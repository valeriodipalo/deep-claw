from __future__ import annotations

import asyncio
import logging

from deep_claw.agent import build_agent
from deep_claw.config import get_settings
from deep_claw.models import IncomingMessage
from deep_claw.telegram_service import TelegramListener
from deep_claw.transcription import AudioTranscriber
from deep_claw.worker import MessageWorker


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


async def async_main() -> None:
    settings = get_settings()
    queue: asyncio.Queue[IncomingMessage] = asyncio.Queue()
    agent = build_agent(
        settings.agent_mode,
        openai_api_key=settings.openai_api_key,
        agno_model_id=settings.agno_model_id,
        agno_db_file=settings.agno_db_file,
        agno_enable_agentic_memory=settings.agno_enable_agentic_memory,
        agno_update_memory_on_run=settings.agno_update_memory_on_run,
    )
    transcriber = None
    if settings.openai_api_key:
        transcriber = AudioTranscriber(
            api_key=settings.openai_api_key,
            model=settings.openai_transcription_model,
            language=settings.openai_transcription_language,
        )

    telegram = TelegramListener(
        token=settings.telegram_bot_token,
        queue=queue,
        transcriber=transcriber,
        allowed_chat_ids=settings.allowed_chat_ids,
    )
    worker = MessageWorker(
        queue=queue,
        agent=agent,
        send_reply=telegram.send_reply,
    )

    await asyncio.gather(
        telegram.run_forever(),
        worker.run_forever(),
    )


def main() -> None:
    configure_logging()
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
