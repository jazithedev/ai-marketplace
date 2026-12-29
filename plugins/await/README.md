# await

Tell sessions that are **waiting on someone else** apart from sessions that are **done**.

When your part is finished (a PR is up, a question is asked), run `/await:await <url>` or
say "let's wait for the ticket to be resolved". The session checks the ticket or PR every
10 minutes. Between checks it shows as working. When it is your turn, the checks stop and
the session ends with a summary, so "done" means "your move".

## Supported targets

- Jira ticket or key; a `?focusedCommentId=` link watches one comment
- GitHub pull request
- GitLab merge request

## When it hands back

Only changes by other people count.

- **Jira**: a comment that mentions you, any status change, or a reply to a watched comment.
- **PR/MR you wrote**: a review or approval, a mention, a reply in your thread, merged or closed.
- **PR/MR you review**: new commits, a reply in your thread, a new review request, a mention, merged or closed.

Everything else (other comments, CI, labels, assignee) goes into the final summary.
The wait ends after 7 days (`--for 3d` to change), or after 3 failed checks in a row.

## Usage

```
/await:await https://github.com/acme/app/pull/42
/await:await BI-5358 --every 15m --for 3d
```

Also: "what am I waiting on?", "stop waiting".

## Installation

```
/plugin install await@jazis-ai-marketplace
```

## Requirements

- `python3`
- GitHub: `gh` signed in
- GitLab: `glab` signed in, or `GITLAB_TOKEN` set
- Jira: the Atlassian connector

## Limits

- Checks run only while the session is open. After `claude --resume` they come back,
  and the first check catches up on anything missed.
- Each check is a short Claude turn, so a long wait uses some tokens.
- Jira comment edits and description edits are not tracked.

## Development

```
python3 -m unittest discover -s plugins/await/skills/await/scripts -v
```
