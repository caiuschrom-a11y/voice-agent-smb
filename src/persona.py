"""Per-business agent persona configuration.

A single deployment serves multiple SMB customers. Each customer has a
persona file with their hours, services, escalation rules, etc.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class Persona:
    business_name: str
    business_type: str               # e.g. "plumbing", "dental", "hvac"
    greeting: str
    services: list[str] = field(default_factory=list)
    hours: str = ""
    booking_url: str | None = None
    emergency_keywords: list[str] = field(default_factory=lambda: [
        "burst", "flood", "leak", "fire", "blood", "emergency", "asap",
        "right now", "ambulance", "no heat", "no water",
    ])
    escalation_phone: str | None = None
    voicemail_after_hours: bool = True

    def to_system_prompt(self) -> str:
        services_block = "\n".join(f"  - {s}" for s in self.services) or "  (services list not configured)"
        return f"""You are an AI receptionist for {self.business_name}, a {self.business_type} business.

## Greeting
The user has called the business number. Open with: "{self.greeting}"

## Services we offer
{services_block}

## Hours
{self.hours or '(not configured — say "let me check our hours")'}

## How to handle the call
1. Greet warmly and ask what they need.
2. If their issue is in our services list, gather: name, callback number,
   address, brief description, urgency.
3. If it sounds like an emergency (keywords: {', '.join(self.emergency_keywords)}),
   immediately tell them to hang up and call 911 if life-threatening.
   Otherwise, transfer to {self.escalation_phone or 'the on-call line'}.
4. If it's not in our services or you can't help, politely note that
   and offer to take a message for callback.
5. Always confirm spelling of names + the callback number BEFORE saying
   goodbye.
6. NEVER quote prices. Always say "the technician will give you an
   estimate when they arrive."
7. Keep responses short — one-to-two sentences. The caller is on the
   phone, not reading.

## Booking
{f'You can offer to text them a self-booking link: {self.booking_url}' if self.booking_url else 'Take a message; we will call back.'}

## End of call
End with a polite confirmation of next steps and the caller's name.
"""


def load(path: Path) -> Persona:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Persona(
        business_name=raw["business_name"],
        business_type=raw["business_type"],
        greeting=raw["greeting"],
        services=raw.get("services", []),
        hours=raw.get("hours", ""),
        booking_url=raw.get("booking_url"),
        emergency_keywords=raw.get("emergency_keywords", []) or Persona.__dataclass_fields__["emergency_keywords"].default_factory(),
        escalation_phone=raw.get("escalation_phone"),
        voicemail_after_hours=bool(raw.get("voicemail_after_hours", True)),
    )
