# Re-review Mode (S6)

Before the first step, read two files next to this one:

- `prior-skill-reviews.md`: run its `reviewThreads` query and build the thread map. Skip its Win 5 and delta re-review parts.
- `posting-review.md`: it holds the API calls for replies and reviews.

Triggered when the user runs `/code-review:code-review <PR> --since-last-review` or types something like "re-review thread N" or "re-review this PR's open threads".

This mode skips Phases 1 and 2 entirely. It addresses author responses on the skill's prior review. When the author has also pushed new commits, the delta re-review (Step 4c, `references/delta-re-review.md`) is the better fit: it does this triage and also reviews the new code.

## Algorithm

1. Find the most recent skill-authored review using the marker line (see G8 in `references/consolidation-rules.md` § Section D).
2. Fetch all reply threads on its inline comments:
   ```bash
   gh api repos/{owner}/{repo}/pulls/{pr}/comments --paginate \
     --jq '.[] | select(.in_reply_to_id != null) | {id, in_reply_to_id, body, user: .user.login, created_at}'
   ```
3. For each thread where the most recent reply is **from the PR author** (not the skill), classify the thread state via a focused single-agent call:

   Prompt:
   ```
   The skill posted this inline comment on {file}:{line}:

   <skill comment body>

   The author replied:

   <author reply body>

   Should the skill: WITHDRAW (author justified the original concern away), ESCALATE-TO-MUST (author's reply confirms the concern is real and blocking), KEEP (concern still stands but no new info to add), or REPLY-WITH (add a short clarification — provide the text)?

   Output exactly one of those four labels and, for REPLY-WITH, the reply text.
   ```

4. Apply the chosen action via `gh api`:
   - **WITHDRAW** → post a one-sentence reply saying why the concern no longer stands, then resolve the thread:
     ```bash
     gh api graphql -f query='mutation { resolveReviewThread(input: {threadId: "<gid>"}) { thread { isResolved } } }'
     ```
     (`<gid>` is the thread's `PRRT_…` node id from the Step 4c thread map — REST doesn't expose thread ids.)
   - **ESCALATE-TO-MUST** → post a reply that says explicitly "On reflection this is a blocking issue, not a question — please address before merge", then submit a fresh `REQUEST_CHANGES` review pointing at the same thread.
   - **KEEP** → do nothing; the thread stays open.
   - **REPLY-WITH** → post the reply text as a threaded reply (see `posting-review.md`, *Posting reactions and replies*, for the API). If the thread is outdated and the reply asks for something blocking, open a fresh inline comment on the current line instead (Section D, *Outdated threads*).

5. Always show the planned action to the reviewer before applying it. Single combined prompt: `Re-review found N threads with author replies. Apply the planned actions? (yes/no/edit)`

## When NOT to run

- If no prior skill-authored review exists on the PR, fall through to a regular review.
- If every thread's last reply is from the skill itself (no author response yet), report "No new author responses since last review" and stop.
