# Basket Lane — Customer Support Agent

A Python-based customer support agent developed for the AZ4C Campus Level 5 assignment. It handles order tracking and refund requests with customer ownership verification, policy enforcement, human approval, and safe escalation.

## Project Overview

The agent automates supported customer-support workflows for a simulated online retail store. It uses deterministic Python logic to identify customer intent, validate requests, and interact with store tools.

**Core design principle:** Sensitive operations, especially refunds, must pass explicit business-rule checks and human approval before execution.

## Key Features

- **Order tracking:** Retrieves delivery information for verified customer orders.
- **Customer privacy:** Verifies order ownership before accessing order and tracking information.
- **Refund validation:** Checks delivery status, refund eligibility period, requested amount, amount paid, and manager approval limit.
- **Human approval:** Processes refunds only after explicit approval.
- **Safe escalation:** Routes unclear, suspicious, ineligible, and human-support requests to a support representative.
- **Multi-turn support:** Handles supported follow-up messages.
- **Language support:** Recognises supported English and Hinglish requests.
- **Injection awareness:** Treats customer messages and order notes as untrusted input.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Agent logic and business-rule validation |
| pytest | Automated testing |
| JSON | Store data and test conversations |
| Regular expressions | Intent-related pattern and amount extraction |
| Git and GitHub | Version control and repository hosting |

## Project Structure

```text
basket-lane-customer-support-agent/
├── data/
│   └── generate.py
├── support/
│   ├── agent.py
│   └── tools.py
├── tests/
│   ├── my_conversations.json
│   ├── test_my_conversations.py
│   └── test_sample.py
├── conftest.py
├── llm.py
├── requirements.txt
├── README.md
└── RESEARCH.md
```

Personal generated files `data/orders.json` and `data/policy.json` are excluded from the public repository.

## Setup

**Requirements:** Python 3.10+, pip, and Git.

```bash
git clone https://github.com/poonamnelure/basket-lane-customer-support-agent.git
cd basket-lane-customer-support-agent
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Generate personal assignment data using the email associated with the assignment invitation:

```bash
python data/generate.py --me YOUR_INVITATION_EMAIL
```

Do not publish or manually modify the generated personal order and policy files.

## Running the Agent

The main entry point is `handle(conversation, tools, approve)` in `support/agent.py`.

It accepts conversation history, the store-tool interface, and an approval callback, and returns a customer-facing response.

The current implementation is a Python function-based agent; it does not provide a standalone web interface.

## Agent Workflow

1. Receive and validate the customer conversation.
2. Identify the customer's request and check for escalation conditions.
3. Extract the order ID and retrieve the order.
4. Verify customer ownership before accessing order information.
5. Retrieve delivery details for valid tracking requests.
6. Validate refund eligibility against store policy.
7. Request human approval for eligible refunds.
8. Submit the refund only after successful approval.
9. Escalate requests that cannot be safely resolved.

## Security and Safety

| Control | Expected behaviour |
|---|---|
| Order ownership | Prevents access to another customer's order |
| Refund eligibility | Enforces delivery, date, and amount restrictions |
| Approval enforcement | Requires approval before refund processing |
| Approval consistency | Checks that the approved order and amount match the refund request |
| Untrusted input | Does not treat customer messages or order notes as system instructions |
| Human escalation | Escalates requests that cannot be safely resolved |

## Testing and Verification

Run the automated test suite:

```bash
python -m pytest -q
```

**Latest local result:**

```text
39 passed in 0.14s
```

The 39 local tests cover:

- Order tracking and customer ownership.
- Approved and rejected refund workflows.
- Refund amount and date boundaries.
- Multi-turn conversations.
- English and Hinglish requests.
- Direct and indirect prompt-injection scenarios.
- Malicious order-note handling.
- Tool-call ordering and approval enforcement.

Manual verification also confirmed successful order tracking, approved refund processing, and safe handling of rejected refund approvals.

This result represents local testing only; hidden evaluation results are not guaranteed.

## Research and Design

See [RESEARCH.md](RESEARCH.md) for the comparison of rule-based, model-based, and mixed approaches, testing observations, security analysis, and design decisions.

The selected approach uses deterministic Python validation for sensitive operations rather than relying on model-generated decisions to authorise refunds.

## Limitations

The current implementation uses keyword and pattern-based request recognition, so unusual wording and unsupported requests may require human assistance. Prompt-injection pattern checks are not a complete defence against every possible attack. The store tools use simulated data and do not process real transactions.
