from dataclasses import dataclass


@dataclass(slots=True)
class IncomingMessage:
    chat_id: int
    user_id: int
    text: str
    source_type: str = "text"
    username: str | None = None
    full_name: str | None = None
