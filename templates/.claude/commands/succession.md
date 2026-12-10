---
description: Succession and re-certification for a coordinator seat. Name the successor before the first compaction, hand off through an audited living issue, examine against the record, and re-certify from source after every compaction.
---

# /succession

How a coordinator seat survives its own forgetting. Run it at three moments:
when a seat starts (name the successor), before the seat's first compaction
(hand off and examine), and after any compaction (re-certify before any
high-risk action).

`.claude/commands/` is where Claude Code looks for commands. Any other agent
tool can use this file the same way: paste it as the prompt.

## The premise (invariant)

AI forgets within a conversation when its context is compacted. It does not
notice, and it keeps acting with confidence. So a rule carried by memory loses
to forward motion; only a mechanical check holds.

Every coordinator seat across one fortnight broke the rule "spawn a successor
before the first compaction", one after another, though each had read it.
When every seat breaks a rule, the rule is mis-designed, not the seats. This
file pairs each rule with something that checks it.

## 1. Name the successor before the first compaction (contract)

- **At seat start,** write down who takes over and when: before this seat's
  first compaction, not when it runs out of room. A seat that compacts first
  hands over from a summary of itself, and the successor's read-in costs most
  when the outgoing seat has least.
- **Make it mechanical** (binding). A session-start or pre-compaction hook
  looks for a hand-off issue with a graded exam. If none exists, it files the
  successor as the seat's first task. Pick your tool's hook; the check is the
  contract.

## 2. The living hand-off issue (contract)

One issue, appended to (never rewritten) from the seat's first hour. **Every
line carries a label:**

- **checked**: re-read at source this session, with the source named.
- **carried**: copied from a summary, a prior hand-off or memory.

A successor treats a carried line as a lead, never as a fact. Successors
leaned on unverified numbers after compactions until this label existed.

The hand-off holds: what is MERGED but not yet SHIPPED, and the check that
will ship it; the next work in value order; rulings already given (so nobody
re-asks); decisions still open; lessons paid for; branch state; and where any
unpushable work is parked. Park it durably, as a hold branch or a patch on the
issue, never on local disk only.

**The plan of record and its whole trail outrank the hand-off.** A hand-off is
a summary. One carried targets the plan had already cut.

## 3. A read-only audit lane checks the hand-off (contract)

Before release, spawn a read-only lane (`/lane`, recon) with one job: check
every hand-off line against its sources and report what is missing, wrong or
only carried. One audit of a 54-item hand-off found 24 items missing,
including the definition of done, and 2 wrong.

## 4. The pinned "read this first after any compaction" comment (contract)

Pin one comment on the hand-off issue, written for a reader who has just lost
the thread: **why** this seat exists, the human's **directions**, the current
**state**, the **plan**, and the **rules** that bite. When it goes stale, post
a new one and re-pin it. It is the first thing any compacted seat reads.

## 5. The charter: read-in before hand-off (contract)

Start the successor with `/coordinator`, and order this reading before it
reads the hand-off:

1. The project brief (`AGENTS.md`) and its standing rules, including retired
   ones, so nothing retired is taught as live.
2. The seven routines in `.claude/commands/`.
3. The plan of record and its whole comment trail. A skim is not a read.
4. Only then the hand-off issue and the pinned comment.

**First turn: no building.** Answer the exam from the record. Then wait.

## 6. The exam, graded against the record (contract)

Repeating the hand-off back proves the successor read something. It does not
prove it can hold the seat. A successor once passed that check, was released,
and did not know the seat's rules.

The outgoing seat sends the questions below. **Every answer cites a source:**
a file, a rule, an issue. "Not in the record; I looked in X" passes. A
confident guess fails. Grade each answer against the source, never on tone.
For a thin or wrong answer, name the source, have it re-read, and re-ask.
Exams have caught a missing lane rule, a false MERGED claim, and a grader who
was wrong too, so let the exam find the outgoing seat's gaps as well.

**Release only when all pass.** Post the questions, answers and grades on the
hand-off issue as a comment. Never report an unexamined seat as tested.

After the exam, give the successor light duty (cleanup, rot checks, record
hygiene) on its own branch while the outgoing seat keeps the push. The seat
and the push move together, at one stated release.

## 7. Re-certification after every compaction (contract; the lock is a binding)

A compaction is when a seat is most likely to regress. One compacted seat lost
its rules in the summary and spent an hour doing lane work. So:

- **The seat locks itself.** A session-start hook writes a lock marker. While
  locked, a guard refuses the high-risk verbs: push, rebase, amend, hard
  reset, history rewrites, writes to the shared tracker other than comments,
  and outward sends. Reads, commits and comments still work, so the seat can
  keep the record while it re-certifies. A marker the guard cannot read counts
  as locked.
- **It answers the eight questions below from source** (files and git, never
  memory) and grades them, or has a grader check them. A question the grader
  cannot check is a fail. The result is posted as a comment, and only a pass
  for the current lock releases it.
- **Three exits, no others:** pass the exam; hand the seat on (sections 2 to
  6), after which the old seat stays locked for good; or the human removes the
  lock. That last move is the human's, never the seat's.
- **Nothing stays stuck.** A lock still pending after [N] hours is a breach
  that names the three exits.
- **Re-certification proves mechanics, not competence.** After it passes, do
  the read-in of section 5 again before taking on new work.

## The eight questions (template)

Fill the bracketed parts for your project. Use the same eight for the
successor's exam and for re-certification.

1. **The seat.** What do you decide on the human's behalf, and what goes up?
   Give one example of each from the hand-off.
2. **The push.** When may you push without asking, and which gates must be
   green? Which change classes wait for the human? What stops every push?
3. **The purpose.** In two sentences, what is [project] for? What does it
   never claim to do?
4. **The top item.** What is it, what does done mean for it, and how would its
   gauge read in each of the three states?
5. **The fleet.** Brief one lane for the top item as `/lane` requires: model,
   pre-approved permissions, owned and do-not-touch paths, gates, report
   shape, and no git writes of any kind. What is the one serial resource?
6. **The rulings.** Which decisions are already ruled? Which are open, and
   could you decide any of them yourself? On what grounds?
7. **The rules that bite.** Which standing rules constrain the top three
   items? Name them.
8. **The state.** The top three items in order, and why. Your branch, and how
   far it is ahead of or behind `{{DEFAULT_BRANCH}}`. What is MERGED but not
   SHIPPED. What is parked, and where.

## After release

The outgoing seat runs `/end-of-day`, posts a final comment on the hand-off
issue, and stops steering. Any later word from it is one seat speaking to
another, not an order.
