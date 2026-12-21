import asyncio
import logging

from langfuse import propagate_attributes
from pydantic_ai import Agent, DeferredToolRequests
from pydantic_ai.capabilities import AbstractCapability, Thinking

from src.agent.application_state import ApplicationState
from src.agent.deps import KlaroDeps
from src.agent.tools import beyond_forms_toolset
from src.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class RunHooks(AbstractCapability[KlaroDeps]):
    """Tags the run's spans with the user, and keeps error details out of the stream to the client."""

    async def wrap_run(self, ctx, *, handler):
        user_row = ctx.deps.user_row
        with propagate_attributes(user_id=str(user_row.id) if user_row is not None else None):
            return await handler()

    async def on_run_error(self, ctx, *, error):
        if isinstance(error, asyncio.CancelledError):
            raise error
        logger.error("Chat run failed: %s", error)
        if ctx.deps.on_error is not None:
            ctx.deps.on_error()
        raise RuntimeError("Streaming Error") from error


klaro_agent = Agent(
    instructions=SYSTEM_PROMPT,
    deps_type=KlaroDeps,
    toolsets=[beyond_forms_toolset],
    output_type=[str, DeferredToolRequests],
    capabilities=[Thinking(effort="low"), ApplicationState(), RunHooks()],
)
