---
name: py-implement
description: Implement or fix Python features end to end, including affected persistence, interfaces, background work, tests, and documentation. Use for Python implementation tasks; use a review workflow for findings-only requests.
---

# Python implementation

Deliver the requested behavior using the project's architecture and tools. Apply database, API, worker, and deployment guidance only when the change touches those concerns. A script or library does not need a web application's layers.

## Establish the task and its constraints

- Read repository instructions, the requested behavior, accepted design decisions, relevant architecture, and existing implementations and tests. Read maintained practice summaries; open the full rule before interpreting an exception or resolving an ambiguity. Do not invent required documents or commands when a project has none.
- Learn what a function you call or depend on, but do not change, does from its docstring: run `python3 tools/print_docstring.py <file> <name>`, where `name` is `function`, `Class`, or `Class.method`. Read its body only when the docstring is missing or does not answer the question, and count each such read. Read the whole body of every function you modify, and understand it from the body rather than its docstring.
- Inspect the working tree and record the starting revision and pre-existing changes. Keep unrelated work intact. Review and verification must distinguish the task's changes from earlier edits, including edits in the same file.
- Follow the project's declared source precedence. Distinguish a binding requirement from a convention, an example, and a summary. Report conflicting requirements; do not silently change a contract or architectural decision. Continue work unaffected by the conflict.
- State a proportionate implementation plan: observable result, affected boundaries, compatibility concerns, failure behavior, and verification. For writes, identify invariants, competing writers, and transaction ownership. For delayed work, identify retries and cancellation. Ask only for missing decisions that materially affect correctness, scope, or authorization.
- Use the existing workflow and environment. Do not introduce branch switches, commits, deployment, new dependencies, or repeated approval gates merely because this skill describes an end-to-end task.

## Design the smallest coherent change

- When asked to match a class or method, inspect its members, initialization, and call sites. Carry that pattern through the requested change. If it leaves a behavioral decision open, ask about the concrete outcome, such as whether reassigning an epic also updates both users’ cards.
- Find existing types, lookups, policies, adapters, and test helpers before adding equivalents. Keep a rule with the module that owns it. Depend on supported interfaces; do not bypass a dependency boundary through a lazy import or global lookup.
- Keep transport handlers focused on parsing, invoking a use case, and presenting its result. Put resource authorization, state validation, and orchestration where every relevant entry point reaches them. CLI commands and workers must not bypass rules enforced only by an HTTP handler.
- Separate pure decisions from I/O where this improves testability. Pass the relevant state and time into the decision. Split modules by cohesive responsibility when there are real reasons to change independently; avoid arbitrary file-size or capability-count thresholds.
- Add an interface or an adapter when it isolates a meaningful boundary. Do not add a repository, generic framework, or duplicate domain model solely to satisfy a pattern. Separate transport, domain, and storage types when their contracts differ.
- Return the authoritative outcome from the operation that decides it. Share query definitions for values that are displayed, filtered, sorted, or used to determine eligibility. Identify affected consumers and caches when a field or state changes.

## Make types and boundaries carry their contracts

- Parse untrusted values where they enter: requests, files, settings, messages, stored payloads, and external responses. Bound text, collections, nesting, and expensive processing as appropriate. Apply storage and encoding restrictions to inputs outside the main schema path too.
- Use narrow parameter and result types. Narrow dynamic values before use; a cast records a justified guarantee and does not perform validation. Do not use broad ignores or `Any` to conceal a known mismatch.
- Use enums, literals, or tagged unions for closed internal outcomes, and check exhaustive handling when appropriate. Reuse the owning definition. Where independent contracts require copies, test their correspondence. Parse externally extensible values with an explicit unknown-value policy.
- Distinguish an omitted update from an explicit clearing request and from a legitimate falsy value. Storage nullability for drafts or erased records does not make a live record's field optional. Revalidate retained values when related fields change their meaning or destination.
- Group settings that are valid only together into a complete typed value or an absent group. Validate configuration at each process's startup before side effects, and require only the capabilities that process uses. Avoid accidental environment aliases and reject known public placeholders for required secrets.
- Keep shared constants immutable where accidental mutation would affect other callers, including nested containers. Give intentionally shared clients, registries, and caches explicit ownership, initialization, synchronization, and cleanup.
- Give every new function, method, and class a docstring contract: its input, behavior, and return value in as few words as possible, keeping every behavior it has. Write argument and code names in single backticks, such as `tracking_root` or `sync()`. List exceptions under `Raises:`, one per line, as `ValueError - bad path`. Leave out rationale; a comment carries a non-obvious reason.
- Use timezone-aware instants and an explicit calendar zone for business dates; obtain decision time through the project's clock seam and pass it onward. Use exact money arithmetic with a currency, scale, and rounding rule: integer minor units or decimal arithmetic as the domain requires.

## Own transactions and concurrent changes

- Define the atomic unit and its owner. A database-only use case normally commits its related writes, required audit records, and durable work intents together. Helpers must not commit a caller's partially completed operation.
- Read write-deciding state under protection that keeps it valid until the write: appropriate isolation, conditional atomic updates, optimistic version checks, locks, or uniqueness constraints. An unlocked pre-check alone is insufficient. Use database constraints for invariants the database can express.
- Trace all competing writers, including jobs, imports, bulk updates, triggers, and administrative paths. Use one consistent lock order, including locks acquired implicitly by updates and helpers. Lock multi-row sets deterministically before holding individual members when the ordering requires it.
- After a wait, re-read the protected state, target relationship, and relevant caller eligibility. A database lock does not necessarily refresh an ORM object already held by the session; use the ORM's refresh mechanism when needed.
- Change the exact protected set rather than re-selecting a broader set with a duplicated predicate. Translate only recognized constraint failures into expected outcomes; let unrelated failures remain visible. Handle uniqueness on every transition into an indexed state, including retry and recovery.
- Determine whether nested transaction helpers join, create savepoints, or commit independently. If a failed sub-operation is allowed to leave the outer operation running, isolate its writes with a savepoint or equivalent mechanism before catching the error.
- Keep an idempotency claim atomic with its local effect and stored outcome. Prevent unrelated commits between the claim and that effect. Verify that a reused key represents the same owner, operation, and input before treating it as a duplicate.
- Reset state-scoped fields on every exit and distinguish them from persistent historical facts. Define derived values once. Materialize pointers or cache versions only when their consistency and performance benefit justify maintaining them across every writer.
- Bound queries and result sets, use deterministic ordering for pagination, and avoid per-row queries and accidental lazy loading. Bind SQL parameters. Add indexes for demonstrated access patterns; inspect representative query plans rather than assuming an index will be used.

## Treat external work as a recoverable workflow

- Avoid holding database locks across slow external calls. Commit local intent, perform the call, then record the result in a separate transaction when appropriate. Revalidate state before applying a result obtained outside the transaction.
- Use durable jobs or an outbox when work must survive a request or process failure. In-process background work is suitable only when losing it is acceptable. Local event subscribers may participate in the transaction; irreversible external effects require an appropriate after-commit delivery mechanism.
- Design for duplicate delivery and crashes between steps. Define retries, backoff, attempt limits, lease ownership, and terminal failure behavior. Preserve attempts and deadlines when merging duplicate work; a merge must not restart a retry budget.
- Distinguish known success, known refusal or non-delivery, and unknown outcome. A lost response after a write may require reconciliation or a remote idempotency key. Do not retry an irreversible operation merely because a later cleanup step failed.
- Recheck delayed work's eligibility when it runs. Revoke obsolete queued work when its cause is canceled, or use a generation/version identity that prevents a later reactivation from reviving it. Define the race with work already claimed or sent.
- Bound external waits and decoded response sizes. Socket-operation timeouts alone may not bound the whole call. Account for resolution, connection, TLS, reads, writes, retries, and cleanup; derive a lease from a defensible bound or renew it safely. Cancellation must actually reach blocked work.
- Map expected integration failures at the adapter boundary, including request construction, transmission, decoding, and parsing. Classify by the failing phase when one exception type covers different outcomes. Preserve useful causes internally without leaking secrets or personal data.
- Distinguish transaction-critical callbacks from optional reporting hooks. Propagate critical failures; isolate optional hook failures so they cannot kill the runner or corrupt bookkeeping. Snapshot report data before callbacks that can roll back or invalidate ORM objects.
- Release resources on every exit. Restore connection-specific state before pooling. For restart-trusted files or directories, build in a temporary location and publish atomically where supported. Track ownership until release succeeds and make cleanup failures observable.

## Evolve persisted and public contracts

- Review generated migrations. Test existing rows, backfills, new constraints, and changes the migration generator cannot detect. Use migration-local schema definitions rather than importing mutable application models.
- Choose a deployment-compatible expansion and contraction sequence when old and new code overlap. Treat queued messages and job payloads as persisted contracts. Preserve runnable old payloads through compatible defaults, versions, or a migration.
- Distinguish application rollback from schema downgrade. Follow the project's recovery policy; do not promise a lossless downgrade where it cannot exist. Test the actual compatibility boundary and document irreversible steps and recovery requirements.
- Update the affected schema, generated artifacts, callers, examples, configuration, and runtime dependencies together. Generate contracts using the project's commands rather than editing generated files by hand. Declare directly imported packages and justify reliance on private library interfaces.
- Apply the project's authentication, privacy, retention, audit, and localization requirements to new data and entry points. Hidden fields must not leak through search, sorting, counts, logs, or errors. Keep production diagnostics useful without logging sensitive values or unsanitized exception text.
- Emit a committed-state success log only after the commit succeeds; keep audit facts atomic with the change. Record unknown outcomes as unknown. Distinguish failures of a claimed work item from transient failures of the polling loop.

## Prove behavior and finish

- After the first implementation, trace each defensive check or transformation to the code that establishes its input contract. Remove runtime type checks when callers already guarantee the declared type. A link writer can use a normalized user ID directly when its type excludes delimiter characters. Keep validation where raw input enters, encoding required by the output format, and checks that distinguish supported types in a union.
- Trace transformations from input to consumer. Reuse an existing collection when it already contains the required values in order. Keep a second representation when a consumer needs information the first loses or when mutation requires an independent copy. For example, compare the committed and edited fields before write-time reconstruction if an assignee deletion must identify the previous owner.
- Fix the findings in each pass, then review the revised code. Stop at the first pass with no findings or after fixing the findings from the third pass, whichever comes first. Run the relevant checks on the resulting code.
- Add meaningful regression tests for behavior changes and bugs, preferably before the fix when practical. Cover acceptance criteria, important refusals, boundaries, and recovery paths according to risk. Do not create tests that merely repeat implementation details or add blanket coverage requirements to trivial edits.
- Test policies directly when an outer gate would mask a missing inner check. Exercise jobs through execution and their outcomes, not only through an enqueue assertion. Test delayed eligibility by changing state after queuing.
- Use the real relevant dependency for behavior that depends on database semantics or a protocol client. Fake an owned boundary for focused unit tests; use an isolated server or compatible infrastructure to exercise transport failures. A mock of the client cannot establish what the client actually does.
- Make concurrency tests interleave separate connections with real commits and bounded synchronization. Prove the intended wait or competing update occurred; surface unexpected thread exceptions. Preserve stale objects when testing refresh behavior. Avoid sleeps as evidence of ordering and isolate shared test databases by run identity or an exclusive run lock.
- Choose fixtures that distinguish the correct behavior from the plausible bug: non-default stored values, distinct timestamps, mixed states, boundary inputs, and differing old/new sort keys. Start invalid-configuration cases from a configuration already shown to pass. Reset process-wide state between tests.
- For scripts and guards, test observable exit status and effective coverage, including a failing example. Check declarations against their consumers rather than copied literals. Static declaration checks supplement runtime behavior; source-call matching is not proof that an invariant holds.
- Run the project's required checks and targeted tests, then the broader suite where required by the change or repository. Coordinate tests that share mutable infrastructure. Report actual results and unavailable checks; do not weaken checks to make them pass.
- Inspect the final diff against applicable rules. If review is part of the workflow, fix substantiated in-scope findings, rerun affected checks, and recheck the fixes. Do not claim independence for a self-review.
- Update stale names, callers, docstrings, documentation, and test descriptions together. When a change alters a function's inputs, behavior, return value, or exceptions, rewrite its docstring to match, including the docstrings of callers whose contract changes with it; remove dead code created by this change. Report the resulting behavior, verification, unresolved constraints, and any work explicitly deferred. End with the docstring statistics: how many functions you looked up with `print_docstring.py`, and how many and which of them needed their body read, with the reason (no docstring, or what it left unanswered). Count the functions you modified separately.

## Resolve competing guidance

Use these defaults only where the project has not already made a binding choice.

| Apparent conflict | Resolution |
| --- | --- |
| Sync versus async | Match the project's concurrency model. Use genuinely asynchronous I/O or a supported offload mechanism in async code; never block its event loop. |
| One transaction versus external calls | One transaction protects each atomic local change. A remote workflow can require several local transactions and explicit reconciliation. |
| Pure rules versus SQL processing | Use SQL for sets and integrity, and pure functions for decisions where practical. Test equivalent eligibility rules when SQL and Python must both express them. |
| Separate models versus duplication | Separate types when responsibilities differ; reuse an existing representation when another class would merely copy it. |
| Real dependencies versus fakes | Choose by the contract being proved. Unit tests isolate owned seams; integration tests prove database and protocol semantics. |
| Exhaustive enums versus compatible clients | Internal closed sets benefit from exhaustive checks. External contracts need their own versioning and unknown-value policy. |
| Reversible migrations versus retained data | Prefer compatible, reversible steps where feasible; never manufacture a destructive downgrade to satisfy a template. |
| Style versus readability | Let configured tools settle mechanical style. Change naming or structure only for a concrete comprehension or maintenance benefit. |
