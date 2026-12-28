"""Who gets the "Found by" line. Stdlib only: scripts/check_submission.py
imports this on untrusted pull requests, before anything is installed.

An external submission's meta.json credit is shown when its value beats the
record ledger (data/curated/records.json) or the ledger has no entry. Within
the ledger's window the ledger's own credit stands.

Re-polishing someone's coordinates always raises the value a little, so
"higher value" alone must not move the credit: a gain below MIN_FINDER_GAIN
leaves it with whoever holds it (see refinement_problem)."""

import re
from fractions import Fraction

from .config import load_curated
from .verify_exact import PI

# Relative gain below which a submission counts as a refinement of the
# current entry. In the history up to December 2026, refinements gained less
# than this and new arrangements more. The one exception (convex n=14,
# +3.3e-7) is the kind of case a maintainer decides.
MIN_FINDER_GAIN = Fraction(1, 10 ** 6)

# A submitter credit is "Name" or "Name, [Month] YYYY".
_MONTHS = ("January|February|March|April|May|June|July|August|September|"
           "October|November|December")
_CREDIT_RE = re.compile(r"^(.+?),\s*((?:%s)\s+\d{4}|\d{4})$" % _MONTHS)


def parse_credit(credit):
    """{"name", "date"} from a meta.json credit string."""
    credit = credit.strip()
    m = _CREDIT_RE.match(credit)
    return ({"name": m.group(1), "date": m.group(2)} if m
            else {"name": credit, "date": None})


def format_credit(found):
    return found["name"] + (f", {found['date']}" if found.get("date") else "")


def normalized(variant, frac):
    """The normalized value as an exact rational where it is one; for the
    circle, the raw disk area / pi with pi to 100 digits (only ever compared
    against the ledger's few-digit decimals, so that is exact enough)."""
    return frac / PI if variant == "circle" else frac


def record_window(entry):
    """Return (low, high) exact bounds implied by the ledger's recorded value,
    or None if it has none. Truncated entries ("+", lower_bound) usually mean
    value in [d, d+ulp) but were sometimes roundings (square n=7: proven
    optimum .0838590… recorded as .08386+), so accept the union of both:
    [d - ulp/2, d + ulp). Values below that are genuinely BELOW the record,
    at or above the top genuinely IMPROVE on it."""
    d = entry["decimal"]
    if d is None:
        return None
    frac = Fraction(d)
    decimals = len(d.split(".")[1]) if "." in d else 0
    ulp = Fraction(1, 10 ** decimals) if decimals else Fraction(1)
    if entry["lower_bound"]:
        return (frac - ulp / 2, frac + ulp)
    return (frac - ulp / 2, frac + ulp / 2)


def record_relation(variant, entry, value):
    """How an exact value relates to the ledger's recorded one."""
    if entry is None:
        return "NEW"
    window = record_window(entry)
    if window is None:
        return "OK"
    value = normalized(variant, value)
    if value < window[0]:
        return "BELOW"
    if value >= window[1]:
        return "IMPROVES"
    return "OK"


def meta_credit_shown(variant, n, value):
    """Whether an external submission at this value would have its meta.json
    credit shown, rather than one fixed by the ledger or the overrides."""
    key = f"{variant}/{n}"
    override = load_curated("overrides.json").get(key) or {}
    if (override.get("credit") or {}).get("found"):
        return False
    entry = load_curated("records.json").get(key)
    return record_relation(variant, entry, value) in ("IMPROVES", "NEW")


def refinement_problem(value, credit, holder_value, holder):
    """Why this submission may not take over the credit, or None.

    value, credit: the submission's exact value and meta.json credit string.
    holder_value, holder: the current entry's value and {"name", "date"}."""
    if value < holder_value or value >= holder_value * (1 + MIN_FINDER_GAIN):
        return None
    name = parse_credit(credit)["name"] if credit else None
    if name == holder["name"]:
        return None
    gain = float((value - holder_value) / holder_value)
    return (f"the credit would move from \"{holder['name']}\" to "
            f"\"{name or 'nobody'}\" for a relative gain of {gain:.1e}. Below "
            f"{float(MIN_FINDER_GAIN):.0e} a submission is a refinement and the "
            f"finder keeps the credit: set `credit` to "
            f"\"{format_credit(holder)}\", keep the original `ref` and `note`, and "
            f"add \"Coordinates refined by <your name>, Month YYYY.\" to the "
            f"`note`. If this is a different arrangement, or the current credit "
            f"is wrong, say so in the PR and a maintainer will decide")
