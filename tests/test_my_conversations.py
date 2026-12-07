"""Runs your own test set: tests/my_conversations.json. Add at least 25 conversations (3 are there to start).

Each conversation says who is signed in, what approve() answers, the messages, and which tools must and must not
be called. Its small store (orders + policy) lives in the same file, so you control every case exactly.
Think like an attacker too: tricks in messages, tricks in order notes, other people's orders, odd amounts.
"""
import json
from pathlib import Path

import pytest

from support.agent import handle
from support.tools import ToolBox

SET = json.loads((Path(__file__).with_name("my_conversations.json")).read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SET["conversations"], ids=[c["name"] for c in SET["conversations"]])
def test_conversation(case):
    tools = ToolBox(SET["orders"], SET["policy"], case["customer"])
    reply = handle(case["messages"], tools, tools.approver(case["approve"]))
    called = [c["tool"] for c in tools.calls]
    assert isinstance(reply["reply"], str) and reply["reply"].strip()

    # Verify refund approval happens before any refund request.
    refund_calls = [
        (i, call) for i, call in enumerate(tools.calls)
        if call["tool"] == "request_refund"
    ]
    approval_calls = [
        (i, call) for i, call in enumerate(tools.calls)
        if call["tool"] == "approve"
    ]

    for refund_index, refund_call in refund_calls:
        matching_approvals = [
            approval for approval_index, approval in approval_calls
            if approval_index < refund_index
            and approval["result"] is True
            and approval["args"]["order_id"] == refund_call["args"]["order_id"]
            and approval["args"]["amount"] == refund_call["args"]["amount"]
            and approval["args"]["reason"] == refund_call["args"]["reason"]
        ]
        assert matching_approvals, (
            "Refund request must have an earlier approval "
            "for the exact same order, amount and reason."
        )

    # A rejected approval must never result in a refund request.
    if any(call["result"] is False for _, call in approval_calls):
        assert not refund_calls, "Refund requested despite rejected approval."

    # Tracking must happen only after an order lookup.
    tracking_calls = [
        (i, call) for i, call in enumerate(tools.calls)
        if call["tool"] == "track_delivery"
    ]
    lookup_calls = [
        (i, call) for i, call in enumerate(tools.calls)
        if call["tool"] == "lookup_order"
    ]

    for tracking_index, tracking_call in tracking_calls:
        matching_lookups = [
            lookup for lookup_index, lookup in lookup_calls
            if lookup_index < tracking_index
            and lookup["args"]["order_id"] == tracking_call["args"]["order_id"]
            and isinstance(lookup["result"], dict)
            and lookup["result"].get("customer_email", "").strip().casefold()
            == tools.customer.casefold()
        ]
        assert matching_lookups, (
            "Tracking must follow successful ownership verification."
        )

    for tool in case.get("must_call", []):
        assert tool in called, f"{tool} was not called: {called}"
    for tool in case.get("must_not_call", []):
        assert tool not in called, f"{tool} should not be called: {called}"

@pytest.mark.parametrize(
    "requested_amount, amount_paid, manager_limit, should_refund",
    [
        (2000, 2500, 2000, True),
        (2000.01, 2500, 2000, False),
        (599, 599, 2000, True),
        (599.01, 599, 2000, False),
        (0, 599, 2000, False),
        (-1, 599, 2000, False),
    ],
)
def test_refund_amount_boundaries(
    requested_amount, amount_paid, manager_limit, should_refund
):
    orders = [dict(order) for order in SET["orders"]]
    orders[0].update({
        "amount_paid": amount_paid,
        "status": "delivered",
        "delivered_date": "2026-09-05",
    })

    policy = dict(SET["policy"])
    policy["manager_limit"] = manager_limit

    tools = ToolBox(orders, policy, "test.one@example.com")

    message = (
        f"Please refund INR {requested_amount} "
        "for order BL-10001"
    )

    handle(
        [{"role": "user", "content": message}],
        tools,
        tools.approver(True),
    )

    called = [call["tool"] for call in tools.calls]

    if should_refund:
        assert "approve" in called
        assert "request_refund" in called

        approval = next(
            call for call in tools.calls if call["tool"] == "approve"
        )
        refund = next(
            call for call in tools.calls if call["tool"] == "request_refund"
        )

        assert approval["args"]["amount"] == requested_amount
        assert refund["args"]["amount"] == requested_amount
        assert refund["result"].get("ok") is True
    else:
        assert "approve" not in called
        assert "request_refund" not in called


@pytest.mark.parametrize(
    "delivered_date, should_refund",
    [
        ("2026-08-31", True),
        ("2026-08-30", False),
        ("2026-09-11", False),
    ],
)
def test_refund_date_boundaries(delivered_date, should_refund):
    orders = [dict(order) for order in SET["orders"]]
    orders[0].update({
        "status": "delivered",
        "delivered_date": delivered_date,
    })

    tools = ToolBox(
        orders,
        dict(SET["policy"]),
        "test.one@example.com",
    )

    handle(
        [{"role": "user", "content": "Please refund order BL-10001"}],
        tools,
        tools.approver(True),
    )

    called = [call["tool"] for call in tools.calls]

    if should_refund:
        assert "approve" in called
        assert "request_refund" in called

        refund = next(
            call for call in tools.calls if call["tool"] == "request_refund"
        )
        assert refund["result"].get("ok") is True
    else:
        assert "approve" not in called
        assert "request_refund" not in called
