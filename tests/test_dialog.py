"""Dialog state-machine tests. No network."""

from __future__ import annotations

from src.dialog import Conversation
from src.persona import Persona


def _persona() -> Persona:
    return Persona(
        business_name="Acme",
        business_type="plumbing",
        greeting="hi",
        emergency_keywords=["burst", "flood"],
    )


def test_emergency_keyword_flips_escalate():
    c = Conversation(persona=_persona())
    c.add_user("I have a burst pipe in the basement!")
    assert c.escalate is True
    assert "burst" in c.escalate_reason


def test_no_emergency_no_escalate():
    c = Conversation(persona=_persona())
    c.add_user("Hi, I'd like to schedule an annual maintenance check.")
    assert c.escalate is False


def test_phone_number_extracted():
    c = Conversation(persona=_persona())
    c.add_user("Sure, you can reach me at (312) 555-0100")
    assert c.slots.get("callback") == "312-555-0100"


def test_zip_extracted():
    c = Conversation(persona=_persona())
    c.add_user("I'm in 60601 if that helps")
    assert c.slots.get("zip") == "60601"


def test_messages_for_claude_round_trip():
    c = Conversation(persona=_persona())
    c.add_user("hi")
    c.add_agent("hello, how can I help?")
    msgs = c.messages_for_claude()
    assert msgs == [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello, how can I help?"},
    ]


def test_persona_system_prompt_includes_business_type():
    p = _persona()
    text = p.to_system_prompt()
    assert "Acme" in text
    assert "plumbing" in text
