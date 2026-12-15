"""Tests for the aoc_solve_day workflow: pure helpers plus a full dry-run
execution with the network/LLM activities faked."""

import asyncio
from datetime import timedelta

from mistralai.workflows import activity
from mistralai.workflows.testing import create_test_worker

from worker.workflows import aoc_solve_day as mod


def test_extract_articles() -> None:
    html = "<main><article><p>one</p></article><article><p>two</p></article></main>"
    assert mod.extract_articles(html) == ["<p>one</p>", "<p>two</p>"]


def test_extract_code_block() -> None:
    assert mod.extract_code_block("```python\nprint(1)\n```") == "print(1)"
    assert mod.extract_code_block("```\nprint(2)\n```") == "print(2)"
    assert mod.extract_code_block("print(3)") == "print(3)"


def test_parse_answer_lines() -> None:
    out = "noise\nPART1: 42\nPART2:  43 \n"
    assert mod.parse_answer_lines(out) == {"1": "42", "2": "43"}


def test_classify_submit() -> None:
    assert mod.classify_submit("That's the right answer!").accepted
    assert mod.classify_submit("That's not the right answer").wrong
    assert mod.classify_submit("You gave an answer too recently").message == "rate limited"


def test_merge_answers_row() -> None:
    md = "# t\n\n| Day | P1 |\n|-----|----|\n| 9 | 1 | 2 |\n"
    assert mod.merge_answers_row(md, "| 9 | 7 | 8 |") == (
        "# t\n\n| Day | P1 |\n|-----|----|\n| 9 | 7 | 8 |\n"
    )
    assert mod.merge_answers_row(md, "| 10 | 3 | 4 |").endswith("| 10 | 3 | 4 |\n")


@activity(name="aoc-fetch-day-page")
async def fake_fetch(params: dict) -> mod.PageData:
    return mod.PageData(
        part1_html="<p>part one statement</p>",
        part2_html="<p>part two statement</p>",
        input_text="hello input",
    )


@activity(name="aoc-llm-solve")
async def fake_llm(params: dict) -> str:
    return "```python\nprint('PART1: 42')\nprint('PART2: 43')\n```"


@activity(name="aoc-submit-answer")
async def fake_submit(params: dict) -> mod.SubmitOutcome:
    return mod.SubmitOutcome(accepted=True, wrong=False, message="accepted")


@activity(name="gh-commit-files")
async def fake_commit(params: dict) -> dict:
    return {"committed": list(params["files"].keys())}


async def test_workflow_dry_run(temporal_env, monkeypatch) -> None:
    monkeypatch.setattr(mod, "fetch_day_page", fake_fetch)
    monkeypatch.setattr(mod, "llm_solve", fake_llm)
    monkeypatch.setattr(mod, "submit_answer", fake_submit)
    monkeypatch.setattr(mod, "commit_files", fake_commit)
    async with create_test_worker(
        temporal_env,
        workflows=[mod.AocSolveDayWorkflow],
        activities=[fake_fetch, fake_llm, mod.run_solver, fake_submit, fake_commit],
    ):
        handle = await temporal_env.client.start_workflow(
            "aoc_solve_day",
            {"year": 2026, "day": 10, "dry_run": True},
            id="test-aoc-dry-run",
            task_queue="test-task-queue",
            execution_timeout=timedelta(seconds=120),
        )
        result = await asyncio.wait_for(handle.result(), timeout=150)
    assert result["parts"][0]["answer"] == "42"
    assert result["parts"][0]["accepted"] is True
    assert result["parts"][1]["answer"] == "43"
    assert result["committed"] is False
