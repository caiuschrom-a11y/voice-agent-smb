"""Dialog state machine.

Each call has a `Conversation` that holds the rolling message history,
extracted slots (name, callback, address, etc.), and a "should escalate"
flag the controller checks after every turn.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .persona import Persona


@dataclass
class Conversation:
    persona: Persona
    history: list[dict[str, str]] = field(default_factory=list)
    slots: dict[str, str] = field(default_factory=dict)
    escalate: bool = False
    escalate_reason: str = ""
    ended: bool = False

    def add_user(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})
        self._scan_for_emergency(text)
        self._extract_slots(text)

    def add_agent(self, text: str) -> None:
        self.history.append({"role": "assistant", "content": text})

    def messages_for_claude(self) -> list[dict[str, Any]]:
        """Convert to Claude messages format. system is set separately."""
        return [{"role": m["role"], "content": m["content"]} for m in self.history]

    def _scan_for_emergency(self, text: str) -> None:
        lower = text.lower()
        for kw in self.persona.emergency_keywords:
            if kw in lower:
                self.escalate = True
                self.escalate_reason = f"emergency keyword: '{kw}'"
                return

    def _extract_slots(self, text: str) -> None:
        # Phone numbers (loose US match)
        m = re.search(r"\b(?:\+?1[-.\s]?)?\(?([2-9]\d{2})\)?[-.\s]?([2-9]\d{2})[-.\s]?(\d{4})\b", text)
        if m and "callback" not in self.slots:
            self.slots["callback"] = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

        # ZIP code
        m = re.search(r"\b(\d{5})(?:-\d{4})?\b", text)
        if m and "zip" not in self.slots:
            self.slots["zip"] = m.group(1)


def build_system_prompt(persona: Persona) -> str:
    return persona.to_system_prompt()
