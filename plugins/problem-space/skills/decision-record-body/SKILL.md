---
name: decision-record-body
description: Use when the user wants only the content of a DACI decision record (DR), not a Confluence page — runs /problem-space:decision-record-body, or says things like "write the body of the DR", "draft the DR in markdown", "write the Outcome section", "add an option to this DR text", "check this DR against the template". Also use when another skill needs a DR body written or changed. Do not use it to create, number, publish or update a DR on Confluence (use decision-record, which calls this skill), for technical architecture decision records kept as ADRs, for meeting notes, or for design documents.
---

# Decision record body

Write and change the body of a DACI decision record: everything on the page, from the header table
to Outcome, following [references/template.md](references/template.md) exactly. The title, the
number, the folder and saving the page are not part of the body; `/problem-space:decision-record`
owns those.

A record is read months later by someone who was not in the room. It must say why the decision was
needed, what was on the table, which way it went and why. It is not a design document: how the
chosen option is built belongs in tickets, specs and code.

## Two forms of the body

| Form | When | People |
|---|---|---|
| **Markdown** | Everything shown in chat, and the result when the user runs this skill directly | `@Name`, no account lookup |
| **Page HTML** | When a calling skill publishes the body, or the user asks for it | Mention HTML with a looked-up account ID |

**Markdown** has each section under its own heading (not bold text), labels as `[DECIDED]` (see
Labels), and in the options table each pro and con on its own line (`<br>`) marked ➕ or ➖, which
stand in for the page's icons.

**Page HTML** is built from the template. For each account ID, use `lookupJiraAccountId` through
`executeRead`, or `atlassianUserInfo` for the user themselves. Every person in the header and in
Action items is a real mention: never plain text, never an invented account ID. If a name matches
several people or none, ask which one. A team or group with no account stays plain text.

Both forms of one body say the same thing: same sections, same words, same label values.

## What belongs in a record

Every sentence answers one of: *why was this needed, what was considered, why was X chosen over Y,
what changes as a result?* A sentence that answers "how do we build X?" does not belong.

| Belongs | Does not belong (put it in a ticket, spec or design doc) |
|---|---|
| What triggered the decision, what stalls without it | Implementation steps, API schemas, field names |
| Constraints that are not negotiable (deadline, contract, regulation) | Code, sequence diagrams of the build |
| The options, described by what they do differently | Architecture pattern labels as option names |
| Facts and numbers that separate the options | Opinions presented as data |
| Which option won, the 1 or 2 reasons that decided it, what was ruled out | A recap of the whole discussion |

Name options by behaviour: "Generate the export in the background and email a link", not
"Async export service".

## Discussion is not decision

When the source is a thread, a transcript or meeting notes, the biggest risk is recording a
discussion point as a decision. Nothing is decided unless the source closes it explicitly ("OK,
we go with X", "X is decided", a named approver saying yes).

| Signal in the source | Goes into |
|---|---|
| "I think we should…", "what if we…", "one option is…" | Options considered, as an option; never Outcome |
| Someone proposes, someone objects, no resolution | Action items, as a question with an owner |
| An earlier decision everyone treats as given | Background, as one sentence with a link |
| An explicit decision with a decider | Outcome |

The user's own preference in the brief ("I think B is best") is a discussion point too. It does not
make the record decided and does not make you recommend B.

## Labels

A record has 4 kinds of label: **Status**, **Impact**, **Needed** and **Estimated cost**. Each is
a Confluence status lozenge: a filled, coloured tag with capital letters. These are every allowed
value:

| Label | Where it goes | Value | Colour on Confluence | `data-color` |
|---|---|---|---|---|
| Status | Header table, Status row; 1 per record | `DRAFT` | Grey | `neutral` |
| | | `UNDECIDED` | Grey | `neutral` |
| | | `IN REVIEW` | Yellow | `yellow` |
| | | `DECIDED` | Green | `green` |
| | | `REJECTED` | Red | `red` |
| Impact | Header table, Impact row; 1 per record | `HIGH` | Red | `red` |
| | | `MEDIUM` | Yellow | `yellow` |
| | | `LOW` | Green | `green` |
| Needed | Required use cases, Needed column; 1 per use case | `NOW` | Green | `green` |
| | | `IN 6 MONTHS` | Yellow | `yellow` |
| | | `NEVER` | Red | `red` |
| Estimated cost | Options considered, Estimated cost row; 1 per option | `HIGH` | Red | `red` |
| | | `MEDIUM` | Yellow | `yellow` |
| | | `LOW` | Green | `green` |

What each status means: `DRAFT` is being written and not ready for review. `UNDECIDED` is ready,
but nobody has decided. `IN REVIEW` means the approvers are reviewing it. `DECIDED` means the
approvers confirmed the outcome. `REJECTED` means it was turned down or is no longer needed.

**On a Confluence page**, write every label as this exact HTML, changing only the colour and
the text:

```html
<span data-type="status" data-color="green" data-status-style="bold">NOW</span>
```

- The colour is the one in the table for that value. Never a different colour, and never a
  colour the table does not list (`blue`, `purple`).
- The style is always `bold`, which shows a filled tag.
- The text is the value exactly as in the table, in capitals. Nothing else goes inside the tag.
  Context goes after it as normal text: `MEDIUM` followed by "— invoice export for the largest
  customers".
- One label per cell. Never two values in one tag or one cell ("MEDIUM / HIGH"), and never a
  value missing from the table. If no value fits, ask the user.
- Never write a label as plain text, bold text or an emoji on the page.

**In markdown** (the chat preview, or any markdown the user asks for), Confluence colours cannot
show. Write each label as its value in square brackets, with no colour, emoji or bold: `[NOW]`,
`[IN 6 MONTHS]`, `[MEDIUM]`. Use the same values as on the page, so the preview reads exactly like
what will be published.

**On an existing record**, keep every label as it is unless the user asks to change it. A page
written before this skill may use a value or colour outside the table (for example
`NO DECISION NEEDED`). Leave it as it is, and mention it in the preview instead of fixing it
on your own.

Three other marks look like labels but are not lozenges:

| Mark | On a Confluence page | In markdown |
|---|---|---|
| Outcome item | Decision-list item, `data-state="DECIDED"` or `"UNDECIDED"` (Confluence shows its own icon) | `- [DECIDED] …` or `- [UNDECIDED] …` |
| Action item | Task-list item with a checkbox, ticked when done | `- [ ] …` or `- [x] …` |
| Pro or con | Emoji `:plus:` (green circle with a plus) or `:minus:` (red circle with a minus), HTML in [references/template.md](references/template.md) | ➕ or ➖ |

## Writing a new body

### 1. Read the source

Read the brief and everything it links: tickets, threads, pages, earlier records. A record that
this one depends on, replaces or contradicts goes into Resources and Background. Verify a claim
about current behaviour before stating it as data; if you can't, leave it out or ask.

Decide which kind of record it is:

- **Open**: no decider has closed it. Status `DRAFT`, even if the discussion is far along: the
  driver moves it to `UNDECIDED` or `IN REVIEW` later. Options considered is filled; Outcome holds
  one `UNDECIDED` decision item.
- **Already decided**: the source names the decision and who made it, and every approver agreed.
  Status `DECIDED`. Fill Outcome, **drop the Options considered section**, and mention the rejected
  alternatives and why in the Outcome text.
- **Reported, sign-off missing**: the source names a decision, but another approver has not agreed or
  you don't know. Ask in step 2. If everyone agreed, it is already decided. If not, or if the
  question stays unanswered, set `IN REVIEW`, fill Options considered, keep one `UNDECIDED` item in
  Outcome, and list what was reported (who decided what, when and why) when you hand over.

### 2. Ask for what you cannot know

If the body will end up as page HTML (a calling skill publishes it, or the user asked for HTML),
look up every person's account ID before you ask, so an unclear name goes into the same message.
Look up a person first named in the answers right after them.

These come from the user or the source, never from you:

| Field | If missing |
|---|---|
| Driver | Ask |
| Approver | Ask. If it is the same person as the driver, say that this removes the second opinion and ask whether there is another approver; accept the answer |
| Impact | Ask, offering HIGH, MEDIUM, LOW with your reading of the brief |
| Due date | Ask. "Before Q1 planning" needs a real date; ask which |
| Resources | Ask for the ticket, thread or meeting where it came up. A record without a source can't be traced |
| Contributors, Informed | Ask once; "none" is a valid answer, and the row stays empty |
| Cost of an option | Ask, offering your estimate |
| Owner and date of an action item | Ask |
| A person whose name matched several accounts or none | Ask which one |
| Decided records: why the chosen option won, and why each other option was ruled out | Ask for each missing reason. Why the other options lost does not say why this one won, so ask for both |

Ask for all of it in one message (one `AskUserQuestion` call when available), not one by
one. If a calling skill has questions of its own, put them in the same message. Never fill a field
with a guess, a placeholder or "TBD" without the user choosing that.

If the user answers only some questions, go on with those answers. Leave each unanswered field empty
(on an existing record, unchanged), leave an unanswered reason out of Outcome, and list every
unanswered question when you hand over.

### 3. Draft

Build the body from [references/template.md](references/template.md):

- **Background**: 1 to 3 sentences on the trigger and what stalls without the decision, with links.
- **Required use cases**: concrete jobs taken from the source, numbered, each tagged `NOW`,
  `IN 6 MONTHS` or `NEVER`. The Notes cell of a `NEVER` row says why it is out of scope. When you
  had to infer a use case or a tag, say so in the preview so the user can correct it.
  To phrase them, run `/problem-space:user-story-writer` on the jobs you took from the source, and
  write each one as its story line: "As a <user>, I want <job>, so that <value>". Keep only that
  line in the Use case cell; the writer's acceptance criteria, definition of done and rationale stay
  out of the record. The writer only rewords and splits jobs: every story must trace back to the
  source, the `NOW`, `IN 6 MONTHS` or `NEVER` tag still comes from the source or the user, and the
  writer's priority order does not set it. A story the writer adds that the source does not
  mention is an inferred use case: flag it in the preview or leave it out.
- **Relevant data**: facts that separate the options — numbers, incidents, limits, deadlines —
  each with its source. If you have fewer than 2 facts, ask the user for more before writing options.
- **Options considered** (open records only): 2 to 4 options, one column each. Fewer than 2 makes
  the decision look made; merge anything past 4 into Background as discarded approaches. Keep the
  order the source gives the options in. Each option lists the numbers of the `NOW` use cases it
  covers (with a short limit when it covers one only in part, e.g. "1, up to 150k invoices"), has
  at least one pro and one con, and an estimated cost lozenge. Each pro and each con is its own
  line, starting with the template's `:plus:` or `:minus:` icon: pros first, then cons.
- **Neutrality**: an open record recommends nothing. No "Recommended", "Preferred" or "Selected"
  marker, no option ordered or worded to look like the winner, no verdict in Background or data.
- **Action items**: what must happen to reach or carry out the decision, each with an owner mention
  and a date. Open questions go here, phrased as actions ("Confirm the 50k limit with Support — @owner").
- **Outcome**: open record — one `UNDECIDED` item stating the question. Decided record — `DECIDED`
  items: the chosen option, the 1 or 2 reasons that decided it, what was ruled out and why, who
  decided and when. Write one item per decision, with all of these parts inside it.

No guidance text, comment or example from the template stays in the body. No emoji other than the
template's `:plus:` and `:minus:`.

### 4. Check, then hand over

Go through [Before handing over](#before-handing-over). Then give the body, plus a list of
everything you inferred and want checked (such as use-case tags) and every unanswered question.

- **Run by the user**: show the markdown, or the page HTML if they asked for it, and that list. Save
  nothing to Confluence.
- **Run by another skill**: return to that skill's next step with the body and that list. That
  skill shows the preview, asks for approval and saves.

## Changing an existing body

1. Start from the current body, as given by the user or the calling skill. Change only what the
   user asked for. Keep every other section, lozenge, mention, table width and local ID exactly as
   it was.
2. Change the status only when the user asks. Reporting that a decider made the call ("Julia
   approved option 2") is such a request: it moves the record to `DECIDED` once every
   approver agrees (step 3). A plain content edit is not.
3. When someone reports a decision:
   - Check the decider is one of the record's approvers. If not, ask whether to add them as
     approver or whether someone still has to sign off.
   - `DECIDED` needs every listed approver. If the source doesn't show that another approver agreed,
     ask whether they agreed, are no longer an approver, or still have to sign off. While someone
     still has to sign off, or the question is unanswered, set `IN REVIEW`, keep the `UNDECIDED`
     item, and skip the rest of this step. In the handover, list what was reported but not written
     (who decided what, when and why), so it isn't lost.
   - Replace the `UNDECIDED` item in Outcome with `DECIDED` items as in step 3 of writing: chosen
     option, the reasons, what was ruled out and why, who decided and when. Take the reasons from
     the user or the source; if the reason for choosing an option or for ruling one out is missing,
     ask instead of writing one.
   - If the decision differs from every option on the page (10 years approved, the option says 7),
     leave the options as they are. Outcome states what was decided, names the closest option, and
     says what differs and why. If the reason for the difference is missing, ask.
   - Keep Options considered: on an existing record it is the history of what was weighed. Remove
     it only if the user asks. (A record created already decided has no options to keep.)
   - Leave the action items as they are, unless the source says an item is done or the user asks.
     If the decision makes an open item pointless, ask whether to close it.
   - Add the source of the decision (meeting, thread) to Resources when there is a link.
4. Ask everything you need in one message, together with any question from the calling skill. Ask
   about sign-off and about missing reasons together, so the user isn't asked twice.
5. Check the changed parts as for a new body, then hand over the same way, showing what changes,
   before and after.

## Checking a body

When the user asks only for a check, compare the body with [Before handing over](#before-handing-over)
and with the template's sections and order. Report each gap and where it is, or say there are none.
Change nothing until the user asks.

## Before handing over

A field left empty because the user did not answer passes, if it is in the list of unanswered
questions.

- [ ] Status, impact, needed and cost are labels with the value and colour from the Labels table
- [ ] A new record is `DRAFT` when open, `DECIDED` when every approver agreed, and `IN REVIEW` when a
      reported decision still misses a sign-off
- [ ] Page HTML: every person is a mention with a looked-up account ID
- [ ] Driver, approver, impact, due date and resources came from the user or the source
- [ ] Every use case is a one-line user story with a `NOW`, `IN 6 MONTHS` or `NEVER` label
- [ ] Open: 2 to 4 options, each with covered `NOW` use cases, pros, cons and cost; nothing recommended
- [ ] Decided: Outcome filled; Options considered dropped from a new record, kept on an existing one
- [ ] No template guidance text, no implementation detail

## Common mistakes

| Mistake | Fix |
|---|---|
| Status or people written as plain text on the page | Lozenge HTML and mention HTML from the template |
| Driver or due date made up from context | Ask |
| User's preference turned into a recommendation | Keep the record neutral; the approver decides |
| Discussion point recorded as a decision | Option or action item until someone closes it |
| Pros and cons run together on one line | One line per pro or con, each with its `:plus:` or `:minus:` icon |
| One option, or six | 2 to 4; merge or drop the weakest |
| Option named after a pattern | Name it by what the system does differently |
| Use case pasted as a full story with acceptance criteria | Keep only the "As a…, I want…, so that…" line |

See [references/example.md](references/example.md) for a brief and the body written from it.
