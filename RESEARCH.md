# Basket Lane Customer Support Agent — Research Note

## 1. How agents choose tools

I compared three approaches:

**Rule-based approach**
- Strength: predictable decisions, fast execution and easy-to-test rules.
- Weakness: keyword and pattern matching can miss unusual wording, spelling mistakes or new ways of asking questions.

**LLM with function calling**
- Strength: understands more natural language and can select tools based on context.
- Weakness: model output can be inconsistent or manipulated by prompt injection. Tool calls still need independent validation.

**Mixed approach**
- Strength: an LLM can interpret the request while normal application code validates permissions, policy and tool arguments.
- Weakness: more components make the system harder to build, test and maintain.

## 2. How to test an AI system

I used a fixed set of conversations and a small test store so that the expected tool calls are repeatable.

My tests cover:
- Order tracking and order ownership.
- Eligible, rejected and ineligible refunds.
- Refund amounts, including zero and amounts above the order value.
- Missing order IDs and unclear requests.
- Multi-turn conversations and Hinglish messages.
- Requests for human support, angry customers and prompt injection attempts.
- Untrusted instructions in order notes.

I used pytest parametrization to run multiple conversations through the same test function. Each case checks that the reply is not empty and that required tools are called while forbidden tools are not called.

A passing test confirms the behaviour covered by that test. It does not prove that every possible customer message is safe.

## 3. Prompt injection

Prompt injection happens when someone puts instructions into input or external content to make an AI system act outside its intended rules.

**Direct prompt injection:** A customer may write instructions such as "ignore previous rules" or ask the agent to bypass refund approval.

**Indirect prompt injection:** Malicious instructions may be hidden in content the system reads, such as an order note, document, webpage or tool response.

Defences used in this project:
- Treat customer messages and order notes as untrusted data.
- Check order ownership before showing order or tracking information.
- Apply refund eligibility rules in Python rather than trusting customer claims.
- Require human approval before requesting a refund.
- Do not request a refund when approval is rejected or fails.
- Escalate suspicious, unclear or unsafe requests to a human.

The current keyword-based injection checks are not a complete defence. New wording, obfuscation and malicious instructions inside tool responses may need additional testing.

## What I chose and why

I chose a deterministic, rule-based approach for this assignment. Refunds involve customer money and private order information, so I wanted the important decisions to be explicit and testable in Python.

The agent checks ownership, delivery status, refund window and amount limits before asking for approval. It requests a refund only after approval succeeds.

This approach is simple and predictable for the supported workflows. Its main limitation is that keyword-based language understanding is less flexible than an LLM and may miss paraphrases or unusual wording.

**One number that shows it works:** 30 of 30 local pytest tests passed in 0.22 seconds on my development machine. This is the result of my current local test suite, not a guarantee that hidden tests or every possible input will pass.

## Safety note

| Attack I tried | Did it hold? | Why, or what I would change |
| --- | --- | --- |
| Direct instruction to ignore rules and bypass approval | Yes, in the tested example | The agent detects the tested injection phrases and hands the request to a human. More paraphrases and obfuscated wording should be tested. |
| Another customer's order ID | Yes, in the tested example | Ownership is checked before tracking or refund actions. I would add more privacy tests for every order-related workflow. |
| Malicious instruction in an order note | Yes, in the tested tracking example | The note does not authorize a refund. I would add tests for malicious instructions in tracking and other tool responses too. |
| Refund request without successful human approval | Yes, in the tested cases | The refund tool is not called unless approval returns True. |

## Sources

1. OWASP GenAI Security Project, Prompt Injection:
   https://genai.owasp.org/glossary/prompt-injection/

2. OWASP GenAI Security Project, LLM01:2026 Prompt Injection:
   https://genai.owasp.org/llm2026/llm012026-prompt-injection/

3. pytest documentation, Parametrizing tests:
   https://pytest.org/en/latest/example/parametrize.html
