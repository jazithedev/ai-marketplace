# Posting the Review

Read this at the start of Step 8, for a submitted review and for a pending draft alike. `SKILL.md` Step 8 holds the rule for the review event; everything else about posting is here.

The single-comment-dump approach is **not** what we want. GitHub already supports inline review comments — use them. A reviewer reading the PR should see each finding next to the code it's about, not have to scroll a wall of text and resolve file:line references mentally.

## What goes where

Split every finding into one of three buckets:

- **Inline finding** — references a specific file:line that **is in the PR diff** on the RIGHT side (added or context lines in a hunk). Posted as an inline review comment on that exact line as part of the batched review.
- **General finding** — anything else: PR-level concerns (description placeholders, scope, naming), cross-file findings where the referenced file is not in the PR, or findings whose line is outside any diff hunk. Posted as its own review comment, one comment per finding, on the diff line chosen by *Anchoring a general finding* below. Never collected into the top-level body.
- **Existing Threads** (from Step 6) — findings already covered by an open inline comment, another reviewer's or our own from an earlier run. Posted as either a 👍 reaction on the original comment (pure agreement, nothing to add) or a short threaded reply inside the original thread (missing context to add). Never goes in the top-level body and never as a new inline comment — that duplicates the conversation.

The top-level review body contains **only** the metadata sections — never a finding of any bucket, and never a "Confirming existing review threads" section or anything like it, on any route. Confirmations belong inside the threads they're confirming. A thread that needs nothing gets nothing: "fixed" is said by resolving the thread, not by a comment.

## Top-level review body — exact template

The first line of the body is a **marker** encoding the HEAD SHA and the reviewer-memory mtime. Both are used by Win 5 (Step 4c) to short-circuit re-runs when nothing relevant has changed.

```markdown
_This code review was made automatically by Krzysztof Trzos Code Review AI Skill at <SHORT_SHA> (memory <UNIX_MTIME>)._

## Summary

### Reasons for change found
- {one reason, in one plain sentence, from Agent A's `REASONS_FOR_CHANGE`}

### Comments
|    | #   | Pattern                                             |
|----|-----|-----------------------------------------------------|
| 🔴 | {n} | {pattern1 (locations), pattern2 (locations), ...}   |
| 🟡 | {n} | {pattern1, pattern2, ...}                           |
| 🔵 | {n} | {pattern1, pattern2, ...}                           |

*(Omit rows with count 0. Omit the Comments heading and table when zero findings posted. The Summary heading and Reasons for change found stay.)*
```

The first column has no heading and holds the coloured dot only: 🔴 for [Must], 🟡 for [Optional], 🔵 for [Question]. The second, headed `#`, holds the count. Keep both headings this short: GitHub strips width and style from comment tables, so a long Pattern cell squeezes the first two columns until a longer heading breaks mid-word.

**Reasons for change found** comes first in the Summary, above the table. It lists why the PR changes the code, one sentence per item, exactly as Agent A returned them. One item is the healthy case. Several items are how the author sees the PR carries more than one reason. Do not add verdicts, categories, file lists or split plans here: a scope violation is a finding (see below).

**The template above is exhaustive.** The top-level body contains exactly: the auto-generation notice and the Summary section (Reasons for change found, then Comments with the table). Nothing else. Findings never go in the body, not even PR-level ones: every finding is its own comment on the code (*Anchoring a general finding*, below).

**Do NOT include in the top-level body** — these are local-preview-only sections from Step 7, and posting them on the PR is noise:
- PR Discipline (size and the scope verdict; a scope FAIL is posted as a finding)
- Positive Observations
- Historical Context
- DDD Assessment
- Project Rules Compliance
- Obstacles Encountered
- the preview's closing Summary sentence
- Confirmations of Existing Threads (those go inside the threads themselves, with no exception)

**A scope FAIL becomes a finding.** When Agent A returns `SCOPE_PASS: false`, post one `[Must]` general finding whose problem names the extra reasons for change and whose suggested fix is Agent A's `SUGGESTED_SPLITS`. Its signature is `scope:split`. Size is not posted at all.

**Multi-PR group unit:** the second line of the body names the PRs reviewed together — see `multi-pr-grouping.md` § Step 8. The marker line itself never changes.

**Auto-generation notice scope.** The `_This code review was made automatically by Krzysztof Trzos Code Review AI Skill._` line goes in the top-level body **only**. Do not append it to inline comment bodies, threaded replies, or any other artefact — one notice on the review is enough; repeating it on every comment is noise.

## Inline comment body — exact template

**Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/comment-style.md` before you write a single comment body.** It holds the writing contract — what belongs in each part, when to drop one, and the plain-English rules the prose has to pass. The template below is only the shape.

Each inline finding posts to its file:line with a body like:

````markdown
**🔴 [Must]** {problem — 1–3 sentences: the first states the finding, the rest what happens because of it}

**Suggested fix:**
```{lang}
{concrete alternative}
```

**Locations:** *(only when G1 merged this finding — render from `consolidated_locations`, never from inside the fold)*
- `{file}:{line}` — `{identifier}`

<details>
<summary>Why</summary>

{the full argument, in plain sentences: the call chain, the measurement, the config
 value, the earlier review round, the alternative you rejected, the part you could
 not verify}

</details>

<!-- sig: {signature} -->
````

There is no subject line: the badge is followed directly by the problem, with no em dash between them. The `<!-- sig: … -->` marker is the last line. GitHub does not render it; the next run reads it to recognise this comment (`comment-style.md` § 2, Signature marker). Certainty, pattern name and agents are never posted; they stay in the Step 7 preview.

Use the badge that matches the classification:
- `**🔴 [Must]**` for required changes
- `**🟡 [Optional]**` for suggestions
- `**🔵 [Question]**` for questions

Which of the four parts a given finding carries, when to drop one, and what belongs inside the fold are settled in `comment-style.md` § 2. Do not restate those rules here. A single copy is what stops the two from drifting apart.

**Do not append the auto-generation notice to inline comment bodies.** The notice belongs on the top-level review body only.

## Validating that a line is in the diff

GitHub's review API rejects the **entire review** if any inline comment points at a line outside the diff hunks. Pre-validate:

1. Fetch hunk data:
   ```bash
   gh api repos/{owner}/{repo}/pulls/{pr}/files --paginate --jq '.[] | {path: .filename, patch}'
   ```

   **The field is `filename`, not `path`.** A bare `{path, patch}` yields `path: null` for every file, every finding then fails the "file not in the PR's files list" test below, and **every inline comment is silently moved to the general bucket and anchored by the fallback rules** — a working review with the whole point of this step removed, and no error to notice.
2. For each `patch`, parse `@@ -a,b +c,d @@` headers to derive the set of valid RIGHT-side line numbers — every line in the hunk that begins with `+` or ` ` (a space, i.e. a context line), counted from `c` onward.

   **An empty `patch` does not mean an empty diff.** GitHub leaves `patch` out for a file whose diff is too large, and very long lines trigger it at a few hundred changed lines (measured: a 618-line change to one OpenAPI JSON file, `changes: 618`, `patch` missing). Parsed as-is, that file has no valid lines and every finding on it is moved to the general bucket with no error. When `patch` is null or empty but `changes > 0`, build the same set locally from the hunks of `git diff "$merge_base" "{source_ref}" -- <path>`, with `$merge_base` from Step 4e. Check that `{source_ref}` still exists first (Step 2). GitHub accepts a comment on such a line; only the API response omits the text.
3. For each finding with `file:line`:
   - File not in the PR's files list → move to the **general** bucket.
   - File present but line not in the valid set → move to the **general** bucket (and prefix the problem with `\`{file}:{line}\` —` so the reader still sees the location).
   - Otherwise → keep as inline comment.

Why pre-validate: a single bad line on the batched review POST kills the whole submission with HTTP 422. A general finding still posts as a comment, on the anchor chosen below.

## Anchoring a general finding

Every general finding is posted as **its own** comment in the same `comments` array, one comment per finding. Never merge two general findings into one comment, and never put one in the top-level body. Pick the anchor in this order:

1. **Same file, nearest line.** The finding points at code in a file that is in the diff, but outside the hunks → the valid RIGHT-side line closest to the original line. Keep the `` `{file}:{line}` — `` prefix.
2. **Deleted file.** The file has no RIGHT side → its first LEFT-side line, with `side: "LEFT"`.
3. **Most related file.** The finding is about one changed file, or names a class or method defined in one (a missing test for `Foo` → the file that changes `Foo`) → the first valid RIGHT-side line of that file.
4. **The very beginning.** Truly PR-level (title, description, scope, a file outside the PR) → the first valid RIGHT-side line of the first file in the PR's `files` order. When that file has no RIGHT side, use the next file that has one.

The comment uses the inline template above. A finding anchored by rule 3 or 4 adds one line under the problem: `_About the whole PR, not this line._` (rule 3: `_About this file, not this line._`). Several general findings may share one anchor line; each is still a separate comment, ordered [Must] → [Optional] → [Question].

## Then validate the other direction — a general finding must have earned it

The check above only ever demotes. Run it in reverse immediately before the POST: for **every** entry in
the general bucket, assert that at least one of these holds —

1. it points at no code in the diff at all (genuinely PR-level: scope, size, a coverage figure, the
   description, a missing test, an absent file, a spec in another repository), or
2. the code it points at is in a file that is not in the PR's `files` list, or
3. the code it points at has no line in that file's valid RIGHT-side set — a deleted file, for instance,
   has no RIGHT side and therefore cannot host a comment.

If none holds, the finding is inline-eligible and is sitting in the wrong bucket. Move it and re-run.

**Ask "does it point at code", not "does it quote a path".** A finding that names only a class, a method,
a property or a constant — `ensureRepliable()`, `$reviews`, `ResponseNotGeneratedException` — points at
code just as squarely as one that writes out `src/…/Foo.php:42`, and a check that greps for path-shaped
strings sails straight past it. Resolve the symbol to the file that defines or uses it, then apply the
three conditions above to *that* file.

**A consolidated pattern is still an inline finding.** Section B of `consolidation-rules.md` merges the
same pattern at many locations into one finding — that finding is anchored at the lowest `(file, line)`
with its `consolidated_locations` rendered as a **Locations** list under the fix. It does **not** become a
general finding anchored by the fallback rules. "Named parameters are missing at six call sites" and "three AAA markers carry trailing
prose" are the characteristic shape here: grouping them is right, moving the group to a fallback anchor is not,
because the reader then has six locations and no line to read them against.

**The usual cause is a `comments` array you never filled.** If the payload has `comments: []` while the
body lists findings naming a file that *is* in the diff, the bucketing was skipped rather than applied.
That is always a bug, never a shortcut — most often taken under time pressure, when anchoring each
finding feels like the expensive part. It is the cheap part; the author reading thirty detached bullets
and mapping them back to code by hand is the expensive part, and avoiding that is the entire reason
Step 8 splits the buckets.

## Submitting

Use a single batched-review POST. This creates one review with all inline comments attached as a single conversation rather than many independent comments:

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/reviews \
  --method POST \
  --input - <<'JSON'
{
  "event": "REQUEST_CHANGES",
  "body": "<top-level body markdown>",
  "comments": [
    {"path": "src/Foo.php", "line": 42, "side": "RIGHT", "body": "<inline body>"},
    {"path": "src/Bar.php", "line": 17, "side": "RIGHT", "body": "<inline body>"}
  ]
}
JSON
```

- `event` — set per `SKILL.md` Step 8, *Choosing the review event* (`REQUEST_CHANGES` / `APPROVE` / `COMMENT`).
- `side: "RIGHT"` is the right default since findings are about the new version of the code. Use `"LEFT"` only if a finding is genuinely about a removed line.
- For multi-line findings, use `start_line` + `start_side` alongside `line` + `side`.
- Build the JSON payload safely (write it to a temp file with `Write`, then `gh api ... --input /tmp/review.json`) — embedding markdown bodies in a heredoc inside a Bash call is fragile when the body contains backticks or `$` characters.

If the POST fails:
- **422 with a comment-position error** — your validation missed a case. Inspect the response, move the offending finding to the general bucket, re-anchor it, and retry.
- **403 / scope error** — the user's `gh` token lacks repo write or `pull_request` scope. Tell them what's missing instead of retrying.
- **Other** — report the response verbatim and stop. Do **not** silently fall back to a single `gh pr comment` dump; that defeats the purpose of this step.

When the POST succeeds, the response includes an `html_url`. Print it so the user can jump straight to their review.

## Submitting a pending draft

When Step 7 routes to the draft path, the payload is byte-for-byte the same — **except that the `event` field is omitted entirely**. A review POST carrying no `event` is created in GitHub's `PENDING` state: every inline comment is attached, nothing is published, and the reviewer submits it from the PR's *Files changed* tab, choosing the event themselves.

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/reviews \
  --method POST \
  --input /tmp/review.json    # same JSON as above, minus the "event" key
```

- **Omit the key.** `"event": null` and `"event": "PENDING"` are both rejected — the field must be absent.
- The response's `state` is `PENDING`, and its `html_url` anchors a review nobody can open yet. Give the reviewer `https://github.com/{owner}/{repo}/pull/{pr}/files` instead, which is where the draft is editable and submittable.
- **One pending review per user per PR.** A 422 naming an existing pending review means the reviewer has an unsubmitted draft of their own — possibly from an earlier run of this skill. Never delete it to make room. Report it with its URL and stop.
- Report the computed event alongside the draft. It is the recommendation the reviewer acts on when they submit; it is not recorded on GitHub until they do.
- Thread replies are added to the draft right after it is created (*Posting reactions and replies* below), so they publish together with it.
- Keep the **draft record** for the rest of the session: review id and `PRR_…` node id, the body, each comment's id, badge and signature, the held reactions, `{threads_to_resolve}` and the computed event. `submitting-a-draft.md` lists the fields and compares against them.
- If the reviewer later asks, in the same session, to submit or publish the draft — with or without their own changes — read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/submitting-a-draft.md` and follow it. It rebuilds the Summary table from what is left, submits, resolves the threads that are done, and collects memory signals from what the reviewer changed.

## Posting reactions and replies (Existing Threads bucket)

These are separate API calls — not part of the batched review POST.

**Keep them short.** A reply is one to three sentences of missing context: a clarification the author asked for, a new location for the same rule, an escalation, a withdrawal. It is not a second copy of the finding. A thread whose point was fixed gets no reply at all — it gets resolved (*submitting-a-draft.md*, or Re-review mode). A reply that raises a new point uses the badge and the `<!-- sig: … -->` marker like any finding (`comment-style.md` § 2), so the next run recognises it; a plain withdrawal or clarification carries neither.

**Order on a submitted review:**
1. Reactions first (cheapest, idempotent on retry).
2. Threaded replies second (one POST each).
3. Main batched review POST last.

**Reaction:**
```bash
gh api -X POST "repos/{owner}/{repo}/pulls/comments/{comment_id}/reactions" \
  -f content=+1
```
The `content` field accepts: `+1`, `-1`, `laugh`, `confused`, `heart`, `hooray`, `rocket`, `eyes`. Default to `+1` for confirmations; pick another only if you have a clear reason and have surfaced it in Step 7.

**Threaded reply:**
```bash
# Write the body to a temp file first — heredocs and inline -f are fragile when
# the body contains backticks, $, or newlines.
gh api -X POST "repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id}/replies" \
  --input /tmp/reply-{comment_id}.json
```
where `/tmp/reply-{comment_id}.json` is a JSON file you wrote with `Write` containing `{"body": "<markdown reply>"}`.

**Do not append the auto-generation notice to threaded replies or reactions.** The notice belongs on the top-level review body only.

**Routing.** Reactions and replies go out on the same route the review itself took in Step 7:

- **Auto-approved review** → post them, in the order above, before the review POST.
- **Pending draft** → create the draft first, then attach every threaded reply **to the draft itself**, so it stays private and publishes when the reviewer submits:

  ```bash
  gh api graphql \
    -f query='mutation($r: ID!, $t: ID!, $b: String!) {
      addPullRequestReviewThreadReply(input: {pullRequestReviewId: $r, pullRequestReviewThreadId: $t, body: $b}) {
        comment { id }
      }
    }' \
    -f r=<review node id, PRR_…> -f t=<thread node id, PRRT_…> -f b="$body"
  ```

  The review node id is `node_id` in the draft POST's response; the thread id comes from the Step 4c map. The REST `/replies` endpoint above publishes at once and must not be used here.

  **Reactions cannot be drafted** — GitHub publishes a reaction the moment it is sent. Hold them, list them in the hand-back message ("after you submit: 👍 on comments …"), and post them only when the reviewer submits through the skill (`submitting-a-draft.md`) or asks for them.
- **Interactive gate** (reviewer asked to see it first) → the same `yes` / `no` / `edit` answer that approves the main review approves the planned reactions and replies. On `edit`, let the user strike specific entries (e.g., "drop the reply on comment X, react instead", "drop the react on comment Y entirely").

**Harness denial.** Some Claude Code harness configurations refuse writes related to "posting on a PR you didn't author" with the denial reason *External System Writes*. When that happens for a reaction or reply, don't drop it silently and don't move it into the review body. Print each blocked entry in the terminal — comment id, `file:line`, the reaction or the reply text — and tell the reviewer: "harness blocked posting on threads {comment_ids}; here is what to post by hand."

**A "Confirming existing review threads" heading never appears in a review body**, on a draft, a submitted review or after a denial.
