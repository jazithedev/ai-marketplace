# Prior Skill Reviews

Read this in Step 4c when the PR already carries a review this skill wrote. It decides whether the run stops, becomes a re-review or continues, and builds `{prior_skill_findings}` for Agent 4.

**Win 5 — short-circuit when nothing relevant has changed.** Before fetching inline comments, parse the most recent skill-authored review's marker line. If it carries a SHA marker and that SHA equals the current PR `headRefOid` AND the memory mtime equals the current `~/.claude/projects/<encoded_cwd>/memory/MEMORY.md` mtime (if it exists), then the diff and the reviewer-memory rules are both unchanged since the prior review.

In that case:

1. If that most recent skill-authored review is still `PENDING`, it is an unsubmitted draft from an earlier run. Print `A review drafted at <SHA> is still pending your submission — https://github.com/{owner}/{repo}/pull/{pr}/files` and exit. Do not start a second one: GitHub allows one pending review per user per PR, and the existing draft may already carry the reviewer's own edits.
2. If there are **author replies** on prior threads since the review was authored, read `re-review-mode.md` in this folder and follow it (**Re-review mode, S6**) to triage those replies.
3. Otherwise, print `No changes since last review at <SHA> — skipping Phases 1 and 2.` and exit.

**When the SHA differs, run a delta re-review, not a fresh one.** A prior skill review whose marker SHA is not the current head means the author pushed after that review — almost always to answer it. A fresh full review then re-raises what was already said, misses which fixes landed, and leaves the author's replies unanswered. Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/delta-re-review.md` and follow it: it adds `{work_dir}/delta.diff`, a `{prior_review_brief}` for every agent, and a fix status for each prior finding. The rest of this file and the flow in `SKILL.md` from Step 4d on still run. `--force` skips this too and runs a plain full review.

To skip the short-circuit and force a fresh run, the reviewer passes `--force` as the second argument: `/code-review:code-review <PR> --force`.

Parsing the marker:
```bash
# Body's first line, e.g.: "_This code review was made automatically by Krzysztof Trzos Code Review AI Skill at 350074b6 (memory 1715701234)._"
prior_sha=$(echo "$body" | head -1 | grep -oP 'at \K[a-f0-9]+')
prior_mtime=$(echo "$body" | head -1 | grep -oP 'memory \K[0-9]+')
```

A marker line without `at <SHA>` was produced by v1.0.3 or earlier — treat as "no SHA captured" and run the full review normally.

For each match, fetch its inline comments via `gh api repos/{owner}/{repo}/pulls/{pr}/comments --paginate` filtered to `pull_request_review_id == <review_id>`. Also fetch each review thread's **resolved state, outdated state and node id** via GraphQL — REST exposes none of the three on inline comments:

```bash
gh api graphql -F owner={owner} -F repo={repo} -F pr={pr} -f query='
  query($owner: String!, $repo: String!, $pr: Int!) {
    repository(owner: $owner, name: $repo) {
      pullRequest(number: $pr) {
        reviewThreads(first: 100) {
          nodes {
            id
            isResolved
            isOutdated
            comments(first: 50) { nodes { databaseId } }
          }
        }
      }
    }
  }'
```

Build a `comment_id -> {thread_id, resolved, outdated}` map (every comment in a thread inherits its state). `outdated` matters as much as `resolved`: GitHub folds an outdated thread away on both tabs, so a reply added there is easy to miss (Section D, *Outdated threads*). `thread_id` is what the resolve and reply mutations take.

**GraphQL node ids carry a type prefix — do not mix them up.** `PRR_…` is a review, `PRRT_…` is a review thread, `PRRC_…` is a review comment. A thread mutation given a `PRR_` id fails with `NOT_FOUND` and writes nothing, which is safe but costs a retry.

Additionally, parse each prior skill-authored review's body for `## General Findings` entries (reviews from before v1.10.0 carry them; newer ones post every finding as its own comment) — see `agents/previous-comments.md` § Skill-self-detection for the parsing rules.

Build the `{prior_skill_findings}` object with both `inline` and `general` collections — see `references/consolidation-rules.md` Section D for the exact shape. Pass it to Agent 4.
