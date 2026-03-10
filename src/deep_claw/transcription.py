from __future__ import annotations

from pathlib import Path

from openai import AsyncOpenAI


class AudioTranscriber:
    def __init__(self, *, api_key: str, model: str, language: str | None = None) -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model
        self._language = language

    async def transcribe(self, audio_path: str) -> str:
        path = Path(audio_path)
        with path.open("rb") as audio_file:
            transcript = await self._client.audio.transcriptions.create(
                file=audio_file,
                model=self._model,
                language=self._language,
            )

        text = getattr(transcript, "text", None)
        if not text:
            raise ValueError("OpenAI returned an empty transcription")
        return text.strip()
