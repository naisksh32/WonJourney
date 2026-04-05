from fastapi import Header
from app.core.security import parse_session_id

async def get_session_id(session_id: str | None = Header(default=None, alias="Session-Id")) -> str | None:
    return parse_session_id(session_id)
