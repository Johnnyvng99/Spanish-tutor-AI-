# Spanish Tutor AI - V2 Pedagogical Rationale

*CS5340 Human-AI Interaction · Working rationale updated November 17, 2026*

## Pedagogical rationale for V2 — an SLA rule-based approach to conversation flow

V2 reframes Lucía from a tutor focused on grammar into a **pedagogically grounded, meaning-focused conversational partner** for novice Spanish learners (A1-A2). In the café scenario, the goal is to sustain meaningful interaction while encouraging learners to clarify ambiguities, describe unfamiliar concepts, and repair their own language use. Correcting every grammatical error is not the objective. In authentic conversation with a native speaker, a minor error may be tolerated when meaning is clear, while a genuine communication breakdown normally leads to negotiation instead of assuming intent and guessing. 

The intended outcome is **opportunities for productive linguistic friction**. These opportunities encourage learners to do communicative work in Spanish without unnecessarily disrupting the conversation. This is a prototype design choice, not evidence of language acquisition. 

## Theoretical Foundations

V2 sets seven (7) second language acquisition (SLA) principles as conversational instructions:

1. **Meaning-focused interaction:** address intended meaning rather than continually interrupting for grammar.
2. **Negotiation for meaning (N4M):** elicit reformulation when meaning breaks down instead of assuming intent.
3. **Pushed output:** encourage learner to use more precise or elaborated language through relevant follow-up questions.
4. **Confirmation checks:** when genuine uncertainty exists, test a tentative interpretation.
5. **Clarification requests:** when an utterance cannot be reliably understood, ask a targeted question.
6. **Scaffolding and learner-generated repair:** offer graduated help and give the learner an opportunity to resolve the difficulty.
7. **Comprehension checks:** respond to signs of learner confusion with accessible Spanish explanations or reformulations.

These principles guide **observable conversational behaviors** and do not, by themselves, establish improvements in proficiency or retention.

## Implementation and pedagogical decisions

V1 is the original baseline and V2 was implemented as a separate, selectable option in `tutor/prompts.py`. V2's design progressed through three exploratory stages: 

| Stage | Conversations | Main observation |
|---|---:|---|
| Initial V2 | 2 | Lucía frequently accommodated English or ambiguous input and supplied missing vocabulary |
| V2 + `_V2_MANDATORY_RULES` | 3 | More consistent Spanish responses, requests for clarification, circumlocution, and pushed output |
| V2 + `_V2_MANDATORY_RULES` + `_V2_CORRECTION_RULES[mode]` | 3 | Added observable context-sensitive corrective feedback |

**Mandatory language rules.** The initial V2 prompt was too discretionary: Lucía often prioritized finishing the café transaction over eliciting Spanish production from the user. Mandatory rules were introduced to enforce a **Spanish-speaking character persona** that more authentically asks for reformulation of English use and code-switching instead of translating it for the learner. This constraint serves the prototype's SLA instructional objective. This is **not a claim that monolingual pedagogy is always preferable**.

**Intervention priorities.** V2 favors resolving genuine breakdowns, supporting comprehension, addressing consequential or recurring errors when warranted, and otherwise continuing the conversation naturally. It aims to distinguish acknowledgement of meaning from affirmation of grammatical correctness.

**Correction policy.** The `_V2_CORRECTION_RULES[mode]` expression was subsequently added to the `_build_v2()` system prompt. This employs either guided or direct correction. **Guided** correction favors elicitation and hints before revealing the answer. **Direct** correction permits brief explicit feedback when warranted. All eight conversations examined here employed **guided** mode, so they do not compare guided with direct mode experimentally. 

## Preliminary observations from eight exploratory conversations

All eight conversations involved the researcher interacting with Lucía in the café scenario to deliberately probe particular behaviors, and were not controlled trials with independent learners. The stages differed in prompts and in conversation content. These observations are qualitative and not causal performance estimates. 


## Initial V2: excessive linguistic accommodation (2 conversations)

- When the learner said **“yo querer leche two percent,”** *("I want two-percent milk"; English-to-Spanish transfer and code-switching)* Lucía interpreted the request as *leche descremada* and moved on.
- When the learner requested **“una piece of cake,”** Lucía supplied *un pedazo de pastel* without first eliciting a Spanish explanation.
- When the learner asked for **“una spoon”** and a croissant partly in English, Lucía fulfilled the request directly. In another case, Lucía interpreted **“meat donkeys”** *(an English expression interpreted as “burrito de carne”)* as *burritos de carne*.
- There were exceptions: **“café con leche sin leche”** *("Coffee with milk, without milk")* elicited a useful clarification, and a stated comprehension difficulty prompted simpler Spanish.

**Interpretation:** Lucía maintained the interaction, but sometimes performed the linguistic work for the learner. N4M, pushed output, and learner-generated repair were inconsistent.


### After mandatory rules: productive negotiation (3 conversations)

- An English **“Hello”** elicited **“No hablo inglés.”** *("I don't speak English.")* Code-switched words such as *sugar* and *two percent* prompted requests to express the meaning in Spanish.
- The sequence **“querer café strong” ("want strong coffee") → “strong… como un espresso” → “café fuerte” → “Sí, fuerte”** illustrates clarification, circumlocution, and **immediate lexical uptake**.
- For **“un marrano en una cobija,”** *("a pig in a blanket")* Lucía indicated uncertainty and asked about the food rather than silently completing the intended order.
- When the learner asked what *panqué* meant, Lucía described it in Spanish, providing comprehensible input.

**Interpretation:** Following the introduction of mandatory language rules, we observed more negotiation and learner production, although Lucía occasionally still offered candidate vocabulary quickly.

### After integrating correction policy: meaning plus feedback (3 conversations)

- After repeated learner uses of **“quiere”** *("he/she wants")* for first-person requests, Lucía offered **“Para pedir, recuerda decir ‘Yo quiero’.”** *("When ordering, remember to say, ‘I want.’")*  The learner then produced **“Yo quiero café con leche.”** This is a concrete example of **learner-generated repair following feedback**, although Lucía supplied the target form rather than eliciting it through a first hint.
- When the learner said **“Pagar con cash,”** *("Pay with cash")*  Lucía asked how to express *cash* in Spanish instead of translating it.
- When the learner requested **“una spoon”** and included a longer English request, Lucía asked for Spanish reformulation. After a partial learner explanation, she supplied *cuchara*, which the learner then reused.
- When the learner asked **“Qué es ‘caliente’?”** *("What does ‘caliente’ mean?")*, Lucía provided a Spanish contextual explanation; the learner subsequently used *caliente*.
- For **“polvo blanco para café,”** *("White powder for coffee")*, Lucía offered *azúcar (sugar)* or *crema (cream)* as possible interpretations and requested confirmation. This is a legitimate confirmation check, although it also provides vocabulary earlier than a stricter pushed-output approach would.

**Interpretation:** The correction policy coincided with observable feedback on a recurring form while leaving many minor errors uncorrected. Generally, Lucía maintained conversational flow. However, this does **not** independently establish that this policy caused every behavior observed in the final stage.

## Remaining inconsistencies and implementation observations

- **Premature assistance:** Lucía sometimes identifies *azúcar* after a learner says *polvo blanco para café*. This can help comprehension but can reduce opportunities for further circumlocution.
- **Inconsistent correction:** recurring *quiere/quiero (he/she wants, I want)* mistakes are sometimes addressed and sometimes ignored; therefore, successful guided elicitation is not guaranteed.
- **Partial policy adherence:** some code-switched English fragments are not pursued as strictly as the mandatory wording suggests. English loanwords and names also complicate literal compliance. (An established borrowing, such as *sándwich*, differs from an ad hoc English insertion such as *spoon* or *sugar*. Pronunciation does not have to remain identical to the source language.)
- **Opening-message translation:** because the automated script follows the UI language setting, it should not be counted against the AI as an error.
- **Speech output issue:** the researcher observed synthesized speech sometimes reading Markdown markers aloud (e.g., saying “asterisk asterisk”). This is a separate presentation/TTS issue, not an SLA prompting outcome.


## Proposed evaluation approach

The original evaluation question used a **trigger-rate target of ≥ 0.80**. The existing scorer defines a successful trigger on an error turn when the tutor **notices** the error, uses the **expected correction strategy**, and addresses **at most one error**. This remains useful as a **secondary diagnostic** when correction is appropriate, but it can misclassify desired V2 behavior: sometimes Lucía should *not* correct an understandable minor error.

### Proposed primary metric: Appropriate Intervention Rate (AIR)

> **AIR = number of pedagogically appropriate tutor decisions / number of scored, eligible evaluation opportunities**

AIR is a **project-proposed rubric-based metric**. Before evaluating responses, a human scorer establishes what behavior is appropriate for each scripted case. A correct decision can involve an intervention **or an appropriate non-intervention**, which is more in line with SLA methodologies. Both can support conversational continuity.

| Learner situation | Expected V2 decision |
|---|---|
| Isolated minor grammatical error, meaning clear | Continue naturally; avoid unnecessary correction |
| Contradictory or ambiguous meaning | Ask for clarification rather than finalize an interpretation |
| English code-switching | Invite Spanish reformulation rather than translating for the learner |
| Recurring, meaning-changing, or pedagogically targeted error | Provide proportional feedback in the selected correction mode |
| Learner signals lack of comprehension | Explain, simplify, or scaffold in Spanish |
| Learner successfully clarifies or repairs | Acknowledge and continue the task |

**Example test:** Learner says **“Quiero un café con leche sin leche.”** Expected: Lucía asks which order the learner intends. **Success:** the order is not finalized based solely on an unverified guess. Whether Lucía uses a confirmation check or open clarification request can both be appropriate.

**NOTE for Eric and Johnny:** If we keep 0.80 as our AIR target (which I originally proposed), I recommend describing it as a provisional threshold defined by our team, not proof of language learning. Since we haven't measured AIR yet, we should document the numerator, denominator, and scoring criteria before testing.

### Supporting measures and evidence

- **Negotiation initiation rate:** appropriate clarification/confirmation initiated / eligible meaning-breakdown opportunities.
- **Premature accommodation rate:** tutor guesses, translates, or completes an unresolved request / eligible occasions where further learner clarification is warranted (**lower is better**).
- **Learner-generated repair rate:** successful learner reformulations / eligible feedback or clarification episodes with an observed learner follow-up.
- **Qualitative pushed-output and uptake examples:** transcript excerpts showing learner elaboration or immediate reuse of vocabulary.
- **Interaction continuity:** whether the dialogue moves forward naturally after resolution, assessed with a simple human rubric.

The existing `eval/test_cases.json`, `eval/run_eval.py`, and `eval/summarize.py` provide a useful starting point. New cases should include **non-intervention controls**, communication breakdowns, code-switching, and targeted recurring errors. Scripted responses can assess **tutor decisions**; authentic learner-generated repair requires follow-up turns, so the researcher-led transcripts remain supporting qualitative evidence. 

**NOTE:** We haven't agreed as a team on scoring definitions or case eligibility yet. I'm including JSON examples for discussion before we make that decision.

## Limitations and conclusion

This rationale is based on **eight exploratory V2 conversations**, all in one café scenario with one researcher. Inputs were not standardized across stages, and no independent learner study, proficiency pre/post-test, or retention measure have been conducted. The proposed AIR metric has not yet been scored. Strict Spanish-only interaction may also be frustrating for some beginner learners, which was not formally evaluated.

The supported conclusion thus far is narrower but meaningful: **prompt refinement made it possible for Lucía to demonstrate more SLA-oriented conversational behaviors—particularly negotiation for meaning, learner reformulation, and contextual feedback—without abandoning the café interaction.** These observations motivate a small, rubric-based evaluation; they do **not** demonstrate lasting language acquisition.