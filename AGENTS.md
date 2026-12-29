# Repository instructions

## Implement the requested change directly

- For every requested code change in this repository, read and follow the [`py-implement` skill](skills/py-implement/SKILL.md), even when the request does not name it.
- Follow the user's algorithm and existing examples literally. When asked to match a class or method, preserve its implementation pattern.
- When a user asks whether a trace shows unexpected behavior, identify the call that produced it and compare it with the requested behavior before editing. If the code already behaves as requested, explain the trace. Keep edits scoped, preserve the user's comments, and report unrelated failures separately.
- Reuse the existing data representation. Add a helper, abstraction, intermediate collection, conversion, or copy only when a concrete operation requires it.
- Prefer fewer lines when the shorter implementation is equally clear and correct.
- Before presenting code, trace its data flow and remove redundant steps. Check whether a collection can be used directly and whether a copy protects something that actually needs to remain separate.
- When questioned about complexity, review the whole affected implementation and simplify it in scope. Avoid defending an unnecessary step with another unnecessary step.

## Manage tracker records

Before managing records under `task-tracking/`, read and follow the [`task-tracker` skill](.agents/skills/task-tracker/SKILL.md). Use it for status changes, scheduling, memberships, dependencies, sprint closure or reopening, and archival.

Use the applicable writing workflow for task descriptions and implementation plans. When a request combines task drafting with tracker management, use `task-tracker` for the management steps.
