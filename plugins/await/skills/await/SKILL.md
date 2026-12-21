---
name: await
description: Wait on someone else. Watches a Jira ticket, a Jira comment, a GitHub pull request or a GitLab merge request every 10 minutes, keeps the session in a working state while nobody owes the user anything, and hands the turn back with a summary the moment it is the user's move again (a mention, a review, a status change, a merge). Use when the user runs /await:await, or says things like "let's wait for the ticket to be resolved", "wait for a review on this PR", "ping me when Anna answers", "watch BI-123 until QA replies", "I'm blocked until they reply", even without a URL (take the ticket or PR from the conversation). After Claude opens a PR or posts a Jira or PR comment for the user, offer it in one line ("Wait for a reply here? /await:await"), but never start it unasked. Also handles "stop waiting" and "what am I waiting on".
---

# await

The user's part is done; someone else's is not. This skill keeps the session visibly
**working** (a pending check every 10 minutes) instead of **done**, so the user can tell
"blocked on someone else" apart from "finished". When it becomes the user's turn, the
checks stop and the session ends with a short summary — so "done" means "your move".

The helper `scripts/await_check.py` holds every rule and the start snapshot. Keep each
check cheap and quiet: one tool call or two, one line of output.

```bash
AWAIT="python3 $CLAUDE_PLUGIN_ROOT/skills/await/scripts/await_check.py"
```

## What stops the wait

Only changes made by someone else count; the user's own actions never stop it.

| Source | Stops (your turn) | Goes into the summary only |
|---|---|---|
| Jira ticket | a comment that mentions you; any status change | other comments, assignee and title changes |
| Jira comment link | the above, plus a reply to that comment | the same |
| PR/MR you wrote | a review (approve, changes, comment) or MR approval; a mention; a reply in your thread; merged or closed | CI, labels, other comments, bot reviews, draft state |
| PR/MR you review | new commits; a reply in your thread; your review requested again; a mention; merged or closed | CI, labels, other reviews and comments |

The wait also ends after 7 days (`--for`), or after 3 failed checks in a row.

## Start

Arguments: `[<url>] [--every 10m] [--for 7d]`. Accepts a Jira URL or key (a
`?focusedCommentId=` link watches that comment), a GitHub PR URL, or a GitLab MR URL.

1. **Find the target.** Use the URL given. Without one, take the ticket or PR the
   conversation is about; if there are several, ask which one. Don't guess.
2. **Snapshot it.**
   - GitHub / GitLab: `$AWAIT start <url> [--every …] [--for …]`
   - Jira: read the ticket as [references/jira.md](references/jira.md) describes, write
     the start file (`comments: []`), then `$AWAIT start <url> --jira <file> […]`.
   - `already_closed`: the PR is merged or closed. Say so in one line and stop.
   - `error`: report it (often `gh auth login`, `glab auth login` or the Atlassian
     connector) and stop.
3. **Schedule the checks.** `CronCreate` with `cron` from the start output,
   `recurring: true`, and prompt `/await:await check <id>`. Then
   `$AWAIT set-job <id> <job-id>`.
4. **Confirm in one line**, e.g. `Waiting on BI-5358 "Require a time zone…" (ticket). Checking every 10 min until 28 Dec; you'll get a summary when it's your turn.`
   Then end the turn. Don't add anything else: the pending check is what keeps the
   session in the working state.

## Check (`check <id>`)

This runs from the cron job. The user is not watching, so keep it to one line unless the
wait ends.

1. Run `$AWAIT check <id>`.
   - Jira returns `need_jira`: read the ticket as references/jira.md describes, write the
     file, and run `$AWAIT check <id> --jira <file>`. If the connector fails, run
     `$AWAIT fail <id> "<reason>"` instead.
2. Act on `verdict`:
   - `continue` → reply `No change yet (check N).` and end the turn.
   - `error` → reply `Check failed (N/3): <error>.` and end the turn.
   - `stop`, `expired`, `give_up` → end the wait (below).
3. If the script says there is no such wait, the cron job is stale: find it with
   `CronList` (its prompt holds the id), `CronDelete` it, and say so in one line.

## End the wait

1. `CronDelete` the `job_id`, then `$AWAIT stop <id>`.
2. Write the summary. Lead with why it is the user's turn; then what else happened
   since the wait began; then the link. Keep it short:

```
Your turn on BI-5358 "Require a time zone…": Anna mentioned you (question about the web time zone id).

While you waited (since 21 Dec 11:09, 14 checks):
- comment by Vlad: "Re-ran AC2 on at5…"
- status In Review → In Testing

https://brightlocal.atlassian.net/browse/BI-5358
```

For `expired`: "Nothing needed you for 7 days on …", plus the summary. For `give_up`:
"Stopped: the last 3 checks failed (<error>)", plus what to fix.

## Other requests

- **"What am I waiting on?"** → `$AWAIT list`; one line per wait.
- **"Stop waiting" / "cancel"** → for each matching wait: `CronDelete` its `job_id` and
  `$AWAIT stop <id>`. With several waits and no target named, ask which one.

## Resuming a session

Cron jobs live in the session. After `claude --resume` they come back if they have not
expired. Each check compares with the start snapshot, so changes made while the computer
was off are caught on the first check. If the job is gone but `$AWAIT list` still shows
the wait, offer to schedule it again (`CronCreate` + `set-job`); don't run `start` again,
because that would reset the snapshot.
