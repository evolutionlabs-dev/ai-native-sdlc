# Governance

Written down early, so that how this project is run never depends on who
remembers what.

## Who decides

For now, the founding maintainers at Evolution Labs decide. A decision is
made in public, on an issue, a pull request or a Discussion, with a one-line
why. Nobody merges their own pull request.

The two rules the kit exists for are not up for a vote: red never leaves,
and risky waits for a person. Everything else can change with evidence.

## The trust ladder

Anyone can climb it. Each step is earned by work others can see.

1. **User.** You run the kit. Your reports of what broke are the most useful
   thing we get.
2. **Reporter.** You open issues and Discussions with receipts: what broke,
   and what the rule should have said.
3. **Contributor.** A pull request of yours has been merged.
4. **Reviewer.** After several merged pull requests and good reviews of
   others' work, a maintainer invites you to review. Your `Reviewed-by:`
   counts toward a merge.
5. **Maintainer.** Reviewers who have shown judgement over time are invited
   by the existing maintainers. Maintainers can merge and tag releases.

## Credit

Every release names who reported, reviewed and wrote its changes. Commits
carry trailers for it: `Reported-by:`, `Reviewed-by:`, `Co-authored-by:` and
`Assisted-by:` for AI help.

## How we work in the open

- Every pull request and issue gets a first reply within 7 days.
- A monthly post in Discussions says what is cooking: what landed, what is
  in review, and what needs a hand.
- Contributions are signed off under the
  [Developer Certificate of Origin](https://developercertificate.org/)
  (`git commit -s`). There is no contributor licence agreement.

## If a maintainer steps away

A maintainer who has been silent for 90 days is asked whether they want to
continue. If the founding maintainers step away, the most active reviewers
choose new maintainers among themselves, in public. The licence means anyone
may carry the work on regardless.

## Changing this document

Like any other change: a pull request with a why, open for at least 7 days
before it is merged.
