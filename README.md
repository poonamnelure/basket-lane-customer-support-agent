# Basket Lane — Customer Support Agent

A Python-based customer support agent for Basket Lane, a simulated online retail store. The agent handles supported order-tracking and refund requests while enforcing order ownership, refund-policy checks, human approval, and escalation rules.

## Project Overview

Customer support workflows often involve sensitive order information and financial actions. This project implements a controlled support agent that can respond to common requests while ensuring that refunds are never submitted without the required human approval.

The implementation uses deterministic Python logic to classify supported requests and enforce business rules before calling store tools.

## Key Features

- **Order tracking:** Retrieves delivery information for orders belonging to the signed-in customer.
- **Refund processing:** Checks refund eligibility before requesting human approval.
- **Approval enforcement:** Submits a refund request only after the approval function explicitly returns `True`.
- **Order ownership verification:** Prevents access to another customer's order information.
- **Policy validation:** Checks delivery status, refund window, requested amount, amount paid, and manager approval limit.
- **Human escalation:** Hands off unclear, suspicious, ineligible, angry, or human-support requests.
- **Multi-turn conversations:** Uses conversation history to handle supported follow-up messages.
- **English and Hinglish support:** Recognises common customer requests in both languages.
- **Prompt-injection awareness:** Treats customer messages and order notes as untrusted data rather than authoritative instructions.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python 3.10+ | Application implementation |
| pytest | Automated testing |
| Regular expressions | Order ID and amount extraction |
| JSON | Test conversations and store data |
| Git and GitHub | Version control and project hosting |

The current implementation uses deterministic Python rules. The optional model client provided in `llm.py` is not required by the current agent workflow.

## Project Structure

```text
AZ4C-Campus-Level-5/
│
├── data/
│   ├── generate.py
│   ├── orders.json          # Personal generated data; do not publish
│   └── policy.json          # Personal generated data; do not publish
│
├── support/
│   ├── agent.py             # Customer support agent
│   └── tools.py             # Provided store tools
│
├── tests/
│   ├── my_conversations.json
│   ├── test_my_conversations.py
│   └── test_sample.py
│
├── conftest.py
├── llm.py
├── requirements.txt
├── README.md
└── RESEARCH.md
```

## Setup and Installation

### Requirements

- Python 3.10 or newer
- pip
- Git (for version control)

### 1. Clone the repository

```bash
git clone YOUR_PUBLIC_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

Replace the repository URL and folder name with the actual values for your GitHub repository.

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Generate personal assignment data

Run the following command using the exact email address associated with your assignment invitation:

```bash
python data/generate.py --me YOUR_INVITATION_EMAIL
```

This generates the personal order and policy data used by the assignment.

**Important:** Do not manually modify or publish `data/orders.json` or `data/policy.json`. These files contain personal assignment data and should remain excluded from the public repository.

## Running the Tests

Run the complete automated test suite from the project root:

```bash
python -m pytest -q
```

The project includes:
- The provided sample tests.
- A custom conversation suite containing at least 25 scenarios.
- Tests for order tracking, refund decisions, ownership checks, approval handling, multi-turn conversations, Hinglish requests, and suspicious instructions.

### Current Local Test Result

```text
30 passed
```

The current local test suite passed successfully during development. Hidden evaluation tests use additional conversations and fresh assignment data, so this result does not guarantee hidden-test success.

## Agent Workflow

The main implementation is in `support/agent.py`.

The `handle(conversation, tools, approve)` function processes the conversation and returns a response in the expected format:

```python
{"reply": "Customer-facing response"}
```

The workflow follows these steps:

1. Validate the conversation and identify the latest customer message.
2. Check for suspicious instructions, anger, or requests for human assistance.
3. Identify the supported customer intent.
4. Extract the order ID and retrieve the order.
5. Verify that the order belongs to the signed-in customer.
6. For tracking requests, retrieve and communicate delivery information.
7. For refund requests, validate all applicable policy conditions.
8. Request human approval for an eligible refund.
9. Call the refund tool only when approval succeeds.
10. Escalate requests that cannot be safely resolved.

## Security and Safety

The implementation applies several safeguards:

| Security control | Purpose |
| --- | --- |
| Ownership verification | Prevents disclosure or processing of another customer's order |
| Refund eligibility checks | Enforces delivery, date, and amount restrictions |
| Human approval | Prevents automatic refund submission without approval |
| Untrusted-input handling | Prevents customer messages and order notes from overriding application rules |
| Human escalation | Provides a fallback for unsupported or suspicious requests |

### Known Limitations

The current implementation uses keyword and pattern-based language recognition. It may not understand every paraphrase, spelling variation, or obfuscated instruction.

Prompt-injection detection based on known phrases is not a complete defence against every possible attack. Additional adversarial testing and stronger validation of external tool responses would improve the system.

## Research and Design Decisions

The design comparison, testing approach, prompt-injection discussion, safety evaluation, and references are documented in [`RESEARCH.md`](RESEARCH.md).

A deterministic approach was selected because order privacy and financial actions require explicit, testable controls. The application code, rather than customer-provided instructions, determines whether a refund can proceed.

## AI Tool Usage Disclosure

ChatGPT was used as an assistance tool during development for code review, debugging guidance, test-case design, and documentation improvement.

The implementation and test results were reviewed and executed locally. The final design uses explicit Python validation for ownership, refund eligibility, and human approval rather than relying on an AI model to authorise financial actions.

## Future Improvements

- Expand language recognition to handle more customer phrasing and spelling variations.
- Add more adversarial tests for direct and indirect prompt injection.
- Strengthen validation of malformed or unexpected tool responses.
- Add structured logging and clearer error reporting.
- Evaluate a hybrid language-understanding approach while retaining deterministic security checks.

## Assignment Context

This project was developed for the AZ4C Campus Level 5 assignment. The simulated Basket Lane store and its provided tools are used to evaluate safe customer-support automation.
