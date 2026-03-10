from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.memory import MemoryManager
from agno.models.openai import OpenAIResponses

from deep_claw.models import IncomingMessage


class AgentRunner(ABC):
    @abstractmethod
    async def run(self, message: IncomingMessage) -> str:
        raise NotImplementedError


class StubAgentRunner(AgentRunner):
    async def run(self, message: IncomingMessage) -> str:
        name = message.full_name or message.username or "there"
        return (
            f"Received from {name}: {message.text}\n\n"
            "This is the stub agent. Replace `StubAgentRunner` with your real agent."
        )


class AgnoAgentRunner(AgentRunner):
    def __init__(
        self,
        *,
        openai_api_key: str,
        model_id: str,
        db_file: str,
        enable_agentic_memory: bool,
        update_memory_on_run: bool,
    ) -> None:
        if enable_agentic_memory and update_memory_on_run:
            raise ValueError(
                "AGNO_ENABLE_AGENTIC_MEMORY and AGNO_UPDATE_MEMORY_ON_RUN are mutually exclusive"
            )

        Path(db_file).parent.mkdir(parents=True, exist_ok=True)
        db = SqliteDb(db_file=db_file)
        model = OpenAIResponses(id=model_id, api_key=openai_api_key)
        memory_manager = MemoryManager(
            model=OpenAIResponses(id=model_id, api_key=openai_api_key),
            db=db,
        )

        self._agent = Agent(
            model=model,
            db=db,
            memory_manager=memory_manager,
            enable_agentic_memory=enable_agentic_memory,
            update_memory_on_run=update_memory_on_run,
            markdown=True,
            add_history_to_context=True,
            num_history_runs=5,
        )

    async def run(self, message: IncomingMessage) -> str:
        response = await self._agent.arun(
            message.text,
            user_id=self._user_id_for(message),
            session_id=self._session_id_for(message),
        )
        content = getattr(response, "content", None)
        return content or "The agent returned an empty response."

    @staticmethod
    def _user_id_for(message: IncomingMessage) -> str:
        return f"telegram-user-{message.user_id}"

    @staticmethod
    def _session_id_for(message: IncomingMessage) -> str:
        return f"telegram-chat-{message.chat_id}"


def build_agent(
    mode: str,
    *,
    openai_api_key: str | None,
    agno_model_id: str,
    agno_db_file: str,
    agno_enable_agentic_memory: bool,
    agno_update_memory_on_run: bool,
) -> AgentRunner:
    if mode == "agno":
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when AGENT_MODE=agno")
        return AgnoAgentRunner(
            openai_api_key=openai_api_key,
            model_id=agno_model_id,
            db_file=agno_db_file,
            enable_agentic_memory=agno_enable_agentic_memory,
            update_memory_on_run=agno_update_memory_on_run,
        )

    return StubAgentRunner()
