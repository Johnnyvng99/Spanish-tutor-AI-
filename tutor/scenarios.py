"""Conversation scenarios the learner can pick from.

Meeting notes: user picks a topic/scenario; each has communicative goals;
everything is skill level 1 (A1-A2) for now. Add new scenarios to SCENARIOS.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str             # shown in the UI
    setting: str           # given to the model
    goals: tuple[str, ...]  # communicative tasks the learner should practice
    opening_line: str      # Lucía's first message (Spanish)
    opening_line_en: str   # English translation


SCENARIOS: dict[str, Scenario] = {
    s.id: s
    for s in [
        Scenario(
            id="ordering_coffee",
            title="Ordering at a café",
            setting=(
                "The learner is a customer at your café ordering a drink and "
                "something to eat."
            ),
            goals=(
                "greet and order a drink",
                "order food",
                "ask for the price and pay",
            ),
            opening_line="¡Hola, buenos días! Bienvenido a Café La Jacaranda. ¿Qué te gustaría tomar?",
            opening_line_en="Hi, good morning! Welcome to Café La Jacaranda. What would you like to drink?",
        ),
        Scenario(
            id="introductions",
            title="Meeting someone new",
            setting=(
                "The learner is a regular customer and you are chatting on a "
                "quiet afternoon, getting to know each other."
            ),
            goals=(
                "say name and where they are from",
                "talk about job or studies",
                "ask the other person questions",
            ),
            opening_line="¡Hola! Te veo aquí seguido, pero no sé tu nombre. ¿Cómo te llamas?",
            opening_line_en="Hi! I see you here often, but I don't know your name. What's your name?",
        ),
        Scenario(
            id="asking_directions",
            title="Asking for directions",
            setting=(
                "The learner is a tourist who just bought a coffee and wants "
                "to find places in Coyoacán (the Frida Kahlo museum, the "
                "market, the metro)."
            ),
            goals=(
                "ask where a place is",
                "understand simple directions (left, right, straight)",
                "ask how far it is",
            ),
            opening_line="Aquí está tu café. ¿Vas a pasear por Coyoacán hoy? ¿Adónde quieres ir?",
            opening_line_en="Here's your coffee. Are you going to walk around Coyoacán today? Where do you want to go?",
        ),
    ]
}

DEFAULT_SCENARIO_ID = "ordering_coffee"
