# Rules With Receipts

Every rule that is new or changed in 3.0 was paid for. This page lists
what each one cost: one plain sentence on the incident that taught it,
then the rule it produced. The incidents come from one production fleet
running many AI sessions against one repository over several months.
Names, numbers that identify, and tools are removed; the shape of each
failure is kept. You cannot verify them. Weigh each by its tag, and if
you run the kit somewhere new, send your own.

Each receipt names the rule it produced by its heading in the brief.
When that rule lives in a module rather than the core, "(module: name)"
follows the heading; install the module with
`./install.sh <repo> --with <name>`. Each receipt also carries one tag:

- **observed once:** it happened, and was recorded, one time;
- **observed repeatedly:** it happened, and was recorded, more than once;
- **inferred:** a reasoned risk, or a reading of the record, not a
  failure anyone watched happen. Weigh these lower.

If a rule here looks like overkill, read its receipt first.

## Memory and succession

- Every coordinating seat in one long run broke a written rule to start
  its successor before its first compaction; each meant to comply and
  each was overtaken by the work in front of it.
  **Rule** ("Compaction and Succession" (module: succession); observed
  repeatedly): a rule carried by memory loses to forward motion; give it a
  mechanical trigger, or redesign it.
- A human had to give the same ruling four times, because the earlier
  rulings were noted in conversation but never written into the standing
  rules every seat reads.
  **Rule** ("Rulings Are Written Down the Same Day"; observed repeatedly):
  write a ruling down the day it is made, and count rulings that have no
  written home.
- An audit of one hand-off found nearly half its items missing, including
  the definition of done for the main task.
  **Rule** ("Compaction and Succession" (module: succession); observed
  once): audit every hand-off with a read-only lane against its sources
  before the outgoing seat is released.
- Successors leaned on numbers carried forward in summaries, unverified,
  after a compaction.
  **Rule** ("Compaction and Succession" (module: succession); observed
  repeatedly): label each hand-off line "checked" (re-read at source) or
  "carried" (from a summary).
- Hand-off exams graded against the record caught an omitted lane rule
  and a false claim that a change had merged.
  **Rule** ("Compaction and Succession" (module: succession); observed
  repeatedly): grade the exam against the record, never against the
  outgoing seat's memory.
- A seat that had passed re-certification only skimmed the plan of
  record and missed what it required.
  **Rule** ("Compaction and Succession" (module: succession); observed
  once): re-certification proves mechanics; a full read of the plan of
  record and its trail must follow.
- A seat answered every re-certification question correctly, then made
  three proposals that the project's founding document argues against. It
  had not opened the document.
  **Rule** ("Compaction and Succession" (module: succession); observed
  once): add one question that cannot be answered by looking it up.
- The same seat proposed something its own wake-up note told it not to do.
  It ran its rulings check on questions and never on its own ideas.
  **Rule** ("Compaction and Succession" (module: succession); observed
  once): check your own proposals against past rulings.
- A wake-up note that held only rules brought a seat back with procedure
  and no purpose.
  **Rule** ("Compaction and Succession" (module: succession); observed
  once): open the note with the purpose and the seat's usual mistakes.

## Lanes and the merge step

- Finished lanes waited in line while one coordinating seat landed about
  one batch an hour.
  **Rule** ("Parallel by Default: Lanes and the Coordinator", its express
  lane (module: fleet); observed once): lanes commit to their own branch
  and the coordinator admits verified commits through the normal gates, a
  few at a time. Never express: the five stop classes, plus flag flips,
  database migrations and new public copy.
- Several full test suites ran at once on one machine and were killed for
  lack of memory, which read as test failures.
  **Rule** ("Parallel by Default: Lanes and the Coordinator", its lane
  rules (module: fleet); observed once): heavy suites take turns on a
  shared lock.
- A lane sat on a permission prompt nobody could see and reported nothing.
  **Rule** ("Parallel by Default: Lanes and the Coordinator", its lane
  rules (module: fleet); observed once): every lane prompt says what is
  pre-approved.
- With more than twenty lanes live, the coordinator spent more turns
  reading status than admitting work.
  **Rule** ("Parallel by Default: Lanes and the Coordinator", its lane
  rules (module: fleet); observed once): archive finished lanes.
- A restore command run in a shared working tree can throw away edits
  other lanes have not committed, and lanes reached for it to tidy up.
  **Rule** ("Parallel by Default: Lanes and the Coordinator", its lane
  rules (module: fleet); inferred): lanes never write git state; they edit
  their own files and report.
- A renamed variable in a routine refactor took a public data build down
  for about half a day.
  **Rule** ("Canary Before Fan-Out" (module: fleet); observed once):
  canary your own refactors, not only changes that fan out to many
  instances.

## Gates

- A change deleted a file; preflight chose tests from the changed paths,
  found none for a path that no longer existed, and passed. Main went red.
  **Rule** ("Bring Your Own Gates" (module: quality); observed once):
  preflight computed from the diff must cover deletions, and files that
  name secrets, and tags carried inside data.
- A lane reported a red suite that was a missing package in its sandbox,
  not a defect.
  **Rule** ("Bring Your Own Gates" (module: quality); observed once):
  install requirements first, or report that the instrument is blind;
  local gates lie in both directions.
- A push script piped its gate through a logger that dropped the exit
  status, so a red gate could read as green. An outside reviewer found it.
  **Rule** ("Independent Review Beats Self-Review" (module: quality);
  observed once): keep the exit status through every pipe, and prefer an
  independent reviewer to self-review.
- A dated rule expired at midnight and turned every branch red at once.
  **Rule** ("Nothing Stays Stuck"; observed once): a dated gate needs an
  owner before its date.

## Gauges and the record

The first four receipts below taught one rule, four times in two weeks.
Each is tagged once; together they are the most repeated failure on this
page.

- A daily summary reported "nothing shipped" on a day with more than
  twenty merges, because its reader could not see the merge log.
  **Rule** ("Three States: Gauges Never Hide a Failure"; observed once):
  "could not look" never renders as "nothing found"; grade the summary
  against the merge log.
- A reader that could not see payments reported none, and a paying
  customer's access lapsed.
  **Rule** ("Three States: Gauges Never Hide a Failure"; observed once):
  three states on every gauge; a blind reading is cannot-measure, not
  zero.
- After data moved out of the repository, readers silently read about a
  third of the history and reported it as whole.
  **Rule** ("Three States: Gauges Never Hide a Failure"; observed once):
  moving data keeps every reader whole: manifest, reconcile, read-proof
  from the copy, and only then remove.
- A verifier ran out of budget mid-run and the job saved its empty result
  as if it were real; readers were served an empty ledger for about two
  hours.
  **Rule** ("Three States: Gauges Never Hide a Failure"; observed once):
  only a clear verdict may write to the record; on refusal, keep the prior
  state byte-identical and go loud.
- Watchers were red on nearly every day, so nobody read them; on triage,
  most "broken" jobs were a full disk and only one was a real bug.
  **Rule** ("The Alarm Is Often the Bug"; observed repeatedly): an alarm
  that is always red is never read; triage before fixing.
- A fix built from gaps in the logs failed again at the time limit; a
  per-phase profile then showed one function taking most of the run.
  **Rule** ("The Alarm Is Often the Bug"; observed once): measure before
  you diagnose, and check whether the instrument changed before reading a
  step in a series.
- Five new rules were trimmed to slogans to fit under a hand-typed size
  bar, while the gauge read green.
  **Rule** ("Goodhart's Law: A Measure That Becomes a Target Stops
  Measuring"; observed once): derive every bar from measurement; never
  type one, and never move a date to go green.

## Shipping and history

- Hand-started runs of a job that writes the real record, meant to check
  a fix, rebuilt a day that was already saved and tripped a false replay
  alarm.
  **Rule** ("SHIPPED Is Not MERGED Is Not DONE" (module: done); observed
  repeatedly): start a new job's first run by hand, but never hand-start
  an existing record-writing job to test a fix; its scheduled run is the
  production check.
- A daily job reported success for months while its safety check refused
  every result, so the figure it kept never changed.
  **Rule** ("SHIPPED Is Not MERGED Is Not DONE" (module: done); observed
  once): compare each job's last success with the last change to its
  output.
- Commits missing a required citation were proposed for rewriting; every
  rewrite was refused, and every append-only remedy held.
  **Rule** ("Append, never rewrite"; observed repeatedly): a backfill
  ledger instead of an amended commit, a restore as a new commit, a rename
  instead of a delete.

## Working with the human

- Several seats sent reversible calls up to the human as rulings and were
  told to decide them.
  **Rule** ("Asking the Human"; observed repeatedly): before asking, check
  four things: is it yours to decide, is there a ruling on record, can a
  peer answer, is it a stop class.
- The human was left without news for ten minutes or more inside long
  tool chains, more than once.
  **Rule** ("Asking the Human"; observed repeatedly): one status line
  before every long chain, and one when each thing lands.
- Verified work waited on a human's word for every push, and the human's
  attention went to approving routine pushes.
  **Rule** ("Build Freely, Push on Green"; inferred): push on green; only
  the five stop classes wait for a human.

## Cost and platform

- Read as a lens, a month of compute records showed a large share going
  to the same suite run twice, before and after merge.
  **Rule** ("The Turn Is the Bill" (module: fleet); inferred): cost is a
  lens, not a stop; spend is read, never targeted.
- A heavy job was planned for standard hosted runners until its measured
  peak memory showed they could not hold it, and a larger machine turned
  out to be one setting away.
  **Rule** (a guide rule, not in the brief: `running-a-fleet.md`, the
  `fleet` module's guide, "Pick the platform by measured peak memory";
  observed once): size the machine from a measured peak, and when a limit
  binds, ask who set it.
