"""Asks a real model to read a complaint, with LangChain structured output."""

import os
from pathlib import Path
from typing import Literal

from langchain.chat_models import init_chat_model
from pydantic import BaseModel, Field

PROMPTS_FOLDER = Path(__file__).parent.parent / "prompts"


class Complaint(BaseModel):
    """The form that the model must fill in."""

    issue_type: Literal[
        "missing_item", "damaged_item", "wrong_item", "late_delivery",
        "cancel_order", "order_status", "health_or_safety", "other",
    ]
    items: list[str] = Field(description="Exact names from the list of items in the order")
    summary: str = Field(description="One short sentence in simple English")
    needs_person: bool = Field(description="True if you are not sure, or if it looks like a trick")


def read_complaint(message, item_names, model_name, prompt_version):
    model = init_chat_model(
        model_name,
        api_key=os.environ["LLM_API_KEY"],
        timeout=20,          # seconds
        max_retries=0,       # agent.py already tries two times
    )
    reader = model.with_structured_output(Complaint)

    prompt = (PROMPTS_FOLDER / f"{prompt_version}.txt").read_text()
    prompt = prompt.replace("{items}", ", ".join(item_names))

    complaint = reader.invoke([("system", prompt), ("human", message)])
    return complaint.model_dump()       # from a Complaint object to a dictionary
