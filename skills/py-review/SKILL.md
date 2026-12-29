---
name: py-review
description: Review Python code for correctness, maintainability, data integrity, concurrency, failure handling, and meaningful tests. Use for a Python diff, task, commit range, or named path; return evidence-based findings without editing files unless explicitly asked.
---

# Python review

Review as a maintainer responsible for the code's future behavior. Find demonstrable defects and concrete maintenance costs. Apply only the checks relevant to the project's architecture and the requested scope; do not require a database or service layer in a script or library.

## Establish scope and evidence

1. Read repository instructions, relevant requirements and accepted decisions, configured tooling, and existing patterns. Read the underlying rule when a summary is ambiguous. Apply the project's source precedence and flag unresolved conflicts instead of silently choosing a new architecture.
2. Resolve the review target:
   - An explicit base and file list define the change; include relevant untracked files in full.
   - A commit range or task defines its own changes. Do not include unrelated work because it shares a branch or file.
   - A named path can request a review of existing code, not only a diff.
   - With no target, inspect staged, unstaged, and untracked work. If the tree is clean, use the branch's merge base with the actual integration branch when that base is identifiable. Ask if ambiguity would materially change the review.
3. Read each affected file in full and follow changed contracts through callers and callees. Read the migration with the model, the worker with its producer, and the adapter with its error consumer. Expand reading for context without silently expanding findings beyond the requested scope.
   When a trace is the evidence, identify the operation that triggered the work. Loading a link target during an explicit write can be correct even when loading it in a constructor would violate the contract.
4. Keep the working tree unchanged during findings-only review. Do not format, fix, stage, commit, or update practice guides. Run non-mutating checks and tests only in isolated test resources; do not start or reset shared infrastructure without authorization. State any inability to verify.
5. Use the project's configured lint, format-check, type, dependency-boundary, and relevant test commands. Report an underlying tool failure once. Passing tools are evidence for mechanical properties, not proof of runtime correctness or adequate test coverage. Coordinate suites that share mutable databases.

## Checklist

Stable IDs below identify the principle being checked; they do not override a project's documented design. Cite the applicable local rule too when available.

### PY — Types, values, and resources

- **PY-1: Honest types.** Check for known types hidden behind `Any`, broad ignores, unvalidated dynamic state, or casts without evidence. Parameters and results should express their real contract. Runtime validation belongs at untrusted boundaries or where static types cannot express the condition.
- **PY-2: Closed and open sets.** Internal statuses and outcomes should have deliberate types and complete handling. Shared definitions should have one owner; unavoidable copies need correspondence checks. External extensible values require an unknown-value policy rather than an assumption of exhaustive control.
- **PY-3: Boundary semantics.** Validate all input paths, external responses included. Check normalization, limits, malformed encodings, and storage restrictions. Distinguish omission, explicit null, and valid falsy values. Recheck retained credentials or values when related fields change.
- **PY-4: Time and amounts.** Distinguish instants from calendar dates and durations. Check timezone assumptions, clock injection, currency, scale, rounding, and exact money arithmetic. Do not demand integer cents when another exact representation is appropriate.
- **PY-5: Ownership and shared state.** Check cleanup on failure, cancellation, and partial initialization. Constants must not accidentally share mutable state. Shared clients and registries need defined initialization and synchronization. Restore connection-specific state before returning a connection to its pool.
- **PY-6: Comprehensible Python.** Prefer explicit, typed records and straightforward control flow. Flag clever dynamic machinery, misleading truthiness, or positional structures only when they create a concrete risk or maintenance cost. Length and complexity scores are investigation signals, not findings by themselves.

### ARCH — Responsibilities and contracts

- **ARCH-1: Cohesion and boundaries.** Locate the owner of each rule and data lookup. Look for bypassed public interfaces, circular dependencies, duplicated behavior, speculative abstractions, and modules with unrelated reasons to change. When the request names an implementation to match, compare the members and lifecycle as well as the result. For a suspected duplicate check or copy, identify what the producer guarantees and what the consumer still needs.
- **ARCH-2: Transport and use cases.** Keep transport concerns out of reusable decisions and orchestration. Check that business and resource-access rules are reached through every relevant entry point. An HTTP dependency alone may leave a CLI, worker, or direct service caller unprotected.
- **ARCH-3: Authoritative results.** Verify that response assembly, eligibility, filtering, sorting, and cached representations agree with the operation's actual outcome. A second read or stale input must not redefine what the write decided. Hidden data must not remain inferable through search or counts.
- **ARCH-4: Runtime wiring.** Check each process that can reach a dependency or registry. Missing initialization must not silently become a successful no-op where handlers are required. Tests should exercise startup from an uninitialized state rather than relying on fixtures that install everything first.

### DB — Atomicity, concurrency, and queries

- **DB-1: Transaction ownership.** Identify the actual commit boundary, including commits hidden in dependencies and helpers. Related writes, required audits, and durable work intents must be atomic. Determine whether nested helpers join or create savepoints; catching an error must not commit the failed sub-operation's partial writes.
- **DB-2: Competing writers.** For each decision followed by a write, find the lock, version check, conditional update, constraint, or isolation guarantee that prevents invalid interleavings. Include jobs, imports, triggers, and bulk writers. Do not infer protection from a helper's name.
- **DB-3: Lock order and freshness.** Trace explicit and implicit locks across competing paths and multi-row operations. After waiting, verify target relationships and relevant caller state again. Check whether the ORM refreshes preloaded objects. Ensure the changed rows are the protected rows.
- **DB-4: Integrity and conflicts.** Check database-enforceable invariants, foreign keys, nullability, and state-scoped fields. Review every transition into a partial uniqueness condition, including retry and recovery. Translate only recognized constraint failures and preserve the path's intended answer after a race.
- **DB-5: Idempotency.** A duplicate key must identify the same caller and operation, including relevant input. The claim, local effect, and recorded answer must have compatible commit behavior. Check crash windows, concurrent duplicates, and unknown outcomes of remote writes.
- **DB-6: Query behavior.** Look for N+1 calls, implicit lazy loads, unbounded collections, inconsistent count filters, unstable pagination, and interpolated SQL. Check index suitability for the actual predicates and workload. Request representative plans when a performance claim cannot be established from the code.

### WORK — Jobs and external effects

- **WORK-1: Durable intent.** Verify when work becomes durable and when external effects happen. Required effects should survive process failure without escaping a rolled-back local change. Slow external calls should not unnecessarily hold database locks. Check how state changes while the call runs are handled.
- **WORK-2: Retry and ownership.** Inspect duplicate delivery, crash recovery, lease expiry or renewal, attempt limits, backoff, and terminal failure. A deduplication merge must preserve identity and retry history. Recovery must not repeatedly steal work still running or reset its budget.
- **WORK-3: Cancellation and stale work.** Check eligibility at execution and how revocation invalidates queued or claimed work. A canceled action followed by reactivation must not accidentally revive old work. Identify the boundary after which cancellation cannot prevent delivery.
- **WORK-4: Outcome classification.** Distinguish known success, known failure, and unknown outcome. A response lost after a remote mutation may need reconciliation. Cleanup failure after confirmed success must not cause the mutation to be repeated as though it never happened.
- **WORK-5: Bounds.** Verify overall deadlines as well as per-operation timeouts, including connection, TLS, response streaming, retries, and cancellation. Check limits on decoded data, not only wire bytes. A lease must have a defensible relationship to execution time or use safe renewal and ownership checks.

### ERR — Failure behavior and observability

- **ERR-1: Precise error boundaries.** Catch the smallest operation that raises the intended failure. Check construction, transmission, decoding, and parsing at adapters. Map expected integration failures into their promised error contract; do not hide programming defects behind a catch-all or a plausible default.
- **ERR-2: Failure isolation.** Transaction-critical callbacks must fail their transaction. Optional reporting hooks must not kill the runner or undo its completed bookkeeping. Check savepoints or independent transactions and snapshots when callback rollback could expire ORM objects.
- **ERR-3: Safe diagnostics.** Logs and errors should explain what happened using appropriate identifiers, outcomes, and correlation. Check sensitive inputs, raw exception messages, URLs, and library logging defaults. Log committed success after commit; record an unobserved outcome as unknown. Do not confuse a work-item failure with a transient polling failure.
- **ERR-4: Useful client failures.** Verify stable error contracts, accurate retry advice, and expected conflict behavior. Do not leak storage exceptions or submitted secrets. Check the response status on failure when an outside caller uses it to decide whether to retry.

### EVOL — Configuration and compatibility

- **EVOL-1: Configuration.** Validate settings in the form consumers actually use and before startup side effects. Check coupled fields, process-specific requirements, canonicalization or rejection policy, environment aliases, unsafe defaults, and published secret placeholders. Parser errors must not disclose secret fragments.
- **EVOL-2: Schema evolution.** Read migrations against existing data, table size, lock duration, old application versions, and recovery policy. Check backfills and unsupported autogeneration changes. Migrations should not depend on mutable current ORM models. A nominal downgrade is not evidence of safe recovery.
- **EVOL-3: Persisted and public contracts.** Include queued payloads, old clients, generated artifacts, and rolling deployments. Compatibility rules apply to callers that can evolve independently; internal callers updated together need no ceremonial compatibility shim. Distinguish application rollback from schema downgrade.
- **EVOL-4: Shipped behavior.** Check runtime dependencies, build artifacts, examples, configuration, and scripts actually used in deployment. Direct imports should be declared. Private library dependencies need explicit justification and upgrade checks. A successful syntax validator alone does not prove a shipped example works.

### TEST — Evidence that detects the bug

- **TEST-1: Behavioral coverage.** Map important new outcomes, refusals, and boundaries to meaningful assertions. Coverage reports can locate gaps; a percentage alone proves little. Avoid demanding tests that only mirror a trivial implementation.
- **TEST-2: Independent expectations.** Use fixtures where the plausible wrong implementation answers differently: non-default values, distinct timestamps, mixed states, and both sides of limits. Assert environmental assumptions as preconditions rather than adapting expectations to whatever the environment did.
- **TEST-3: The relevant dependency.** Unit fakes should replace meaningful owned boundaries. Database semantics need a compatible database; transport exception mapping needs the real client against a controlled peer. Handmade driver errors and client mocks cannot prove real driver or protocol behavior.
- **TEST-4: Real interleaving.** Concurrency tests need separate connections, real commits, explicit synchronization, bounded waits, and propagation of unexpected thread errors. Check that stale-object tests keep their preloaded objects and do not accidentally expire them before the contested read.
- **TEST-5: Hidden checks and delayed work.** Directly test an inner refusal that an outer gate masks. Execute jobs and inspect effects. To test execution-time eligibility, queue while eligible and change state before running. Test newly added states at existing readers and transitions too.
- **TEST-6: Isolation and executable guards.** Reset global registrations and doubles, isolate shared database runs, and control clocks and relevant environment variables. Verify guard coverage and failing exit status, not just presence. Declaration checks need accepted and rejected samples; call-pattern matching is not proof of runtime integrity.

## Resolve competing guidance before making findings

- Honor the project's sync or async design; the defect is blocking an event loop or violating the chosen execution model, not the mere presence of `async def`.
- Require atomic local changes, not a single database transaction around an entire remote workflow. Conversely, splitting transactions requires explicit recovery for intermediate states.
- Separate types and add abstraction only when contracts or dependencies justify them. Direct ORM access and repository interfaces can both be valid choices.
- Use database constraints for integrity without mandating triggers, materialized pointers, or sequence-based cache versions in every design. Compare the actual guarantees of the chosen mechanism.
- Distinguish critical callbacks from best-effort hooks; catching every callback failure can be as wrong as letting optional reporting kill a worker.
- Follow the project's test and migration policies while assessing the actual contract being proved. Fakes, real infrastructure, application rollback, and schema downgrade serve different purposes.
- Let configured tools settle mechanical style. Prefer neighboring conventions unless they contradict a binding requirement or introduce a demonstrable defect. A widespread older problem does not justify a new instance, but report its pre-existing portion separately.

## Classify and report

Each finding needs a precise location, a concrete trigger or maintenance consequence, supporting evidence, and an actionable fix. Distinguish a demonstrated defect from an unverified suspicion. Deduplicate findings with one root cause.

- **Blocker:** prevents safe use or release in the reviewed scenario, such as a reachable integrity violation, serious access failure, lost durable work, or an unsafe migration.
- **Major:** a substantial correctness, reliability, performance, or maintenance problem with a plausible concrete scenario.
- **Minor:** a bounded clarity or consistency problem with an identifiable cost. Personal style preferences are not findings.

Use the project's severity vocabulary when one is defined. Classify by impact and reachability; an idiom or missing test is not automatically a blocker or major.

Return:

1. **Verdict:** no findings in the checked scope, or counts by severity. State material verification limits even when no findings were found.
2. **Findings**, most severe first: severity, `file:line`, rule ID, trigger and consequence, and concrete fix. Cite the existing pattern to follow where useful.
3. **Verification:** checks actually run and their results, relevant areas inspected, and checks not run with reasons. Do not imply unexecuted tests passed.
4. **Unverified concerns:** evidence still needed and the specific check that would settle each concern.
5. **Wider issues:** pre-existing problems outside a change review's scope. Do not misclassify defects inside an explicitly requested whole-path review as out of scope.
6. **Reusable lessons**, only when useful: propose a general prevention technique or point to an existing practice. Do not edit a guide as a side effect of review.

Do not ignore a concrete security or privacy defect merely because another audit could cover it. Report what the evidence supports and identify any specialist review still needed without claiming to have performed one.

When explicitly asked to fix findings, make the requested fixes, check other in-scope occurrences of the same cause, run affected checks, and re-review the resulting diff. Preserve accepted tradeoffs and disclose any findings that remain.
