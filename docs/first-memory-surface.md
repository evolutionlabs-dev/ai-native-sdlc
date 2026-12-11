# Bootstrapping Your First Memory Surface

The core brief (`AGENTS.md`) assumes a memory surface already exists:
issues, labels and a protocol every session reads. It teaches how to use
one. This page is what comes before: how to build one in a
repository that has none.

You do this once per project. After a few sessions the surface maintains
itself: issues get filed as work happens, labels get applied by habit,
and attachment points grow as new task shapes appear.

The examples use an issue tracker, because most repositories have one.
The tracker is a binding. The rule underneath it is not: memory lives
outside the worker, because the worker forgets.

---

## Step 1: Open the protocol issue

**Layer:** contract

Open one issue that every session is told to read first. Give it a title
nobody can miss, such as `Agent Protocol: Read This First`, and pin it.
Keep the body short, a pointer and not a copy of the brief. It says:

- where the brief lives (`AGENTS.md`), and that a session must not
  assume its tool loaded it: check, and read it if not;
- the starting label vocabulary and what each label means (Step 2);
- how to claim an issue before working on it (Step 4);
- that "needs a human decision" means stop and wait;
- where the attachment-point list lives, if you use the `architecture`
  module.

Link it from the brief (`{{REPO_URL}}/issues/<number>`), so a fresh
session's first act is to read it.

Why: a fresh worker has nothing but what it is told to read. One fixed
entry point is the cheapest way to tell it.

---

## Step 2: Start with a small label vocabulary

**Layer:** binding

You do not yet know what shapes of work the project will produce, so do
not design a taxonomy up front. Start with five families and grow them
on evidence:

- **Area:** which part of the system (`area/api`, `area/docs`). Add one
  when a real division appears, not before.
- **Type:** what kind of work (`type/bug`, `type/feature`, `type/chore`).
- **Priority:** three levels is enough: `priority/now`, `priority/next`,
  `priority/later`.
- **State:** `state/in-progress`, `state/blocked`,
  `state/needs-human-decision`. The last is a hard stop for every agent.
  It marks a call that trades two legitimate goals against each other,
  where the answer is a judgment no agent should make alone.
- **Risk:** a small `risk/*` family, so the items that need care stand
  out in a list: `risk/data-loss`, `risk/security`, `risk/cost`.

Keep the total under about thirty. A vocabulary an agent cannot scan in
one glance has stopped doing its job.

---

## Step 3: Write the first handful of issues

**Layer:** contract

An empty surface teaches a fresh agent nothing about how work happens
here. Seed it:

- File three to five real, small, current pieces of work. No filler.
- Close at least one for real, with a comment that says why the fix
  worked, not only what changed. That is the pattern every later closed
  issue follows.
- Write down any decision that will look wrong to someone revisiting it
  ("why is it built this way and not the obvious way?"). Do it now, while
  you remember the reason. A fresh agent cannot reconstruct it, and this
  is the highest-value thing to seed early.

---

## Step 4: Claim before you start, from day one

**Layer:** contract

Before starting anything non-trivial, check for an existing claim, then
comment on the issue to claim it and apply the in-progress label. With one
agent this costs nothing. With two it is essential, and a habit set in
session one is far easier than one retrofitted onto a team that already
grabs whatever looks interesting.

---

## Step 5: Search two ways

**Layer:** invariant

A semantic search that returns nothing proves nothing. It can miss an
exact name, an identifier or a phrase it was never shown. Back every
"nothing found" with a lexical search (`{{SEARCH_TOOL}}`) and a
history search on the file in question (`git log -S'<literal>'`).

Why: an instrument that cannot see reads the same as one that saw
nothing. The core brief's "The Memory Surface" section has the full
rule.

---

## Step 6: The first run of a scheduled job is part of shipping it

**Layer:** contract

When you add a new scheduled job, start its first run by hand right after
it merges, and read the output. Do not wait for the schedule. A job that
has never run is not shipped, however good its code looks.

This applies to new jobs only. Never hand-start an existing job that
writes the real record just to see whether a fix worked. Its scheduled
run is the production check, and extra runs can rebuild a day that was
already saved.

---

## Originating your first attachment point

**Layer:** contract

An attachment point is a named neighborhood on the chart: the files,
docs and commands that one recurring kind of task needs. Attachment
points belong to the `architecture` module; its brief, installed in
`docs/ai-native-sdlc/modules/`, teaches how to use one.
Skip this part until you need it. Here is how to make the first.

1. **Run your scanner** (`{{CHART_SCAN_CMD}}`). It builds the graph from
   what exists: imports, directories, references between docs and code.
2. **Pick your most repeated task shape.** For almost every project it is
   "a fresh agent needs to understand enough to make a safe first change."
   That is your universal entry point; every cold-started session reads
   it first.
3. **Name its neighborhood** in plain words: one sentence on what it
   covers and why, a list of paths, the commands that prove it still
   works, and a "last verified" date of today.
4. **Confirm it with `{{CHART_QUERY_CMD}}`.** Ask for the neighborhood
   back and compare. A mismatch usually means the scanner missed a
   relationship, such as a doc naming code in prose rather than linking
   it. Fix the reference, not the tool.

No chart tool yet? Write the same entry by hand. It is still worth having.

### Growing the list

**Layer:** contract

Add an attachment point only when a repeated task shape appears that the
existing ones do not cover. Too many narrow, overlapping points are as
bad as none: a fresh agent must first work out which one applies.

Signs it is time:

- the same handful of files gets explained from scratch at the start of
  several unrelated sessions;
- a task outgrows its starting point and keeps touching a distinct,
  recurring cluster of files.

Use the same four steps. If no point fits and the task is not yet common
enough for a new one, say so in the session report. "No attachment point
covers this" is information, not a gap to hide.

### Keeping the list honest

**Layer:** contract

An attachment point nobody has verified in months is worse than none. It
routes attention, with full confidence, to a neighborhood that may have
moved. Run `{{STALENESS_CHECK}}` on a schedule from the start, even with
one or two points. The habit is cheap at two and expensive to retrofit at
forty.
