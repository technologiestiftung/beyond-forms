import functools
import os

from pydantic_ai.models import Model
from pydantic_ai.models.test import TestModel
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.providers.google_cloud import GoogleCloudProvider
from pydantic_ai.realtime.google import GoogleRealtimeModel, GoogleRealtimeModelSettings


@functools.cache
def build_model() -> Model:
    """Build model only at startup not at import"""
    if os.getenv("MOCK_LLM_RESPONSES") == "true":
        return TestModel(custom_output_text="Hallo! Wie kann ich dir heute helfen?", call_tools=[])
    provider = GoogleCloudProvider(project=os.getenv("GCLOUD_PROJECT"), location="global")
    return GoogleModel(os.environ["GEMINI_MODEL_NAME"], provider=provider)


@functools.cache
def build_realtime_model() -> GoogleRealtimeModel:
    """On the Gemini Developer API: Vertex AI doesn't offer the current Live models."""
    return GoogleRealtimeModel(
        "gemini-4-live",
        provider=GoogleProvider(api_key=os.environ["GEMINI_API_KEY"]),
        settings=GoogleRealtimeModelSettings(google_voice="Charon"),
    )
