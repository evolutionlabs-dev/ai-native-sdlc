# Module: architecture

**Adds:** the chart and the ship: a computed map of the repository, and
attachment points that tell a cold-started agent which neighborhood to read
for its task.

**You need it when:** the repository is too large for an agent to read whole,
and agents keep reading the wrong files or editing outside their task.

## The Chart and the Ship: Attachment Points

**Layer:** contract

Why: a cold-started agent can neither read the whole repository nor guess.

The content is **the ship**. A computed map of how it connects is **the
chart**, built by `{{CHART_SCAN_CMD}}` and queried by
`{{CHART_QUERY_CMD}}`. When they disagree, the ship is right. A named
neighborhood for one recurring task is an **attachment point** (AP).

1. Sync the shared branch.
2. Read the universal onboarding AP once (`AGENTS.md`, until you have more).
3. State your task in one line and query for its AP. If none fits, say so.
4. Read only that neighborhood as required; the rest is reference.
5. Run the AP's entry commands to confirm the machinery still works.
6. **Re-clip when scope grows.** Editing files your AP does not name is
   scope drift; query again first.

Date every AP and run `{{STALENESS_CHECK}}` on a schedule. Bump the date on
any AP you touch at the end of a session. Never commit the generated chart;
commit the scanner and let it regenerate.
