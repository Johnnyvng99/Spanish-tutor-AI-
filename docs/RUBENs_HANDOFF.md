# Spanish Tutor AI — SLA V2: Ruben's Handoff

**To:** Eric and Johnny
**From:** Ruben
**Branch:** `ruben-sla-v2`
**Latest commit:** `b52e79e`

- I've finished the SLA V2 prompting logic and preliminary evaluation. The changes are on my GitHub branch `ruben-sla-v2` and ready for integration.
- I have several Spanish teachers that will play with the chatbot as if they were Spanish 1 and Spanish 2 for non-natives. They're not very tech saavy, so a link to a website is pretty much their speed. So, I'll leave that to you guys.
- All we need from the teachers is the transcript of their conversations. I think we should have each teacher try each scenario at least 2 times.
- The logic I created for V2 is completely based on sla-methodology, and works better than any other conversation bot I've worked with - Excellent!
- The tests are promising, and show that prompting can achieve results >= .8 - but it might not be a realistic goal with the time we have. However, I think we'll have plenty of material that suggests it can be done.

## 1. Files and their purposes

| File | Purpose |
|---|---|
| `tutor/prompts.py` | Implements Lucía's V2 SLA conversation rules, including negotiation for meaning, pushed output, scaffolding, and guided/direct correction. V1 remains available. |
| `docs/SLA-V2_RATIONALE.md` | Explains the pedagogical reasoning, development changes, and evaluation findings. |
| `eval/test_cases_AIR_75.json` | Contains 75 SLA test cases across three conversational scenarios. |
| `eval/summarize_air.py` | Prepares scored evaluation files, calculates Appropriate Intervention Rate (AIR), and exports a CSV summary. |
| `eval/results/v2_guided_air_75_report.csv` | Original Gemini evaluation responses. |
| `eval/results/v2_guided_air_75_scored.csv` | Responses evaluated using the AIR rubric. |
| `eval/results/v2_guided_air_75_summary.csv` | Final evaluation summary, including passed and failed cases. |

None of Eric's original application and evaluation modules were modified.

## 2. Frontend integration

Since the application already supports three scenarios in `tutor/scenarios.py`:

- **Ordering coffee** — Learners interact with Lucía at Café La Jacaranda.
- **Introductions** — Learners introduce themselves and exchange personal information.
- **Asking directions** — Learners ask about places and directions around Coyoacán.

**Suggested frontend changes: to me, these are the most pressing, but I leave that to your discretion.**

- Make V2 the default for teacher testing, while keeping V1 available internally. V2 currently requires explicit activation, such as `TUTOR_PROMPT_VERSION=v2`.
- Make the three scenarios easy to select and clearly display each scenario's conversational goals.
- Default to **guided correction** and **Spanish-only interaction** for the teacher prototype.
- Verify that changing scenarios starts a fresh session with the correct opening message.
- Verify microphone input, synthesized speech, and conversation history. Speech should not read Markdown formatting aloud. It reads "asterisk asterisk *inserted word* asterisk asterisk"

These are frontend integration suggestions, not changes I've made to `app.py`.

## 3. Evaluation results

The metric I used is Appropriate Intervention Rate (AIR): AIR = Pedagogically appropriate responses / Total scored responses x 100. It evaluates the appropriateness of Lucia's conversational interventions, and **not whether learners actually acquire Spanish**.

| Scenario | AIR |
|---|---:|
| Ordering coffee | 84% (21/25) |
| Introductions | 64% (16/25) |
| Asking directions | 72% (18/25) |
| **Overall** | **73.3% (55/75)** |

There were no API errors.

Lucía was particularly consistent at handling English code-switching and avoiding unnecessary corrections. Remaining weaknesses include missed clarification opportunities, inconsistent pushed output, and occasionally giving too much help too soon.

These scores describe responses judged against a predefined rubric; they do not demonstrate actual language acquisition. The scored CSV and rationale provide further details.

## 4. Before sharing with teachers

I recommend a short end-to-end check of all three scenarios to ensure V2, guided correction, language display, microphone input, speech playback, and conversation history work together.

Once stable, I'd like to share the prototype with five Spanish 1/2 teachers for informal feedback on its conversational behavior, novice-level appropriateness, and pedagogical usefulness.

The team should provide a simple way for teachers to access the app, ideally through a hosted link rather than requiring a local installation. For our Team's meet for 11/19, I should have an update from Bluehost.com.

My immediate goal is a working, accessible prototype—not additional architectural changes to prompts.py - until after we get feedback from teachers.

Thanks,
Rubén
