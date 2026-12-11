# Module: quality

**Adds:** independent review, study to the test, quiet recovery on the product
path, and a stronger push gate (preflight, meta-suite and coverage ratchet)
with the pre-push review.

**You need it when:** pushes are routine and the test command alone no longer
catches what reaches users.

## Independent Review Beats Self-Review

**Layer:** contract

Why: a model grading its own work shares its own blind spots. Incident:
an outside reviewer caught an exit status lost through a pipe in a push
script that the coordinator's self-check had passed.

A change that matters is read by a reviewer that did not write it: a
fresh session, another model or vendor, or a person. A sub-agent you
spawned with your own framing is not independent. Give the reviewer the
diff and the goal, not your conclusion, and record what it found.

## Study to the Test

**Layer:** contract

Why: a module is worth what it does for what you deliver, not a score.

- **The test is the outcome.** A count without a denominator is a rumor.
- **Keyword matching is not reasoning.** Ask whether this evidence
  supports this claim.
- **Validate against something that can disagree with you:** a real
  outcome, a frozen baseline, an independent judgment.

## The Product Path Recovers Quietly

**Layer:** contract

Why: a product should absorb its own failures, so users never pay.

Fall back, retry then log, skip what is optional. A user sees a result
or silence, never a stack trace: the opposite of the gauge rule in
"Three States: Gauges Never Hide a Failure" in `AGENTS.md`.

## Bring Your Own Gates

**Layer:** contract

Why: the kit ships no tools for your stack, so each gate is defined by its job.

With this module the push gate is stronger than the core's: the coordinator
pushes when preflight, the meta-suite and the coverage ratchet are green on
a quiet tree, as well as the test command, and after `/manager-pre-push-review`
is answered in writing.

- **`{{TEST_CMD}}`:** the one command every agent and CI use.
- **Preflight (`{{PREFLIGHT_CMD}}`):** checks selected from the diff.
  Selection also covers deletions (check what referenced a deleted file),
  workflow files that name secrets, tags carried inside data, string pins.
- **Meta-suite (`{{TEST_CMD}} {{META_TEST_PATH}}`):** fast checks of
  the repository's shape, quick enough that nobody skips them.
- **Coverage ratchet (`{{COVERAGE_RATCHET_CMD}}`):** a guarded measure
  that moves only the safe way and blames only what the branch changed.
- **`{{STALENESS_CHECK}}`:** flags anything stale that claims to be current.
- **`{{DOMAIN_CRITICAL_MARKER}}`:** tags the few user-facing tests the
  critical path gates on. Mark sparingly.
- **`{{METRICS_MODULE}}`:** reads production data; the referee for DONE
  if the done module is installed.

**Local gates lie both ways.** A red is often the environment: a missing
package, another interpreter version, memory exhausted by a concurrent
suite. A green misses what preflight could not select. Tests read
fixtures, never live artifacts. Agents without database access read
derived data committed on a schedule to `{{DATA_DIR}}`, under a
retention policy.
