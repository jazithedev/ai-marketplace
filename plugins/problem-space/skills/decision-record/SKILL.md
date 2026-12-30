---
name: decision-record
description: Use when the user wants to write, draft, record or update a DACI decision record (DR) on Confluence — runs /problem-space:decision-record, or says things like "write a DR for this", "record this decision", "draft a decision record from this thread", "we decided X, put it in a DR", "update DR #12", "mark the DR as decided", "add an option to the record". Drafts the page from a short brief, numbers it inside its product folder, previews it, and publishes only after approval. Do not use it when the user wants only the text of a record and no Confluence page (use decision-record-body), for technical architecture decision records kept as ADRs (MADR-style, numbered like BE-0001 or ADR-0020), for meeting notes, or for design documents.
---

# Decision record

Create and maintain DACI decision records on Confluence. A user gives a few sentences, a ticket, a
thread or a meeting summary; you put the record in the right folder with the next free number, show
a preview, and publish only after the user approves it.

**The body comes from `/problem-space:decision-record-body`.** The body is everything on the page,
from the header table to Outcome. That skill owns the template, the labels, the questions about the
content and the writing rules. Run it with the Skill tool for every new record and every change to
one, and never write or edit a body without it. This skill owns the rest: the folder, the number,
the title, the approval and the Confluence calls.

## Where records live

Records sit in one **Decision Records folder** in Confluence, split into one subfolder per product
or area. Each subfolder numbers its records on its own, with a title prefix its pages share, for
example `PAY DR #7: …` in one subfolder and `DR #3: …` in another.

1. **Find the folder.** Look in memory for the user's Decision Records folder link and Atlassian
   site. If there is none, ask the user for the folder link, then save the link and the site to
   memory so later runs skip the question. If the user names another folder this time, use it and
   save it as the new default.
2. **Pick the subfolder.** List the folder's child folders (`searchConfluence` with
   `parent = <folder id>`). Choose the one the brief clearly belongs to and say which; if two fit
   or none fits, ask, offering the candidates and "new subfolder". Create a new subfolder only when
   the user says so.
3. **Number it.** List every page in the subfolder (`ancestor = <subfolder id>`). Read the prefix
   and number from titles shaped like `<prefix> #<N>`. The new record gets the prefix most siblings
   use and the highest number plus one. Titles marked for deletion still hold their number: never
   reuse one. In an empty or new subfolder, ask the user for the prefix and start at `#1`.
4. **Title it** `<prefix> #<N>: <subject>`. While the decision is open, the subject is the question
   with its options when they fit ("Do we paginate the invoice export, or build it in the background?").
   Once decided, it may state the decision instead. No date in the title.

## Creating a record

1. **Place it.** Read the brief and what it links, then follow
   [Where records live](#where-records-live) to get the subfolder, prefix and number. Look for
   related records in that subfolder. If the folder link is missing, ask for it now. Hold any
   question about the subfolder or prefix for step 2.
2. **Get the body.** Run `/problem-space:decision-record-body` with the brief, the related records
   and your held questions. It asks the user for everything in one message, and gives back the body
   and the list of inferred things, unanswered questions and anything reported but not written. Then
   come back here: a finished body is not a published record.
3. **Settle the number.** If the answers settled the subfolder or prefix, number the record now and
   look for related records there. Pass any you find to the body skill. If the subfolder or prefix is
   still open, ask again: a record can't be numbered without them.
4. **Preview and approve.** Show the user, in the chat:
   - the title as a heading, and the folder it will go into,
   - the body in its markdown form,
   - the inferred things to check, the unanswered questions and anything reported but not written.

   Then ask for approval. Publish nothing before the user says yes. If they ask for changes, apply
   them with the body skill and preview again.
5. **Publish.** Create the page with `createConfluenceContent`: `contentType: "page"`, parent the
   chosen subfolder, body `format: "html"` with the page HTML form of the approved body. Before the
   first write in a session, read the format guide (`getContentFormatGuide` with
   `toolName: "createConfluencePage"`) and follow the space's instructions as that tool asks. Reply
   with the page link and one line on what was created.

## Updating a record

1. **Read the page** again right before editing (`getConfluenceContent`, `content_format: "html"`,
   `detail: "full"`). Never edit from an earlier copy: someone may have changed it since.
2. **Change the body.** Run `/problem-space:decision-record-body` with the fetched HTML and the
   requested change; it follows its "Changing an existing body" section. Leave the title as it is
   unless the user asks.
3. **Preview** the change (what changes, before and after), with the inferred things to check, the
   unanswered questions and anything reported but not written. Wait for approval.
4. **Write it** with `updateConfluenceContent`, after reading the format guide once per session
   (`getContentFormatGuide` with `toolName: "updateConfluencePage"`). If the write fails because
   the page changed, read it again, re-apply the change, and preview again if it no longer applies
   cleanly.

## Before the preview

- [ ] Title is `<prefix> #<N>: <subject>` with the next free number in the subfolder
- [ ] The body came from `/problem-space:decision-record-body` and passed its checklist

## Common mistakes

| Mistake | Fix |
|---|---|
| Body written from memory, without the body skill | Run `/problem-space:decision-record-body` |
| Folder question and content questions sent as 2 messages | Hand your questions to the body skill; it asks once |
| Numbering across all subfolders | Number within the chosen subfolder only |
| Published before the user saw it | Preview first, publish on approval |
| Edit from a stale copy overwrote someone's change | Read the page right before every update |

See [references/example.md](references/example.md) for a brief and the preview built from it.
