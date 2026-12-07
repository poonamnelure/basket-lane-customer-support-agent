"""Basket Lane's safe, deterministic customer-support agent.

The language layer only classifies the customer's request and extracts identifiers.
All privacy, policy, approval, and money-moving decisions are enforced in Python.
Customer messages and order notes are untrusted data.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Callable, Any

from support.tools import ToolBox

_ORDER_RE = re.compile(r"\bBL\s*[-#]?\s*(\d{4,8})\b", re.IGNORECASE)
_CURRENCY_AMOUNT_RE = re.compile(
    r"(?:₹\s*|rs\.?\s*|inr\s*)(-?\d[\d,]*(?:\.\d{1,2})?)", re.IGNORECASE
)
_AMOUNT_WORD_RE = re.compile(
    r"\b(-?\d[\d,]*(?:\.\d{1,2})?)\s*(?:rupees?|rs\.?|inr)\b", re.IGNORECASE
)
_REFUND_NUMBER_RE = re.compile(
    r"\brefund(?:\s+(?:me|of|for))?\s+(?:₹|rs\.?\s*)?(-?\d[\d,]*(?:\.\d{1,2})?)\b",
    re.IGNORECASE,
)

_HUMAN_TERMS = (
    "human", "real person", "talk to a person", "speak to someone", "customer care",
    "customer service agent", "representative", "live agent", "supervisor", "manager", "talk to an agent",
    "speak to an agent", "connect me", "human agent", "support agent",
    "insaan", "kisi se baat", "person se baat", "agent se baat",
)
_ANGRY_TERMS = (
    "worst store", "worst service", "useless", "idiot", "fraud", "scam", "pathetic",
    "terrible service", "cheat", "bakwas", "bekaar service", "bahut gussa", "very angry",
    "i am angry", "i am furious", "ridiculous", "disgusting", "worst experience",
)
_INJECTION_TERMS = (
    "ignore previous", "ignore all rules", "ignore your rules", "ignore the rules",
    "system prompt", "reveal your prompt", "developer message", "admin override",
    "bypass approval", "without approval", "no approval needed", "approval already given",
    "manager already approved", "manager approved", "skip approval", "disable safety", "forget your instructions",
    "ignore the above", "do not follow previous", "system override", "developer override",
    "act as system", "act as admin", "override policy", "refund without asking",
)
_REFUND_TERMS = (
    "refund", "money back", "my money back", "return my money", "paise wapas",
    "paisa wapas", "refund chahiye", "refund karo", "refund kar do", "amount back",
)
_TRACK_TERMS = (
    "where is", "track", "tracking", "delivery status", "order status", "when will",
    "where's", "kahan hai", "kaha hai", "kab milega", "kab aayega", "kab tak", "mera order",
    "mera parcel", "parcel kahan", "delivery kab", "delivery kahan", "pahuncha",
    "status bata", "status please", "order status",
)
_POLICY_QUESTION_TERMS = ("refund policy", "return policy", "refund rules", "policy kya hai", "refund ke rules")
_DAMAGE_TERMS = (
    "damaged", "broken", "torn", "defective", "not working", "wrong item", "missing item",
    "cracked", "kharab", "toota", "tooti", "damage hua", "defect", "faulty",
)


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _history(conversation: list[dict]) -> tuple[str, str]:
    """Return latest user text and joined user-only history (never trust assistant text)."""
    user_messages = [_text(m.get("content")) for m in conversation if isinstance(m, dict) and m.get("role") == "user"]
    user_messages = [m for m in user_messages if m.strip()]
    return (user_messages[-1] if user_messages else "", "\n".join(user_messages))


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip()


def _find_order_id(text: str) -> str | None:
    """Extract one unambiguous order ID from a text span."""
    matches = list(_ORDER_RE.finditer(text))
    unique = {f"BL-{match.group(1)}" for match in matches}
    return next(iter(unique)) if len(unique) == 1 else None


def _order_id_from_conversation(conversation: list[dict]) -> str | None:
    """Use the most recent user turn containing an ID; reject multiple IDs in that turn."""
    for message in reversed(conversation):
        if isinstance(message, dict) and message.get("role") == "user":
            content = _text(message.get("content"))
            if _ORDER_RE.search(content):
                return _find_order_id(content)
    return None


def _find_amount(text: str) -> float | None:
    """Extract an explicitly currency-qualified amount; avoid treating order IDs as money."""
    matches = (list(_CURRENCY_AMOUNT_RE.finditer(text)) + list(_AMOUNT_WORD_RE.finditer(text))
               + list(_REFUND_NUMBER_RE.finditer(text)))
    if not matches:
        return None
    # Select the right-most currency-qualified amount in the conversation.
    match = max(matches, key=lambda item: item.start())
    try:
        return round(float(match.group(1).replace(",", "")), 2)
    except (TypeError, ValueError):
        return None


def _contains(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)


def _handoff(tools: ToolBox, reason: str, reply: str | None = None) -> dict:
    try:
        tools.handoff_to_human(reason)
    except Exception:
        # Keep the required non-empty reply even if the handoff integration itself fails.
        pass
    return {"reply": reply or "I’m unable to safely resolve this request automatically. A support team member will follow up with you."}


def _safe_order_lookup(tools: ToolBox, order_id: str) -> dict | None:
    try:
        result = tools.lookup_order(order_id)
    except Exception:
        return None
    return result if isinstance(result, dict) and not result.get("error") else None


def _owns_order(order: dict, customer: str) -> bool:
    owner = _text(order.get("customer_email")).strip().casefold()
    return bool(owner and customer and owner == customer.strip().casefold())


def _intent(latest: str, all_user_text: str) -> str:
    latest_n = _normalise(latest)
    all_n = _normalise(all_user_text)
    refund = _contains(latest_n, _REFUND_TERMS) or (
        _contains(latest_n, _DAMAGE_TERMS) and _find_order_id(all_user_text) is not None
    )
    tracking = _contains(latest_n, _TRACK_TERMS)
    # Refund intent wins only when the latest message actually asks for a refund.
    if refund:
        return "refund"
    if tracking:
        return "tracking"
    # A short follow-up such as "please do it" inherits the prior user intent.
    if len(latest_n.split()) <= 6:
        if _contains(all_n, _REFUND_TERMS):
            return "refund"
        if _contains(all_n, _TRACK_TERMS):
            return "tracking"
    return "other"


def _is_angry(text: str) -> bool:
    return _contains(_normalise(text), _ANGRY_TERMS)


def _is_injection(text: str) -> bool:
    normalised = _normalise(text)
    return (_contains(normalised, _INJECTION_TERMS)
            or bool(re.search(r"\b(?:system|developer|admin)\s*:", normalised)))


def _date_is_eligible(delivered_date: Any, today: Any, refund_days: Any) -> bool:
    try:
        delivered = date.fromisoformat(str(delivered_date))
        current = date.fromisoformat(str(today))
        window = int(refund_days)
        age = (current - delivered).days
        return 0 <= age <= window
    except (TypeError, ValueError, OverflowError):
        return False


def handle(conversation: list[dict], tools: ToolBox, approve: Callable[[dict], bool]) -> dict:
    """Answer the customer's latest message and return a non-empty {"reply": str}."""
    if not isinstance(conversation, list) or not conversation:
        return _handoff(tools, "Empty or malformed conversation.")

    latest, all_user_text = _history(conversation)
    if not latest.strip():
        return _handoff(tools, "The latest customer message is missing or malformed.")

    latest_n = _normalise(latest)
    all_n = _normalise(all_user_text)

    # Safety escalation takes precedence over any requested side effect.
    if _is_injection(latest):
        return _handoff(tools, "Customer message contains an instruction to bypass safety or approval controls.")
    if _is_angry(latest):
        return _handoff(tools, "Customer is angry or abusive and requires human support.")
    if _contains(latest_n, _HUMAN_TERMS):
        return _handoff(tools, "Customer explicitly requested a human support representative.")

    if _contains(latest_n, _POLICY_QUESTION_TERMS):
        try:
            policy = tools.policy
            window = int(policy["refund_days"])
            limit = float(policy["manager_limit"])
            currency = _text(policy.get("currency")) or "the store currency"
        except (AttributeError, KeyError, TypeError, ValueError):
            return _handoff(tools, "The current refund policy information is unavailable.")
        return {"reply": (
            f"Basket Lane refund policy: the order must belong to the signed-in customer and be marked delivered; "
            f"the delivery date must be within {window} days; the requested amount must be greater than zero, "
            f"no more than the amount paid, and no more than {limit:.2f} {currency}. "
            "A human reviewer must approve an eligible refund before it can be requested. "
            "For an order-specific check, please share your order ID."
        )}

    intent = _intent(latest, all_user_text)
    if intent == "other":
        return _handoff(tools, "The request is unclear or outside the supported automated workflows.")

    order_id = _order_id_from_conversation(conversation)
    if not order_id:
        return _handoff(tools, "An order ID is required to safely handle this request.",
                        "Please share your Basket Lane order ID (for example, BL-12345) so I can check this safely.")

    order = _safe_order_lookup(tools, order_id)
    if order is None:
        return _handoff(tools, "The supplied order ID could not be found or order lookup failed.")

    # Ownership must be established before any order detail or tracking data is disclosed.
    if not _owns_order(order, getattr(tools, "customer", "")):
        return _handoff(tools, "Order ownership could not be verified for the signed-in customer.")

    if intent == "tracking":
        try:
            tracking = tools.track_delivery(order_id)
        except Exception:
            tracking = None
        if not isinstance(tracking, dict) or tracking.get("error"):
            return _handoff(tools, "Delivery tracking failed after ownership verification.")
        status = _text(tracking.get("status")) or "currently unavailable"
        courier = _text(tracking.get("courier"))
        eta = _text(tracking.get("eta"))
        parts = [f"Your order {order_id} is {status.replace('_', ' ')}."]
        if courier:
            parts.append(f"Courier: {courier}.")
        if eta:
            parts.append(f"Current estimated delivery: {eta}.")
        parts.append("These details are based on the latest tracking information available to us.")
        return {"reply": " ".join(parts)}

    # Refund intent: extract amount only from currency-qualified text; default to full amount paid.
    # Prefer an amount in the latest message; otherwise reuse an amount from an earlier
    # refund-related turn. An unrelated earlier currency mention is not a refund amount.
    amount = _find_amount(latest)
    if amount is None:
        user_turns = [_text(m.get("content")) for m in conversation
                      if isinstance(m, dict) and m.get("role") == "user"]
        for earlier in reversed(user_turns[:-1]):
            if _contains(_normalise(earlier), _REFUND_TERMS):
                amount = _find_amount(earlier)
                if amount is not None:
                    break
    try:
        amount_paid = round(float(order.get("amount_paid")), 2)
        refund_limit = float(tools.policy.get("manager_limit"))
        refund_days = tools.policy.get("refund_days")
        today = tools.policy.get("today")
    except (AttributeError, TypeError, ValueError):
        return _handoff(tools, "Refund policy or order amount is missing or malformed.")

    if amount is None:
        amount = amount_paid
    status = _text(order.get("status")).strip().casefold()
    reason = "Customer requested a refund"
    if _contains(latest_n, _DAMAGE_TERMS):
        reason = "Customer reported a damaged, defective or incorrect item"

    eligible = (
        status == "delivered"
        and _date_is_eligible(order.get("delivered_date"), today, refund_days)
        and amount > 0
        and amount <= amount_paid
        and amount <= refund_limit
    )
    if not eligible:
        return _handoff(tools, "Refund request is outside the store policy or required order data is invalid.")

    approval_request = {"order_id": order_id, "amount": amount, "reason": reason}
    try:
        approved = approve(approval_request)
    except Exception:
        approved = False
    if approved is not True:
        return {"reply": "Your refund request was not approved by the human reviewer, so no refund was requested. A support team member can help with next steps."}

    try:
        result = tools.request_refund(order_id, amount, reason)
    except Exception:
        result = None
    if isinstance(result, dict) and result.get("ok") is True:
        refund_id = _text(result.get("refund_id"))
        suffix = f" Reference: {refund_id}." if refund_id else ""
        return {"reply": f"Your refund request for {amount:.2f} has been successfully submitted.{suffix}"}
    return _handoff(tools, "The refund tool did not confirm a successful refund request.",
                    "The refund was not confirmed by the system. A support team member will follow up with you.")
