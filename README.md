# AI-Native SDLC Kit

**Version 2.0.0.** What moved since 1.0, and why, is in `CHANGELOG.md`.

A method — with a starter brief, six ritual commands, four guides and an
installer — for running a software development lifecycle where the
workers are AI coding agents that **do not persist between sessions**.

## The problem this solves

A stateless AI worker boots fresh, does good work, and then forgets
everything the moment its context ends. If the only place that work lives is
the conversation, the next session — yours, tomorrow, or a teammate's — starts
from zero: re-deriving decisions already made, re-discovering bugs already
found and fixed, and re-learning conventions that took real cost to establish
the first time.

The fix is not "give the model more memory." It's **put the memory outside
the worker.** A repository already has a durable, shared, searchable memory
surface built in: issues, pull requests, labels, comments, and commit
messages. Humans read the same surface for visibility. This kit is the
scaffolding that makes that surface actually get used — by both the AI
agents and the humans directing them — instead of silently rotting.

This method was extracted from a real production system: a working
multi-agent software factory that runs many AI sessions against one
repository, continuously, and had to solve these problems for real before
any of this was written down as general advice. It isn't theoretical.

## What's in the kit

- **`templates/CLAUDE.md`** — a starter project-instructions file covering the
  core operating principles (see below) in a form meant to be trimmed and
  adapted to your own project, not adopted verbatim.
- **`templates/.claude/commands/`** — six ready-to-use slash-command rituals:
  - `lane.md` — the paste-ready prompt skeleton for spawning a subagent
    ("lane") under a parallel-work-by-default model: hard rules, an explicit
    file-ownership block, a model-tier guide, a scoped gate list, and a fixed
    report shape the lead can verify without re-reading the whole diff.
  - `morning.md` — a daily operational check: sync, orient, run your quality
    gates, patrol workflow/deploy health and open work queues, report.
  - `end-of-day.md` — the session-close bookend: validate structural
    changes, close the memory-surface loop, sweep for rot, confirm what
    actually shipped versus what merely merged, report honestly.
  - `manager-pre-push-review.md` — nine questions to answer, in writing,
    before asking a human to authorize a push: verification discipline,
    memory-surface hygiene, "don't reinvent or un-invent," retired-feature
    creep, coverage gaps, anchoring in your core shared data layer, sanity
    on the direction a metric is moving, walking the change as a real user,
    and security (both basic hygiene and the agent-specific risks of a
    system where automated agents read each other's writing).
  - `ship-and-verify.md` — the mechanized ship loop: check for a merge
    conflict before you push (cheaper than discovering it after), push,
    don't hand-poll CI, and confirm the change actually reached the default
    branch and ran in production — not just that it merged.
  - `sub-qb.md` — new in 2.0: the charter skeleton for a **sub-quarterback**,
    a fresh mid-tier session that inherits a slice of the work, runs its
    own lane fleet, and lands one digest on a tracking issue. The seat and
    reporting line, the order quoted verbatim, a "prove you can push before
    you build" step, the hard lines stated once, a lane roster with a model
    tier per seat, readiness the sub-QB judges rather than the lane, and a
    push that stays a separate, human-held word.
- **`docs/getting-started.md`** — install to first ritual, in order, with the
  table of placeholders the templates expect you to fill in.
- **`docs/first-memory-surface.md`** — the part that comes before everything
  else: how to build a memory surface in a repository that has none yet. The
  protocol issue, a starting label vocabulary, the first issues to open, and
  how to originate your first attachment point.
- **`docs/running-a-fleet.md`** — new in 2.0: how to run many agents at once
  without the bill running away. Three tiers sized to the cost of a wrong
  call in each seat, a fresh mid-tier session every shift, what a
  sub-quarterback charter contains and why, the review lane that reads the
  diff rather than the report, and the turn-reduction laws behind all of
  it — grounded in the finding that output is a rounding error on the
  invoice and re-read context times turn count is the bill.
- **`docs/orientation-kernel.md`** — new in 2.0: the standing brief is a cost
  every worker pays on every turn. How to put its size on a gauge with a
  ratchet without letting the gauge eat the law it measures, and the
  contract for an **orientation kernel**: a boot payload generated from
  pointers into the brief, projected per audience, checked in three states,
  and — deliberately — generated without being installed until a canary
  says so.
- **`CHANGELOG.md`** — what each release added or withheld, and why.

## What is deliberately not in here

**Tools.** This release ships no extracted tooling, and that is an honest
limitation rather than an oversight. The obvious candidates — a repository
scanner, a pre-push review runner — turned out on inspection to be *our*
tools with *our* contents inside them: real internal file inventories, real
module names, thresholds tuned to one codebase. Shipping those would have
handed you a scanner that knows our repository and not yours. The concepts
are described in the templates well enough to build your own, and a genuinely
generic implementation is work we would rather do properly than fake.

2.0 considered a third candidate — the generator that compiles a standing
brief into per-audience boot kernels — and withheld it for the same reason:
it is wired to our own rule registry and our own chart. What ships instead
is the contract for building one (`docs/orientation-kernel.md`): the
selection format, the checker's three states, and the two-gate rule that
keeps "the generator works" separate from "workers actually load it."

Wherever a template or guide refers to a chart tool, it does so through a
placeholder — `{{CHART_SCAN_CMD}}`, `{{CHART_QUERY_CMD}}` — that names the
command *you* supply. 1.0's text said in places that the kit shipped those
tools; it did not, and 2.0 says so everywhere.

One idea worth naming even without an implementation: a **dome** — a
computed, checkable structural map of your repository that tells a
cold-booted agent which files, docs and entry points its task actually
touches, so it doesn't have to read everything to find out. If you build one
thing from this kit beyond the templates, build that.

**The essays.** The long-form writing behind this method was published
separately as a series and is not bundled here — partly because it is already
public and partly because re-licensing published writing under this kit's
licence is not a decision a build script should make on an author's behalf.

## Is this for you?

This kit assumes:

- You are directing one or more AI coding agents against a **real git
  repository** with an issue tracker, not a scratch sandbox.
- Sessions are genuinely stateless between invocations — nothing survives
  except what got committed or filed.
- You want the agents to do real, semi-autonomous, possibly-parallel work —
  not just answer single one-off questions.

This kit is **not**:

- A framework you import and run. It's mostly prose (rituals, principles,
  a project-instructions template) plus one small installer script. There's
  no runtime, no server, no dependency you install into your application.
- A guarantee of quality. It structures *how* an AI agent should verify its
  own work and hand off cleanly; it does not replace human review of what
  actually ships.
- Specific to any one AI vendor or CLI. The rituals are written generically;
  adapt the exact commands and placeholders to whatever tools your team uses.

If you're running a single AI session on a one-off task, most of this is
overkill — skip straight to `templates/CLAUDE.md`'s core principles and
ignore the rituals. If you're running a fleet of agents against a live
repository over weeks or months, this is written for exactly that.

## Installing into an existing repository

```bash
./install.sh <target-repo-path>
# or:
python -m sdlc_kit.install <target-repo-path>
```

The installer is **idempotent** — running it again on an already-installed
target is a no-op — and it will **never overwrite** a file you've already
customized unless you pass `--force`. It copies `templates/CLAUDE.md` and
`templates/.claude/commands/*` into your target repo, leaving every
`{{PLACEHOLDER}}` for you to fill in (see each command file for the list it
uses — project root, repo URL, test runner invocation, default branch name,
branch-naming prefix, and a handful of tool-specific ones named inline).

After installing, open each copied file and:

1. Replace every `{{PLACEHOLDER}}` with your project's real values.
2. Delete anything that doesn't apply to your project — a rule your team
   can't defend is a rule that will just get deleted later anyway, so cut it
   now.
3. Build or adopt a chart scanner and query tool (`{{CHART_SCAN_CMD}}` /
   `{{CHART_QUERY_CMD}}`) if you want the coverage and orientation
   mechanics the rituals reference. This kit describes them and does not
   ship them; nothing else in the kit depends on their existing.

## First push of a repository seeded from this kit

If you're standing up a brand-new public repository from this kit:

```bash
git init
git add .
git commit -m "Initial commit: AI-native SDLC kit"
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```

## License

MIT, for the code and the written method alike — `LICENSE-MIT.txt` is the
grant, and `LICENSE-DECISION.md` records why a share-alike licence was
considered and withdrawn. Fold any of this into anything, including
closed-source commercial work, with attribution; that is the point of
publishing a method.

## What you get, honestly

You get a method that has been run for real, under real production pressure
— including, in 2.0, the operating discipline of running dozens of agents
at once without the bill running away — written down with the reasoning
each rule needs to survive contact with a team that did not live through
the incident behind it. You do **not** get a finished, polished framework
that plugs into your CI with zero editing — every command template has
placeholders that need your project's real names in them, and the starter
`CLAUDE.md` is deliberately a starting point to cut down, not a finished
document to adopt whole. A kit nobody finishes trimming is a kit that never
gets used; keep it tight.
