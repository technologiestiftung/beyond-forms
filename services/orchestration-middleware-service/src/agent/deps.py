from dataclasses import dataclass, field
from typing import Callable, Optional

from pydantic_ai.messages import ModelMessage
from sqlalchemy.orm import Session

from src.models import Users as DbUser


@dataclass
class KlaroDeps:
    db: Session
    user_row: Optional[DbUser]
    # the next open section and the state text, kept current by the ApplicationState capability
    open_section: Optional[dict] = None
    application_state: str = ""
    state_dirty: bool = True
    card_shown: bool = False
    # saves what the run can't, when it fails
    on_error: Optional[Callable[[], None]] = None
    # adds messages to the conversation in the open transaction, for a write that commits them with it
    add_messages: Optional[Callable[[list[ModelMessage]], None]] = None
    # the calls whose results are stored already, so the run's own save skips them
    stored_call_ids: set[str] = field(default_factory=set)
