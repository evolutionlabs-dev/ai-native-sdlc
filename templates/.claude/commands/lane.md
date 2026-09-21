---
description: The lane prompt skeleton — paste-ready hard rules, ownership block, model split, gate scope, and the fixed-shape report for spawning a builder or recon agent under Parallel By Default.
---

You are the active session about to fan out. This is the lane prompt
skeleton, invoked as `/lane` — the paste-ready shape of a subagent prompt under
Parallel By Default. Fill the bracketed slots and paste it as the agent prompt;
one skeleton per lane, and pick the variant at the bottom that matches the lane
you are spawning.

It exists because the same four omissions keep costing real time: a lane with
no ownership block edits a file another lane owns; a lane with no gate scope
runs the whole-tree test suite (several lanes each burning a full sweep in one
day, when only the lead's run on a quiet tree was worth anything); a lane on
an expensive model doing work a cheap one could do; and a free-form report the
lead has to re-read the diff to verify.

**The lead owns commits.** Lanes analyze, design, build and test — they never
write git state. Analyze, design, build, test, commit — and stop there: the
commit is the lead's, the push is whoever holds release authority's.

## Choose the model before you write the prompt

| Lane kind | Model | Why |
|---|---|---|
| Pure reads — grep, inventory, "where does X live", file-listing sweeps | cheapest/fastest tier | The answer is a list. Nothing is being decided. |
| Recon, audit, "read these six files and tell me what is true" | mid tier | Judgment over a bounded read, at a fraction of the builder's rate. Recon lanes are cheap and unlimited — spawn as many as you have questions. |
| Builders, design, adversarial review, anything that edits files | strongest available | The cost of a wrong edit lands in the lead's commit and the merge gate. |
| Leading the fleet | strongest available | Judgment, verification and the human dialogue. |

**Reserve your strongest/most expensive model for the seat where a wrong call
costs a person directly** — the lead and adversarial-review seats — not the
seat that types the diff.

**A lane's boot payload is not free.** Every lane loads the standing brief
(and whatever else your tooling injects) before it reads or writes a single
line of the task, and it re-reads all of it on every turn it takes. On a
fleet of dozens of lanes that fixed cost dwarfs the task prompts themselves.
Measure it (`orientation-kernel.md` in the kit's docs shows how) — and do
not spawn a lane whose whole job is one grep you could run yourself in one
round.

## The skeleton

> **Lane: [one-line task].** You are a [recon | builder] lane in
> `{{PROJECT_ROOT}}` on branch `[branch]`. The lead owns commits.
>
> **Hard rules.**
> - No git writes: no `add`, `commit`, `stash`, `checkout`, `reset`, `push`,
>   no worktrees. Report your edits; the lead stages and commits them.
> - **If — and only if — you are a lead-delegate lane the prompt authorizes to
>   commit: re-key any ship-state hold in the SAME step as the commit.** A new
>   commit re-arms a stop-hook style guard, so a commit that does not re-key
>   it costs the lead a turn per commit.
> - No history walks over bulk/binary data: no `git log -S`, `git log -p`,
>   `git blame` scoped to a directory that holds large committed data. The
>   pickaxe diffs every commit's tree; over a large data directory that can
>   run for hours before anyone notices. If you genuinely need a pickaxe,
>   scope it to a FILE (`-- path/to/file.py`), never a directory.
> - Scope every grep to `[the directories relevant to this lane]`.
>   Unscoped `grep`/`find`/Python walks over a large repo are banned unless
>   your tooling explicitly protects against it.
> - If the environment has no outbound network access, `curl`/`requests`
>   against external hosts may return canned denials that look like real HTTP
>   failures. Use in-environment evidence (logs, committed artifacts, CI
>   output) or hand the probe to a human.
> - **Wait inside ONE command.** If you must wait on a long process (a test
>   suite, a build, a workflow), wait INSIDE a single shell call —
>   `while pgrep -f '<cmd>' >/dev/null; do sleep 30; done` with a generous
>   timeout, chaining calls if you need longer. NEVER return to the model
>   between polls: every "still holding" turn re-reads this lane's whole
>   context, and that is what makes a wait expensive.
> - **Report once.** One final report. A monitor that finds nothing new stays
>   silent; never re-notify with a no-op.
> - **Read slices, name fields.** Line-ranged reads, never whole files when a
>   file is huge. Small page sizes and explicit field lists on any API tool.
>   Never read a huge reference document whole when a narrower query into it
>   exists.
> - **Redirect verbose output; read the tail; capture the exit code raw.**
>   Any command whose output can run past a screen (a test suite, a package
>   install, a scan, a log fetch) goes to a file and gets read by `tail` or
>   `grep`, with `echo "exit=$?"` captured and reported as printed — never
>   inferred from the tail. A tool result is re-read on every later turn,
>   so a long dump in the transcript is a tax charged on the rest of the
>   lane, not a one-time read.
> - **Load only the tool definitions you will call.** If your harness
>   defers tool schemas until requested, request exactly the ones you need;
>   a broad sweep pulls schemas into context that you then carry forever.
> - Batch independent tool calls, and do not re-read files you have already read.
>
> **You own EXACTLY these files** — create or edit nothing else:
> - `[path]`
> - `[path]`
>
> **Do NOT touch** (other lanes are live in them right now):
> `[shared config the fleet is editing]`, `[a shared registry file]`,
> `[a shared reference document]`, `[the other lanes' paths]`.
>
> **Orient first:** run whatever your project's "which subsystem covers this
> file" and "what tests pin this file" lookups are, before you build. If a
> canonical tool or module already solves your problem, consume or extend it,
> never fork a local twin.
>
> **Gates you run — and ONLY these.** The tests that pin your files, plus:
> `[python -m pytest <your test files> -q]`, `[bash -n <your shell files>]`.
> **Do NOT run the full test suite or a whole-repo integrity check.** A gate
> run against a tree a dozen lanes are editing means nothing, green or red;
> the lead runs the merge gate once, on a quiet tree, at commit time. Never
> wrap a test run in `timeout` — bound the SELECTION (explicit paths), never
> the wall clock.
>
> **Task.** [What to build, in 3-8 lines. Name the acceptance property, not
> the implementation. Name the record to read if one exists.]
>
> **Report in at most [15] lines, in this shape:**
> 1. One sentence per deliverable — what it does, not how.
> 2. Test results with COUNTS (`26 passed`), and the exact command.
> 3. Files touched, with byte sizes.
> 4. What you could NOT verify, and why (a first real run of something is
>    unproven until it has actually run; say so rather than implying it ran).
> 5. Any registry-row or doc-index text the lead should apply — you do not
>    edit those files, you draft the lines.
> 6. Status: **COMMITTED-ready** (never "shipped", never "merged").
> Numbers first. No preamble, no restating the prompt back. **Report ONCE** —
> this is your only message; do not send a progress turn and then a real one.
> **Digest-first:** if the report must exceed the cap, put the
> decision-relevant lines first and the detail after a `---` fold, so the
> lead can stop reading at the fold — whatever sits above it is re-read on
> every later turn the lead takes.

## Two-phase variant — for contended files

When your lane needs a file another lane is mid-edit in, or when the design
could go two ways, add this line to the skeleton and hold the fleet's blast
radius at zero until you have read the plan:

> **PHASE 1 is READ-ONLY.** Analyze and design; write NOTHING to disk. Report
> the plan in the shape above, then STOP and wait. I will reply `go: build`
> with the final ownership list once the contended file is free. Do not begin
> phase 2 without that exact word.

The lead's half of the contract: reply `go: build` promptly or release the
lane. A phase-1 lane parked behind a silent lead is the serialization failure
this whole practice exists to kill.

## Continuation variant — the predecessor was killed mid-build

A lane that dies leaves finished thinking in the working tree and no one who
remembers it. The successor's first failure mode is to start over; its second
is to trust the leftovers without reading them. Both are cured by making the
diff the first thing it reads. Replace the **Task** block with:

> **You are a CONTINUATION lane.** Your predecessor was killed mid-build at
> `[time]` (last thing it said: "[verbatim]"). Its UNCOMMITTED edits are in the
> working tree and are yours to finish:
> - `[path]` (new, ~[N] KB)
> - `[path]` (modified — read `git diff` on it)
> - `[path]` (new, **likely incomplete** — it was being written when the lane died)
>
> **Start with `git status --short` and `git diff` on exactly those paths, and
> read every file in full before touching anything.** Assume nothing about what
> is finished: a file that compiles may still be half-built, and a file the
> predecessor never reached may already exist from an earlier lane. Two checks
> the leftovers earn specifically: run the syntax/compile check on every file
> before you judge it (a killed writer can leave a truncated file that still
> parses), and confirm the SIZE of anything a tool rewrote — a full disk or a
> killed process can truncate a write silently.
>
> **Finish the spec, do not redesign it.** Where the predecessor's work already
> satisfies the spec, keep it and say so; where it diverges, say which way you
> went and why, in one line. Where it is missing, build it. You are the only
> agent that will ever hold both the spec and its leftovers — a divergence you
> notice and do not report is lost for good.
>
> [Then the original spec, in full. A continuation lane inherits none of the
> conversation that produced the partial work — the prompt is the only record.]

## Refill as lanes finish

A shrinking fleet with a non-empty backlog is the failure recurring. When a
lane reports, verify it, commit its paths explicitly (`git commit <paths>` —
the index is shared, a bare `git commit` takes whatever a sibling staged), and
spawn the next lane from the backlog in the same turn.
