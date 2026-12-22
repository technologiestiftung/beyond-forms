"""
The Grundsicherung wizard rules (`schemas/rules/basic-welfare-rules.jsonc`): which step asks
what, and which `users` column or income row answers each field.
"""

import os
from functools import lru_cache
from pathlib import Path

import json5


RULES_PATH = Path(
    os.environ.get("WIZARD_RULES_PATH")
    or Path(__file__).resolve().parents[4] / "schemas" / "rules" / "basic-welfare-rules.jsonc"
)


@lru_cache(maxsize=1)
def load_rules() -> dict:
    return json5.loads(RULES_PATH.read_text(encoding="utf-8"))


def rules_steps() -> dict[str, dict]:
    return load_rules()["steps"]


def application_start_step() -> str:
    """The first step after the anonymous eligibility check."""
    sections = [section for section in load_rules()["sections"] if section["id"] != "eligibility_check"]
    return sections[0]["steps"][0]
