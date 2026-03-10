# Deep Claw

Minimal skeleton for a background service that:

1. receives Telegram messages,
2. transcribes Telegram voice/audio to text with OpenAI,
2. forwards them to an agent interface,
3. sends the agent output back to Telegram.

## Architecture

- `TelegramListener`: receives updates from Telegram using long polling.
- `AudioTranscriber`: converts Telegram voice/audio into text with OpenAI.
- `MessageQueue`: decouples Telegram I/O from agent processing.
- `AgentRunner`: interface for your AI logic.
- `StubAgentRunner`: placeholder while you build the real agent.
- `AgnoAgentRunner`: adapter using `agno`, `SqliteDb`, and persistent memory.

Flow:

`Telegram -> handler -> async queue -> agent runner -> Telegram reply`

## Quick start

### 1. Create the bot in Telegram

Use the official Telegram flow with `@BotFather`:

1. Open Telegram and message `@BotFather`.
2. Run `/newbot`.
3. Choose a display name and a unique username ending in `bot`.
4. Copy the bot token.

Telegram's official docs:

- https://core.telegram.org/bots
- https://core.telegram.org/bots/tutorial

### 2. Configure environment

```bash
cp .env.example .env
```

Set:

- `TELEGRAM_BOT_TOKEN`: the token from `@BotFather`
- `OPENAI_API_KEY`: required when `AGENT_MODE=agno`
- `OPENAI_TRANSCRIPTION_MODEL`: OpenAI transcription model, default `gpt-4o-mini-transcribe`
- `OPENAI_TRANSCRIPTION_LANGUAGE`: optional ISO-639-1 language hint, default `it`
- `AGENT_MODE`: `agno` or `stub`
- `AGNO_MODEL_ID`: model id used by `OpenAIResponses`
- `AGNO_DB_FILE`: SQLite file for sessions and memories
- `AGNO_ENABLE_AGENTIC_MEMORY`: let the agent decide when to save/recall memory
- `AGNO_UPDATE_MEMORY_ON_RUN`: force a memory update after each run
- `TELEGRAM_ALLOWED_CHAT_IDS`: optional comma-separated allowlist

Important:

- Do not enable both `AGNO_ENABLE_AGENTIC_MEMORY` and `AGNO_UPDATE_MEMORY_ON_RUN`.
- `enable_agentic_memory=True` is the lower-latency default.

### 3. Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 4. Run the service

```bash
source .venv/bin/activate
python -m deep_claw.main
```

Then send a message to your bot in Telegram.

For a minimal connectivity test, send:

- `/ping` and expect `pong`
- a normal text message and expect:
  - `Message received. Processing...`
  - then the stub-agent reply or the Agno response
- a voice note and expect:
  - `Audio received. Transcribing...`
  - `Transcription: ...`
  - then the agent response based on the transcribed text

## How Telegram connection works

This skeleton uses long polling because it is the simplest way to keep a bot running in the background while you build the agent.

- Your process opens a persistent connection to Telegram.
- Telegram returns new updates as users send messages.
- Your code handles the update and can reply with the Bot API.

To confirm your token is valid, Telegram documents a simple check:

```text
https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getMe
```

If you later want a production setup:

- keep polling for a single-process worker, or
- switch to webhooks if you already run a public HTTPS server.

## Connecting your agent

The Telegram worker calls an async runner:

```python
async def run(self, message: IncomingMessage) -> str:
    ...
```

This project already includes an `AgnoAgentRunner` equivalent to:

```python
db = SqliteDb(db_file="tmp/agents.db")

memory_manager = MemoryManager(
    model=OpenAIResponses(id="gpt-5.2"),
    db=db,
)

agent = Agent(
    model=OpenAIResponses(id="gpt-5.2"),
    db=db,
    memory_manager=memory_manager,
    enable_agentic_memory=True,
    markdown=True,
)
```

For each Telegram message, the adapter passes:

- `user_id = "telegram-user-<telegram_user_id>"`
- `session_id = "telegram-chat-<telegram_chat_id>"`

This gives you persistent user preferences and persistent chat history across restarts.

## Voice transcription

Telegram voice notes and audio files are downloaded through `python-telegram-bot`, then sent to OpenAI's transcription API before entering the agent flow.

The transcription adapter uses `client.audio.transcriptions.create(...)` with an audio model such as `gpt-4o-mini-transcribe`.

## Files

- `src/deep_claw/main.py`: app entrypoint
- `src/deep_claw/telegram_service.py`: Telegram intake and reply
- `src/deep_claw/worker.py`: background queue worker
- `src/deep_claw/agent.py`: agent interface and implementations
- `src/deep_claw/config.py`: environment settings

## Next steps

- Persist conversations in SQLite or Postgres.
- Add structured logging.
- Add retry and dead-letter handling for failed jobs.
- Switch from polling to webhook mode if needed.
