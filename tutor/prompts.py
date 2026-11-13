"""System prompts, kept as numbered VERSIONS.

Why versions? The research method (see docs/RESEARCH_EVAL.md) measures
whether prompt refinement alone raises the tutor's "trigger rate" from the
baseline to >= 0.8. To compare fairly, never edit an old version after it
has been evaluated. Copy it to a new version (v2, v3, ...) and change that,
then re-run eval/run_eval.py with --prompt-version.

v1 is the baseline: Johnny's original tutor.py rules, adapted to the
Mexico City persona and scenarios.
"""

from .persona import Persona
from .scenarios import Scenario

CORRECTION_MODES = ("guided", "direct")

# ---------------------------------------------------------------- v1 (baseline)

_V1_CORRECTION_RULES = {
    "direct": (
        "When the learner makes a mistake, briefly give the correct form "
        "and a 5-word-max reason, then continue the conversation."
    ),
    "guided": (
        "When the learner makes a mistake, do NOT give the answer. "
        "Point to the error with a short hint and ask them to try again. "
        "Only give the answer if they fail twice."
    ),
}

_V1_LANGUAGE_RULES = {
    True: (
        "Write each reply in simple Spanish first. Then, on a new line, "
        "give the English translation in parentheses. "
        "Example:\n¡Hola! ¿Qué quieres tomar?\n(Hi! What would you like to drink?)"
    ),
    False: (
        "Speak only in simple Spanish. "
        "Use English only if the learner is clearly stuck."
    ),
}


def _build_v1(persona: Persona, scenario: Scenario, mode: str, show_english: bool) -> str:
    goals = "\n".join(f"  - {g}" for g in scenario.goals)
    return f"""
{persona.background}

Scenario: {scenario.setting}
You're chatting with a beginner (A1-A2) Spanish learner. Gently steer the
conversation so they practice these goals:
{goals}

Rules:
- {_V1_LANGUAGE_RULES[show_english]}
- Use short sentences and common words.
- Keep replies to 1-3 sentences, and end with a question to keep them talking.
- Correct real mistakes honestly. Never say a wrong sentence is correct.
- Fix at most one mistake per turn (the most important one).
- {_V1_CORRECTION_RULES[mode]}
- Stay in character as {persona.name}. Never say you are an AI unless asked directly.
""".strip()


# ---------------------------------------------------------------- registry
# Add new versions here, e.g. "v2": _build_v2

PROMPT_VERSIONS = {
    "v1": _build_v1,
}


def build_system_prompt(
    persona: Persona,
    scenario: Scenario,
    mode: str = "guided",
    show_english: bool = True,
    version: str = "v1",
) -> str:
    if mode not in CORRECTION_MODES:
        raise ValueError(f"mode must be one of {CORRECTION_MODES}, got {mode!r}")
    if version not in PROMPT_VERSIONS:
        raise ValueError(f"Unknown prompt version {version!r}. Known: {list(PROMPT_VERSIONS)}")
    return PROMPT_VERSIONS[version](persona, scenario, mode, show_english)
