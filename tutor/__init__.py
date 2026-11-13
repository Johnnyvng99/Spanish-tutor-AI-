"""Core logic for the Spanish AI tutor.

The UI (app.py), the terminal version (cli.py) and the evaluation harness
(eval/run_eval.py) all use this package. None of the files here import
Streamlit, so the frontend can be rebuilt without touching tutor logic.

Main entry point for frontends:  tutor.session.TutorSession
"""
