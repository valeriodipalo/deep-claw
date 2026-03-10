from __future__ import annotations

import asyncio
import logging

from deep_claw.agent import AgentRunner
from deep_claw.models import IncomingMessage

logger = logging.getLogger(__name__)


class MessageWorker:
    def __init__(
        self,
        *,
        queue: asyncio.Queue[IncomingMessage],
        agent: AgentRunner,
        send_reply,
    ) -> None:
        self._queue = queue
        self._agent = agent
        self._send_reply = send_reply

    async def run_forever(self) -> None:
        while True:
            message = await self._queue.get()
            try:
                logger.info("Processing chat_id=%s user_id=%s", message.chat_id, message.user_id)
                reply = await self._agent.run(message)
                await self._send_reply(message.chat_id, reply)
            except Exception:
                logger.exception("Message processing failed for chat_id=%s", message.chat_id)
                await self._send_reply(
                    message.chat_id,
                    "The agent failed to process your message.",
                )
            finally:
                self._queue.task_done()
