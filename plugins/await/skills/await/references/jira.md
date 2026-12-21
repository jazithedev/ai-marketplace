# Reading a Jira ticket for await

The Atlassian connector is only reachable by Claude, so Claude reads the ticket and
writes a small JSON file for `await_check.py`. Keep the reads cheap: they run every
10 minutes.

## 1. Who you are (start only)

`atlassianUserInfo` → `accountId`. The script stores it as `me`; `check` returns it in
`need_jira`.

## 2. The ticket

`getJiraIssue` with `fields: ["summary", "status", "assignee", "updated"]` and
`fieldsByKeys: true`. Never ask for `comment` or `expand: "changelog"` here: they return
whole comment bodies and history, often 100k characters.

## 3. New comments

- At **start**: don't read comments; write `"comments": []`.
- On a **check**: read comments only when `updated` differs from `last_updated` in the
  `need_jira` output. Otherwise write `"comments": []`; the script keeps comments it saw
  earlier.
- To read them: `listJiraIssueComments` with `orderBy: "-created"`, `maxResults: 20`,
  `view: "evidence"` (it has the author's `accountId`). Keep only comments created at or
  after `started_at`. If all 20 are newer, page with `startAt`.
- Mentions are in the HTML body as `data-user-id="<accountId>"` on
  `<span data-type="mention">`. A non-null `parentId` means a reply to that comment.

## 4. The file

Write it under `$CLAUDE_JOB_DIR/tmp` when set, else `/tmp`, e.g. `await-BI-5358.json`:

```json
{
  "me": "712020:81c8…",
  "title": "Require a time zone and run time on every report",
  "status": "In Review",
  "assignee": "Krzysztof Trzos",
  "updated": "2026-12-21T10:55:15.741+0000",
  "comments": [
    {
      "id": "171622",
      "parent_id": null,
      "author_id": "712020:99bb…",
      "author_name": "Anna Lymorenko",
      "created": "2026-12-21T10:55+0000",
      "mentions": ["712020:81c8…"],
      "excerpt": "@Krzysztof Trzos one question from the Test plan is still open…"
    }
  ]
}
```

`excerpt` is the comment's first ~160 characters as plain text. Don't copy whole bodies:
the script only needs who, when, whom it mentions, and a line to quote.
