import asyncio
import datetime
from dataclasses import dataclass
from typing import Optional

from pydantic_ai import RunContext
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.messages import ModelRequest, UserPromptPart
from pydantic_ai.models import ModelRequestContext

from src.agent.deps import KlaroDeps
from src.chat_cards import APPLICATION_DONE_PROMPT, card_prompt, next_section
from src.models import StatusType, Users as DbUser
from src.services.form_context import profile_tree
from src.services.user_service import missing_fields

CARD_EVALUATION_TIMEOUT_SECONDS = 3
STATE_HEADER = "[Application state of `{form_type}` from the system, not written by the user; never quote it]\n"
DEFAULT_FORM_TYPE = "antrag_grundsicherung_im_alter"


@dataclass
class ApplicationState(AbstractCapability[KlaroDeps]):
    """Tells the model the application state with every request, recomputed after a tool wrote data."""

    async def before_model_request(
        self, ctx: RunContext[KlaroDeps], request_context: ModelRequestContext
    ) -> ModelRequestContext:
        deps = ctx.deps
        await refresh_state(deps)
        if deps.application_state:
            state = ModelRequest(parts=[UserPromptPart(content=deps.application_state)])
            request_context.messages = [*request_context.messages, state]
        return request_context


async def refresh_state(deps: KlaroDeps) -> None:
    """Recomputes the open section and the state text after a write."""
    if deps.state_dirty:
        deps.open_section, deps.application_state = await _next_section(deps.user_row)
        deps.state_dirty = False


async def _next_section(user_row: Optional[DbUser]) -> tuple[Optional[dict], str]:
    """The next open section of the first form the validation engine has a model of, and the application state
    the model is told. The form decides what comes next; the model words the questions and picks which quick
    answers to ask together."""
    if user_row is None:
        return None, ""
    # profile_tree lazy-loads related rows on the session, which the worker thread must not touch,
    # so only the finished dict is handed over
    form_content = profile_tree(user_row)
    for form_type in _form_types(user_row):
        missing = await asyncio.to_thread(missing_fields, form_type, form_content, CARD_EVALUATION_TIMEOUT_SECONDS)
        if missing is not None:
            break
    else:
        return None, ""
    header = STATE_HEADER.format(form_type=form_type)
    if missing["is_complete"]:
        return None, header + APPLICATION_DONE_PROMPT
    section = next_section(missing["missing_fields"])
    prompt = (
        header + "This application is not complete yet. Never tell the user it is complete or that everything is "
        "recorded.\n"
        "Still open in this part, the user's own unless marked `partner.` for their spouse or partner: "
        + ", ".join(section["open"])
        + ". Ask in everyday words, a few questions that belong together at a time. Never mention forms, fields, "
        "sections, attachments or cards; the user should feel they are talking, not filling in a form.\n"
    )
    return section, prompt + card_prompt(section)


def _form_types(user_row: DbUser) -> list[str]:
    """The forms of the user's open applications, the one worked on last first; without one, the default form,
    so a new user is guided too."""
    open_applications = [a for a in user_row.user_applications if a.status == StatusType.IN_PROGRESS]
    open_applications.sort(key=lambda a: a.updated_at or datetime.datetime.min, reverse=True)
    return list(dict.fromkeys(a.form_type for a in open_applications)) or [DEFAULT_FORM_TYPE]
