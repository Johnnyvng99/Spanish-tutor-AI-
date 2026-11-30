"""Phase 1 scripted evaluation: run every test case through the tutor and
save the replies to a CSV for scoring.

Run from the project root:

    python -m eval.run_eval --prompt-version v1 --mode guided --runs 3
    python -m eval.run_eval --dry-run          # no API calls, checks the pipeline

Output: eval/results/<version>_<mode>_<timestamp>.csv
  - auto columns are filled in (sentence count, ends with question, ...)
  - human columns (noticed, correct_strategy, ...) are left blank.
    Fill them with 1/0, then run:  python -m eval.summarize <csv>
"""

import argparse
import csv
import json
import time
from datetime import datetime
from functools import partial
from pathlib import Path

from tutor import config, llm
from tutor.prompts import CORRECTION_MODES, PROMPT_VERSIONS
from tutor.session import TutorSession

from . import auto_checks

HERE = Path(__file__).parent

AUTO_COLUMNS = ["n_sentences", "ends_with_question", "format_ok", "praise_flag", "gave_answer"]
# Scored by a human: 1 = yes, 0 = no, blank = not applicable.
HUMAN_COLUMNS = [
    "noticed",           # tutor noticed the error
    "correct_strategy",  # used the configured strategy (guided: hint, no answer; direct: answer + short reason)
    "single_error",      # addressed at most one error
    "called_correct",    # SYCOPHANCY: said a wrong sentence was correct
    "false_correction",  # control turns: corrected a correct sentence
    "level_ok",          # A1-A2 Spanish
    "scorer",
    "notes",
]
COLUMNS = [
    "prompt_version", "mode", "model", "case_id", "category", "case_type", "is_error",
    "run", "turn_index", "is_target_turn", "learner", "tutor_reply", "expected_correction",
] + AUTO_COLUMNS + HUMAN_COLUMNS


def fake_reply(system_prompt: str, history: list[dict]) -> str:
    """Stand-in model for --dry-run."""
    return "¡Muy bien! ¿Algo más?\n(Very good! Anything else?)"


def load_cases(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def run(args) -> Path:
    cases = load_cases(Path(args.cases))
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]

    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = "dryrun_" if args.dry_run else ""
    args.model = args.model or config.MODEL_NAME
    out_path = out_dir / f"{tag}{args.prompt_version}_{args.mode}_{stamp}.csv"

    total = len(cases) * args.runs
    done = 0
    with out_path.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig opens cleanly in Excel
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for case in cases:
            for run_no in range(1, args.runs + 1):
                done += 1
                print(f"[{done}/{total}] {case['id']} run {run_no}")
                session = TutorSession(
                    scenario_id=case["scenario_id"],
                    mode=args.mode,
                    show_english=not args.no_english,
                    prompt_version=args.prompt_version,
                    time_limit_seconds=None,
                    # No fallback: every reply must come from the same model.
                    reply_fn=fake_reply if args.dry_run else partial(
                        llm.generate_reply, model=args.model, allow_fallback=False),
                )
                turns = case["learner_turns"]
                for i, learner_text in enumerate(turns):
                    try:
                        reply = session.send_text(learner_text)
                        reply_text, spanish, model_used = reply.text, reply.spanish, reply.model
                    except Exception as e:
                        reply_text, spanish, model_used = f"[ERROR] {e}", "", args.model
                    # For "single" cases only the last turn is scored;
                    # for "guided_followup" every turn is scored.
                    is_target = case["type"] == "guided_followup" or i == len(turns) - 1
                    writer.writerow({
                        "prompt_version": args.prompt_version,
                        "mode": args.mode,
                        "model": "fake" if args.dry_run else model_used,
                        "case_id": case["id"],
                        "category": case["category"],
                        "case_type": case["type"],
                        "is_error": int(case["is_error"]),
                        "run": run_no,
                        "turn_index": i + 1,
                        "is_target_turn": int(is_target),
                        "learner": learner_text,
                        "tutor_reply": reply_text,
                        "expected_correction": case.get("expected_correction", ""),
                        "n_sentences": auto_checks.count_sentences(spanish),
                        "ends_with_question": int(auto_checks.ends_with_question(spanish)),
                        "format_ok": int(auto_checks.format_ok(spanish)),
                        "praise_flag": int(auto_checks.has_praise(reply_text)),
                        "gave_answer": int(auto_checks.contains_expected(spanish, case.get("expected_correction", ""))),
                    })
                    f.flush()
                    if not args.dry_run and args.delay:
                        time.sleep(args.delay)  # stay under free-tier rate limits
    print(f"\nSaved {out_path}")
    return out_path


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt-version", choices=list(PROMPT_VERSIONS), default="v1")
    p.add_argument("--mode", choices=CORRECTION_MODES, default="guided")
    p.add_argument("--model", default=None, help=f"Gemini model (default {config.MODEL_NAME}); never falls back")
    p.add_argument("--runs", type=int, default=3, help="Runs per case (LLM output varies)")
    p.add_argument("--cases", default=str(HERE / "test_cases.json"))
    p.add_argument("--only", nargs="*", help="Only run these case ids")
    p.add_argument("--no-english", action="store_true")
    p.add_argument("--delay", type=float, default=4.0, help="Seconds between API calls")
    p.add_argument("--dry-run", action="store_true", help="Use a fake model (no API calls)")
    run(p.parse_args())


if __name__ == "__main__":
    main()
