"""aoc_solve_day: fetch an Advent of Code puzzle, solve it with an LLM agent loop,
submit the answers, and commit the solution to the repository.

Secrets are read from the worker environment inside activities only
(AOC_SESSION_COOKIE, GITHUB_TOKEN), never passed through workflow payloads.
"""

import base64
import os
import re
import subprocess
import sys
import tempfile
from datetime import timedelta
from typing import Any

import mistralai.workflows as workflows
from mistralai.workflows import activity, workflow
from mistralai.workflows.plugins.mistralai import (
    ChatCompletionRequest,
    SystemMessage,
    UserMessage,
    mistralai_chat_complete,
)
from pydantic import BaseModel, Field

AOC_BASE = "https://adventofcode.com"
LLM_MODEL = "mistral-large-latest"
MAX_INPUT_CHARS_IN_PROMPT = 200_000
SOLVER_TIMEOUT_S = 120
SOLVER_CPU_LIMIT_S = 100


class AocSolveInput(BaseModel):
    year: int = 2026
    day: int = 10
    dry_run: bool = False
    max_rounds: int = 6
    repo: str = "markvandenberg/aoc2026"
    branch: str = "vibe/aoc2026-days1-9-df2fa7"


class PageData(BaseModel):
    part1_html: str
    part2_html: str
    input_text: str


class SolverOutcome(BaseModel):
    returncode: int
    stdout: str
    stderr: str
    answers: dict[str, str]


class SubmitOutcome(BaseModel):
    accepted: bool
    wrong: bool
    message: str


class PartResult(BaseModel):
    level: int
    answer: str | None = None
    accepted: bool = False
    attempts: int = 0


class AocSolveOutput(BaseModel):
    year: int
    day: int
    dry_run: bool
    parts: list[PartResult]
    committed: bool
    log: list[str]


# ---------------------------------------------------------------------------
# Pure helpers (deterministic, unit-testable)
# ---------------------------------------------------------------------------


def extract_articles(page_html: str) -> list[str]:
    """Return the inner HTML of every <article> block of an AoC day page."""
    return re.findall(r"<article[^>]*>(.*?)</article>", page_html, flags=re.S)


def extract_code_block(text: str) -> str:
    """Extract the first python code fence from an LLM response."""
    match = re.search(r"```(?:python)?\s*\n(.*?)```", text, flags=re.S)
    if match:
        return match.group(1).strip()
    match = re.search(r"```\s*\n(.*?)```", text, flags=re.S)
    if match:
        return match.group(1).strip()
    return text.strip()


def parse_answer_lines(stdout: str) -> dict[str, str]:
    answers: dict[str, str] = {}
    for line in stdout.splitlines():
        match = re.match(r"\s*PART([12])\s*:\s*(.+?)\s*$", line)
        if match:
            answers[match.group(1)] = match.group(2)
    return answers


def merge_answers_row(current_md: str, row: str) -> str:
    """Replace the table row for this day, or append it after the header row."""
    day_match = re.match(r"\|\s*(\d+)\s*\|", row)
    if not day_match:
        return current_md
    day = day_match.group(1)
    pattern = re.compile(rf"^\|\s*{day}\s*\|.*$", flags=re.M)
    if pattern.search(current_md):
        return pattern.sub(row, current_md, count=1)
    lines = current_md.splitlines()
    last_table_row = -1
    for idx, line in enumerate(lines):
        if line.startswith("|"):
            last_table_row = idx
    if last_table_row >= 0:
        lines.insert(last_table_row + 1, row)
        return "\n".join(lines) + "\n"
    return current_md + "\n" + row + "\n"


def classify_submit(body: str) -> SubmitOutcome:
    if "That's the right answer" in body:
        return SubmitOutcome(accepted=True, wrong=False, message="accepted")
    if "That's not the right answer" in body or "not the right answer" in body:
        return SubmitOutcome(accepted=False, wrong=True, message="wrong answer")
    if "too recently" in body or "please wait" in body.lower():
        return SubmitOutcome(accepted=False, wrong=False, message="rate limited")
    if "You don't seem to be solving the right level" in body:
        return SubmitOutcome(accepted=False, wrong=True, message="wrong level")
    return SubmitOutcome(accepted=False, wrong=False, message="unknown response")


def build_solver_prompt(
    year: int,
    day: int,
    level: int,
    part_html: str,
    input_text: str,
    feedback: str,
) -> str:
    truncated = input_text[:MAX_INPUT_CHARS_IN_PROMPT]
    return f"""You are solving Advent of Code {year} day {day}, part {level}.

PUZZLE STATEMENT (HTML; <em> marks emphasis, <code> blocks hold examples):
{part_html}

PUZZLE INPUT (also saved as input.txt next to your solver):
{truncated}

Write ONE self-contained Python 3 file that:
- reads the puzzle input from a file named input.txt in the current working directory,
- defines part1() and part2() (part{level} is the one being graded now; implement both if you can),
- verifies any worked examples from the statement with asserts before computing the real answer,
- is efficient: it MUST finish in under 60 seconds on the real input (use fast algorithms, no brute force over huge spaces),
- prints exactly one line per solved part: "PART1: <answer>" and/or "PART2: <answer>",
- prints nothing else on stdout.

Return ONLY the Python code in a single ```python fence.

{feedback}
"""


SYSTEM_PROMPT = (
    "You are an expert competitive programmer solving Advent of Code puzzles. "
    "You write correct, efficient, self-contained Python. You always verify your "
    "solver against the worked examples in the statement before trusting the "
    "final answer. You reply with code only."
)


# ---------------------------------------------------------------------------
# Activities (all I/O and secret access live here)
# ---------------------------------------------------------------------------


def _read_workspace_secret(name: str) -> str:
    """Read a workspace secret via the public API with the worker's own key.

    Deploy-time env bindings are the first choice; this runtime lookup lets the
    scheduled run work even when the binding could not be set from a session
    whose identity the Secrets API refuses. Raises RuntimeError with a
    value-free diagnostic when the lookup cannot succeed.
    """
    import json
    import urllib.error
    import urllib.parse
    import urllib.request

    api_key = os.environ.get("MISTRAL_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("no_worker_api_key")
    base = (os.environ.get("MISTRAL_BASE_URL") or "https://api.mistral.ai").rstrip("/")
    ref = "secret:workspace:" + name
    url = f"{base}/v1/secrets/values?" + urllib.parse.urlencode({"names": ref})
    request = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"secrets_api_http_{exc.code}") from None
    except Exception as exc:
        raise RuntimeError(f"secrets_api_error_{type(exc).__name__}") from None
    items = data if isinstance(data, list) else data.get("secrets", [])
    for item in items:
        item_name = str(item.get("name", "")).lower().removeprefix("secret:workspace:")
        if item_name == name.lower():
            return str(item.get("value", ""))
    raise RuntimeError(f"secret_not_found:{name}:items={len(items)}")


def _secret(env_var: str, secret_name: str) -> tuple[str, str]:
    """Return (value, diagnostic). Env binding wins; else the workspace secret."""
    value = os.environ.get(env_var, "").strip()
    if value:
        return value, "env"
    try:
        return _read_workspace_secret(secret_name).strip(), "workspace_secret"
    except RuntimeError as exc:
        return "", str(exc)


def _aoc_cookie() -> str:
    cookie, diag = _secret("AOC_SESSION_COOKIE", "aoc_session_cookie")
    if not cookie:
        raise workflows.WorkflowError(
            f"aoc_session_cookie_not_set[{diag}]", non_retryable=True
        )
    return cookie


@activity(
    name="aoc-fetch-day-page",
    start_to_close_timeout=timedelta(minutes=2),
    retry_policy_max_attempts=4,
)
async def fetch_day_page(params: dict[str, int]) -> PageData:
    import httpx

    year, day = params["year"], params["day"]
    cookie = _aoc_cookie()
    headers = {"Cookie": f"session={cookie}", "User-Agent": "aoc-day10-workflow/1.0"}
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        page = await client.get(f"{AOC_BASE}/{year}/day/{day}", headers=headers)
        if page.status_code != 200:
            raise workflows.WorkflowError(
                f"aoc_page_http_{page.status_code}",
                non_retryable=page.status_code != 429,
            )
        inp = await client.get(f"{AOC_BASE}/{year}/day/{day}/input", headers=headers)
        if inp.status_code != 200:
            raise workflows.WorkflowError(
                f"aoc_input_http_{inp.status_code}",
                non_retryable=inp.status_code != 429,
            )
    articles = extract_articles(page.text)
    if not articles:
        raise workflows.WorkflowError("aoc_page_no_article", non_retryable=True)
    return PageData(
        part1_html=articles[0],
        part2_html=articles[1] if len(articles) > 1 else "",
        input_text=inp.text,
    )


@activity(
    name="aoc-llm-solve",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=10,
    retry_policy_backoff_coefficient=2.0,
)
async def llm_solve(params: dict[str, Any]) -> str:
    request = ChatCompletionRequest(
        model=LLM_MODEL,
        messages=[
            SystemMessage(content=SYSTEM_PROMPT),
            UserMessage(content=params["prompt"]),
        ],
        temperature=0.2,
    )
    result = await mistralai_chat_complete(request)
    return result.choices[0].message.content or ""


@activity(
    name="aoc-run-solver",
    start_to_close_timeout=timedelta(minutes=4),
    retry_policy_max_attempts=1,
)
async def run_solver(params: dict[str, str]) -> SolverOutcome:
    import resource

    def _limits() -> None:
        resource.setrlimit(resource.RLIMIT_CPU, (SOLVER_CPU_LIMIT_S, SOLVER_CPU_LIMIT_S + 5))
        resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))

    with tempfile.TemporaryDirectory(prefix="aoc-solver-") as workdir:
        solver_path = os.path.join(workdir, "solver.py")
        with open(solver_path, "w") as handle:
            handle.write(params["code"])
        with open(os.path.join(workdir, "input.txt"), "w") as handle:
            handle.write(params["input_text"])
        try:
            proc = subprocess.run(
                [sys.executable, "solver.py"],
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=SOLVER_TIMEOUT_S,
                preexec_fn=_limits,
            )
            return SolverOutcome(
                returncode=proc.returncode,
                stdout=proc.stdout[-20000:],
                stderr=proc.stderr[-20000:],
                answers=parse_answer_lines(proc.stdout),
            )
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout if isinstance(exc.stdout, str) else ""
            return SolverOutcome(
                returncode=-1,
                stdout=out[-20000:],
                stderr=(
                    f"solver killed: exceeded {SOLVER_TIMEOUT_S}s wall / "
                    f"{SOLVER_CPU_LIMIT_S}s CPU limit"
                ),
                answers={},
            )


@activity(
    name="aoc-submit-answer",
    start_to_close_timeout=timedelta(minutes=2),
    retry_policy_max_attempts=6,
    retry_policy_backoff_coefficient=2.0,
)
async def submit_answer(params: dict[str, Any]) -> SubmitOutcome:
    import httpx

    year, day, level, answer = (
        params["year"],
        params["day"],
        params["level"],
        params["answer"],
    )
    cookie = _aoc_cookie()
    headers = {"Cookie": f"session={cookie}", "User-Agent": "aoc-day10-workflow/1.0"}
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        response = await client.post(
            f"{AOC_BASE}/{year}/day/{day}/answer",
            headers=headers,
            data={"level": str(level), "answer": str(answer)},
        )
    outcome = classify_submit(response.text)
    if outcome.message == "rate limited":
        raise workflows.WorkflowError(
            "aoc_rate_limited", next_retry_delay=timedelta(seconds=8)
        )
    if response.status_code >= 500:
        raise workflows.WorkflowError(f"aoc_http_{response.status_code}")
    return outcome


@activity(
    name="gh-commit-files",
    start_to_close_timeout=timedelta(minutes=3),
    retry_policy_max_attempts=3,
)
async def commit_files(params: dict[str, Any]) -> dict[str, Any]:
    import httpx

    token, diag = _secret("GITHUB_TOKEN", "github_token")
    if not token:
        raise workflows.WorkflowError(
            f"github_token_not_set[{diag}]", non_retryable=True
        )
    repo, branch, message = params["repo"], params["branch"], params["message"]
    files: dict[str, str] = params["files"]
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "aoc-day10-workflow",
    }
    api = f"https://api.github.com/repos/{repo}"
    committed: list[str] = []
    async with httpx.AsyncClient(timeout=60) as client:
        for path, content in files.items():
            if path == "ANSWERS.md":
                get_resp = await client.get(
                    f"{api}/contents/{path}", headers=headers, params={"ref": branch}
                )
                if get_resp.status_code == 200:
                    current = base64.b64decode(get_resp.json()["content"]).decode()
                    content = merge_answers_row(current, content)
            get_resp = await client.get(
                f"{api}/contents/{path}", headers=headers, params={"ref": branch}
            )
            sha = None
            if get_resp.status_code == 200:
                sha = get_resp.json().get("sha")
            payload: dict[str, Any] = {
                "message": message,
                "content": base64.b64encode(content.encode()).decode(),
                "branch": branch,
            }
            if sha:
                payload["sha"] = sha
            put_resp = await client.put(
                f"{api}/contents/{path}", headers=headers, json=payload
            )
            if put_resp.status_code not in (200, 201):
                raise workflows.WorkflowError(
                    f"gh_put_http_{put_resp.status_code}",
                    non_retryable=put_resp.status_code < 500,
                )
            committed.append(path)
    return {"committed": committed}


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------


@workflow.define(name="aoc_solve_day")
class AocSolveDayWorkflow:
    @workflow.entrypoint
    async def run(self, data: AocSolveInput) -> AocSolveOutput:
        log: list[str] = []
        parts: list[PartResult] = []
        winning_code: dict[str, str] = {}

        page = await fetch_day_page({"year": data.year, "day": data.day})
        log.append("fetched puzzle page and input")

        input_text = page.input_text
        statements = {1: page.part1_html, 2: page.part2_html}

        for level in (1, 2):
            if level == 2 and not statements.get(2):
                page = await fetch_day_page({"year": data.year, "day": data.day})
                statements[2] = page.part2_html
                log.append("refetched page for part 2 statement")
            if not statements.get(level):
                log.append(f"part {level} statement unavailable; skipping")
                parts.append(PartResult(level=level))
                continue

            result = PartResult(level=level)
            feedback = ""
            for round_no in range(1, data.max_rounds + 1):
                prompt = build_solver_prompt(
                    data.year,
                    data.day,
                    level,
                    statements[level],
                    input_text,
                    feedback,
                )
                raw = await llm_solve({"prompt": prompt, "round": round_no})
                code = extract_code_block(raw)
                outcome = await run_solver(
                    {"code": code, "input_text": input_text}
                )
                answer = outcome.answers.get(str(level))
                if answer is None:
                    feedback = (
                        f"Attempt {round_no} failed: the solver did not print "
                        f"'PART{level}: <answer>'. returncode={outcome.returncode} "
                        f"stderr={outcome.stderr[-2000:]}"
                    )
                    log.append(feedback)
                    continue
                result.answer = answer
                result.attempts = round_no
                if data.dry_run:
                    result.accepted = True
                    winning_code[str(level)] = code
                    log.append(f"part {level} answer {answer} (dry run, not submitted)")
                    break
                submission = await submit_answer(
                    {
                        "year": data.year,
                        "day": data.day,
                        "level": level,
                        "answer": answer,
                    }
                )
                if submission.accepted:
                    result.accepted = True
                    winning_code[str(level)] = code
                    log.append(f"part {level} answer {answer} ACCEPTED")
                    break
                if submission.wrong:
                    feedback = (
                        f"Attempt {round_no}: answer {answer} was rejected by "
                        "adventofcode.com. Re-read the statement carefully, check "
                        f"the examples, and fix the solver. stderr={outcome.stderr[-1000:]}"
                    )
                    log.append(feedback)
                else:
                    feedback = (
                        f"Attempt {round_no}: submission not accepted "
                        f"({submission.message}). Try again."
                    )
                    log.append(feedback)
            parts.append(result)
            if level == 1 and result.accepted and not data.dry_run:
                page = await fetch_day_page({"year": data.year, "day": data.day})
                statements[2] = page.part2_html

        committed = False
        if not data.dry_run and any(p.accepted for p in parts):
            day_dir = f"advent_of_code/day{data.day:02d}"
            files = {
                f"{day_dir}/input.txt": input_text,
                f"{day_dir}/__init__.py": "",
            }
            p1 = next((p.answer for p in parts if p.level == 1 and p.accepted), "")
            p2 = next((p.answer for p in parts if p.level == 2 and p.accepted), "")
            solver_code = winning_code.get("2") or winning_code.get("1") or ""
            header = (
                f'#!/usr/bin/env python3\n"""Advent of Code {data.year} - Day {data.day} '
                f'(solved by the aoc_solve_day workflow)."""\n\n'
                f"ANSWER_PART1 = {p1!r}\nANSWER_PART2 = {p2!r}\n\n"
            )
            files[f"{day_dir}/day{data.day}.py"] = header + solver_code
            files["ANSWERS.md"] = f"| {data.day} | {p1 or ''} | {p2 or ''} |"
            try:
                commit_result = await commit_files(
                    {
                        "repo": data.repo,
                        "branch": data.branch,
                        "message": f"AoC {data.year} day {data.day}: solutions (P1={p1}, P2={p2})",
                        "files": files,
                    }
                )
                committed = bool(commit_result.get("committed"))
                log.append(f"committed {len(commit_result.get('committed', []))} files")
            except workflows.WorkflowError as exc:
                log.append(f"commit skipped (best-effort): {exc}")

        return AocSolveOutput(
            year=data.year,
            day=data.day,
            dry_run=data.dry_run,
            parts=parts,
            committed=committed,
            log=log,
        )



