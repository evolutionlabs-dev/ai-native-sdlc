# AI-Native SDLC Kit

[![CI](https://github.com/evolutionlabs-dev/ai-native-sdlc/actions/workflows/ci.yml/badge.svg)](https://github.com/evolutionlabs-dev/ai-native-sdlc/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/evolutionlabs-dev/ai-native-sdlc)](https://github.com/evolutionlabs-dev/ai-native-sdlc/releases)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

**Your AI agents can't push red tests, or changes you have marked risky, without you.**

Version 3.1.0. Free, MIT, Python 3.9 or newer, nothing else to install.

Three rules, enforced by a plain git hook on your own machine:

1. **Red never leaves.** A push whose tests fail, or could not run, is blocked.
2. **Risky waits for a person.** A commit is held when its path is listed in
   `.sdlc/stop-paths` or it carries a `Stop-Class:` trailer, until someone
   other than the author approves.
3. **One page a day.** A digest shows what needs you, what you approved and
   what landed.

## See it in 2 seconds

```
$ git clone https://github.com/evolutionlabs-dev/ai-native-sdlc.git && cd ai-native-sdlc
$ ./install.sh --demo
1. agent-1 commits a test that fails, and pushes
   BLOCKED: breach: the tests failed (exit 1). Push blocked.
2. agent-1 fixes the code, and pushes
   went through: clear: the tests passed.
3. agent-1 changes docs/public/pricing.md, a public page, and pushes
   BLOCKED: needs you: these commits are in a stop class and carry no valid approval.
4. you read it and approve it: git commit --amend --trailer 'Approved-by: you'
   went through: stop classes: 1 commit(s) approved by an Approved-by: trailer.
5. the digest, your daily view
   Approved (2) ... Landed (2) ... Routed to you: 0 of 4 commit(s)
```

The demo builds a throwaway repository in a temporary folder, runs the real
hook, and deletes it. Nothing else on your machine is touched.

## Put it on your repository

```bash
./install.sh ~/src/your-repo --hook --commit
```

That writes a short brief every agent reads (`AGENTS.md`), the three core
routines, the digest and the hook, fills in what it can infer, and commits the
install with your approval on it. Your next agent push is guarded.
[Getting started](docs/getting-started.md) walks through it in ten minutes.

## What you get

- **The core:** `AGENTS.md` (10 KB or less, so agents re-read it every turn),
  the pre-push hook, the digest, and 3 core routines: `lane`, `coordinator`
  and `end-of-day`. Any agent can use them; Claude Code finds them on its own.
- **Seven opt-in modules** for when you grow: `fleet`, `succession`, `done`,
  `quality`, `architecture`, `accessibility`, `attention-factory`. They bring
  the kit to 7 routines in all. `./install.sh --list-modules` says when each
  one is worth adding.
- **A server-side check** for pull requests: `--ci` adds a workflow that holds
  the same two rules on GitHub.

The [reference](docs/reference.md) has the module table, the two install
paths, the glossary and how the kit checks itself.

[Where the Next One Starts](docs/where-the-next-one-starts.md) is a short essay,
written for AI workers and the people who run them, on how a worker that forgets
comes back understanding the work.

## Honest limits

- The hook stops mistakes, not a determined agent. An agent can skip a local
  hook or sign a trailer under someone else's name. Use `--ci` and give each
  agent its own git identity.
- It tests the tip. A weakened test still passes.
- Deletions of unlisted paths and secrets inside file content are not
  detected; content-based stop classes are planned.
- How much review time it saves has not been measured. The digest prints the
  share of commits it routed to you, so you can measure it on your own work.
- The [receipts](docs/receipts.md) behind the rules come from one team's
  fleet. Each is tagged by how often it was seen.

## How it compares

Spec Kit, superpowers and BMAD help agents plan and write better code. This
kit guards what leaves the machine. They work well together: plan with one of
them, push through this one.

It is not for you if you want a hosted service, a dashboard, or a tool that
writes code. It is a hook, a page and a short brief.

## Does the kit run on itself?

Yes. Its own [AGENTS.md](AGENTS.md) follows the method, and CI runs the same
gates on every push:

```bash
python3 scripts/kit_check.py      # the kit's 11 gates, each clear, breach or cannot-measure
python3 -m pytest -q              # proves every gate can fail
```

## Pairs well with the Attention Factory

The kit keeps your agents' work safe to land. The Attention Factory is a
method for keeping an understanding current, with a receipt for every claim:
15 statements and a paper, CC BY 4.0, by Evolution Labs. The optional
`attention-factory` module lets a build name the statements it serves.
Its repository is at
<https://github.com/evolutionlabs-dev/attention-factory>.

## Join in

Start with a [receipt](https://github.com/evolutionlabs-dev/ai-native-sdlc/issues/new/choose):
what broke in your fleet, and what the rule should have said. That is the most
useful thing you can send. Then read [CONTRIBUTING.md](CONTRIBUTING.md): sign
off your commits (`git commit -s`), AI-assisted work is welcome when you say
so, and every pull request gets a first reply within 7 days.
[GOVERNANCE.md](GOVERNANCE.md) explains how decisions are made, and
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) how we treat each other.

## Licence

MIT, for the code and the written method alike: [LICENSE](LICENSE).
[LICENSE-DECISION.md](LICENSE-DECISION.md) records why.
What changed is in [CHANGELOG.md](CHANGELOG.md).
