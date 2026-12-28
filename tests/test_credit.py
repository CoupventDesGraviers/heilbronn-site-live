"""A refinement must not move the "Found by" credit (build/credit.py)."""

import json
from fractions import Fraction

import pytest

from build import credit
from scripts import check_submission

ANN = {"name": "Ann Finder", "date": "May 2026"}
OLD = Fraction(1, 100)


def moved(gain, name):
    return credit.refinement_problem(OLD * (1 + Fraction(gain)), name, OLD, ANN)


@pytest.mark.parametrize("gain", ["0", "1e-190", "1e-12", "6.7e-8", "9.9e-7"])
def test_refinement_cannot_take_the_credit(gain):
    for name in ("Bob Polisher, June 2026", "Ann Finder and Bob Polisher, June 2026", None):
        assert '"Ann Finder, May 2026"' in moved(gain, name)
    assert moved(gain, "Ann Finder, May 2026") is None


def test_real_improvement_and_lower_value_are_free_to_name_anyone():
    assert moved("1e-6", "Bob, June 2026") is None
    assert moved("0.01", "Bob, June 2026") is None
    assert moved("-1e-12", "Bob, June 2026") is None


def submission(tmp_path, monkeypatch, name, scale):
    """square n=20's coordinates, against a canonical row worth 1/scale of
    them that credits Ann."""
    src = check_submission.ROOT / "data/sources/external/square-n20"
    d = tmp_path / "square-n20"
    d.mkdir()
    (d / "coordinates.txt").write_text((src / "coordinates.txt").read_text())
    (d / "meta.json").write_text(json.dumps({"ref": "x", "credit": name}))
    points = check_submission.parse_coordinates(d / "coordinates.txt", [])
    value = check_submission.verify("square", points)["_value"] / Fraction(scale)
    row = tmp_path / "n20.json"
    row.write_text(json.dumps({"credit": {"found": ANN},
                               "verify": {"value_fraction": str(value)}}))
    monkeypatch.setattr(check_submission, "canonical_path", lambda v, n: row)
    return d


def test_checker_blocks_credit_change_on_refinement(tmp_path, monkeypatch):
    d = submission(tmp_path, monkeypatch, "Bob, June 2026", "1.000000001")
    res = check_submission.check_dir(d)
    assert not res["ok"] and "refinement" in res["problems"][0]
    assert check_submission.check_dir(d, allow_credit_change=True)["ok"]


def test_checker_accepts_refinement_that_keeps_the_credit(tmp_path, monkeypatch):
    d = submission(tmp_path, monkeypatch, "Ann Finder, May 2026", "1.000000001")
    assert check_submission.check_dir(d)["ok"]


def test_checker_accepts_new_finder_on_real_gain(tmp_path, monkeypatch):
    d = submission(tmp_path, monkeypatch, "Bob, June 2026", "1.001")
    assert check_submission.check_dir(d)["ok"]


def test_merged_but_not_yet_ingested_entry_still_holds_the_credit(tmp_path, monkeypatch):
    # Canonical lags: main's copy of the directory already holds Carol's find.
    d = submission(tmp_path, monkeypatch, "Bob, June 2026", "1.01")
    text = (d / "coordinates.txt").read_text()
    files = {"coordinates.txt": text, "meta.json": '{"credit": "Carol, June 2026"}'}
    monkeypatch.setattr(check_submission, "base_file", lambda _d, _b, name: files[name])
    res = check_submission.check_dir(d, base="HEAD")
    assert not res["ok"] and '"Carol, June 2026"' in res["problems"][0]
