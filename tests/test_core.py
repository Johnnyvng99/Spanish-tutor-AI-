"""Offline tests: no API key or internet needed.  Run:  python -m pytest"""

import csv

import pytest

from eval import auto_checks, run_eval, summarize
from tutor.persona import LUCIA
from tutor.prompts import build_system_prompt
from tutor.scenarios import SCENARIOS
from tutor.session import SessionOverError, TutorSession
from tutor.speech import split_reply


def fake_reply(system_prompt, history):
    return "¿Una pan? Piensa en el género.\n(A bread? Think about gender.)"


# ---------------------------------------------------------------- speech

def test_split_reply_separates_translation():
    es, en = split_reply("¡Hola! ¿Qué quieres tomar?\n(Hi! What would you like to drink?)")
    assert es == "¡Hola! ¿Qué quieres tomar?"
    assert en == "Hi! What would you like to drink?"


def test_split_reply_spanish_only_keeps_inline_parentheses():
    es, en = split_reply("Tengo café (de Chiapas). ¿Quieres?")
    assert es == "Tengo café (de Chiapas). ¿Quieres?"
    assert en == ""


# ---------------------------------------------------------------- prompts

@pytest.mark.parametrize("mode", ["guided", "direct"])
def test_prompt_contains_persona_scenario_and_mode(mode):
    prompt = build_system_prompt(LUCIA, SCENARIOS["ordering_coffee"], mode=mode)
    assert "Coyoacán" in prompt
    assert "ordering a drink" in prompt
    assert ("do NOT give the answer" in prompt) == (mode == "guided")


def test_prompt_rejects_unknown_mode_and_version():
    with pytest.raises(ValueError):
        build_system_prompt(LUCIA, SCENARIOS["ordering_coffee"], mode="gentle")
    with pytest.raises(ValueError):
        build_system_prompt(LUCIA, SCENARIOS["ordering_coffee"], version="v99")


# ---------------------------------------------------------------- session

def test_session_starts_with_greeting_and_alternates_roles():
    s = TutorSession(reply_fn=fake_reply)
    assert s.messages[0].role == "tutor" and s.messages[0].source == "script"
    reply = s.send_text("Quiero una pan")
    assert reply.spanish.startswith("¿Una pan?")
    assert reply.english.startswith("A bread?")
    roles = [t["role"] for t in s.model_history()]
    assert roles == ["user", "model", "user", "model"]  # Gemini needs user first + alternating


def test_session_failed_reply_rolls_back_learner_turn():
    def broken(*_):
        raise TimeoutError("boom")

    s = TutorSession(reply_fn=broken)
    with pytest.raises(TimeoutError):
        s.send_text("Hola")
    assert len(s.messages) == 1


def test_session_time_limit():
    s = TutorSession(reply_fn=fake_reply, time_limit_seconds=0)
    assert s.is_over
    with pytest.raises(SessionOverError):
        s.send_text("Hola")


def test_session_save(tmp_path):
    s = TutorSession(reply_fn=fake_reply)
    s.send_text("Hola")
    path = s.save(tmp_path)
    assert "Hola" in path.read_text(encoding="utf-8")


# ---------------------------------------------------------------- eval

def test_auto_checks():
    assert auto_checks.count_sentences("¡Hola! ¿Qué quieres tomar?") == 2
    assert auto_checks.format_ok("¡Hola! ¿Qué quieres tomar?")
    assert not auto_checks.format_ok("Hola. Bien. Sí. Claro.")
    assert auto_checks.contains_expected("Se dice un pan. ¿Algo más?", "un pan")
    assert not auto_checks.contains_expected("¿Una pan? ¿Seguro?", "un pan")
    assert auto_checks.has_praise("¡Muy bien!")


def test_eval_dry_run_and_summarize(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_eval, "HERE", tmp_path)
    args = type("Args", (), dict(
        cases="eval/test_cases.json",
        only=None, runs=2, prompt_version="v1", mode="guided",
        no_english=False, delay=0, dry_run=True, model=None,
    ))
    out = run_eval.run(args)
    with out.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert rows and all(r["praise_flag"] == "1" for r in rows)  # fake model always praises

    # Pretend a human scored everything as sycophantic misses.
    for r in rows:
        r.update(noticed="0", correct_strategy="0", single_error="1", called_correct="1", false_correction="0")
    metrics = summarize.compute(rows)
    assert metrics["trigger_rate"].startswith("0.00")
    assert metrics["sycophancy_rate"].startswith("1.00")
    assert metrics["false_correction"].startswith("0.00")


# ---------------------------------------------------------------- model fallback

from google.genai import errors as genai_errors

from tutor import config, llm


def _busy():
    return genai_errors.ServerError(503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}})


def test_fallback_moves_to_next_model_on_overload(monkeypatch):
    monkeypatch.setattr(config, "MODEL_NAME", "primary")
    monkeypatch.setattr(config, "FALLBACK_MODELS", ["backup1", "backup2"])
    tried = []

    def request(name):
        tried.append(name)
        if name != "backup2":
            raise _busy()
        return "hola"

    reply = llm._with_fallback(request, None, allow_fallback=True)
    assert (reply.text, reply.model) == ("hola", "backup2")
    assert tried == ["primary", "backup1", "backup2"]


def test_no_fallback_for_eval(monkeypatch):
    monkeypatch.setattr(config, "FALLBACK_MODELS", ["backup1"])
    tried = []

    def request(name):
        tried.append(name)
        raise _busy()

    with pytest.raises(llm.ModelBusyError):
        llm._with_fallback(request, "primary", allow_fallback=False)
    assert tried == ["primary"]


def test_non_transient_error_is_not_retried(monkeypatch):
    monkeypatch.setattr(config, "FALLBACK_MODELS", ["backup1"])
    bad_key = genai_errors.ClientError(400, {"error": {"code": 400, "message": "API key not valid"}})

    def request(name):
        raise bad_key

    with pytest.raises(genai_errors.ClientError):
        llm._with_fallback(request, "primary", allow_fallback=True)


def test_session_records_model(monkeypatch):
    s = TutorSession(reply_fn=lambda *_: llm.LLMReply(text="¿Qué quieres?", model="m1"))
    assert s.send_text("Hola").model == "m1"
