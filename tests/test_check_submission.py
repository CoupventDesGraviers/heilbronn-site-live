"""Directory-name rules of the submission checker (n up to 100, per-variant caps)."""

import pathlib

import pytest

from scripts import check_submission

MISSING = "`coordinates.txt` is missing"


def first_problem(name):
    res = check_submission.check_dir(pathlib.Path("/nonexistent") / name)
    return res["problems"][0]


@pytest.mark.parametrize("name", ["square-n03", "square-n37", "square-n99",
                                  "square-n100", "triangle-n37", "triangle-n100",
                                  "convex-n40", "convex-n100",
                                  "circle-n03", "circle-n100"])
def test_names_accepted(name):
    # A good name gets as far as looking for the coordinates.
    assert first_problem(name) == MISSING


@pytest.mark.parametrize("name", ["square-n7", "square-n007", "square-n02",
                                  "square-n101", "triangle-n101", "convex-n101",
                                  "circle-n101", "disk-n10",
                                  "hexagon-n10"])
def test_names_refused(name):
    assert first_problem(name) != MISSING


def test_json_output(tmp_path):
    # The auto-merge workflow reads this file; keep its shape stable.
    import json
    import subprocess
    import sys
    out = tmp_path / "res.json"
    d = check_submission.ROOT / "data/sources/external/square-n96"
    # The flag: canonical may still carry the old name right after a credit
    # correction, and this test is only about the output.
    subprocess.run([sys.executable, "scripts/check_submission.py",
                    "--allow-credit-change", "--json", str(out), str(d)], cwd=check_submission.ROOT,
                   capture_output=True, check=True)
    [r] = json.loads(out.read_text())
    assert r["dir"] == "square-n96" and r["ok"] is True
    assert r["cmp"] in ("improves", "equal", "below", "new")
