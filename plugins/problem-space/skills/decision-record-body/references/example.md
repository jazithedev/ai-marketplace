# Example

The scenario is invented. A billing team's invoice export times out for large customers.

## The brief

> Write a DR for this: the invoice export times out for customers with more than 50k invoices
> (FIN-210, about 40 support tickets last quarter). We could paginate the export, build it in the
> background and email a link, or raise the timeout. I think background + email is the way to go.
> Anna Kowalska is driving. Needs deciding before Q1 planning.

## What the skill asks first

Missing fields go in one question:

> Before I draft the record, I need a few things the brief doesn't say:
> 1. Who approves it? (Anna is the driver.)
> 2. Impact: I'd say MEDIUM, since it affects one feature for large customers. Agree?
> 3. Which date is "before Q1 planning"?
> 4. Contributors and Informed, if any.
> 5. Cost of each option: I'd say LOW for pages, MEDIUM for background + email, LOW for the longer
>    timeout. Agree?
> 6. Who can confirm the largest invoice count expected for 2027, and by when?

The user answers: approver Tom Hale, impact MEDIUM, due 2027-01-20, contributors Ola Wiśniewska,
informed "Billing team", costs as suggested, and Ola confirms the count by 2027-01-15. For page HTML, all three people resolve to account IDs.

## The body in markdown

| | |
|---|---|
| Status | [DRAFT] |
| Impact | [MEDIUM] — invoice export for the largest customers |
| Driver | @Anna Kowalska |
| Approver | @Tom Hale |
| Contributors | @Ola Wiśniewska |
| Informed | Billing team |
| Due date | 20 Jan 2027 |
| Resources | FIN-210 |

### Background

Customers with more than 50k invoices can't export them: the request times out after 30 seconds
(FIN-210). Support had about 40 tickets about it last quarter, and the workaround is a manual
export by an engineer.

### Required use cases


| # | Use case | Needed | Notes |
|---|---|---|---|
| 1 | As a customer with up to 500k invoices, I want a complete export, so that I have all my invoices in one place | [NOW] | Largest customer has 310k |
| 2 | As a customer, I want to leave the page while the export runs, so that I can keep working | [IN 6 MONTHS] | Asked for by 3 customers |
| 3 | As a customer, I want the export in formats other than CSV, so that I can open it in other tools | [NEVER] | No demand; CSV opens everywhere |

### Relevant data

- About 40 support tickets last quarter (FIN-210).
- Exports above 50k invoices take 45 to 120 seconds; the timeout is 30 seconds.
- The largest customer has 310k invoices.

### Options considered


| | Option 1: split the export into pages | Option 2: build it in the background and email a link | Option 3: raise the timeout to 5 minutes |
|---|---|---|---|
| Description | The customer downloads the export in files of 50k invoices each. | The export is built in the background; the customer gets an email with a link when it is ready. | The export stays as it is, with a longer timeout. |
| NOW use cases covered | 1 | 1 | 1, up to about 150k invoices only |
| Pros and cons | ➕ No new infrastructure<br>➕ The download starts at once<br>➖ Customers merge files themselves<br>➖ 7 files for the largest customer | ➕ Works for any size<br>➕ The customer can leave the page<br>➖ Needs a job queue and an email template | ➕ One setting<br>➖ Ties up a server for minutes per export<br>➖ Still fails above about 150k invoices |
| Estimated cost | [LOW] | [MEDIUM] | [LOW] |

### Action items

- [ ] Confirm the largest expected invoice count for 2027 — @Ola Wiśniewska — 15 Jan 2027

### Outcome

- [UNDECIDED] Which way does the invoice export handle more than 50k invoices?

In markdown, ➕ and ➖ stand in for the Confluence icons, which only render on the page. Each
pro and each con sits on its own line. In page HTML, option 2's cell is:

```html
<td>
  <p><span data-type="emoji" data-shortname=":plus:" data-emoji-id="atlassian-plus" data-emoji-text=":plus:">:plus:</span> Works for any size</p>
  <p><span data-type="emoji" data-shortname=":plus:" data-emoji-id="atlassian-plus" data-emoji-text=":plus:">:plus:</span> The customer can leave the page</p>
  <p><span data-type="emoji" data-shortname=":minus:" data-emoji-id="atlassian-minus" data-emoji-text=":minus:">:minus:</span> Needs a job queue and an email template</p>
</td>
```

Handed over with the body:

> Please check: I inferred the IN 6 MONTHS tag for use case 2.

Note what the body does not do: the user's preference for option 2 is not marked, ordered first
or argued for. It is the approver's call.

## The same brief, already decided

If the brief had said "Tom approved background + email in today's call (2027-01-13), because it is
the only option that covers any size. Pages are out because customers would merge files by hand, and
a longer timeout still fails above about 150k invoices", the record would be `[DECIDED]`: Tom is the
only approver, and every reason is given. Options considered would be dropped, and the Outcome would
read:

> [DECIDED] Large invoice exports are built in the background and the customer gets an email link.
> It is the only option that covers any size of export. Splitting into pages was ruled out because
> customers would merge files by hand, and a longer timeout still fails above about 150k invoices.
> Decided by @Tom Hale on 13 Jan 2027.

If the brief had named only the decision, the skill would ask for the missing reasons first.
