---
name: create-jira-ticket
description: >-
  Create or update a Jira ticket following a standard template (Context, Expected Result,
  numbered full-sentence Acceptance Criteria, and optional Action Points, QA Notes and
  Implementation Plan sections; plus Data / Steps to Reproduce / Actual Result for bugs). Use
  whenever the user wants to create, raise, open, file, or log a Jira ticket / issue / task / bug /
  story — e.g. "create a Jira ticket for…", "raise a ticket about…", "make a bug for…", "log a
  story for…", "/create-jira-ticket" — and equally when they want to change a ticket that already
  exists: "update the ticket", "revise the description", "add an acceptance criterion to ABC-123",
  "reword the ACs", "fold this answer into the ticket", "these questions got answered, update the
  tickets". Also offer to use it proactively when the user describes a bug, task, or piece of work
  that clearly belongs in a ticket, even if they don't explicitly say "Jira". The skill remembers
  which Jira site and board/project the user usually files to and reuses them, drafts the content
  for the user to approve, and previews before writing to the tracker. When a brief holds more than
  one ticket's worth of work, it proposes splitting it into several smaller tickets under an Epic.
  Because these tickets are
  read by Product Managers, it keeps code-level technicals (class names, namespaces, types) out of
  the Context, Expected Result and Acceptance Criteria sections — favouring the Implementation Plan
  for technical detail — and formats any technical tokens as inline code.
---

# Create or update a Jira ticket

Turn a short brief into a properly structured Jira ticket, using the standard template in
`references/ticket-template.md`. You draft the content; the user approves; you create it. The goal is
that the user types a sentence or two and gets back a clean, reviewable ticket without having to
remember the template structure or which project to file to.

The same template governs **updates**. Tickets change — an upstream team answers a question, a
reviewer trims the ACs, scope shifts — and an update should leave the ticket as well-formed as a
fresh one. See "Updating an existing ticket" below, and read it *before* editing anything: the
description field is replace-only, so a careless update destroys content silently.

The skill is **project- and site-agnostic** — the Jira site, project, and board all come from the
user's saved preferences or from a quick discovery step, never from anything hard-coded.

## When to use it

Trigger on any explicit request to create/raise/open/file/log a Jira ticket, issue, task, bug, or
story. Also offer it proactively: if the user describes a bug or a unit of work that clearly wants
to be a ticket (e.g. "the export silently drops rows when the file is huge — someone should fix
that"), ask "Want me to raise a Jira ticket for this?" rather than waiting to be told. Don't force
it — a single offer is enough; if they decline, drop it.

## Workflow

Follow these steps in order. Each exists for a reason — the preview step in particular is what makes
it safe to let the skill draft content, because the user sees exactly what will be created before
anything hits Jira.

### 1. Resolve the Jira site and target project

A "board" in this workflow just resolves to a **project**; the ticket is created in that project's
**backlog** (no sprint assignment). Resolve the site and project like this:

1. **Recall** the saved preferences from memory (see "Remembering site and board" below): the Jira
   **site** (used as `cloudId`) and the default **board/project**.
2. If no site is remembered, **discover** it with `getAccessibleAtlassianResources`, which lists the
   Atlassian sites the user can access (each with a `url` and `cloudId`). If there's exactly one,
   use it; if there are several, ask which one. Remember the choice.
3. For the project: if a default exists, use it but tell the user which one you're using so they can
   override ("Filing to **`<PROJECT-KEY>`** — say the word if you want a different board."). If the
   user named a board/project in their request, use that instead and treat it as the new
   most-recent choice.
4. If **nothing** is saved and none was named, ask the user to type the board name or project key.
   Don't try to enumerate every board on the site — just ask.
5. Once resolved, confirm the project key is valid if unsure (a quick `getVisibleJiraProjects`
   search by key), then remember it (see below).

### 2. Gather the brief and issue type

Ask the user (or infer from what they already said):

- **Issue type** — `Task`, `Bug`, or `Story` (use whatever the project actually calls them; some
  projects name the story type `User Story`). This decides whether the bug-only subsections appear.
  When choosing between a story and a task, apply the **observable-user-outcome test**: if delivering
  the ticket changes something a user can see or do, it's a story; if it only moves the system
  towards that (wiring, plumbing, an event nobody consumes yet), it's a task. A ticket whose value
  only materialises once *another* team consumes it is a task, not a story.
- **The brief** — a sentence or two on what the ticket is about. You'll expand this into the
  template; ask only the follow-up questions you genuinely need (for a bug: the relevant IDs and
  reproduction steps; for a task: the desired outcome).

Keep questioning light. The user chose this skill so they don't have to write the whole thing — pull
what you need, infer the rest, and let the preview catch anything you got wrong.

**Offer an analysis first when the brief leaves a lot open.** Only when the `problem-space` plugin's
`/problem-space:problem-analyst` skill is available in this session. If the brief is a new feature
whose business rules, users or edge cases it doesn't settle, or the user says the scope is unclear,
offer it once before drafting: "This brief leaves a lot open. Want me to run
`/problem-space:problem-analyst` first?" If the user accepts, run it, then draft from its findings:
its business rules and edge cases feed the criteria, and its assumptions to validate are candidate
Action Points, filtered like any other. Don't paste the analysis into the ticket. Don't offer it for
a bug with clear steps or a small, well-defined task, and if the user declines, continue without it.
When the skill isn't available, say nothing about it.

**One ticket or several?** Before drafting, check whether the brief is really one ticket. If it holds
more than one independent outcome, needs "and" in its title, would carry more than about eight
criteria, or has a part blocked by an open question while the rest could start, propose a split
instead: show a plan of smaller tickets, cut by outcome, and wait for the user to approve it or keep
one ticket. Read `references/splitting-into-tickets.md` for when to split, how to cut, the plan
format, the parent Epic and the shared title prefix. The remaining steps then run for every ticket in
the plan.

### 3. Draft the description from the template

Read `references/ticket-template.md` and assemble the **Description** body:

- `# Context` — always.
- `## Data`, `## Steps to Reproduce`, `## Actual Result` — **only for Bugs**. Drop any Data line that
  doesn't apply rather than leaving `<…>` placeholders.
- `# Expected Result` — always.
- `# Acceptance Criteria` — always; draft a **numbered list** of criteria inferred from the brief.
  The user will refine them in the preview, so propose concrete criteria rather than vague ones.
  Each criterion is one numbered item holding **one full, coherent sentence** that states the
  behaviour to verify. Fold a Given/When/Then ordering into the sentence when it reads naturally
  ("Given …, when …, then …"); when it doesn't, write a plain sentence instead — a readable sentence
  always takes precedence over the GIVEN/WHEN/THEN format. See the template and
  `references/creating-with-an-expander.md` for the exact markdown and ADF.
  - **A criterion states observable behaviour, in plain language.** Implementation decisions —
    naming conventions, types and nullability, internal payload structure — are not acceptance
    criteria and belong in the Implementation Plan. The template's "What is not an acceptance
    criterion" section lists the recurring offenders; read it before drafting.
  - **Cover the unhappy paths.** Alongside the success path, draft criteria for invalid input,
    boundaries, empty state, permissions and failing dependencies wherever they apply — see "Cover
    the unhappy paths" in the template. A brief rarely mentions them; that is exactly why you add them.
  - **Too many criteria means too big a ticket.** If the list grows past about eight criteria,
    don't merge criteria to shorten it — stop and propose a split (see "One ticket or several?").
  - **Mark what you added.** A criterion the brief did not state directly gets a trailing
    *(to confirm)* in the preview, so the user verifies it instead of approving invented behaviour.
    If it needs a decision someone else has to make, raise an Action Point instead of a criterion —
    blocking when the answer changes the work, non-blocking with a default when it only changes a
    value. See "Criteria to confirm" in the template.
  - **Sentry follow-up:** if the ticket references any Sentry issue(s) (e.g. a link in the Data
    section or mentioned in the brief), add a criterion that the linked Sentry issue is **Resolved**
    once the work is done — e.g. *Once this ticket is delivered, the linked Sentry issue is marked
    Resolved and stops recurring.* Reference the specific issue (ID/link) when one is known. Skip
    this criterion when no Sentry issue is involved.
  - **Published-documentation follow-up:** if the ticket changes a documented or published
    interface (an API payload, an endpoint, a CLI contract), add a criterion that the published
    documentation is updated to reflect the endpoints or commands named in QA Notes. Name the
    project's actual docs location (Stoplight, Swagger, a docs site, a README) rather than assuming
    one, and delegate the specifics to QA Notes instead of restating every field, so the criterion
    doesn't rot when the field list changes. Skip it when nothing published changes.
- `# Action Points` — **only if the ticket cannot be fully specified yet.** A visible section (not an
  expander) holding the numbered questions that must be answered before the work is buildable —
  typically things only another team can confirm. Before adding a point, filter it: drop what the
  brief or linked tickets already answer, look up what the code or docs can tell you, and drop what
  belongs to another ticket or to the Implementation Plan. Merge parts of one decision into one
  point, put blocking points first and non-blocking ones (safe default, value-only answer) last, and
  suggest an answer when the facts point to one. See the template for what qualifies, these rules in
  full, and how points are retired.
- `# QA Notes` — **only if the ticket involves specific API endpoints or console/CLI commands.**
  Goes directly after Acceptance Criteria. List the concrete things that make a QA's testing easier:
  endpoint URLs/paths (with method), and console command names **with their parameters/flags spelled
  out** where you can. Format endpoints and commands as inline code (or a fenced block for a full
  command line). Like the Implementation Plan, render it as a visible `# QA Notes` **heading
  followed by a collapsed expander** that holds the notes (not an expander on its own). If the ticket
  has no such endpoints or commands, **omit this section entirely** — don't add an empty or
  speculative QA Notes.
- `# Implementation Plan` — **only if the user provided or approved real implementation detail.** If
  there's no plan, omit the section entirely. When present, render it as a visible
  `# Implementation Plan` **heading followed by a collapsed expander** that holds the plan body (not
  an expander on its own) — see step 5 and `references/creating-with-an-expander.md`.

**Audience-aware language.** `# Context` and `# Expected Result` are read primarily by Product
Managers, who won't recognise code-level technicals (class names, namespaces, types, method
signatures, table names). Keep those two sections in plain, outcome-focused language and minimise
technicals as far as you can — describe *what* and *why*, not *how*. The natural home for technical
detail is the `# Implementation Plan`. This is a strong preference, not an absolute rule: if a
specific technical reference genuinely belongs in Context or Expected Result to make it
unambiguous, keep it — but make it the exception.

Whenever a technical token *does* appear anywhere in the body (any section), format it as **inline
code** with backticks — e.g. `InvoiceCalculator`, `Billing\Tax\VatResolver`, `int`, `order_items` —
so it's visually distinct and unambiguous. Use a fenced code block for multi-line snippets
(signatures, config, SQL). (These are illustrative names only — use the real identifiers from
whatever codebase you're working in.)

Also draft the **Summary** (title) following `references/ticket-title-rules.md` — pick the pattern
for the chosen issue type, keep it to one outcome, and make it understandable without opening the
ticket. Keep the title **PM-understandable**: default to plain language and include code-level
technicals only when omitting them creates real ambiguity, or when the ticket is inherently very
technical (e.g. a pure refactor/infra change). When in doubt, leave them out — the body carries the
detail.

### 4. Ask about parent, labels and components, then preview

- Ask whether the ticket has a **Parent** — usually an Epic in the same project (optional; skip if
  none). Accept an issue key (e.g. `ABC-123`). If the user doesn't know the key, offer to list the
  project's open epics with a quick JQL search
  (`project = <KEY> AND issuetype = Epic AND statusCategory != Done ORDER BY updated DESC`) and let
  them pick. The parent must belong to the **same project** as the ticket. For a split, ask once for
  the whole set, and offer to create a new Epic when none fits (see
  `references/splitting-into-tickets.md`).
- Ask whether to add any **labels** or **components** (both optional — skip if the user has none).
  **Only ever apply labels that already exist** — Jira creates a brand-new label silently if you pass
  an unknown string, which pollutes the shared label set. So: never invent a label, and never add one
  the user didn't explicitly ask for. Before applying a requested label, confirm it exists (e.g. a
  quick `searchJiraIssuesUsingJql` with `labels = "<label>"` — if it returns at least one issue, the
  label is in use). If a requested label doesn't exist, don't create it: tell the user it isn't an
  existing label and ask them to pick an existing one or drop it. Components are defined per project,
  so an unknown component name simply fails rather than being created — still, only use real ones.
- Then show the user the **full assembled ticket** for approval: project + issue type, summary,
  parent (if any), every description section rendered, and any labels/components. Before showing it,
  sanity-check the summary against `references/ticket-title-rules.md` (verb/subject-led, one outcome,
  understandable without opening, within length). Also run every acceptance criterion through the
  "Quality checklist for every criterion" in `references/ticket-template.md` — atomic, unambiguous
  (no vague words), testable, complete, correct, necessary, feasible, consistent — and check that the
  unhappy paths are covered. Fix what fails before showing the preview; if a fix needs information
  only someone else has, raise an Action Point instead of guessing. Wait for an explicit "yes / go /
  looks good" before creating anything. This is non-negotiable — creating a ticket is a real action
  in a shared tracker. If they want changes, revise and re-show. For a split, show one preview for
  the whole set — the new Epic, if any, then every ticket in plan order — and take one approval.

### 5. Create the ticket

Use `createJiraIssue` with:

- `cloudId` = the resolved Jira site (hostname or UUID from step 1), plus `projectKey`,
  `issueTypeName`, `summary`, `description`.
- `parent = "<EPIC-KEY>"` when the user chose a parent (the `parent` param accepts an Epic key for
  standard issue types, not just subtasks). Omit it otherwise.
- `additional_fields` for labels/components when given, e.g.
  `{ "labels": ["data-export"], "components": [{ "name": "Backend" }] }`. Pass **only existing**
  labels here (validated in step 4) — never a new one.
- **No** priority, Definition of Done, or assignee — leave them at project defaults (unassigned,
  backlog).

For a split, create the new Epic first (if any), then the tickets in plan order with `parent` set to
it, and name earlier tickets by key where a later one depends on them. If a create fails midway, stop
and report what exists before retrying. Details in `references/splitting-into-tickets.md`.

Body format:
- **Neither QA Notes nor Implementation Plan** → `contentFormat: "markdown"`, description as markdown.
- **QA Notes and/or Implementation Plan present** → a rich format so their expanders render: `adf`
  where the tool accepts it, otherwise `html` with `<details><summary>`. Atlassian MCP servers
  differ in which formats `createJiraIssue` and `editJiraIssue` accept, so check the tool's
  `contentFormat` enum first. Both sections are "heading + collapsed expander". Follow
  `references/creating-with-an-expander.md` for the ADF and HTML structure, how to verify the
  expander landed, and the markdown fallback.

**Verifying expanders.** The `description` field always comes back as markdown, and markdown has no
expander, so a read-back *always* looks flattened. Don't judge from it, and don't rewrite a ticket
because of it. Check `renderedFields` instead (details in the reference).

### 6. Report back and update memory

- When a created ticket has Action Points and the `problem-space` plugin's
  `/problem-space:open-questions` skill is available in this session, add one line just before the
  link(s): "Before refinement, `/problem-space:open-questions <KEY>` can check what's still open."
  Use the real key; for a split, name the tickets that have Action Points. One line, no further
  explanation. When the skill isn't available, or no ticket has Action Points, leave it out.

- As the **very last thing** in the creation process, always display the specific, clickable URL of
  the created ticket — `https://<jira-site>/browse/<KEY>` (build it from the resolved site) —
  alongside its key. Do this automatically every time; never ask the user whether they want the
  link. It is the final output of the workflow. For a split, list every created ticket this way,
  the Epic first.
- Update the remembered preferences: keep the resolved site, set the default board (if it changed),
  and push this board to the top of the recents list.

## Updating an existing ticket

Use the same template and the same standards as a fresh ticket — an update should leave the ticket
as well-formed as it started. Four rules, in this order:

### 1. Re-fetch immediately before writing

Never build an update from a copy of the description you read earlier in the conversation. Fetch the
issue again right before you write. The description field is **replace-only**: if someone edited the
ticket in the meantime — including the user, by hand, in the UI — writing a stale copy silently
reverts their work and the API returns success. This is the single easiest way to do real damage with
this skill.

### 2. Re-send the complete description

There is no partial update of a description. Whatever you send *becomes* the description. Re-send
every heading, every expander, and every link and inline-code mark. Anything you omit is deleted, with
no error. See `references/creating-with-an-expander.md`.

### 3. Preview the change — as a diff

Show what changes, not the whole ticket again: "AC 3 reworded, AC 5 removed, Implementation Plan gains
two bullets, Action Point 1 resolved and dropped". A re-print of sixty lines isn't reviewable.

**When approval is required:** if *you* are proposing the update (you spotted a discrepancy, or new
information arrived), get explicit approval before writing. If the user has explicitly told you to
make the change — "update the tickets", "reword AC 3", "drop that criterion" — just do it and report
what you changed afterwards. Don't make someone approve an edit they just ordered.

### 4. Tell the owner, for material changes

If the ticket is **assigned**, or **in an active sprint**, and the change is material — reworked ACs,
changed scope, a new blocking question, a corrected contract — add a comment saying what changed and
why, and `@`-mention the assignee. Changing the spec under someone mid-sprint without telling them
wastes their work.

"Material" excludes typo fixes, formatting, and adding a link. If every trivial edit generates a
comment, the rule gets ignored wholesale. When a ticket is in a sprint but unassigned, still comment —
just note there was nobody to notify.

Keep such comments short: a one-line header of what happened, then the detail in a collapsed
expander, so the ticket's comment thread stays scannable.

### Retiring Action Points

When an Action Point gets answered, don't leave it sitting there answered-in-a-comment. Fold the
answer into the ACs, QA Notes or Implementation Plan where it now belongs, then delete the Action
Point. If every Action Point is resolved, remove the section entirely rather than leaving an empty
heading. Record where the answer came from (see the template's provenance note).

## Remembering site and board

Persist the user's filing preferences using your memory system so they survive across sessions.
Store:

- the Jira **site** (hostname / `cloudId`),
- a **default** board/project (project key + friendly name), and
- a short **recents** list of boards (most-recent first, ~5 entries).

Use a stable, greppable memory slug such as `jira-ticket-board-preference`. On each run, recall it;
reuse the default silently but always announce it so the user can override; after a successful
create, update site + default + recents.

**Caveat to be honest about:** Claude's auto-memory is scoped per project/repo, so preferences saved
while working in one repo may not be visible from another. If you can't find saved preferences, just
discover the site (step 1.2) and ask the user for the board key (step 1.4), then save them there —
worst case is a question or two the first time you're used in a new project. Don't pretend a
preference exists when you can't find one.

## Notes

- This skill **creates and updates** tickets, and creates an Epic only as the parent of a split the
  user approved. It does not transition them, manage issue links, or
  work the board. If the user asks for those, do them directly with the Jira tools; don't shoehorn
  them in here. It comments only in service of an update it just made (see "Tell the owner"), never
  as a general-purpose commenting tool.
- If the Atlassian MCP tools aren't connected, say so plainly and stop — don't fabricate a ticket
  key or URL.
