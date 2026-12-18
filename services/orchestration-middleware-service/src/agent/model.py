import functools
import os

from pydantic_ai.models import Model
from pydantic_ai.models.test import TestModel
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google_cloud import GoogleCloudProvider


@functools.cache
def build_model() -> Model:
    """Build model only at startup not at import"""
    if os.getenv("MOCK_LLM_RESPONSES") == "true":
        return TestModel(custom_output_text="Hallo! Wie kann ich dir heute helfen?", call_tools=[])
    provider = GoogleCloudProvider(project=os.getenv("GCLOUD_PROJECT"), location="global")
    return GoogleModel(os.environ["GEMINI_MODEL_NAME"], provider=provider)
