# Example

The scenario is invented. A billing team's invoice export times out for large customers.

## The brief

> Write a DR for this: the invoice export times out for customers with more than 50k invoices
> (FIN-210, about 40 support tickets last quarter). We could paginate the export, build it in the
> background and email a link, or raise the timeout. I think background + email is the way to go.
> Anna Kowalska is driving. Needs deciding before Q1 planning.

## Placing it

The folder link is already in memory. The subfolder `Billing` holds `BILL DR #1` to `BILL DR #6`,
so this record is `BILL DR #7`. There is no question about the folder to hand over.

## Getting the body

`/problem-space:decision-record-body` gets the brief, asks for the missing approver, impact, due
date, contributors, costs and action item owner in one message, and gives back the body. Its
[example](../../decision-record-body/references/example.md) shows that question and the full body.

## The preview

> ### BILL DR #7: Do we paginate the invoice export, build it in the background, or raise the timeout?
>
> Folder: Decision Records / Billing
>
> *(the whole body in markdown, from the header table to Outcome)*
>
> Please check: I inferred the IN 6 MONTHS tag for use case 2.
>
> Shall I publish it?

After "yes", the page is created in `Billing` from the page HTML form of the same body.
