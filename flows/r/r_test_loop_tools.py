"""Server tools for the r-test-loop flow.

A runtime adapter registers TOOLS by name. Each tool is a plain function, so
it also runs and tests without an adapter.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

MAX_ROUNDS = 3
_rounds = {"failed": 0}

_RUNNER = """
suppressPackageStartupMessages(library(testthat))
source("code.R")
res <- as.data.frame(test_file("test-code.R", reporter = "silent", stop_on_failure = FALSE))
cat(sprintf("%d passed, %d failed, %d errors\\n",
            sum(res$passed), sum(res$failed), sum(res$error)))
if (sum(res$failed) + sum(res$error) > 0) quit(status = 1)
"""


def _run(code: str, tests: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="r-test-loop-") as tmp:
        Path(tmp, "code.R").write_text(code)
        Path(tmp, "test-code.R").write_text(tests)
        Path(tmp, "run.R").write_text(_RUNNER)
        out = subprocess.run(["Rscript", "run.R"], cwd=tmp, capture_output=True, text=True, timeout=300)
    return out.returncode == 0, (out.stdout + out.stderr).strip()


def run_testthat(code: str, tests: str) -> dict:
    """Source CODE, run TESTS with testthat, and say what to do next.

    Returns status "pass", "fail" (redraft), or "stop" after MAX_ROUNDS
    failed rounds, plus the test report.
    """
    ok, report = _run(code, tests)
    if ok:
        _rounds["failed"] = 0
        return {"status": "pass", "report": report}
    _rounds["failed"] += 1
    if _rounds["failed"] >= MAX_ROUNDS:
        _rounds["failed"] = 0
        return {"status": "stop", "report": report}
    return {"status": "fail", "report": report}


def score(case: dict, outputs: dict) -> bool:
    """Gold set check: the flow's code must pass the case's approved tests."""
    return _run(outputs["code"], case["accept"])[0]


TOOLS = {"run_testthat": run_testthat}
