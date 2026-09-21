# Bootstrapping Your First Memory Surface

`CLAUDE.md` assumes a memory surface — issues, labels, a protocol every
session reads, attachment points — already exists, and teaches how to
*use* one. This document is the part that comes before that: how to build
one from a repository that has none of it yet.

You only need to do this once per project. After the first few sessions,
the surface starts maintaining itself — new issues get filed as work
happens, labels get applied as a matter of habit, and the attachment
points grow as new task shapes show up.

---

## Step 1: Open the Protocol Issue

Before anything else, open a single issue that every future session is
told to read first. Title it something unmistakable, like `Agent Protocol
— Read This First`, and pin it or otherwise make it easy to find. Its
body should be short — a pointer, not a duplicate of `CLAUDE.md` — and
should say, in plain terms:

- Where the standing brief lives (`CLAUDE.md`) and that it's read
  automatically.
- The label vocabulary you're starting with (see Step 2) and what each
  label means.
- How to claim an issue before starting work on it (comment "starting
  this now," apply an in-progress label).
- What a "needs a human decision" label means (stop, and wait).
- Where to look for the current attachment-point taxonomy, once you have
  one (Step 4).

Reference this issue's URL from `CLAUDE.md` itself
(`{{REPO_URL}}/issues/<number>`), so every fresh session's very first
action is "go read the protocol issue," the same way every fresh employee
reads the handbook before their first day.

---

## Step 2: Start With a Small Label Vocabulary

Don't design an elaborate label taxonomy up front — you don't yet know
what shapes of work your project will actually produce. Start with five
categories and grow deliberately from there:

- **Area** — which part of the system this touches (`area/api`,
  `area/docs`, `area/infra` — whatever your project's real top-level
  divisions are). Add new area labels as real divisions emerge; don't
  invent one for a division that doesn't exist yet.
- **Type** — what kind of work this is (`type/bug`, `type/feature`,
  `type/chore`).
- **Priority** — how urgent (`priority/now`, `priority/next`,
  `priority/later` — three levels is usually enough to start).
- **State** — where the work stands (`state/in-progress`,
  `state/needs-human-decision`, `state/blocked`). `needs-human-decision`
  is the one label every agent must treat as a hard stop, not a
  suggestion — it exists specifically for calls that trade off two
  legitimate goals against each other, where the right answer depends on
  judgment an agent shouldn't be making alone.
- **Risk** — for anything touching something hard to undo
  (`risk/destructive`, `risk/irreversible`), so it's visually obvious in
  a list view which items need extra care.

Keep the total label count small — under thirty is a reasonable target
for a while. A taxonomy that grows without discipline stops being
something an agent can scan in one glance, which defeats the purpose of
having labels at all.

---

## Step 3: Write the First Handful of Issues

A memory surface with zero issues in it teaches a fresh agent nothing
about how work happens on this project — the first sessions have no
episodic memory to search. Seed it deliberately:

- File three to five real, small, currently-true pieces of work — actual
  bugs, actual missing features, actual chores. Not filler.
- Close at least one of them for real, with a comment explaining *why*
  the fix worked, not just *what* changed. This is your first example of
  episodic memory — the pattern every future closed issue should follow.
- If you already know of a design decision that was made and might look
  wrong to someone revisiting it later ("why is this built this way and
  not the obvious other way"), write that down as a closed issue or a
  short doc now, while you still remember the reasoning. This is the
  single highest-leverage thing to seed early, because it's exactly the
  kind of context a fresh agent has no way to reconstruct on its own.

---

## Step 4: Claim Before You Start — From Day One

The very first time two people (human or agent) might plausibly work on
the same repository at once, establish the habit immediately: comment on
an issue to claim it, apply the in-progress label, and check for existing
claims before starting anything non-trivial. This costs nothing when
there's only one agent working and becomes essential the moment there's
more than one — and it's much easier to establish as a default habit from
session one than to retrofit onto a team that's already used to silently
grabbing whatever looks interesting.

---

## Originating Your First Attachment Point

An attachment point is a named neighborhood on your repository's
structural chart — a cluster of files, docs, and entry commands relevant
to one recurring kind of task. `CLAUDE.md` teaches how to *consume* one;
here's how to create the first one, and how to grow a real taxonomy from
it.

### Creating AP number one

1. **Run your scanner** (`{{CHART_SCAN_CMD}}`) against your repository. It builds
   the structural graph automatically from what already exists — imports,
   directory structure, references between docs and code — without you
   having to hand-describe anything.
2. **Pick your single most-repeated task shape.** For almost every
   project, this is "a fresh agent needs to understand enough of the
   system to make a safe first change." Call this your universal
   onboarding attachment point — every cold-started session reads it
   first, regardless of what it's actually here to do.
3. **Name its neighborhood explicitly**: which files, which docs, which
   commands prove the neighborhood still works as described. Write this
   as a short, plain-language entry — a sentence describing what it
   covers and why, plus a list of paths — and give it a "last verified"
   date of today.
4. **Confirm it with `{{CHART_QUERY_CMD}}`** — ask it to show the neighborhood back
   to you and check that it matches what you intended. A mismatch here
   usually means the scanner isn't picking up a relationship you expected
   (a doc referencing code by name in prose rather than by an actual
   link, for instance) — fix the reference, not the tool.

### Growing the taxonomy

Add a new attachment point only when a *repeated* task shape emerges that
the existing ones don't cover well — not preemptively for every
imaginable future task. A taxonomy with too many overlapping, narrowly
scoped attachment points is as unhelpful as having none, because a fresh
agent then has to figure out *which* AP applies before it can even start.

Signs it's time to add one:

- You notice the same handful of files getting explained fresh, in
  prose, at the start of multiple unrelated sessions — that's a
  neighborhood that should be named once instead of re-explained every
  time.
- A session's task grows past what its starting attachment point
  describes and starts touching a distinct, recurring cluster of files
  that would clearly benefit a future session doing the same kind of
  work.

When you add one, follow the same four steps as AP number one: scan,
name the neighborhood in plain language, verify it with the query tool,
date it. If no existing attachment point fits a task and you don't think
the task is common enough yet to deserve a new one, say so explicitly in
your session's report — "no AP covers this" is useful information, not a
gap to silently paper over.

### Keeping the taxonomy honest

An attachment point that nobody has touched in months is worse than none
at all — it routes attention with total confidence toward a neighborhood
that may no longer match reality. Run your staleness check
(`{{STALENESS_CHECK}}`) on a schedule from the very beginning, even when
you only have one or two attachment points. It's much cheaper to build
the habit of periodic re-verification when there are two APs to check
than to retrofit it once there are forty.
