# voice-agent-smb

24/7 AI phone receptionist for SMB service businesses (HVAC, plumbing,
dental, locksmith, garage door). Books appointments, takes messages,
flags emergencies for transfer. Twilio + Claude + ElevenLabs.

## Pricing

- $299/mo per business — up to 200 calls/mo, 1 number, business hours
- $599/mo — up to 800 calls/mo, 24/7, after-hours voicemail-to-text
- $999/mo — multi-location, custom integrations (Jobber, ServiceTitan,
  Housecall Pro), CRM push

Compare:
- AnswerConnect: $179-389/mo (human receptionists, English only)
- Smith.ai: $370-3,250/mo
- Goodcall: $59-149/mo (limited AI capabilities, no service-business focus)

## Architecture

```
Caller dials business number
        │
        ▼
┌──────────────────────┐
│ Twilio routes to     │
│ /twilio/voice        │
└──────────┬───────────┘
           │ TwiML <Connect><Stream>
           ▼
┌──────────────────────┐    ┌─────────────────┐
│ /twilio/stream WS    │◄──►│ Twilio Media    │
│ (mu-law 8kHz audio)  │    │ Stream          │
└──────────┬───────────┘    └─────────────────┘
           │
           ▼
┌──────────────────────┐
│ STT: Deepgram WS     │  (or Whisper local)
│ → text transcription │
└──────────┬───────────┘
           │ text
           ▼
┌──────────────────────┐
│ agent.py             │
│ Claude Haiku 4.5     │
│ streaming reply      │
└──────────┬───────────┘
           │ text chunks
           ▼
┌──────────────────────┐
│ TTS: ElevenLabs WS   │  (streaming)
│ → mu-law audio       │
└──────────┬───────────┘
           │ frames
           ▼
        back to Twilio
```

## What's shipped in v0

- ✅ Persona configuration (per-business YAML)
- ✅ Dialog state machine + slot extraction (callback#, ZIP)
- ✅ Emergency-keyword escalation flag
- ✅ Claude reply generation (`agent.py` — single-shot + streaming)
- ✅ FastAPI Twilio webhook scaffold (TwiML + WS endpoint)
- ⚠️ Audio codec wiring is **STUB** — operator wires Deepgram + ElevenLabs

## v1 wiring TODO

The hot-path audio pipeline:
1. Twilio inbound mu-law → base64 envelopes
2. Decode + send to Deepgram WS for streaming STT
3. Pipe transcribed turns to `agent.stream_reply`
4. Stream Claude output to ElevenLabs WS for streaming TTS
5. Receive ElevenLabs PCM, encode mu-law, base64, send back to Twilio

This is ~300 lines of glue code. References:
- Twilio Media Streams docs: twilio.com/docs/voice/twiml/stream
- Deepgram streaming: developers.deepgram.com/docs/streaming
- ElevenLabs streaming: elevenlabs.io/docs/api-reference/text-to-speech-stream

## Run locally

```powershell
cd C:\openclaw-products\voice-agent-smb
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"

$env:ANTHROPIC_API_KEY="sk-ant-..."
$env:PERSONA_FILE="examples/plumbing-persona.yaml"

uvicorn src.twilio_app:app --port 8090
# Expose via ngrok / cloudflared so Twilio can reach it
# Configure your Twilio number's Voice webhook to https://<tunnel>/twilio/voice
```

## Test

```powershell
pytest tests/ -v
```

## Sales pitch (for the cold-outreach playbook)

Target: HVAC, plumbing, electrical, locksmith, dental, garage-door,
landscaping. Owner-operated, 1-15 trucks, $500K-5M revenue.

Hook: "You're losing 30-50% of after-hours calls. We answer them all
for $299/mo. Books a slot if it's routine, transfers to you if it's
an emergency."

The ROI math: One missed $1,500 emergency job/mo pays for the service
~5x over.
