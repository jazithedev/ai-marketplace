# Jira ticket description template

This is the canonical Jira ticket template. Use it to assemble the **Description** field. Every heading below is a real `#`/`##` heading
in the ticket body. Fill each section from the user's brief; never leave a placeholder like
`<ID>` or "Describe…" in a real ticket — either populate it or omit the line.

## Section reference

### `# Context`
Always present. The whole context of the ticket: what we want to achieve and why. One or two
short paragraphs is usually enough. **Read primarily by Product Managers** — keep it in plain,
outcome-focused language and minimise code-level technicals (class names, namespaces, types, table
names). Put technical detail in the Implementation Plan instead. If a technical reference is truly
necessary here, format it as inline code (see "Formatting technicals" below).

### Bug-only subsections (include **only** when issue type is `Bug`)
These live under `# Context`, before `# Expected Result`. Omit all three for Task/Story.

```
## Data

A list of initial data to ease the engineer's work. Include only the lines that apply — use whatever
identifiers are meaningful in the relevant domain. Generic examples:

* Account / Customer ID: <ID>
* Affected entity ID: <ID>      (e.g. the record, order, or item involved)
* Reference ID: <ID>            (if applicable)
* Reference URL: <URL>          (if applicable)

## Steps to Reproduce

A simple numbered list of steps that reproduce the problem.

## Actual Result

What actually happens — the behaviour considered a bug or otherwise invalid.
```

### `# Expected Result`
Always present. The result we want to achieve in this ticket. For bugs, this is the correct
behaviour that should replace the actual result. Like Context, this is **PM-facing** — describe the
observable outcome in plain language and keep technicals to a minimum; format any that remain as
inline code.

### `# Acceptance Criteria`
Always present. A **numbered list** of criteria (`1.`, `2.`, `3.` — never plain bullets), so
reviewers and QA can reference each one unambiguously ("AC 3"). Draft these from the brief, then
let the user refine them in the preview. Prefer several small, independently checkable criteria
over one big one.

**Shape of a criterion:** each numbered item holds **one full, coherent sentence** that states the
behaviour to verify — no bold keywords, no line breaks inside the item, no telegram-style
fragments. Fold a Given/When/Then ordering into the sentence when it reads naturally
("Given …, when …, then …"); when it doesn't, write a plain sentence instead — a readable sentence
always takes precedence over the GIVEN/WHEN/THEN format. Example:

```
1. Given an account with no saved records, when the user opens the list view, an empty-state
   message is shown instead of a loading spinner.
2. The empty-state message links to the "create record" form.
```

In markdown this is an ordinary ordered list. In ADF it is an `orderedList` node with one
full-sentence paragraph per `listItem` — see `creating-with-an-expander.md`.

**What is not an acceptance criterion.** A criterion is something a reviewer or QA can verify against
the running system, written in plain language. These four keep appearing and none of them belong —
move each to the `# Implementation Plan`, which is where an implementer will look for them anyway:

| Not a criterion | Why | Where it goes |
|---|---|---|
| "Field names use camelCase" | A naming convention, not a behaviour | Implementation Plan |
| "The field is non-nullable, mirroring upstream" | A typing decision | Implementation Plan |
| "The summaries are grouped under a single section" | An internal structure choice | Implementation Plan |
| "The value uses the same scale as the other rates" *(while the scale is still an open question)* | Pre-commits the team to a decision nobody has made | Action Points, until answered |

That last one is the subtle one. An AC that quietly assumes the outcome of an unresolved question
turns into a silent commitment: someone implements to satisfy it and, in doing so, decides something
that was supposed to be decided elsewhere. If a question is open, it belongs in `# Action Points`, not
smuggled into a criterion.

**Avoid type vocabulary.** Say what a consumer observes, not how it is represented. "The narrative
section is `null`" becomes *"no summary content is returned"*; "those fields are `null` for unmatched
rows" becomes *"no directory details are returned for that row"*. The precise representation — `null`
versus the key being absent — is real and worth writing down, but it belongs in the Implementation
Plan for the developer, not in the sign-off contract.

**Don't force a count.** Fewer criteria and less technical criteria are different goals. Keep every
distinct verifiable behaviour as its own numbered item so a reviewer can point at "AC 3"; merging two
to shorten the list makes sign-off harder, not easier. A ticket may legitimately end with two criteria
or with six.

**Quality checklist for every criterion.** Before a criterion goes into the preview, check it against
each property below. A criterion that fails one is rewritten, split, or moved — not shipped as is.

| Property | The criterion passes when… | Typical fix |
|---|---|---|
| **Atomic** | It states exactly one behaviour. If it needs "and" / "or" to join two outcomes, it is two criteria. | Split into separate numbered items. |
| **Unambiguous** | Every reader would verify it the same way. No vague words (see below), no undefined terms. | Replace the vague word with a concrete value, message, or state. |
| **Testable** | A QA can run one check against the running system and get a clear pass or fail. | Name the observable result: the exact message, the visible state, the number. |
| **Complete** | The trigger, the condition, and the expected result are all stated; nothing has to be guessed. | Add the missing part, or raise an Action Point if only someone else can supply it. |
| **Correct** | It reflects what the user or the brief actually asked for. | If the brief didn't state it, mark it or move it (see "Criteria to confirm"). |
| **Necessary** | Removing it would lose a behaviour someone needs. | Drop it. |
| **Feasible** | Nothing in the brief or codebase suggests it cannot be built as stated. | Raise an Action Point describing the doubt. |
| **Consistent** | It does not contradict another criterion, the Expected Result, or the Context. | Resolve it, or raise an Action Point naming both sides. |

**Vague words.** These almost always mean the criterion is not yet verifiable: *fast, quickly, easy,
user-friendly, intuitive, flexible, appropriate, properly, correctly, etc., and so on, if needed, as
required, normally, usually, should be able to, supports* (without saying what). Replace each with
the concrete thing a reviewer would observe:

| Vague | Verifiable |
|---|---|
| The page loads quickly. | The report page renders within 2 seconds for an account with 500 locations. |
| The form handles invalid input properly. | When the email field is empty and the user clicks Save, "Email is required" is shown under the field and the form is not submitted. |
| The export supports large files. | An export of 100,000 rows completes and the downloaded file contains all 100,000 rows. |

If the concrete value isn't known yet (no one has decided the threshold), that is an Action Point, not
a vaguer criterion.

**Cover the unhappy paths.** A criteria list that describes only the success path is incomplete. For
every behaviour in the ticket, ask which of these apply and add a criterion for each that does:

* invalid or missing input — what the user sees, and that nothing is saved;
* boundary values — the minimum, the maximum, and one step past each;
* no data / empty state;
* insufficient permissions — a user without access sees what, and cannot do what;
* a failing dependency — what the user sees when the upstream call fails or times out.

Skip a category only when it genuinely cannot occur for this ticket, not because the brief didn't
mention it.

**Criteria to confirm.** When a criterion is not directly stated in the brief but added by you
(typically the unhappy paths above), decide which kind it is:

* **An obvious consequence** — anyone on the team would answer it the same way (an empty required
  field shows an error and nothing is saved). Keep it as a criterion and mark it with a trailing
  *(to confirm)* in the preview, so the user confirms it rather than skims past it. Remove the marker
  before creating the ticket.
* **A decision someone else has to make that changes the work** — the behaviour could reasonably go
  more than one way, and the answer changes the scope, the contract or the amount of work (does a
  changed email need confirmation before it takes effect?). Do not write it as a criterion: raise it
  as a blocking Action Point instead, saying who decides and what changes depending on the answer. A
  guessed criterion here is exactly the silent commitment described above.
* **A decision someone else has to make that only changes a value** — every reasonable answer
  changes only a value, a wording or a setting, and there is a safe default, usually today's
  behaviour (the subject line of the confirmation email). Write the criterion with the default, so
  the work can start, and raise a non-blocking Action Point that states the default (see "Blocking
  and non-blocking" under Action Points).

The difference: a *(to confirm)* criterion is settled by the ticket author with a yes or no in the
preview; an Action Point waits for an answer from someone else and stays on the ticket until it comes.

**Sentry follow-up criterion (conditional):** if the ticket references any Sentry issue(s) — a link
in the bug `## Data` section, or mentioned in the brief — add a criterion that the issue must be
**Resolved** once the work is done. Name the specific issue when known. Example:

```
3. Once this ticket is delivered, the linked Sentry issue (`PROJECT-BACKEND-1A2B`) is marked
   Resolved and stops recurring.
```

Omit this when no Sentry issue is connected to the ticket.

**Published-documentation criterion (conditional):** if the ticket changes a **documented or
published** interface — an API response payload, an endpoint, a CLI contract — add a criterion that
the published documentation is updated. Without it you ship fields that consumers can't discover,
because they read the published reference rather than your code. Example:

```
4. The Stoplight documentation has been updated to reflect the endpoints mentioned in the QA Notes.
```

Two things make that wording work, and both are worth copying: it **names the project's actual docs
location** (swap Stoplight for Swagger, a docs site, a README — whatever this project really uses),
and it **delegates the detail to QA Notes** instead of listing every field, so the criterion doesn't
go stale when the field list changes. Omit it when nothing published changes.

### `# Action Points`  (**only when the ticket isn't fully specified** — after Acceptance Criteria)

Include this **only** when something still needs an answer and the answer isn't ours to give —
typically a contract detail owned by another team, or a product decision still open. Most points block
the work until they're answered; a few have a safe default and don't (see "Blocking and
non-blocking" below). A **numbered list**, and unlike QA Notes and Implementation Plan it stays
**visible**: an unanswered blocking question that nobody sees is worse than no question at all.

What qualifies:

* an upstream field name, type, unit or scale that the upstream ticket left ambiguous
* a contradiction *within* the source material ("the summary says total checks, the AC says checks
  with a response — which is intended?")
* a decision waiting on someone else (design, product, another team's ticket)

Each point should say what to confirm, with whom, and why it matters — what changes depending on the
answer. "Confirm the field name" is weak; "Confirm the field name: the upstream AC offers both
`is_branded` and `type`, and we can't map either until it's fixed" tells the reader why they can't
just start.

What does **not** qualify: work we could simply decide ourselves, or a reminder to do part of the
ticket. If it's ours to choose, choose it in the Implementation Plan.

**Filter before adding a point.** Every point costs a busy reader's attention, and each weak one makes
the real ones easier to miss. Test each candidate:

* **Already answered** in the brief, the linked tickets or their comments? Drop it, even if it looked
  like an assumption.
* **Could you find the answer yourself** — in the code, the docs, the linked tickets? Find it. Then
  drop the point, or use the answer as context inside a point that still needs a person: "Today the
  limit is 50 exports per day; what should it be for scheduled exports?" Questions about what exists
  today ("Do we store X?", "What happens when Y?") are almost always lookups.
* **Outside this ticket?** Drop it. A real question that belongs to another ticket — how the front end
  shows an error, success metrics, rollout — doesn't go on this one.
* **Rhetorical, nice-to-know, or about how to build it?** Drop it. Implementation choices belong in the
  Implementation Plan.

**Merge, don't pad.** Parts of one decision that the same person would answer in one breath become one
point that names the options: "Send the export as an attachment, a download link, or both?" Never join
unrelated questions under one number to shorten the list. There is no target count; one sharp point
beats five padded ones, and a ticket with nothing open has no Action Points section.

**Order.** First the points that decide whether the work happens at all or what it is, then the ones
that shape it, details last.

**Blocking and non-blocking.** A point is non-blocking only if both are true:

* every reasonable answer changes only a value, a wording or a setting — never the scope, the contract
  or the amount of work;
* it has a safe default, usually today's behaviour, so the work can start and the answer can come
  later.

When in doubt, it is blocking: a point wrongly marked non-blocking gets skipped, and the surprise lands
mid-work. Put non-blocking points after the blocking ones, under a paragraph that says only
"Non-blocking:", numbering straight through. End each with its default, so silence is a valid answer,
and write the matching criterion with that default:

```
Non-blocking:

3. Should the export email keep today's subject line, or include the date range? Unless someone says
   otherwise, it keeps today's subject line.
```

**Suggest an answer when the facts point to one.** When the brief, the code or today's behaviour points
to one answer and you can give the reason in one sentence, add it to the point: "Suggested: a download
link, so large exports aren't rejected by mail servers." Keep it to the choice and one reason. When the answer depends on a business
priority, a budget, taste, or facts another team holds, add no suggestion and write nothing in its
place.

**Retiring them.** Action Points are temporary. When one is answered, fold the answer into the
Acceptance Criteria, QA Notes or Implementation Plan wherever it now belongs, then delete the point.
When all of them are answered, remove the whole section rather than leaving an empty heading. A ticket
whose Action Points all sit there answered-in-a-comment is a ticket nobody trusts.

### `# QA Notes`  (**only when relevant** — directly after Acceptance Criteria, or after Action Points)
Include this section **only** when the ticket involves specific **API endpoints** or **console/CLI
commands**. Its job is to make a QA's testing easier by handing them the concrete entry points:

* API endpoints — method + path/URL, e.g. `` `POST /api/v2/reports/{id}/refresh` ``. Add a link if
  there's a relevant API doc or environment URL.
* Console / CLI commands — the command name **with its parameters/flags**, e.g.
  `` `bin/console app:report:regenerate --report-id=123 --force` ``. Use a fenced code block for a
  full command line.

Keep it concrete and copy-pasteable. Like the Implementation Plan, keep the visible `# QA Notes`
**heading** and place the notes inside a **collapsed expander** directly beneath it. If the ticket
has no endpoints or commands to test through, **omit the section entirely** — never add an empty or
guessed QA Notes.

### `# Implementation Plan`  (heading + expander — **only when a plan exists**)
Include this section **only** when the user provides or approves real implementation detail.
If there is no plan, omit the section entirely (do not emit an empty heading or expander).

When present, keep the visible `# Implementation Plan` **heading**, then place the plan body inside a
**collapsed expander** directly beneath it — so the section is always visible but the detail stays
folded and the ticket stays readable. In the Jira editor the expander is the `/expand` slash
command; programmatically it is an ADF `expand` node following the heading node. See
`creating-with-an-expander.md` for the exact ADF and how to send it.

This is also the home for everything the Acceptance Criteria deliberately exclude — naming
conventions, types and nullability, internal structure — plus the reasoning behind a decision, so a
reviewer doesn't reopen it. Where a choice went against an obvious alternative, or against an existing
pattern in the codebase, say so and say why: "this deliberately diverges from X, which throws on an
unknown value; throwing is right there and wrong here because…".

**Provenance (when the plan rests on someone else's answer).** If the field-level detail came from
another team, open the plan by citing it: who confirmed it, when, a link to where, and whether it's
settled or provisional. For example:

```
Contract confirmed by <person> in the [#channel thread of <date>](<link>) (planned, not yet
implemented, so shapes may still move): the field is `is_branded`, a boolean, always present.
```

This earns its place twice over: it lets a later reader check the claim instead of trusting the
ticket, and the settled-versus-provisional note tells the implementer whether to verify against a real
response before relying on it. When a stated premise turns out to be wrong, correct it in place and
say that it was wrong — a plan that silently contradicts an earlier version invites the same mistake
again.

## Formatting technicals

Whenever a code-level token appears in **any** section, wrap it so it reads unambiguously:

- Class names, namespaces, types, method names, field/column names, config keys → **inline code**
  with backticks (illustrative names only): `` `InvoiceCalculator` ``, `` `Billing\Tax\VatResolver` ``,
  `` `int` ``, `` `order_items` ``.
- Multi-line snippets (method signatures, SQL, config, JSON) → a fenced code block.

This matters most in Context / Expected Result (where a stray bare class name confuses a PM), but
apply it everywhere for consistency — including inside the Implementation Plan expander.

## Fields beyond the body

| Field | How the skill sets it |
|---|---|
| Project | Resolved from the remembered board/project (see SKILL.md). |
| Issue type | Asked each time: `Task`, `Bug`, or `Story`. |
| Parent | Optional. Usually an Epic in the same project; sent via the `parent` param as an issue key. Skip if none. |
| Summary | A concise, verb-led title derived from the brief; confirmed in preview. |
| Labels | Asked (optional). Sent via `additional_fields.labels` as a string array. **Only existing labels** — never invent one (Jira silently creates unknown labels) and never add one the user didn't ask for; validate before applying. |
| Components | Asked (optional). Sent via `additional_fields.components` as `[{"name": "…"}]`. |
| Priority | **Not set** by the skill — Jira applies the project default. |
| Definition of Done | **Not set** by the skill — left at the project default. |
| Assignee | **Not set** — ticket is created unassigned and lands in the backlog. |

## Full skeleton (Task / Story)

```
# Context

<context>

# Expected Result

<expected result>

# Acceptance Criteria

1. <one full-sentence criterion>
2. <one full-sentence criterion>

# Action Points               ← only if something still needs someone else's answer; blocking first, then "Non-blocking:"; stays VISIBLE
1. <what to confirm, with whom, and what changes depending on the answer>

# QA Notes                    ← only if there are API endpoints / console commands; keep this heading…
<endpoints (method + path) and/or command names with params, inside a collapsed /expand expander beneath the heading>

# Implementation Plan        ← only if a plan exists; keep this heading…
<plan body inside a collapsed /expand expander directly beneath the heading>
```

## Full skeleton (Bug)

```
# Context

<context>

## Data

* Account / Customer ID: …
* Affected entity ID: …

## Steps to Reproduce

1. …
2. …

## Actual Result

<what happens>

# Expected Result

<what should happen>

# Acceptance Criteria

1. <one full-sentence criterion>
2. <one full-sentence criterion>

# Action Points               ← only if something still needs someone else's answer; blocking first, then "Non-blocking:"; stays VISIBLE
1. <what to confirm, with whom, and what changes depending on the answer>

# QA Notes                    ← only if there are API endpoints / console commands; keep this heading…
<endpoints (method + path) and/or command names with params, inside a collapsed /expand expander beneath the heading>

# Implementation Plan        ← only if a plan exists; keep this heading…
<plan body inside a collapsed /expand expander directly beneath the heading>
```
