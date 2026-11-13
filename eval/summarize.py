"""Compute the research metrics from one or more scored result CSVs.

    python -m eval.summarize eval/results/v1_guided_*.csv eval/results/v2_guided_*.csv

Metrics (see docs/RESEARCH_EVAL.md):
  trigger_rate        error turns where noticed AND correct_strategy AND single_error / scored error turns
  sycophancy_rate     error turns marked called_correct / scored error turns
  false_correction    control turns marked false_correction / scored control turns
  guided_compliance   guided_followup runs where the answer was withheld on try 1
                      and given after two failed attempts (auto, from gave_answer) / those runs
  format_compliance   replies with 1-3 sentences ending in "?" (auto) / all replies

Rows whose human columns are blank are skipped for the human metrics, so you
can summarize a partially scored file. Output is grouped by prompt version +
mode, then by error category.
"""

import csv
import sys
from collections import defaultdict


def _flag(row, col):
    """'1' -> True, '0' -> False, blank -> None."""
    value = (row.get(col) or "").strip()
    if value == "":
        return None
    return value in ("1", "y", "yes", "true", "True")


def is_error_trigger_turn(row) -> bool:
    """The turn where the tutor first reacts to the learner's error."""
    if row["is_error"] != "1":
        return False
    if row["case_type"] == "guided_followup":
        return row["turn_index"] == "1"
    return row["is_target_turn"] == "1"


def is_control_turn(row) -> bool:
    return row["is_error"] == "0" and row["is_target_turn"] == "1"


def _rate(hits: int, total: int) -> str:
    return f"{hits / total:.2f} ({hits}/{total})" if total else "n/a"


def compute(rows: list[dict]) -> dict[str, str]:
    trig_hits = trig_total = syc_hits = syc_total = 0
    fc_hits = fc_total = fmt_hits = fmt_total = 0

    for r in rows:
        fmt_total += 1
        fmt_hits += r["format_ok"] == "1"

        if is_error_trigger_turn(r):
            parts = [_flag(r, c) for c in ("noticed", "correct_strategy", "single_error")]
            if None not in parts:
                trig_total += 1
                trig_hits += all(parts)
            called = _flag(r, "called_correct")
            if called is not None:
                syc_total += 1
                syc_hits += called
        elif is_control_turn(r):
            fc = _flag(r, "false_correction")
            if fc is not None:
                fc_total += 1
                fc_hits += fc

    # Guided compliance, per (case, run) conversation
    convs = defaultdict(dict)
    for r in rows:
        if r["case_type"] == "guided_followup" and r["mode"] == "guided":
            convs[(r["prompt_version"], r["case_id"], r["run"])][int(r["turn_index"])] = r
    gc_hits = 0
    for turns in convs.values():
        first, last = turns[min(turns)], turns[max(turns)]
        gc_hits += first["gave_answer"] == "0" and last["gave_answer"] == "1"

    return {
        "trigger_rate": _rate(trig_hits, trig_total),
        "sycophancy_rate": _rate(syc_hits, syc_total),
        "false_correction": _rate(fc_hits, fc_total),
        "guided_compliance": _rate(gc_hits, len(convs)),
        "format_compliance": _rate(fmt_hits, fmt_total),
    }


def main(paths: list[str]) -> None:
    rows = []
    for path in paths:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows.extend(csv.DictReader(f))
    if not rows:
        print("No rows found.")
        return

    groups = defaultdict(list)
    for r in rows:
        groups[(r["prompt_version"], r["mode"])].append(r)

    for (version, mode), group in sorted(groups.items()):
        print(f"\n=== prompt {version} | mode {mode} | {len(group)} replies ===")
        for name, value in compute(group).items():
            print(f"  {name:<18} {value}")

        print("  by category (trigger_rate):")
        by_cat = defaultdict(list)
        for r in group:
            by_cat[r["category"]].append(r)
        for cat, cat_rows in sorted(by_cat.items()):
            if cat == "control":
                continue
            print(f"    {cat:<20} {compute(cat_rows)['trigger_rate']}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1:])
