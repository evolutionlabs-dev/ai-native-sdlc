# Module: succession

**Adds:** the hand-off from one coordinator session to the next, the exam
graded against the record, and re-certification after every compaction.

**You need it when:** one session coordinates long enough for its context to
compact, or one coordinator hands over to another.

## Compaction and Succession

**Layer:** contract

Why: a long-running seat such as the coordinator regresses at compaction
without knowing it. Incident: every coordinating seat in one long run
broke a written rule to start its successor before its first compaction.

A **seat** is a role a session holds, such as coordinator or lane.

- **Start the successor before the first compaction:** a living hand-off
  issue, a read-in, an exam graded against the record, a written release.
- **Re-certify after every compaction.** Push, delete and send stay
  locked until the seat answers, from source and not from its summary,
  the eight questions in `/succession`. That proves mechanics, not
  judgment; a full read-in of the plan of record follows.
- **Then ask one question that cannot be looked up:** given a proposal,
  which principle of this project does it break, and why? A seat once
  answered every lookup correctly, then made three proposals its own
  founding document argues against.
- **Check your own proposals against past rulings,** not only your
  questions. The ruling you need is the one you do not know you need.
- **Label every hand-off line** "checked" (re-read at source) or
  "carried" (from a summary), and **audit the hand-off with a read-only
  lane:** one audit found nearly half its items missing.
- **Pin a "read this after compaction" note** that opens with the purpose
  and how this seat tends to go wrong, then state, plan and rules. Date
  it, and say what to do when it is stale.
- **Park unpushable work on a held branch,** never on disk only.
- **Make it mechanical.** A rule carried by memory loses to forward
  motion. A hook on start or compaction is a binding your team provides;
  the kit installs none. The hand-off and the exam are the contract.
