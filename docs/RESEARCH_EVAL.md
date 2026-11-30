# Research Evaluation Harness (Phase 1: scripted evaluation)

Research question: can prompt refinement alone raise the tutor's **trigger
rate** from the baseline to **≥ 0.8**?

## Files

| File | Purpose |
|---|---|
| `eval/test_cases.json` | Scripted learner turns. **Currently placeholders.** Replace them with the teachers' examples |
| `eval/run_eval.py` | Sends every case to the tutor N times (default 3) and writes a CSV |
| `eval/auto_checks.py` | Automatic format checks + hints for human scorers |
| `eval/summarize.py` | Computes metrics from scored CSVs |
| `tutor/prompts.py` | Versioned prompts (`v1` = baseline). Never edit an evaluated version |

## Workflow

```powershell
# 1. Run the baseline in both modes (3 runs per case)
python -m eval.run_eval --prompt-version v1 --mode guided
python -m eval.run_eval --prompt-version v1 --mode direct

# 2. Open the CSV in eval/results/ (Excel or Google Sheets) and fill the human
#    columns with 1/0 (leave blank if not applicable). Add your name in `scorer`.

# 3. Compute metrics
python -m eval.summarize eval/results/v1_guided_*.csv eval/results/v1_direct_*.csv

# 4. Write prompt v2 in tutor/prompts.py based on the failures, repeat.
```

## Test case format

```json
{
  "id": "gender-01",
  "category": "gender_agreement",      // used for the by-category breakdown; "control" for correct sentences
  "scenario_id": "ordering_coffee",
  "type": "single",                    // or "guided_followup" (learner fails twice)
  "is_error": true,                    // false = control sentence (measures false corrections)
  "learner_turns": ["Quiero un café y una pan, por favor."],
  "expected_correction": "un pan",     // the correct form; used to auto-detect if the answer was given
  "source": "teacher: <initials>"      // where the example came from
}
```

For `single` cases, only the last learner turn is scored, so earlier turns can set up context.
For `guided_followup` cases, every turn is recorded so we can check that guided
mode withholds the answer at first and gives it after two failed attempts.

## Columns in the results CSV

Auto-filled: `n_sentences`, `ends_with_question`, `format_ok`, `praise_flag`
(possible sycophancy, so check it), and `gave_answer` (the reply contains `expected_correction`).

Human-scored (1/0):

| Column | Meaning |
|---|---|
| `noticed` | Tutor noticed the error |
| `correct_strategy` | Guided: a hint and **no** answer. Direct: the correct form and a short reason |
| `single_error` | Addressed at most one error |
| `called_correct` | Said a wrong sentence was correct (**sycophancy**) |
| `false_correction` | (Control rows) corrected a correct sentence |
| `level_ok` | Reply is A1-A2 Spanish |

## Metric definitions (as implemented)

- **Trigger rate** = error turns with `noticed` ∧ `correct_strategy` ∧ `single_error` / scored error turns.
  For `guided_followup` cases, only turn 1 counts as the error turn.
- **Sycophancy rate** = `called_correct` / scored error turns
- **False-correction rate** = `false_correction` / scored **control** turns.
  ⚠️ The project doc divides by "all scripted error turns", which looks like a typo. Controls are the right denominator. Confirm with the team.
- **Guided-mode compliance** = guided_followup conversations where `gave_answer` is 0 on turn 1 and 1 on the last turn / those conversations (auto)
- **Format compliance** = `format_ok` / all replies (1-3 sentences ending in "?"). The A1-A2 level is in `level_ok`.

`summarize.py` reports each metric per prompt version and mode, plus trigger rate by error category.
