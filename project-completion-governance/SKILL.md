---
name: project-completion-governance
description: Govern multi-agent projects so scope, ownership, review gates, and full end-to-end completion remain aligned.
---

# Project Completion Governance

Use this skill for multi-step projects with separate planning, review, implementation, testing, or delivery roles. Its purpose is to prevent scope drift, duplicate work, premature “complete” claims, and unverified handoffs.

## Core rule

Preserve the requester’s original outcome. Simplifying implementation is allowed; silently removing required behavior or deliverables is not. A prototype, mock, partial test, or passing subcomponent is not project completion.

## Before work starts

Create a compact requirements ledger:

- final outcome and non-negotiable capabilities;
- explicit exclusions and acceptable simplifications;
- deliverables and their paths/formats;
- measurable acceptance conditions;
- assumptions, each labeled as fact, hypothesis, or engineering simplification.

Trace every plan and implementation decision back to this ledger. If a proposal narrows the outcome, stop and request a scope decision rather than approving it implicitly.

## Role boundaries

- **Planner:** owns the solution design, scope, assumptions, and revisions.
- **Independent reviewer:** reads the planner’s submitted artifact, identifies contradictions and missing requirements, and returns pass or rejection. It does not co-design or silently repair the plan.
- **Implementer/RD:** implements only a reviewed plan and reports concrete artifacts and tests. It must return ambiguities to the planner instead of inventing rules.
- **Coordinator:** routes work, checks session/file state, enforces gates, and reports truthfully. It must not make domain decisions for planner or reviewer.

Do not run planner and reviewer as a synchronous design pair. The sequence is: planner submits → reviewer reviews → planner revises if rejected → reviewer re-reviews → implementer starts only after pass.

## Handoff gates

Use this order unless the requester explicitly changes it:

```text
requirements → complete plan → independent review → implementation → tests → integration → real-environment acceptance → delivery
```

A failed gate blocks the next gate. Do not start implementation based on a planner’s claim that review passed; verify the reviewer’s own session result or signed report and the reviewed artifact’s hash/version.

## Assumptions and failures

For every non-factual assumption record:

- why it is needed;
- what behavior it predicts;
- how it will be tested;
- what result falsifies it;
- the fallback decision.

When work fails, state the failed gate and root cause. Do not hide a structural failure with parameter tuning, a new version label, replacement seeds, forced minimum outputs, or an untracked fallback.

## Session discipline

Before creating or stopping a session, list existing sessions and identify the canonical one. Keep one primary planner and one primary implementer per project task. Never revive a session the requester stopped without explicit authorization. A stopped task remains stopped; preserve its files and report the resume condition.

Do not report a session as active from a queued message alone. Verify status, last activity, and actual files. Do not treat a file written by one role as proof that another role approved it.

## Completion standard

Report completion only when every requested deliverable has:

- an actual artifact at the required path;
- a real execution or installation check where applicable;
- end-to-end behavior matching the original requirements;
- tests covering failure paths, not only happy paths;
- independent review evidence where the workflow requires it.

Otherwise report “not complete” and continue authorized work. Never present “partially complete” as the requested final deliverable.

## Repeated rejection stop rule

Track reviewer rejections by plan version. After three consecutive rejections of the same project direction, pause the project and report:

- each rejection’s concrete blocker;
- the shared root cause;
- what decision, evidence, or scope change is required to proceed.

Do not automatically open another planner, rewrite indefinitely, or start implementation after the third rejection.
