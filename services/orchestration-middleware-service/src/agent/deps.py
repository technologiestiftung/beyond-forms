from dataclasses import dataclass
from typing import Callable, Optional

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
