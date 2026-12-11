#!/bin/sh
# pre-push hook written by the AI-Native SDLC Kit installer (install.sh --hook).
#
# The core push gate: your test command passes on a quiet tree. This hook
# needs no kit and no pip. It blocks the push on breach (the tests fail) and
# on cannot-measure (the command cannot run, the tree is not quiet, or the
# commit pushed is not the one checked out). To change the command, edit
# TEST_CMD below.
TEST_CMD=@TEST_CMD@

say() { printf 'pre-push: %s\n' "$*" >&2; }

top=$(git rev-parse --show-toplevel 2>/dev/null) || {
  say "cannot-measure: not inside a git work tree, so nothing was tested. Push blocked."
  exit 1
}
cd "$top" || exit 1

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  say "cannot-measure: the tree is not quiet (uncommitted changes), so the tests would not see what you push. Commit or stash, then push again. Push blocked."
  exit 1
fi

head=$(git rev-parse --verify -q 'HEAD^{commit}')
while read -r local_ref local_sha remote_ref remote_sha; do
  case "$local_sha" in
    *[!0]*) ;;
    *) continue ;;  # a deletion: nothing to test
  esac
  sha=$(git rev-parse --verify -q "$local_sha^{commit}") || continue
  if [ "$sha" != "$head" ]; then
    say "cannot-measure: $local_ref is not the checked-out commit, so the tests here would not test it. Check it out, then push again. Push blocked."
    exit 1
  fi
done

first=${TEST_CMD%% *}
case "$first" in
  *=*) ;;  # starts with an environment setting; let the shell report a missing command
  *)
    if ! command -v "$first" >/dev/null 2>&1; then
      if [ "$first" = python ] && command -v python3 >/dev/null 2>&1; then
        TEST_CMD="python3${TEST_CMD#python}"
      else
        say "cannot-measure: the test command '$first' was not found, so nothing was tested. Install it, or edit TEST_CMD in this hook. Push blocked."
        exit 1
      fi
    fi
    ;;
esac

say "running: $TEST_CMD"
sh -c "$TEST_CMD" </dev/null
code=$?
if [ "$code" -eq 0 ]; then
  say "clear: the tests passed."
  exit 0
fi
if [ "$code" -eq 126 ] || [ "$code" -eq 127 ]; then
  say "cannot-measure: the test command could not run (exit $code), so nothing was tested. Push blocked."
  exit 1
fi
case "$TEST_CMD" in
  *pytest*)
    if [ "$code" -eq 5 ]; then
      say "cannot-measure: pytest collected no tests, so nothing was tested. Push blocked."
      exit 1
    fi
    ;;
esac
say "breach: the tests failed (exit $code). Fix them, commit, then push again. Push blocked."
exit 1
