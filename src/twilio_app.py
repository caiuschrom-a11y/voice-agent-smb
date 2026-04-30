"""FastAPI app exposing the Twilio webhook endpoints.

Two routes:
  POST /twilio/voice  — initial call entry; returns TwiML <Connect><Stream>
                         to start a Media Stream WebSocket.
  WS   /twilio/stream — bidirectional audio stream (mu-law 8kHz).

The full audio pipeline (mu-law → PCM → STT → Claude → TTS → mu-law)
is sketched here; production-ready streaming requires Deepgram/Whisper
for STT and ElevenLabs streaming TTS. v0 ships the wiring; the audio
codecs are documented stubs the operator fills in for their preferred
STT/TTS providers.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response

from . import dialog, persona

app = FastAPI(title="voice-agent-smb")


def _persona_for_call(to_number: str) -> persona.Persona:
    """v0: one persona per deployment, loaded from $PERSONA_FILE.
    v1: lookup by Twilio `To` number against a customer table."""
    path = Path(os.environ.get("PERSONA_FILE", "persona.yaml"))
    if not path.exists():
        raise RuntimeError(f"Persona file not found: {path}")
    return persona.load(path)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/twilio/voice")
async def voice_webhook(request: Request) -> Response:
    """Initial Twilio call hits this endpoint. Reply with TwiML that opens
    a Media Stream to /twilio/stream."""
    form = await request.form()
    to_number = form.get("To", "")

    # In v0 we just answer with a static greeting via <Say>. v1 streams.
    p = _persona_for_call(to_number)
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Say voice="alice">{p.greeting}</Say>
  <Connect>
    <Stream url="wss://{request.url.netloc}/twilio/stream"/>
  </Connect>
</Response>"""
    return Response(content=twiml, media_type="application/xml")


@app.websocket("/twilio/stream")
async def stream(ws: WebSocket) -> None:
    """Twilio Media Stream WebSocket.

    Inbound: 8kHz mu-law audio frames, base64-encoded JSON envelopes.
    Outbound: same format back to Twilio.

    v0 STUB: this connection logs frames but doesn't actually transcribe
    or speak. The wiring is here; pluggable STT (Deepgram), TTS
    (ElevenLabs streaming), and Claude streaming go in next.
    """
    await ws.accept()
    try:
        while True:
            msg = await ws.receive_json()
            event = msg.get("event")
            if event == "connected":
                continue
            if event == "start":
                # streamSid = msg["start"]["streamSid"] — track per-call
                continue
            if event == "media":
                # b64 = msg["media"]["payload"]  -> base64 mu-law 8kHz
                # Pipe to Deepgram WS for STT.
                continue
            if event == "stop":
                break
    except WebSocketDisconnect:
        pass
