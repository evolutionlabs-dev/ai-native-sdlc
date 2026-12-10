---
description: The nine questions the coordinator answers in writing before ANY push under push-on-green. Verify, memory surface, house protocols, retirement, coverage, architecture anchor, direction, walk it as a user, security. Then push, or ask the human only for a stop class.
---

# /manager-pre-push-review

Nine questions a human manager kept asking by hand, written down so the
coordinator asks them unprompted. Run it before ANY push: after the gates are
green, before `/ship-and-verify`. Under push-on-green this review is what
earns the push; the human is asked only when a stop class applies.

`.claude/commands/` is where Claude Code looks for commands. Any other agent
tool can use this file the same way: paste it as the prompt.

**Where it sits.** Pre-commit hygiene asks whether the repo is structurally
sound. The gates ask whether the tests that pin the diff pass. This asks
whether the WORK is right. `/end-of-day` asks whether the session is closed.

**Judgment never prints green** (contract). Q1, Q7, Q8 and Q9 take a written
answer in prose. A check that reports a pass over a question it did not ask is
a gate that cannot fail: it asserts something true by construction. Silence is
not a pass, and neither is a ticked box.

**A conductor, not a toolkit.** Each mechanical step calls a tool your project
already has. If you are writing a new checker just for this review, you have
probably failed Q3 on this file.

```bash
{{MANAGER_REVIEW_CMD}}   # mechanical subset: nine rows, judgment rows print UNMEASURED
```

---

## Q1: Verify, don't assume (invariant; WRITTEN)

AI can state a thing confidently that it never checked. So list every claim
you are about to report as fact, and beside each name the command whose output
you read. A claim with no command is an assumption: measure it now, or label
it unverified.

- **Silence is not health.** An alarm that did not fire is unmeasured, not
  green. Unknown is never zero: say "I could not look".
- **Your own earlier claims are not evidence.** Saying it twice does not make
  it checked. After a compaction, your summary is carried, not checked.

**Good answer:** "Three claims. (a) Throughput 2.3 req/s, read from the
metrics endpoint. (b) The consumer is registered on the right topic, config
pasted. (c) Last night's job ran: **unverified**, I never opened its log."

## Q2: Memory surface (contract)

Am I duplicating work, is everything connected, is it recorded?

```bash
{{SEARCH_TOOL}} "<2-3 distinctive words>"         # lexical search over issues and docs
git log --all -S'<exact literal>' -- <one file>    # fixed before and lost? (scope to a FILE)
```

- **Not duplicating.** A zero from a semantic search proves nothing on its
  own; back it with the lexical search and a scoped `git log -S`.
- **Intersected.** If the work touches a set of files meant to move together,
  every member was read before any was edited.
- **Recorded.** The work is on its anchoring issue as a comment, never a body
  overwrite.

## Q3: House protocols (contract)

Am I re-inventing, or un-inventing, something built for a reason?

```bash
{{CAPABILITY_AUDIT_CMD}} --for <each file you touched>
git log --all -S'<literal you REMOVED>' -- <that file>
```

- **Re-inventing:** a local twin of a registered capability. Extend the
  canonical tool instead.
- **Un-inventing:** you deleted a guard or carve-out whose reason nobody wrote
  next to it. Read the commit that added it before you remove it.

## Q4: Retirement (contract)

Am I perpetuating anything that should be retired?

```bash
{{METRICS_MODULE}} cover <each file you touched>
```

- **Operational:** code that still runs a retired feature. Confirm its switch
  is off and its frozen record untouched: never extended, never deleted.
- **Cartographic:** the project's own index files live machinery under
  "retired", or dead machinery as live. Nothing fails when this drifts; a
  fresh session just gets routed into a stale model.

## Q5: Coverage (contract)

Is everything I did findable, and what gaps did I see in the map?

```bash
{{METRICS_MODULE}} cover <each new or changed file>
{{CHART_SCAN_CMD}} >/dev/null && {{CHART_QUERY_CMD}} coverage --check
git checkout -- <any generated index file>   # derived, never committed (binding)
```

The sweep is mechanical. The second half is not: report gaps in the map
itself, including ones you walked past in other people's areas. You are the
only session that will hold both this task and what the map failed to give
you. Surface a stale entry outside your area; do not silently patch it.

## Q6: Architecture anchor (contract)

Is the work anchored in the system's shared substrate (its core data model,
knowledge store or event schema), not just the module I touched?

```bash
{{ARCHITECTURE_GAUGE_CMD}}                      # is the substrate carrying anything, and how well?
{{ARCHITECTURE_READ_CMD}} '<your subject>'      # what does it already hold on this subject?
```

- **The gauge** says whether the pipe flows. Read its state field, never a
  bare row count. Three answers: matched, no result, could not measure. The
  third never collapses into the second.
- **The read** asks what the record already knows about your subject. A gauge
  checked without a read is a pipe checked without a drink.
- Then: does the code you touched query the substrate where it plausibly
  should? A module that never reads the shared store redoes its work.

## Q7: Does the direction make sense? (contract; WRITTEN)

For every number you are about to report, ask whether it should move that way
at all. Growth surfaces grow. An accumulating record does not shrink. When a
number moves against the design, suspect the instrument first, and check
whether the instrument itself changed. A machine can flag a sign change; only
a reader can ask whether it should point the other way. One sentence per
headline number.

A gauge once reported an accumulating count as "decreasing" because it read a
routine cleanup sweep as a decline: a real move on the wrong axis.

## Q8: Walk it as a user (contract; WRITTEN)

Everything above reviews the change. This reviews the reader. Open what you
built as the person who will open it.

```bash
{{APP_PROBE_CMD}}          # exercise the real UI or API at realistic sizes
{{ACCEPTANCE_WALK_CMD}}    # a standing multi-persona walker, if you have one
```

For a CLI or report, run it and read the output as prose. An exit code says
it ran, not that it reads. Then, per surface:

- Can a person tell what this is for? Cryptic is a defect even when correct.
- Is the headline number the one they need?
- Does it parse without color? Every meaning carried by color also arrives
  as text, shape or position. Left-align, generous line height, no long
  all-caps runs.
- Would you hand it to a non-technical person with no patience for tricks?

The mechanical half can name the surfaces the diff touches. It cannot know
whether you looked. Three surfaces once shipped on green unit tests without
anyone opening them; the first human who did found one too dense, with a
metric nobody could explain.

**Good answer:** "Two surfaces. (a) Settings panel, walked at phone and
desktop widths; status carries an icon and the word 'active'. (b) Freshness
report, read as rendered; the headline is 'oldest record: 9 days', the number
an operator acts on. No walk owed on (c): a shape-only API change whose only
consumer is (a)."

## Q9: Security, basic and advanced (contract; WRITTEN)

**Basic, for the diff in front of you:**

- **Secrets:** none in a file, log, error, fixture or committed artifact. Run
  your secret scanner where you can.
- **Untrusted input:** escaped on render, parameterized in queries, never
  concatenated into a shell, never fetched because it named itself.
- **Authorization:** does the new surface check who is asking, and does an
  error reveal what a refusal should not?
- **Egress:** does it fetch something an attacker controls, and what if that
  thing is hostile or enormous?

**Advanced, for systems where agents read each other's writing:**

- **Prompt injection through stored state.** Trace every path from untrusted
  text into a prompt. Agent to agent is the dangerous case: no human reads
  either end. Ask where the text you store gets READ.
- **The confused deputy.** If outside input can start internal automated
  work, the outsider borrows the agent's credentials.
- **Provenance as a field.** If a consumer's safety depends on where data came
  from, the data carries its origin explicitly.
- **At the edge:** name every credential or binding the change adds or uses,
  and what an attacker driving its inputs could reach.

The mechanical half names the sinks (prompt builds, render paths, credentials,
outbound fetches). It cannot say they are safe. A public text box was once
being wired straight into a prompt inside an autonomous pipeline with no
"this is data, not instructions" guard. It was safe that day only because no
outsider could reach the field yet.

**Good answer:** "Three sinks. (a) The comment field stores visitor text,
flagged untrusted at write, escaped on render, read by its one consumer as a
display string. (b) No new secret or binding. (c) One outbound fetch, to a
fixed allowlisted host. Open risk: if this field ever feeds a summary prompt,
it becomes live. Filed as a follow-up."

---

## Then: push, or ask (contract)

Write the nine answers in order: what you ran, what it said, what you
concluded. Name anything you found and did not fix, and whose it is.

- **No stop class applies, and the gates are green on a quiet tree** → push
  through `/ship-and-verify`. No human ask.
- **A stop class applies** (customer-facing sends; money; secrets created,
  rotated or exposed; deletions or history rewrites; public surfaces) → ask
  the human once, naming the class, your recommendation, and the review above
  as evidence. A yes covers this push only.
- **The diff changes a gate workflow or gate script** → a human reviews it. A
  branch never rewrites the gate that judges it.
- **A standing "hold"** → no push of any kind until it is lifted.
- **Any answer is red or cannot-measure** → no push. Fix it or report it.

State plainly that the work is COMMITTED, not MERGED, not SHIPPED.

## Growth path: how a new question gets in (contract)

A manager asking something this list does not cover is the signal it is
incomplete. Close the loop the same day, in one commit:

1. **Add the question** with the gap that produced it and what a good answer
   looks like. A rule that names the failure it prevents beats one that does
   not.
2. **Append; never renumber.** Questions are cited by number elsewhere.
3. **Mechanize it, or declare it judgment** and add it to the written set.
4. **Record it** on the anchoring issue.
