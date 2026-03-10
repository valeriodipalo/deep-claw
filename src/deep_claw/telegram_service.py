from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from deep_claw.models import IncomingMessage
from deep_claw.transcription import AudioTranscriber

logger = logging.getLogger(__name__)


class TelegramListener:
    def __init__(
        self,
        *,
        token: str,
        queue: asyncio.Queue[IncomingMessage],
        transcriber: AudioTranscriber | None = None,
        allowed_chat_ids: set[int] | None = None,
    ) -> None:
        self._queue = queue
        self._transcriber = transcriber
        self._allowed_chat_ids = allowed_chat_ids or set()
        self._application = Application.builder().token(token).build()
        self._application.add_handler(CommandHandler("start", self._handle_start))
        self._application.add_handler(CommandHandler("ping", self._handle_ping))
        self._application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_text_message)
        )
        self._application.add_handler(
            MessageHandler(filters.VOICE | filters.AUDIO, self._handle_audio_message)
        )

    async def send_reply(self, chat_id: int, text: str) -> None:
        await self._application.bot.send_message(chat_id=chat_id, text=text)

    async def run_forever(self) -> None:
        logger.info("Starting Telegram polling")
        await self._application.initialize()
        me = await self._application.bot.get_me()
        logger.info("Connected to bot username=@%s id=%s", me.username, me.id)
        await self._application.start()
        await self._application.updater.start_polling(drop_pending_updates=True)

        try:
            await asyncio.Event().wait()
        finally:
            await self._application.updater.stop()
            await self._application.stop()
            await self._application.shutdown()

    async def _handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat:
            return

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Bot connected. Send a text message to forward it to the agent.",
        )

    async def _handle_ping(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat:
            return

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="pong",
        )

    async def _handle_text_message(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
    ) -> None:
        del context

        if not update.effective_chat or not update.effective_user or not update.effective_message:
            return

        chat_id = update.effective_chat.id
        if self._allowed_chat_ids and chat_id not in self._allowed_chat_ids:
            logger.warning("Rejected message from non-allowed chat_id=%s", chat_id)
            return

        text = update.effective_message.text
        if not text:
            return

        message = IncomingMessage(
            chat_id=chat_id,
            user_id=update.effective_user.id,
            text=text,
            username=update.effective_user.username,
            full_name=update.effective_user.full_name,
        )
        logger.info("Received message chat_id=%s text=%r", chat_id, text)
        await self._queue.put(message)
        logger.info("Queued chat_id=%s user_id=%s", message.chat_id, message.user_id)
        await self.send_reply(chat_id, "Message received. Processing...")

    async def _handle_audio_message(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
    ) -> None:
        del context

        if not self._transcriber:
            if update.effective_chat:
                await self.send_reply(
                    update.effective_chat.id,
                    "Audio transcription is not configured.",
                )
            return

        if not update.effective_chat or not update.effective_user or not update.effective_message:
            return

        chat_id = update.effective_chat.id
        if self._allowed_chat_ids and chat_id not in self._allowed_chat_ids:
            logger.warning("Rejected audio from non-allowed chat_id=%s", chat_id)
            return

        telegram_file_id = None
        suffix = ".bin"
        source_type = "audio"

        if update.effective_message.voice:
            telegram_file_id = update.effective_message.voice.file_id
            suffix = ".ogg"
            source_type = "voice"
        elif update.effective_message.audio:
            telegram_file_id = update.effective_message.audio.file_id
            filename = update.effective_message.audio.file_name or ""
            suffix = Path(filename).suffix or ".mp3"

        if not telegram_file_id:
            return

        await self.send_reply(chat_id, "Audio received. Transcribing...")

        try:
            telegram_file = await self._application.bot.get_file(telegram_file_id)
            with TemporaryDirectory(prefix="deep-claw-audio-") as temp_dir:
                local_path = Path(temp_dir) / f"input{suffix}"
                await telegram_file.download_to_drive(custom_path=local_path)
                transcript = await self._transcriber.transcribe(str(local_path))
        except Exception:
            logger.exception("Audio transcription failed for chat_id=%s", chat_id)
            await self.send_reply(chat_id, "Audio transcription failed.")
            return

        message = IncomingMessage(
            chat_id=chat_id,
            user_id=update.effective_user.id,
            text=transcript,
            source_type=source_type,
            username=update.effective_user.username,
            full_name=update.effective_user.full_name,
        )
        logger.info("Transcribed audio chat_id=%s text=%r", chat_id, transcript)
        await self._queue.put(message)
        await self.send_reply(chat_id, f"Transcription: {transcript}\n\nProcessing...")
