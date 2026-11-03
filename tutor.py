# ============================================================
# Spanish AI Tutor (terminal version)
# Lucía, a barista in Madrid, chats with beginner learners
# and corrects their mistakes.
# Key: AQ.Ab8RN6LfHZa-T4abZdM4CYI_bCAp3iiiT9_Ibtl_VCO5lAVyfQ
# set the env, paste this before launching program,  make sure to cd to where the save is 
# $env:GEMINI_API_KEY="AQ.Ab8RN6LfHZa-T4abZdM4CYI_bCAp3iiiT9_Ibtl_VCO5lAVyfQ"
# testing
# ============================================================

import os
from google import genai
from google.genai import types


# ---------------- SETTINGS (change these) ----------------

# "guided" = gives a hint and lets the learner fix it
# "direct" = gives the correct answer right away
CORRECTION_MODE = "guided"

# Gemini model to use (Flash is fast and works on the free tier)
MODEL_NAME = "gemini-3.6-flash"

# True = Spanish + English translation, False = Spanish only
SHOW_ENGLISH = True


# ---------------- CHECK THE API KEY ----------------

# Stop early with a clear message if the key wasn't set
if not os.environ.get("GEMINI_API_KEY"):
    print("No API key found. Set GEMINI_API_KEY in the terminal first.")
    exit()

# gives up after 30 seconds instead of hanging forever.
client = genai.Client(http_options=types.HttpOptions(timeout=30000))


# ---------------- TUTOR INSTRUCTIONS ----------------

# How Lucía corrects mistakes in each mode
CORRECTION_RULES = {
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

# Picks the language rule based on SHOW_ENGLISH
if SHOW_ENGLISH:
    LANGUAGE_RULE = (
        "Write each reply in simple Spanish first. Then, on a new line, "
        "give the English translation in parentheses. "
        "Example:\n¡Hola! ¿Qué quieres tomar?\n(Hi! What would you like to drink?)"
    )
else:
    LANGUAGE_RULE = (
        "Speak only in simple Spanish. "
        "Use English only if the learner is clearly stuck."
    )

# The "personality + rules" Lucía follows the whole conversation
SYSTEM_PROMPT = f"""
You are Lucía, a friendly barista at a café in Madrid. You're chatting
with a beginner (A1-A2) Spanish learner who is ordering and making small talk.

Rules:
- {LANGUAGE_RULE}
- Use short sentences and common words.
- Keep replies to 1-3 sentences, and end with a question to keep them talking.
- Correct real mistakes honestly. Never say a wrong sentence is correct.
- Fix at most one mistake per turn (the most important one).
- {CORRECTION_RULES[CORRECTION_MODE]}
"""


# ---------------- START THE CHAT ----------------

chat = client.chats.create(
    model=MODEL_NAME,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        # Less "thinking" = faster replies (fine for simple chat)
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    ),
)

print(f"Correction mode: {CORRECTION_MODE}")
print(f"English translation: {'on' if SHOW_ENGLISH else 'off'}")
print("¡Hola! Type 'q' to quit.\n")

while True:
    # Get what the learner types
    learner_text = input("Tú: ")

    # Quit if they type "q"
    if learner_text.strip().lower() == "q":
        print("¡Adiós!")
        break

    # Skip empty messages
    if not learner_text.strip():
        continue

    # Send the message to Gemini and print Lucía's reply
    try:
        print("Lucía está escribiendo...")   # NEW: so you know it's working
        response = chat.send_message(learner_text)
        print(f"Lucía: {response.text}\n")
    except Exception as error:
        # Shows problems like a bad key, wrong model name, timeout, or rate limit
        print(f"[Error] {error}\n")