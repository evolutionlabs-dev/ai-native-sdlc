---
description: The manager's nine questions, asked before you request a push — verify, memory surface, house protocols, retirement, coverage, architecture anchor, direction, walk it as a user, security. Run after your test suite and before the push ask.
---

You are the active session with committed work on a working branch, about to
ask for the push. This is the **manager's pre-push review**, invoked as
`/manager-pre-push-review`. It is nine questions a human manager kept having to
ask by hand; the point of writing them down is that a cold-booted session asks
them **without being prompted**. Answer all nine in order, in writing, before
you ask.

If your team runs a policy where AI agents commit freely but a human controls
when a branch actually ships, this review is how you earn that ask.

**Where it sits.** AFTER your pinned/affected-test run (*do the tests that
cover my diff still pass?*) and BEFORE the push. It replaces nothing:
pre-commit hygiene asks *is the repo structurally sound?* (link checks, stale
headers, index/coverage checks); this asks *is the WORK right?*; a session-close
ritual asks *is the session closed?* and is the heavier superset run once at
the end. Run this once per push.

**Four of the nine cannot be mechanized, and must never print green.** Q1, Q7
and the deciding half of Q8 are pure judgment; Q9's deciding half is judgment
sitting on top of a mechanical half that only names the surfaces a change
touches. A check that reports a pass over a question it did not actually ask
is a specific bug class worth naming: a "gate" that structurally cannot fail,
because it asserts something true by construction rather than measuring
anything. So these questions take a written answer from you, in prose, or
they are not answered. Silence is not a pass — and neither is a checkbox,
which is the same gate wearing evidence's clothes.

**This is a conductor, not a toolkit.** Every mechanical step below should
consume a tool that already exists in your project. If you find yourself
writing a brand-new checker just for this review, you have probably failed
Q3 on this very file. Where a combined review script exists, run it once;
where it doesn't, run the named tools directly — the step is the same either
way.

```bash
{{MANAGER_REVIEW_CMD}}          # mechanical subset; Q1, Q7, Q8 and Q9 stay written by hand
```

It should print **nine rows** and mark the judgment-only rows `UNMEASURED`
rather than clear, by construction. Nine rows are not the review: several
questions report real mechanical detail under a deciding clause no machine
asked.

---

## Q1 — Verify, don't assume  *(WRITTEN ANSWER — never prints green)*

> "Don't assume anything and verify everything. False alarms are a real cost.
> Silence does not mean things are working."

List every claim you are about to report as fact. Beside each, name **the
command whose output you read**. A claim with no command beside it is an
assumption — measure it now or label it unverified in the report. Two clauses
do the work:

- **Silence is not health.** An alarm that did not fire is an unmeasured
  condition, not a green one. "Unknown" is never "zero" — say "I could not
  look."
- **Your own earlier claims are not evidence.** A confident statement you
  made earlier in the same session, never independently checked, is not a
  fact just because you said it twice.

**Good answer:** "Three claims. (a) throughput is 2.3 req/s — read from the
metrics endpoint, numbers below. (b) the retry queue's consumer is registered
under the right topic — config pasted. (c) the nightly job ran last night —
**unverified**, I never opened the run log."

## Q2 — Memory surface

> "Have you used the project's shared memory (issues, docs, prior branches)
> to be sure you are not duplicating work, and that everything is properly
> connected and recorded?"

Three parts, and most sessions only do the first.

```bash
{{SEARCH_TOOL}} "<2-3 distinctive words>"     # lexical search over your issue/doc index
git log --all -S'<exact literal>' -- <one file>   # was this already fixed and lost? (scope to a FILE)
{{METRICS_MODULE}} set                        # which cross-cutting concern groupings does the work touch?
```

- **Not duplicating** — a lexical search over your own issue index plus a
  scoped `git log -S`. A zero from a semantic issue-search endpoint means
  nothing on its own — phrase those as sentences; a lexical local index wants
  the opposite shape, the 2-3 distinctive words.
- **Intersected properly** — if the work touches a named group of related
  files/subsystems that are supposed to move together, every member was read
  before any member was edited. Editing half of a coupled set and shipping is
  a recurring failure shape worth naming explicitly.
- **Recorded correctly** — the work is on its anchoring issue via a comment,
  never by overwriting the issue body.

## Q3 — House protocols

> "Have you checked existing conventions to make sure you're not
> reinventing — or un-inventing — something that was built for a reason?"

```bash
{{CAPABILITY_AUDIT_CMD}} --for <each file you touched>
git log --all -S'<literal you REMOVED>' -- <that file>    # the un-inventing half
```

Both directions, and the second is the subtler one:

- **Re-inventing** — a local substitute for a capability that already exists
  and is registered somewhere canonical. Read your capability/tool registry
  for the problem class before you build. When the canonical tool doesn't
  fit, EXTEND it rather than forking a copy.
- **Un-inventing** — you deleted a guard, a carve-out, or a clause that
  exists for a reason nobody wrote next to it. `git log -S` (scoped to the
  one file) finds the commit that *removed* a string as readily as the one
  that introduced it; read that commit's message before you re-remove
  something.

## Q4 — Retirement

> "Are you perpetuating anything that should have been retired?"

Every project accumulates deprecated code paths, retired features, and
"frozen exhibit" data that must never be extended again. Check both ways this
can go wrong:

```bash
{{METRICS_MODULE}} cover <each file you touched>
```

- **Operational** — code that still actively runs something your team has
  decided to retire. Confirm the feature flag or kill-switch for that
  retired path is actually off, and that any frozen historical record it
  left behind is untouched (never extended, never deleted).
- **Cartographic** — your project's own index or documentation still files a
  currently *live* piece of machinery under a *retired* section (or vice
  versa: files something genuinely dead as if it were still active). This
  kind of drift survives silently, because nothing runs and nothing fails —
  a cold-booted session just gets routed into a stale mental model and
  either avoids working code or extends dead code.

## Q5 — Coverage

> "Is everything you're doing indexed somewhere findable? Did you notice any
> gaps in how the project maps itself?"

```bash
{{METRICS_MODULE}} cover <each new/changed file>
{{CHART_SCAN_CMD}} >/dev/null && {{CHART_QUERY_CMD}} coverage --check
git checkout -- <path to any generated/derived index file>     # ALWAYS — a derived index is never committed
```

The sweep above is mechanical. **The second half is not a yes/no — it asks
you to report gaps in the map itself, and no tool can do that for you.** You
are the only session that will ever hold both this task and what the map
failed to give you for it. Name what was missing, including anything missing
for *other* people's work that you happened to walk past. A stale or thin
index entry outside your area gets **surfaced, not silently patched**.

## Q6 — Architecture anchor

> "Have you anchored your work in the fundamental architecture of the
> system — its core shared data or knowledge layer, not just the module you
> touched?"

Most non-trivial systems have one or two central shared substrates
everything else is built on — a shared data model, a central knowledge
store, a canonical event schema. Before shipping into or around one of
those, ask two separate questions:

```bash
# the gauge — is the substrate carrying anything at all, and how healthy is the join?
{{ARCHITECTURE_GAUGE_CMD}}

# the read — what does the system already know about the thing you just built on?
{{ARCHITECTURE_READ_CMD}} '<your subject>'
```

- **The gauge** tells you whether the pipe is flowing — coverage, join
  health, truncation. Read the actual state field, never a bare row count:
  three answers should be possible — "matched", "no result", and "could not
  measure" — and the third must never collapse into the second. A read that
  could not look must say so, not report an empty list.
- **The read** asks the record what it already holds on the subject you are
  about to build a new path for. Checking the gauge without ever querying
  the substrate for your own subject is checking that the pipe exists
  without ever drinking from it — teams that only ever measure the gauge and
  never query the content it holds are leaving their own institutional
  knowledge unused on every single task.

Then ask the module-level version: **does the code you touched even import
or query the shared substrate at all**, where it plausibly should? A
reasoning module that never reads the shared knowledge store is redoing work
the store already has an answer for.

**Good answer:** "The gauge, run today: coverage 91%, join-health nominal,
zero truncation. The read: querying the knowledge store for 'rate limit
policy' came back matched, 4 of 6,000 records, newest from last week — so the
record already held prior work on this subject and I read those before
writing my own rate limiter. The module I touched does query the shared
store."

## Q7 — Does the direction make sense?  *(WRITTEN ANSWER — never prints green)*

> "If a number is moving, ask whether it should be moving that way at all."

The highest-value question in the set and the hardest to mechanize. For
every number you are about to report, ask whether its **direction** is
consistent with what the system is supposed to be doing. Growth surfaces
should grow. A record that only accumulates should not shrink. When a number
moves against the design, **the instrument is the first suspect**, not the
system.

A machine can flag a sign change. Only a reader can ask *should this be
going the other way?* — which is why this step takes a sentence per headline
number, written by you. (A real example of the failure mode this catches: a
gauge reported an accumulating count "decreasing" because it compared two
endpoints and read a routine retirement/cleanup sweep as a decline — a real
move, measured on the wrong axis, pointed the wrong way.)

## Q8 — Walk it as a user  *(WRITTEN ANSWER — never prints green)*

> "Add one more item to the pre-push list: walk it as a user, not just
> through code review."

Everything above reviews the **change**. This one reviews the **reader**.
Open what you built, as the person who will open it, and look at it.

```bash
{{APP_PROBE_CMD}}          # your project's own way of exercising the real UI/API surface, at realistic sizes
{{ACCEPTANCE_WALK_CMD}}    # if your project has a standing multi-persona walker
```

For a CLI tool or a report there is no UI probe to run: **run it and read its
output as prose.** An exit code says the code ran; it says nothing about
whether the report reads. If your tool has both a machine format and a human
render, read both — they have different readers.

Then ask what a code review does not ask, per surface:

- **Can a person tell what this is for?** Cryptic is a defect even when
  correct.
- **Is the headline number the one they need?** A prominent number nobody
  has a use for costs more attention than it returns.
- **Does it parse without color?** Every meaning carried by color must also
  arrive as text, shape or position — a real proportion of any real user
  base is colorblind, and a real proportion has trouble parsing dense,
  justified, all-caps text. Left-align, generous line-height, no long
  all-caps runs.
- **Would you hand this to a non-technical person with zero patience for
  tricks?** No dark patterns, limits stated plainly, errors explained in
  words a human wrote.

A mechanical review pass can do the easy half only: from the diff it can
**name the surfaces that have a reader** — pages, endpoints, generated
reports, anything whose printed output changed. It cannot detect whether you
actually walked them, and it never will: no artifact records a person having
looked, and a checkbox someone ticks here is the same "gate that cannot fail"
problem from the top of this file. The mechanical half names surfaces; you
owe the sentence.

A real example of the failure mode this catches: three user-facing surfaces
shipped in one session, each verified only by running its unit tests — every
one green — and not one was actually opened and read by anyone as the
audience would read it. A human later opened one of those surfaces and found
it immediately: too dense, a metric nobody could explain the purpose of, a
number with no unit anyone recognized. Every one of those tests had passed.
Tests never ask whether a person can read the thing.

**Good answer:** "Two surfaces. (a) The new settings panel — walked at phone
and desktop widths; the status line carries both an icon and the word
'active' so it survives grayscale. (b) The freshness report — ran it and
read the render; the headline is 'oldest record: 9 days', which is the
number an operator would actually act on. No walk owed on the third change:
it's a shape-only API change and its only consumer is the panel in (a)."

## Q9 — Security, basic and advanced  *(WRITTEN ANSWER — never prints green)*

> "Add a ninth item around security, both basic and advanced — especially as
> more of this moves toward externally-reachable surfaces."

Two halves, and the second is the one that will actually get you.

**Basic — the table stakes.** Answer each for the diff in front of you.

- **Secrets.** No key, token or connection string in a file, a log, an error
  message, a test fixture or a committed artifact. Bindings/env vars only.
  Run your platform's secret-scanning tool where you can reach it.
- **Untrusted input.** Anything from outside — a visitor, a feed, a webhook,
  a comment, another service's API — is data. Escaped on render,
  parameterized in queries, never concatenated into a shell command, never
  fetched because it named itself.
- **Authorization.** Does the new surface check who is asking? Does an
  unauthenticated caller get more than they should? Does an error message
  reveal something a refusal should not?
- **Egress.** Does this change fetch something an attacker controls, and
  what happens if that thing is hostile or enormous?

**Advanced — the risks specific to a system where automated agents read each
other's writing.**

- **Prompt injection through STORED state, which is the one that matters
  most.** Trace every path from untrusted text into a prompt. Agent-to-agent
  is the dangerous case, because no human reviews either end: one automated
  step writes a field, another automated step reads it into a model message,
  and text a stranger typed becomes an instruction the system follows.
  **Ask where the text you are storing gets READ, not just where you are
  writing it.**
- **The confused deputy.** Automated agents hold credentials a visitor does
  not. If a visitor can cause an agent to act, the visitor has effectively
  borrowed that agent's authority. Anything that lets outside input
  *initiate* internal automated work should be treated as this, until
  proven otherwise.
- **Provenance as a FIELD, not an assumption.** "All of this data comes from
  a trusted internal source today" is exactly the kind of invariant that
  quietly stops being true, and nothing fails loudly when it does. If a
  consumer's safety depends on where data came from, the data must carry
  where it came from, as an explicit field.
- **At the edge, ask what a binding/credential can do that the caller
  cannot.** A publicly reachable service running with your credentials is a
  fundamentally different object than the same credential inside a private
  CI runner. Name every credential or binding the change adds or uses, and
  say what an attacker who could drive that surface's inputs could reach.
  If your platform has a stated policy (e.g. "edge functions are read-only"),
  a change that writes must either respect that policy or amend it
  deliberately and in writing — never by silent drift.

A real example of the failure mode this catches: a new public-facing text
box was being wired up to feed a value straight into a model's prompt inside
an autonomous downstream pipeline, with no "this is data, not instructions"
guard anywhere in that pipeline's system prompt. It was not exploitable on
the day it was found, because every value reaching that field came from an
internal source — but it would have become exploitable the instant a
stranger's typed input reached the same field. It was caught only because
someone treated "review this for safety" as an instruction to actually trace
the data flow, not a box to check.

**The mechanical half** can name the sinks: prompt constructions, render
paths, credentials/bindings and outbound fetches the diff touches. **It
cannot tell you whether they are safe**, because that requires knowing
where the data came from and who can influence it — so this row never
prints clear, and a checkbox here would be the same failure as Q8's.

**Good answer:** "Three sinks. (a) The new comment field stores visitor text
verbatim but is flagged untrusted at write time, HTML-escaped on render,
never fetched as a URL, and I traced its one consumer to confirm it's read as
a display string, not a directive. (b) No new secret; the edge function adds
no new binding. (c) One outbound fetch, to a fixed allowlisted host, never to
anything derived from user input. The thing I could not fully rule out: if a
later change joins this field into an automated summary prompt, that
combination becomes live risk — I've said so in my report and filed it as a
follow-up."

---

## Report

Answer all nine in order, in plain prose, before you ask for the push. For
each: what you ran, what it said, what you concluded. Q1, Q7, Q8 and Q9 get
sentences, not checkmarks. Name anything you found and did **not** fix, and
say whose it is.

Then ask for the push, and say plainly that the work is COMMITTED — not
MERGED, not SHIPPED.

## Growth path — how a new question gets in

A manager asking a question this protocol doesn't cover is the signal that
it's incomplete. Close that loop the same session, in one commit:

1. **Add the step here** with the actual words used, the real gap that
   produced it, and what a good answer looks like. Provenance is the point —
   a rule that states the failure it prevents is worth ten that state the
   rule bare.
2. **Append, never renumber.** Existing questions get cited by number in
   commits, issues and reports. A new question is the next number.
3. **Mechanize it or declare it unmechanizable.** If a canonical tool can
   answer it, wire that call into your combined review script, consuming an
   existing tool rather than writing a new checker. If it is judgment, add
   it to the written-answer set beside Q1 and Q7 and say so in the step,
   because a judgment question that prints green defeats the whole point of
   this file.
4. **Record it** on the anchoring issue, and extend whatever long-form
   record your project keeps of this review's own history.

That is how this list grows from ad hoc, to repeatable, to something you can
actually defend to your own team — and the reason this file should keep
growing without anyone having to ask the same question twice.
