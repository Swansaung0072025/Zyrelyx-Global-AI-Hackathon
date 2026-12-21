# Competitor & Differentiation — ProofGrid

**Prepared:** 2026-12-21 | Zyrex Global AI Hackathon 2026

## Differentiation thesis (one sentence)

Most agent products ask judges to trust a chat transcript; ProofGrid makes every consequential claim independently inspectable — no action is complete until it produces evidence and passes deterministic validation.

## How ProofGrid is positioned

| Dimension | Generic agent wrapper / chatbot | ProofGrid |
|---|---|---|
| Completion signal | Model says "done" | Evidence + deterministic validation says "done" |
| Agent structure | Theatrical names, identical prompts | Specialist agents with distinct tools, inputs, outputs, validation |
| State | Conversation history only | Durable workflow state, checkpoints, audit events in SQLite |
| Verification | None / self-review | Independent verifier agent; generator ≠ validator |
| Recoverability | Restart from scratch | Resume interrupted workflows; replay execution without side effects |
| Human control | None or vague "approve" buttons | Risk-aware gates before publish/merge/deploy/destructive actions |
| Output | Natural-language summary | Evidence-backed release-readiness report with file/line references |

## Why judges should remember it

The rubric's largest category (technical architecture, 35%) rewards genuine orchestration, structured outputs, durable state, fault tolerance, and observable traces — all are ProofGrid's core mechanics, not veneer. Innovation (25%) is satisfied by proof-carrying execution, a structural property of the runtime, not a feature list.

## Honest limitations (disclosed, not hidden)

- Model provider optional offline: complex reasoning quality depends on local model availability (Ollama) or cloud keys the user supplies; deterministic validation carries the product regardless.
- Sandbox: repository code is statically analyzed and tested in an isolated subprocess copy, not a full VM/container (Docker absent). Documented as a limitation; destructive actions are never run on user code outside the isolated copy.
- Single-user demo workspace; workspace isolation enforced in code but multi-tenancy is post-competition scale work.

## Competitive context (stated without claiming third-party research)

Other hackathon entries likely optimize for demo-day flash (chat UI, fabricated agent activity, dashboard animations). ProofGrid optimizes for inspectable execution: a judge can open the evidence explorer and see actual tool outputs, validation results, and failure reasons for every claim.
