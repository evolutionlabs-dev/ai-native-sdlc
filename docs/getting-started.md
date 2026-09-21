# Getting Started

This kit sets up an AI-native software development lifecycle for a new or
existing project: a standing brief (`CLAUDE.md`) every agent reads first, a
computed structural map of your repository (the "chart," built by a
scanner you adopt or build — this kit describes the tool and does not
ship one) so agents can find the right files without reading everything,
and a small set of working practices for running several AI coding agents
against one repository without them stepping on each other.

Read this document in order the first time. After that, keep it around as
a reference for the pieces you don't touch often (originating a new
attachment point, re-deriving a DONE hold period).

---

## 1. Install

1. **Copy the template.** Place `templates/CLAUDE.md` at the root of your
   repository (or merge it into an existing one — see the note at the end
   of this section). Fill in every `{{PLACEHOLDER}}` — the full table is
   below. Do not leave a placeholder un-filled; an agent reading a literal
   `{{TEST_RUNNER}}` string will not know what command to run.
2. **Set up your chart tools.** This kit does not ship them (the README
   says why). Adopt or build two commands: one that walks the repository
   and emits its structural graph (`{{CHART_SCAN_CMD}}`), and one that
   answers questions against that graph — which neighborhood covers this
   file, which tests pin it, is the graph internally consistent
   (`{{CHART_QUERY_CMD}}`). Until you have them, the standing brief plays
   the role of the universal attachment point, and
   `first-memory-surface.md` shows how to name a first neighborhood by
   hand. Nothing else in the kit depends on these two commands existing.
3. **Wire your own gates.** This kit does not ship a test runner, a
   linter, or a staleness checker — those are yours. See "Bring Your Own
   Gates" in the `CLAUDE.md` template for exactly what each gate needs to
   do; you're free to use whatever tools already fit your stack.
4. **Set up your merge review path**, whatever that looks like for your
   team: a required status check, a review bot, a human reviewer. The
   working practices in this kit assume *something* stands between a
   pushed branch and the shared main branch — they don't require any
   particular implementation of that gate.
5. **If you're starting from zero** — no issues, no labels, no history —
   read `first-memory-surface.md` before your first real session. It
   walks through bootstrapping the memory surface and your first
   attachment point from nothing.

**Merging into an existing `CLAUDE.md`:** if your repository already has
one, don't just concatenate the two files — that produces exactly the
bloated, unreadable manual this kit warns against. Read through the
template's sections, keep the ones that don't already exist in your file,
and skip or trim anything that duplicates what you already have. The
"Closing Note" at the end of the template — keep this file lean — applies
doubly hard to a merge.

---

## 2. Your First Session

Start a new agent session against the repository and give it a small,
well-scoped task — not a sweeping first task. The point of the first
session is to prove the loop works, not to ship something ambitious.

A first session should, in order:

1. **Sync** — pull the latest shared branch before reading anything.
2. **Read `CLAUDE.md`** — this happens automatically if your agent tooling
   auto-injects project instructions; confirm it actually did, don't
   assume.
3. **State the task in one line** and check whether an attachment point
   already covers it (on a brand-new repository, none will yet — that's
   expected; see `first-memory-surface.md` for creating the first one).
4. **Do the work** — analyze, design, build, test, commit. Small, and on
   its own branch.
5. **Stop before pushing** if your team follows the ADBTC discipline (see
   the template) — report what's committed and let a human decide when it
   goes live. If your team has decided some pipelines push automatically,
   say so explicitly rather than assuming.
6. **Close the loop** — if the session found anything worth remembering
   (a bug, a decision, a gap in the chart), write it down as an issue or a
   doc update before ending the session. Nothing survives in the agent's
   own memory past the end of the session.

Watch for exactly one thing on this first run: did the agent read the
brief and actually follow it, or did it work as if `CLAUDE.md` didn't
exist? If the latter, check that your tooling is actually injecting
project instructions before troubleshooting anything else.

---

## 3. Your First Ritual

Pick one recurring discipline and run it end-to-end before adding more.
The two cheapest ones to start with:

- **End-of-session close-out.** Before ending any work session, confirm:
  nothing uncommitted is sitting in the working tree, every bug found got
  an issue, every attachment point touched got its "last verified" date
  bumped, and the report states plainly whether work is committed, merged,
  or actually verified in production — see "Clean the Kitchen as You Cook"
  in the template for the full checklist.
- **Attachment-point staleness.** Run `{{STALENESS_CHECK}}` on a schedule
  (weekly is reasonable to start) and look at what it flags. An
  attachment point nobody has verified in months is actively misleading,
  not just out of date.

Once both of those are running smoothly for a week or two, layer in the
heavier rituals from the template as they become relevant: the
canary-before-fan-out discipline the first time you're about to roll a
change out across many similar things, the DONE-hold formula the first
time you're grading whether a fix actually worked, the capability
registry the first time you notice two agents built the same thing twice.

Don't adopt every ritual on day one. A kit this size adopted all at once
is exactly the "boot cost nobody reads" failure mode the template warns
about — bring in each practice when you hit the problem it solves, not
before.

---

## Placeholder Reference

Every `{{PLACEHOLDER}}` used in `templates/CLAUDE.md` (and referenced from
this guide), what it means, and an example value:

| Placeholder | Meaning | Example |
|---|---|---|
| `{{PROJECT_NAME}}` | The name of your project or repository, used in the template's title. | `Acme Data Platform` |
| `{{REPO_URL}}` | The canonical URL of your repository, used anywhere the manual points an agent at "the repo" (for example, the protocol issue every session reads first). | `https://github.com/acme/data-platform` |
| `{{TEST_RUNNER}}` | The single command that runs your test suite — the same command every agent and every CI run should use. | `pytest tests/ -q` or `npm test` |
| `{{STALENESS_CHECK}}` | The command or script that flags docs, headers, or attachment points that claim to be current but describe something that has since changed. | `python scripts/check_stale_docs.py --strict` |
| `{{METRICS_MODULE}}` | The module or script that reads real production data and reports the metric that decides whether a fix is actually DONE. | `metrics.calibration_report` |
| `{{DOMAIN_CRITICAL_MARKER}}` | The test marker (or equivalent tag in your test runner) used to tag the small subset of tests whose failure means a wrong result could reach a real user. | `@pytest.mark.domain_critical` |
| `{{DATA_DIR}}` | The directory where your team commits derived production data so sandboxed agents can read it without live database access. | `data/snapshots/` |
| `{{CHART_SCAN_CMD}}` | The command that walks your repository and emits its structural graph (the chart). Yours to build or adopt; the kit describes it and does not ship it. | `python -m tools.chart_scan` |
| `{{CHART_QUERY_CMD}}` | The command that answers questions against the chart: which neighborhood covers a file, which tests pin it, is the graph consistent. | `python -m tools.chart_query` |
| `{{MANAGER_REVIEW_CMD}}` | The mechanical half of the pre-push review (the ritual in `.claude/commands/manager-pre-push-review.md`); the judgment questions stay hand-written. | `python -m tools.pre_push_review` |
| `{{KERNEL_GEN_CMD}}` | The command that generates your orientation kernel and its per-audience projections from pointers into the brief, and verifies them with `--check` (`docs/orientation-kernel.md`). Yours to build; the kit gives the contract. | `python -m tools.kernel_gen` |

The ritual command files under `templates/.claude/commands/` carry a few
more placeholders of their own (`{{DEFAULT_BRANCH}}`, `{{BRANCH_PREFIX}}`,
`{{PROJECT_ROOT}}`, and the paths of the status artifacts your scheduled
jobs write); each is named inline where it is used, and each is meant to
be replaced in the same pass as the table above.

If you introduce additional placeholders when adapting the template for
your own stack, add a row here for each one — an un-filled placeholder
that no one remembers the meaning of is exactly the kind of small rot
this kit is meant to prevent.
