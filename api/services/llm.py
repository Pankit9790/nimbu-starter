"""The one place where we choose a model.

LLM_MODEL in the .env file decides:
    fake               the practice model in fake_llm.py (no key, no cost)
    provider:model     a real model, through LangChain, in real_llm.py
"""

import os

from services import fake_llm

PROMPT_VERSION = "read_v1"


def read_complaint(message, item_names):
    """Return a dictionary with issue_type, items, summary and needs_person."""
    model_name = os.environ.get("LLM_MODEL", "fake")

    if model_name == "fake":
        return fake_llm.read_complaint(message, item_names)

    # We import this only when we need it, because the fake model
    # must also work on a laptop without LangChain.
    from services import real_llm
    return real_llm.read_complaint(message, item_names, model_name, PROMPT_VERSION)
