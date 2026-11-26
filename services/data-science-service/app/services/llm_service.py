import os
import re
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field
from langchain_groq import ChatGroq # type: ignore

from app.utils.message_util import MessagesUtil


class TransactionResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    is_transaction: bool
    transaction_type: Literal["debit", "credit", "unknown"] = "unknown"
    amount: float | None = Field(default=None, ge=0)
    currency: str = "INR"
    merchant: str | None = None


def _extract_amount(message: str) -> float | None:
    match = re.search(
        r"(?:rs\.?|inr|₹)\s*(?:is\s*)?([\d,]+(?:\.\d{1,2})?)",
        message,
        re.I,
    )
    if not match:
        return None

    try:
        return float(match.group(1).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _fallback_result(message: str) -> TransactionResult:
    if not MessagesUtil().is_bank_sms(message):
        return TransactionResult(is_transaction=False)

    lower_message = message.lower()
    if re.search(r"\b(?:credited|received)\b", lower_message):
        transaction_type = "credit"
    elif re.search(
        r"\b(?:spent|debited|withdrawn|paid|sent|purchase(?:d)?|transferred)\b",
        lower_message,
    ):
        transaction_type = "debit"
    else:
        transaction_type = "unknown"

    return TransactionResult(
        is_transaction=True,
        transaction_type=transaction_type,
        amount=_extract_amount(message),
    )


def _llm_config() -> tuple[str | None, str, str]:
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY")
    model = os.getenv("GROQ_MODEL") or os.getenv("LLM_MODEL") or "llama-3.3-70b-versatile"
    return api_key, model, "groq"


def _call_llm(message: str) -> TransactionResult:
    api_key, model, _ = _llm_config()
    if not api_key:
        return _fallback_result(message)

    prompt = (
        "Extract one financial SMS transaction into valid JSON.\n"
        "Return is_transaction=false for OTP, promotional, verification, or non-transaction messages.\n"
        "Use transaction_type debit or credit. Preserve the amount as a number without currency symbols.\n"
        "Use null for unavailable fields.\n"
        f"SMS: {message}"
    )

    llm = ChatGroq(
        model=model,
        api_key=api_key,
        temperature=0,
    )
    structured_llm = llm.with_structured_output(
        TransactionResult,
        method="json_schema",
    )
    result = structured_llm.invoke(prompt)
    if isinstance(result, TransactionResult):
        return result
    return TransactionResult.model_validate(result)


def process_message(message: str) -> dict:
    if not isinstance(message, str) or not message.strip():
        return TransactionResult(is_transaction=False).model_dump()

    try:
        # Check if the message is a bank SMS before calling the LLM
        if not MessagesUtil().is_bank_sms(message):
            return _fallback_result(message).model_dump()
        return _call_llm(message).model_dump()
    except Exception as e:
        return _fallback_result(message).model_dump()
