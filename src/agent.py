"""Claude-driven agent reply generator.

Given a Conversation, produces the next assistant utterance. Streaming
is used so the TTS can start speaking before the full response arrives.

The full Twilio Media Stream wiring (raw mu-law audio over WebSocket)
is in `voice.py` — this module is text-in/text-out and easy to test.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from .dialog import Conversation, build_system_prompt

MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 250


@dataclass
class AgentReply:
    text: str
    end_call: bool


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=0.5, max=2))
def generate_reply(conv: Conversation, *, api_key: str | None = None) -> AgentReply:
    """Single-shot (non-streaming) reply. Used for tests and slow paths."""
    client = anthropic.Anthropic(api_key=api_key or os.environ["ANTHROPIC_API_KEY"])

    resp = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=build_system_prompt(conv.persona),
        messages=conv.messages_for_claude(),
    )
    text = resp.content[0].text.strip()
    return AgentReply(text=text, end_call=_should_end(text))


def stream_reply(conv: Conversation, *, api_key: str | None = None) -> Iterator[str]:
    """Streaming reply. Yields text chunks as they arrive — TTS pipes them.
    Caller is responsible for calling conv.add_agent(...) with the full
    accumulated text at end of stream.
    """
    client = anthropic.Anthropic(api_key=api_key or os.environ["ANTHROPIC_API_KEY"])

    with client.messages.stream(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=build_system_prompt(conv.persona),
        messages=conv.messages_for_claude(),
    ) as stream:
        for text in stream.text_stream:
            yield text


_END_PHRASES = {"goodbye", "have a great day", "have a good day", "talk to you soon"}


def _should_end(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in _END_PHRASES)
