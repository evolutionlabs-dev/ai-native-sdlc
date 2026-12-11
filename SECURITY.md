# Security policy

The kit runs on your machine and guards what your agents push, so a flaw
in it matters. Thank you for reporting one privately.

## How to report

Use GitHub's private vulnerability reporting:
[report a vulnerability](https://github.com/evolutionlabs-dev/ai-native-sdlc/security/advisories/new).
Please do not open a public issue for a security problem.

Tell us what you found, how to reproduce it, and what an attacker could do
with it. We reply within 7 days, agree a fix and a date with you, and credit
you in the release notes unless you ask us not to.

## What counts

- A way past the pre-push hook that the README does not already list as a
  known limit (an agent skipping the hook or signing under a false name is
  listed).
- A stop-class commit that the hook or the `--ci` workflow lets through
  without a valid approval.
- The installer or digest writing outside the folder you named, or running
  code it should not.
- A release whose zip does not match a fresh build of its tag.

## Supported versions

Only the latest release gets fixes. The kit is small and has no
dependencies, so upgrading is one install command.
