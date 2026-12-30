# DACI decision record template

The structure every record follows. The HTML below is the Confluence page body format
(the HTML the Atlassian MCP converts to the editor's document format). Build each record
from it: keep the sections, order and table shapes, and replace every guidance text with
real content. Nothing in *italics* and no placeholder survives into a published record.

## Sections at a glance

| Section | What goes in it | When |
|---|---|---|
| Header table | Status, Impact, Driver, Approver, Contributors, Informed, Due date, Resources | Always |
| Background | What triggered the decision and what stalls without it, 1 to 3 sentences, with links | Always |
| Required use cases | Numbered jobs the solution must do, each a one-line user story tagged NOW, IN 6 MONTHS or NEVER | Always |
| Relevant data | Facts, numbers, constraints, incidents, quotes; links, not opinions | Always |
| Options considered | 2 to 4 options as columns: Description, NOW use cases covered, Pros and cons, Estimated cost | Only while the decision is open |
| Action items | Task list: action, owner, date | When anything is left to do |
| Outcome | Decision list: what was decided, why, what was ruled out | Always; one UNDECIDED item while open |

## Labels

Every value for Status, Impact, Needed and Estimated cost, with its colour and style, is listed
in the Labels section of [../SKILL.md](../SKILL.md#labels). Use only those values and colours.

## Inline elements

| Element | HTML |
|---|---|
| Lozenge | `<span data-type="status" data-color="green" data-status-style="bold">DECIDED</span>`; colour and text from the Labels table in SKILL.md |
| Mention | `<span data-type="mention" data-user-id="ACCOUNT_ID">@Name</span>` |
| Date | `<time datetime="2027-03-15">15 Mar 2027</time>` |
| Plus / minus | `<span data-type="emoji" data-shortname=":plus:" data-emoji-id="atlassian-plus" data-emoji-text=":plus:">:plus:</span>` (`:minus:` / `atlassian-minus` for cons) |
| Link to a page or ticket | `<a href="URL" data-card-appearance="inline"></a>` |

`ACCOUNT_ID` is a real Atlassian account ID, looked up, never guessed.

## Page body

```html
<table data-width="760">
  <tbody>
    <tr><th data-colwidth="156"><p><strong>Status</strong></p></th>
        <td data-colwidth="603"><p><span data-type="status" data-color="neutral" data-status-style="bold">DRAFT</span></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Impact</strong></p></th>
        <td data-colwidth="603"><p><span data-type="status" data-color="yellow" data-status-style="bold">MEDIUM</span></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Driver</strong></p></th>
        <td data-colwidth="603"><p><!-- one mention: the person accountable for reaching the decision --></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Approver</strong></p></th>
        <td data-colwidth="603"><p><!-- mentions: everyone who signs off before DECIDED --></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Contributors</strong></p></th>
        <td data-colwidth="603"><p><!-- mentions: everyone consulted for input --></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Informed</strong></p></th>
        <td data-colwidth="603"><p><!-- mentions or a team name: told once it is decided --></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Due date</strong></p></th>
        <td data-colwidth="603"><p><!-- <time>: the date the decision must be made by --></p></td></tr>
    <tr><th data-colwidth="156"><p><strong>Resources</strong></p></th>
        <td data-colwidth="603"><p><!-- links: the ticket, thread or meeting that triggered it, plus specs and related records --></p></td></tr>
  </tbody>
</table>

<h2>Background</h2>
<p><!-- What triggered this decision? What breaks or stalls if we do not make it? --></p>

<h2>Required use cases</h2>
<table data-width="760">
  <thead><tr>
    <th data-colwidth="49"><p><strong>#</strong></p></th>
    <th data-colwidth="289"><p><strong>Use case</strong></p></th>
    <th data-colwidth="125"><p><strong>Needed</strong></p></th>
    <th data-colwidth="292"><p><strong>Notes</strong></p></th>
  </tr></thead>
  <tbody>
    <tr><td data-colwidth="49"><p>1</p></td>
        <td data-colwidth="289"><p><!-- a job the solution must do, as a user story: As a …, I want …, so that … --></p></td>
        <td data-colwidth="125"><p><span data-type="status" data-color="green" data-status-style="bold">NOW</span></p></td>
        <td data-colwidth="292"><p><!-- who needs it and why --></p></td></tr>
    <tr><td data-colwidth="49"><p>2</p></td>
        <td data-colwidth="289"><p><!-- --></p></td>
        <td data-colwidth="125"><p><span data-type="status" data-color="yellow" data-status-style="bold">IN 6 MONTHS</span></p></td>
        <td data-colwidth="292"><p><!-- do not design for it now, but do not block it either --></p></td></tr>
    <tr><td data-colwidth="49"><p>3</p></td>
        <td data-colwidth="289"><p><!-- --></p></td>
        <td data-colwidth="125"><p><span data-type="status" data-color="red" data-status-style="bold">NEVER</span></p></td>
        <td data-colwidth="292"><p><!-- why it is out of scope, so it is not argued again --></p></td></tr>
  </tbody>
</table>

<h2>Relevant data</h2>
<ul><li><p><!-- a fact, number or constraint, with its source --></p></li></ul>

<h2>Options considered</h2>
<table data-layout="wide" data-width="960">
  <thead><tr>
    <th><p></p></th>
    <th><p><strong>Option 1</strong>: <!-- what it does, in a few words --></p></th>
    <th><p><strong>Option 2</strong>: <!-- --></p></th>
  </tr></thead>
  <tbody>
    <tr><th><p>Description</p></th>
        <td><p><!-- how it works, 2 or 3 sentences --></p></td>
        <td><p><!-- --></p></td></tr>
    <tr><th><p>The “NOW” use cases covered</p></th>
        <td><p><!-- numbers of the NOW rows it satisfies, e.g. 1, 3 --></p></td>
        <td><p><!-- --></p></td></tr>
    <tr><th><p>Pros and cons</p></th>
        <td><p><span data-type="emoji" data-shortname=":plus:" data-emoji-id="atlassian-plus" data-emoji-text=":plus:">:plus:</span> <!-- pro --></p>
            <p><span data-type="emoji" data-shortname=":plus:" data-emoji-id="atlassian-plus" data-emoji-text=":plus:">:plus:</span> <!-- pro --></p>
            <p><span data-type="emoji" data-shortname=":minus:" data-emoji-id="atlassian-minus" data-emoji-text=":minus:">:minus:</span> <!-- con --></p>
            <p><span data-type="emoji" data-shortname=":minus:" data-emoji-id="atlassian-minus" data-emoji-text=":minus:">:minus:</span> <!-- con --></p></td>
        <td><p><!-- --></p></td></tr>
    <tr><th><p>Estimated cost</p></th>
        <td><p><span data-type="status" data-color="yellow" data-status-style="bold">MEDIUM</span></p></td>
        <td><p><!-- --></p></td></tr>
  </tbody>
</table>

<h2>Action items</h2>
<ul data-type="task-list">
  <li data-type="task-item"><input type="checkbox"> <!-- action — owner mention — <time> --></li>
</ul>

<h2>Outcome</h2>
<ul data-type="decision-list">
  <li data-type="decision-item" data-state="UNDECIDED"><!-- open: the question, in one sentence. Decided (data-state="DECIDED"): the decision, the 1 or 2 reasons for it, what was ruled out and why, who decided and when --></li>
</ul>
```

The `<!-- -->` comments mark what to write; none of them is published. Add one option
column per option (2 to 4). Add one use-case row per use case. In Pros and cons, every pro and
every con is its own `<p>`, starting with the `:plus:` or `:minus:` icon: pros first, then cons,
never two on one line.
