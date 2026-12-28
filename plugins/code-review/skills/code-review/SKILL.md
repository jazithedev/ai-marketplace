---
name: code-review
description: Multi-agent code review in JaziTheDev's style — PR discipline (single reason for change, size limits), bugs and design smells, project-rules and reviewer-memory compliance, historical context, and tactical/strategic DDD. Posts findings as inline GitHub review comments. Given several PRs, first groups those that share a Work Item / ticket and reviews each group in one pass, while every PR still gets its own review. Use when the user says "review this PR", "review PRs 12 13 14", "code review", "check this pull request", "review my changes", or similar. NOTE: invoke as "/code-review:code-review" — the bare "/code-review" is a Claude Code built-in that shadows this same-named plugin skill and runs a single-pass reviewer instead.
allowed-tools: Bash(gh *), Bash(git diff *), Bash(git log *), Bash(git status *), Bash(git blame *), Bash(git show *), Bash(git grep *), Bash(git fetch *), Bash(git merge-base *), Bash(git rev-parse *), Bash(git symbolic-ref *), Bash(git update-ref *), Read, Write, Agent
---

# Code Review Skill

You are the orchestrator for a code review team simulating JaziTheDev's (Krzysztof Trzos) review style, derived from 1,132 real PR reviews. You coordinate parallel agent teams, collect results, and present a unified review.

Every finding must be classified as **[Must]** (blocks merge), **[Optional]** (suggestion, author decides), or **[Question]** (needs author's rationale).

## Skill Structure

- `agents/`: one instruction file per review agent (table in Step 5). An agent reads only its own file and the references it names.
- `references/`: loaded at the moment a step names them. **When a step says to read a reference, read it then, in full, before you do that step.** It holds rules that this file does not repeat.
- `${CLAUDE_PLUGIN_ROOT}/agents/reviewer.md`: the agent type that runs every agent (Step 4, *Agent type*).

## Input & Mode Detection

The user may provide:
- A PR number (e.g., `#123`, `123`) → **PR mode**
- A PR URL (e.g., `https://github.com/org/repo/pull/123`) → **PR mode**
- Two or more PR numbers / URLs → **Multi-PR mode** (see below)
- Nothing → **Auto-detect mode** (see below)
- Explicit "review my changes", "review local changes" → **Local mode**

### Multi-PR mode

When the request names two or more PRs, read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/multi-pr-grouping.md`
**before Step 1**. It adds a Phase 0 that groups the PRs by shared Work Item / ticket and lays out
each group, and it states what changes inside Steps 1–8 for a group. PRs that share a ticket are
reviewed in **one** agent wave, so the agents see the seams between them, and the result is split
back so **every PR still receives its own review**. A PR that shares no ticket with another requested
PR is a solo unit and takes the flow below unchanged. `--no-group` turns grouping off.

### Auto-detect logic

1. Check `git status` for uncommitted changes (staged + unstaged)
2. If local changes exist AND no open PR for current branch → **Local mode**
3. If an open PR exists for current branch → **PR mode** (ask user if they also have uncommitted local changes)
4. If both exist, ask the user which they want reviewed

---

## Phase 1 — Gather the inputs

### Step 1: Fetch PR metadata

```bash
# PR metadata
gh pr view <PR> --json number,title,body,additions,deletions,changedFiles,files,baseRefName,headRefName,url,state,mergedAt

# Full diff
gh pr diff <PR>

# Changed-files list
gh pr view <PR> --json files --jq '.files[].path' 
```

**Stop on a merged PR.** If `state` is `MERGED`, do not review it. Print `PR #<PR> was merged at <mergedAt> into <baseRefName> — not reviewing it. Say so explicitly if you want a review anyway.` and exit, before Step 2. A merged PR is merged whatever its base: one merged into a collective or stacked branch counts too. Review it only when the reviewer asked for it explicitly ("review it even though it's merged"); a bare PR number or URL is not such a request. In multi-PR mode, drop each merged PR from the set with the same line, and review the rest.

`gh pr diff` accepts neither `--stat` nor `--name-only` — both belong to `git diff`. The line-count totals come from the `additions` / `deletions` / `changedFiles` fields on `gh pr view --json` above, and the file list comes from that same call's `files` array. Verify any `gh` flag before writing it into this file: an invalid one fails loudly here, but the same mistake inside a `--jq` filter fails silently (see `posting-review.md`, *Validating that a line is in the diff*).

In **local mode**: use `git diff HEAD` and `git diff HEAD --name-only` instead. Infer purpose from branch name and commit messages.

**Derive `{size_verdict}` here — do not spend an agent on it.** The size thresholds in
`references/pr-discipline.md` are arithmetic over two numbers this call already returned:

```bash
total=$(( additions + deletions ))      # local mode: git diff HEAD --shortstat
# Target ≤200 · Acceptable ≤400 · Must split >400
```

Render it as a single line — `577 lines (+574/-3), 10 files — MUST_SPLIT` — and pass it to every
agent with the other PR facts. Computing it once is not only cheaper than a model doing `a + b`
per review; it is the only way the verdict cannot differ between two agents looking at one PR.
Judging whether an over-threshold diff earns the *mechanical-uniformity exception* is a real call,
and that stays with Agent A.

### Step 2: Make the PR's files readable (`{source_ref}`) — PR mode only

**Do this before launching any agent, including Phase 1.** Every agent needs to read the *full* versions of changed files, not just the diff hunks — the hunks hide the surrounding context that distinguishes a real finding from a misreading (helper methods, the rest of a class, what a refactor replaced).

The working copy is usually checked out on the default branch, which for a **stacked PR does not contain the changed files at all**. An agent that greps the working copy in that situation gets zero hits and silently concludes the code doesn't exist. Fetch the PR head into a local ref instead:

```bash
git fetch origin refs/pull/<PR>/head:refs/pr/<PR>
```

Pass `{source_ref} = refs/pr/<PR>` to **every** agent (Phase 1 and Phase 2) along with the read recipe:

```bash
git show refs/pr/<PR>:<path>                              # full file content at PR head
git grep -n <pattern> refs/pr/<PR> -- <pathspec>          # search the PR's tree
git show refs/pr/<PR> --stat                              # commits on the branch
```

A named ref is deliberate — `FETCH_HEAD` is overwritten by any concurrent fetch, and agents run in parallel.

**The ref belongs to the orchestrator.** Agents read it and never write it: no `git update-ref`, no fetch into it, no teardown. The Step 5 prompt says so. The rule still gets broken: in one measured run the ref was gone by the time the agents reported, and a later `git show refs/pr/<PR>:…` failed with "invalid object name". So check it again before every step that reads it after the agent wave — Step 6 and the Step 8 line check — and fetch it again when it is missing:

```bash
git rev-parse --verify -q refs/pr/<PR> >/dev/null || git fetch origin refs/pull/<PR>/head:refs/pr/<PR>
```

**In zsh, brace the variable before a colon.** `git show $ref:path` does not do what it says: zsh reads `:r` as a modifier, removes everything after the last `.` of `$ref`, and the command fails or reads the wrong object. Write `git show "${ref}:path"`. The same applies to every `$var:…` in this skill's recipes.

**Tear it down after Step 9** so the reviewer's repo is left as it was found — the ref and the Step 3 workspace together:

```bash
git update-ref -d refs/pr/<PR>
rm -rf "$work_dir"
```

Notes:

- Use `gh api "repos/{owner}/{repo}/contents/{path}?ref={sha}"` only as a fallback when the fetch fails (no push access to the fork, detached CI checkout). Never `curl raw.githubusercontent.com` — it returns an empty body on private repos instead of failing.
- In **local mode** there is no ref to fetch; `{source_ref}` is the working tree and agents read files directly.
- Do not `git checkout` the PR branch. The reviewer may have uncommitted work, and a checkout changes state you don't own.

### Step 3: Materialise the review workspace (`{work_dir}`)

Agents used to be told to fetch each changed file themselves. Seven agents over nine changed files is up to sixty-three `git show` calls for sixty-three copies of the same nine files, and those calls run serially *inside* each agent, so they land straight on the review's wall-clock. Fetch once here and pass the path.

```bash
work_dir=$(mktemp -d)
gh pr diff <PR> > "$work_dir/pr.diff"              # always, not only when the diff is large

mkdir -p "$work_dir/files"
gh pr view <PR> --json files --jq '.files[].path' | while read -r f; do
  mkdir -p "$work_dir/files/$(dirname "$f")"
  git show "{source_ref}:$f" > "$work_dir/files/$f" 2>/dev/null || rm -f "$work_dir/files/$f"
done
```

A file the PR **deletes** has no blob at the head ref. The `rm -f` leaves it absent rather than empty, so an agent reading it gets "no such file" instead of quietly concluding the file is now empty.

**In local mode** the changed files are already in the working tree, so `{work_dir}/files` *is* the working tree and only `pr.diff` is written, from `git diff HEAD`.

Pass `{work_dir}` to every agent. `{source_ref}` still goes too: the workspace holds only the **changed** files, and an agent legitimately needs the rest of the tree for prevalence probes and sibling comparisons.

**Tear it down after Step 9**, along with the ref — see the teardown in Step 2.

---

Phase 1 ends here. **Size is already decided — `{size_verdict}` from Step 1. Scope, and any size exception, are reviewed by Agent A in the single wave below, not in a separate pass.** They used to run first, behind a "continue anyway?" prompt; that gate cost a round of wall-clock on every review and never once stopped one, because a reviewer who asked for a review wants the findings either way. Discipline is still the most important feedback — Step 7 leads with it, and a FAIL is stated before anything else.

---

## Phase 2 — One parallel agent wave (up to 9 agents)

### Step 4: Gather project context

**Agent type.** Start every agent in this skill with `subagent_type: "code-review:reviewer"`: the rules loader (4a), the review wave (Step 5) and the rewrite pass (Step 7). Pass `model` on each call, as the steps say. This type has only `Read` and `Bash`, and loads neither `CLAUDE.md` nor the saved memory. That cuts an agent's start-up context from about 59k tokens to about 5k, so what an agent needs must be in its prompt or in `{work_dir}`.

If that type is not available, use `general-purpose` for all of them and list this under Obstacles Encountered: "Slim reviewer type unavailable, used general-purpose". Never drop an agent for this reason.

Step 4 is **four** parallel collection passes:

**4a. Project rules.** Use a Haiku agent to follow `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/project-rules-loading.md`. It collects every CLAUDE.md / AGENTS.md from the changed directories up to the repository root, follows their `@` imports, lists the configs that enforce the rules, and writes `{work_dir}/rules.md`. That file is `{rules}`. Pass its path to Agents A, 1, 2, 3, 5, 6, 7 and 8, and use it in Step 6.

**Check that `{work_dir}/rules.md` exists and is not empty before Step 5.** If it is missing, stop the review and say why: agents have no other copy of the rules, so they would judge the PR without them and nobody would notice. A project without rules still gets a file, with "No project rules found" in it.

**4b. Reviewer auto-memory (G5).** Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/reviewer-memory-loading.md` and follow the load procedure to produce a `{reviewer_rules}` block. Encoding rule: replace `/` with `-` in the current working directory, prepend `~/.claude/projects/`, then read the resulting directory's `MEMORY.md` and every linked memory file. Filter to `type ∈ {feedback, user}`. Pass `{reviewer_rules}` to Agents 1, 5, 8 in Step 5. If `MEMORY.md` does not exist, the block is empty.

**4c. Prior skill-authored reviews (G8b) — PR mode only.** Fetch existing reviews. The marker prefix is the stable identifier; the rest of the marker line may carry an optional SHA and memory mtime (added in v1.0.4):

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/reviews --paginate \
  --jq '.[] | select(.body | startswith("_This code review was made automatically by Krzysztof Trzos Code Review AI Skill")) | {id, body}'
```

If there is no match, `{prior_skill_findings}` is empty: go on to 4d. **If there is at least one, read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/prior-skill-reviews.md` now and follow it before 4d.** It holds:

- **Win 5**, the short-circuit. It ends the run when neither the head SHA nor the reviewer memory changed since that review. A second argument `--force` skips it: `/code-review:code-review <PR> --force`.
- The switch to a **delta re-review** when the author pushed after that review.
- The thread map (`comment_id -> {thread_id, resolved, outdated}`) that Steps 6 and 8 use, and `{prior_skill_findings}` for Agent 4.

**4d. Stacked-PR detection (S4).** Look at `baseRefName` from Step 1. If it is NOT in `{main, master, develop, production}`, this is a stacked PR. Pass `{base_ref}` and `{default_branch}` to Agent 3 so it can run `git log <default_branch>..<base_ref>` and surface conventions established in earlier stack PRs.

**4e. Verified repo facts (ground truth).** Compute a small block of measured facts **once**, here, and pass it to every agent as `{repo_facts}`.

Agents reason about "what the codebase does now" constantly — is this convention already established, did a sibling PR already fix this, does this helper exist. Left to discover it alone, each agent re-derives the same topology from `git log`, they burn tokens duplicating the work, and — because `git log` on a task branch lists sibling commits that are *not* on the default branch — they can reach **opposite conclusions from the same repo**. A finding's severity then turns on which agent the orchestrator happens to believe. Measuring once removes the ambiguity for all of them.

```bash
# 1. Merge base, and what landed on the default branch since the PR branched.
merge_base=$(git merge-base origin/{default_branch} {source_ref})
git log --oneline "$merge_base"..origin/{default_branch} | head -30

# 2. For every commit or branch an agent might mistake for landed work — the
#    siblings of a stacked/collective epic, anything the PR body references —
#    settle it by ancestry, never by `git log` membership:
git merge-base --is-ancestor <sha> origin/{default_branch} \
  && echo "<sha>: ON {default_branch}" || echo "<sha>: NOT on {default_branch}"

# 3. Where a PR merged is not where it appears to have merged:
gh pr view <PR> --json state,baseRefName,mergedAt

# 4. Existence of key symbols at BOTH refs — they differ, and the difference matters:
git grep -l "<Symbol>" {source_ref} -- <pathspec> || echo "<Symbol>: absent at PR head"
git grep -l "<Symbol>" origin/{default_branch} -- <pathspec> || echo "<Symbol>: absent on {default_branch}"
```

Seed the symbol probes from the names the diff introduces, renames, or calls into. Keep the block short — a dozen lines of measured fact, not a survey.

Emit it as `{repo_facts}` in this shape, and state plainly that these are measured, authoritative, and **override any agent's own inference**:

```
VERIFIED REPO FACTS (measured by the orchestrator — authoritative, do not re-derive):
- Default branch: master. PR merge base: 48e9a33 (14 commits behind origin/master).
- 1e4d33e43e8 ("validate platform keys", PR #28431): NOT on master — merged into
  task/BI-4821-collective-competitor-metrics. Do NOT treat it as landed precedent.
- PlatformMapper: EXISTS on origin/master, ABSENT at PR head. A grep of the PR tree
  alone will miss it.
```

**A collective/stacked epic is the case this exists for.** A child PR reports `state: MERGED` when it merged into the *collective* branch, not into the default branch, and every task branch in the epic then shows those commits in `git log` as though they were upstream. Treating one as landed precedent turns a merge-order question into a phantom MUST-grade regression. `baseRefName` on the merged PR is what reveals the real target.

If a fact cannot be measured, say so in the block (`unverified: …`) rather than omitting it — an agent that knows a thing is unknown will hedge; an agent that never hears about it will guess.

When an agent — or you, in a later step — needs the actual content of a file at the PR's head SHA (typical reasons: validating that a finding's `file:line` falls inside a diff hunk before posting an inline comment, mapping a diff-line offset back to a file-line number, or verifying a referenced symbol still exists), use `gh api`, not `curl https://raw.githubusercontent.com/...`. The raw-content host is only reachable for public repos when no auth is provided, so a `curl` against a private repo silently returns an empty body and the next step quietly fails. `gh api` carries the user's token and works on both public and private repos:

```bash
gh api "repos/{owner}/{repo}/contents/{path}?ref={sha}" --jq '.content' | base64 -d
```

The PR's head SHA comes from the API, not from `gh pr view` — there is no `headRefOid` JSON field:

```bash
gh api repos/{owner}/{repo}/pulls/{pr} --jq '.head.sha'
```

### Step 5: Launch all review agents in parallel

Launch all agents in a **single message** so they run concurrently, each with the agent type from Step 4. In multi-PR mode this is one wave **per review unit**, and units run two at a time (see `multi-pr-grouping.md` § Scheduling). **Model selection is per-agent** — see the table below. In **local mode**, skip Agent 4.

Pattern-checking agents that produce structured output run on **Haiku** (cheaper, fast, sufficient for rule-matching). Judgement-heavy agents that reason about design, intent, and DDD concepts run on **Sonnet**.

For each agent, the prompt follows this pattern:
```
Read your instructions from ${CLAUDE_PLUGIN_ROOT}/skills/code-review/agents/{agent-file}.md

{Any agent-specific context: rules, diff, PR number, etc.}

Reading the PR's files: every changed file is already on disk, in full, at
`{work_dir}/files/<path>`. Read them from there rather than fetching your own copy. The diff
is at `{work_dir}/pr.diff`. Do read the full versions and not only the hunks — the hunks hide
the surrounding context that separates a real finding from a misreading.

For anything outside the change set — a sibling file, a prevalence probe, the rest of the tree —
use `git show {source_ref}:<path>` and `git grep -n <pattern> {source_ref} -- <pathspec>`. The
working copy may not contain the PR's files at all on a stacked PR.

{repo_facts}

The facts above were measured by the orchestrator and are authoritative. Do not re-derive them,
and do not contradict them from your own reading of `git log` — a task branch's log lists sibling
commits that never reached the default branch. If your finding depends on a repo fact that is not
in that block, measure it (`git merge-base --is-ancestor`, `git grep` at an explicit ref) and
report the command and its output alongside the finding.

`{source_ref}` is read-only for you. Never run `git update-ref`, never fetch into it, never delete
it, and never delete `{work_dir}`. The orchestrator owns both and tears them down at the end.

Project rules: {work_dir}/rules.md (only for agents whose row lists `{rules}`). Read it before you
report a finding about naming, placement, structure or consistency, and follow section 8 of the
output contract.

{prior_review_brief}

Diff to review: {work_dir}/pr.diff
```

`{prior_review_brief}` is empty unless Step 4c routed to a delta re-review — `references/delta-re-review.md` defines it.

**Launch these agents simultaneously:**

Every agent additionally receives `{work_dir}` from Step 3, `{source_ref}` from Step 2 and `{repo_facts}` from Step 4e.

| Agent | File | Model | Needs | Notes |
|-------|------|-------|-------|-------|
| Agent A | `agents/scope-analysis.md` | **Haiku** | PR title, description, file list, diff, `{size_verdict}`, `{rules}` | Scope verdict, plus the size exception. Was a separate Phase 1 pass |
| Agent 1 | `agents/project-rules.md` | Sonnet | `{rules}` + `{reviewer_rules}` + diff | Checks compliance; the others only avoid contradicting `{rules}` |
| Agent 2 | `agents/bug-smell-scan.md` | Sonnet | diff + `{rules}` | |
| Agent 3 | `agents/historical-context.md` | **Haiku** | file list + `{base_ref}` + `{default_branch}` + `{rules}` | Git log/blame summarisation, stacked-PR aware |
| Agent 4 | `agents/previous-comments.md` | **Haiku** | PR number, repo, `{prior_skill_findings}` | **PR mode only** — skip entirely when the PR has zero reviews and zero comments; it has nothing to parse |
| Agent 5 | `agents/code-documentation.md` | Sonnet | diff + `{rules}` + `{reviewer_rules}` | |
| Agent 6 | `agents/tactical-ddd.md` | Sonnet | diff + `{rules}` | Reads its own references (on-demand) |
| Agent 7 | `agents/strategic-ddd.md` | Sonnet | diff + `{rules}` + `{reviewer_rules}` | Reads its own references (on-demand) |
| Agent 8 | `agents/jazi-craftsmanship.md` | Sonnet | diff + `{rules}` + `{reviewer_rules}` | Reads its own references |

#### Which agents to launch

Launch every agent whose subject matter is actually present in the diff. **Turn one off only when you are certain it has nothing to read** — not when you suspect it will find little.

The bar is "certain", and it is deliberately high, because a skipped agent leaves no visible gap. An agent that runs and finds nothing tells you so; an agent that never ran is indistinguishable from one that found nothing, and you will never learn which it was. Measured behaviour supports this: on a diff with no history to mine, Agent 3 ran and honestly reported nothing notable rather than inventing a finding. Idle agents do not produce noise, so trimming the roster buys cost, not quality.

It costs quality in one specific way, so weigh it: the certainty gate holds findings scored 40-79 and lets independent agreement between agents lift them over the bar. Every agent you drop is one fewer chance for a true-but-unconfirmed finding to be corroborated, and it is silently binned instead.

Certain, so skip:

- **Agents 6 and 7** (tactical and strategic DDD) when the diff contains no application source code — documentation, prompts, Markdown, configuration, lock files. They read for domain models and module boundaries; prose has neither.
- **Agent 4** (previous comments) when the PR has zero reviews and zero comments, or in local mode. There is nothing to parse.
- **Agent 3** (historical context) when every changed file is new in this PR. There is no history behind a file that did not exist.

Not certain, so launch: anything else. A small diff, an unfamiliar language, a file type you have not seen the agent handle before - none of those are certainty, they are a guess.

**Record every skip.** List the agents you did not launch, and why, in the Step 7 preview under Review Scope. An undeclared skip is the failure this rule exists to prevent.

Agents A, B, 3 and 4 run on **Haiku** — see their respective files.

The `{reviewer_rules}` block is the output of Step 4b. Always pass it to the agents listed above, even when empty — agents check for content and skip the section if blank.

**When a `{reviewer_rules}` entry states a checkable fact, say so in the prompt.** A memory body that asserts something about the codebase ("these dirs are excluded from coverage", "the team removes X") gives the agent a premise it can verify. Instruct the agent to verify it and report the measurement alongside the finding — that measurement is what Section C-bis consumes in Step 6. Without it the orchestrator has to re-derive the check itself.

---

## Phase 3 — Aggregate & Present

### Step 6: Aggregate, classify, and filter

Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/consolidation-rules.md` and apply the run order it specifies. Check first that `refs/pr/<PR>` still exists and fetch it again if not (Step 2) — the evidence replay below reads it. The high-level sequence:

1. Collect all findings from all agents. **A scope FAIL becomes a finding.** When Agent A returns `SCOPE_PASS: false`, add one `[Must]` general finding whose problem names the extra reasons for change and whose suggested fix is Agent A's `SUGGESTED_SPLITS`. Its signature is `scope:split`. Give it `certainty: 100` and the general bucket. In a group unit, add one per failing PR with `prs: [N]`, and never merge them. Size is not posted at all.
1b. **Evidence replay.** Gather every finding's `evidence.command` (see `references/agent-output-contract.md` § 5) into **one** shell batch and run it. Compare each result against the claimed `output`:
   - **Matches** → the finding's factual core is confirmed. Do not re-derive it later.
   - **Differs** → strip the claim to unverified and measure it yourself before classifying.
   - **Empty, where output was claimed** → the citation was never run. Drop the finding and note it in Obstacles.
   - **`evidence: interpretive`** → nothing to replay. Carry it forward untouched; a judgement is not weaker than a measurement, it just answers a different question.

   Run this before the certainty gate, so a fabricated citation cannot be lifted over the bar by convergence in sub-step 5. One batch, not one call per finding — the saving is that verification stops being a serial reasoning loop over each claim.
2. **Gate on certainty (two-stage)** — `certainty` is "is this observation factually true of the code", NOT "does it matter" — see Section E of `consolidation-rules.md`. Drop findings below 40; **hold** 40–79 in a pending set rather than discarding them, because independent cross-agent agreement in sub-step 5 can lift them over the bar; pass 80+ straight through. A finding that is definitely present but arguably harmless clears this gate and is settled by classification instead. Findings carrying only a legacy `confidence` field are treated as `certainty = confidence`.
3. **Default missing classifications** — derive from `materiality`: MUST for high, OPTIONAL for medium, QUESTION for low. No finding leaves Step 6 unclassified.
4. **Same-agent dedup** — within one agent's output, merge findings whose `(file, line)` AND `pattern` match.
5. **Cross-agent dedup with disagreement handling (G7 + G4-pre + G4)** — see Section A of `consolidation-rules.md`. Two findings dedup when location matches AND descriptions share Jaccard similarity ≥ 0.5 on token bigrams AND pattern matches. Then split disagreements by kind: a **factual** dispute (agents assert incompatible things about the repo) is settled by measuring it yourself per **G4-pre** and classifying once from the fact, with the measurement carried into the posted body — weakest-wins must not arbitrate a question that has a right answer. Only a genuine **severity** dispute falls through to G4: pick the weakest (QUESTION beats OPTIONAL beats MUST) and annotate the finding with the disagreement (shown only in the local preview). **Independent agreement raises `certainty`** — see Section A's convergence rule; three agents arriving at the same observation separately is evidence, not noise.
5b. **Multi-PR group unit only — attribute and split per PR.** Run step 5b of `multi-pr-grouping.md` § Step 6: blame decides which PR owns a stacked line, cross-PR findings get one copy per involved PR, and sub-steps 6–12 then run **per PR**.
6. **Pattern consolidation (G1)** — see Section B of `consolidation-rules.md`. Group remaining findings by `(pattern, classification)`. For any group with size ≥ 2 whose `suggested_fix` shapes are identical modulo identifier substitution, merge into a single finding anchored at the lowest (file, line). The merged body lists every location.
6b. **Rule conflict check (G10)** — see Section B-bis of `consolidation-rules.md`. Check every finding that asks for a rename, a move, a new structure or consistency with other files against `{rules}` and the configs it lists. Drop a suggestion that would break a rule, and never count baselined files as precedent.
7. **Prevalence calibration (G3)** — see Section C of `consolidation-rules.md`. For every finding with `pattern_kind: "convention"`, run a codebase-prevalence probe via `grep` against a structurally-similar file glob. Reclassify: ≥0.8 keep MUST, 0.5–0.8 downgrade to Optional, <0.5 drop. Skip the probe for `pattern_kind ∈ {bug, project-rule, memory}`.
7b. **Memory-premise verification (G9)** — see Section C-bis of `consolidation-rules.md`. For every finding with `pattern_kind: "memory"` whose rule body asserts a **falsifiable claim about the codebase**, verify that claim before allowing `[Must]`. If the premise is false, downgrade to `[Optional]`, state both the rule and the contradicting measurement in the body, and raise a memory-correction candidate in Step 9. Memory rules that assert only a preference (no factual premise) are unaffected and keep their prevalence bypass.
8. **Match existing PR review comments** (PR mode only). Fetch existing inline comments via `gh api repos/{owner}/{repo}/pulls/{pr}/comments`. For each remaining finding, check whether an existing comment already points at the same `file:line` and makes the same essential point. When it matches, **remove the finding from the Required / Suggestions / Questions buckets** and place it instead in a new **Existing Threads** bucket, recording:
   - The original comment ID (you'll need it to react/reply)
   - Stance: `react` if your point is identical to the existing comment, `reply` if you have something to add.
   - For `reply`: the body text you'd post inside the thread — keep it short, only what's actually additive.
9. **Match prior skill-authored artefacts (G8b)** — see Section D of `consolidation-rules.md`. Matching is **by rule (normalised signature), not by file:line**, so the same rule on a different file is recognised as related work. Using the `{prior_skill_findings}` from Step 4c, each candidate maps to one of four actions:
   - **Same file, prior thread open** → 👍 react on the prior comment.
   - **Different file, prior thread open** → threaded reply on the oldest matching prior comment with a cross-file rollup listing the new locations.
   - **Only resolved priors match** → keep as a fresh inline finding (the rule was addressed for the old locations; this is new ground).
   - **General finding already raised** → in a prior body (before v1.10.0): drop it. As a prior comment: 👍 react when its thread is open, drop it when resolved.

   Classification escalation (e.g., prior was `[Optional]`, candidate is `[Must]`) flips Case 1 (react) into Case 2 (reply with an escalation note).

   Two more rules from Section D apply before any of those cases:
   - **Outdated prior thread + blocking candidate** → a `[Must]` or `[Question]` never goes into an outdated thread, because GitHub folds those away. It becomes a fresh inline finding on the current line, with one line pointing at the earlier thread.
   - **The author followed our own earlier suggestion** → a candidate that would undo or redo a change the author made because a prior skill comment asked for it is dropped, unless the result is factually wrong. A different preference is not enough. If it is kept, the comment says plainly that it corrects our earlier suggestion.
10. Collect positive observations from Agent 8.
11. **Collect Obstacles Encountered** from every agent's output. Deduplicate identical entries and keep them verbatim. Drop entries that say "None".
12. Group by classification (MUST → OPTIONAL → QUESTION) and within each, sort by `certainty` descending.

Each finding leaving Step 6 has the shape described at the bottom of `references/consolidation-rules.md`.

### Step 7: Present findings

Before rendering the local preview, run two pre-passes:

**Pre-pass 7A — Shape each body into a readable comment (S5, batched).** Skip it only when there are no findings. Otherwise read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/comment-shaping.md` and follow it. One batched Haiku call splits each finding's `body` into `problem` and `why`; you then validate that no evidence was dropped. Keep the original as `body_raw`.

**Pre-pass 7B — Self-review check (S2).** If `gh api user --jq '.login'` equals the PR author's login AND the computed verdict is `APPROVE`, prepend this banner to the local preview:

```
⚠️ Self-review detected — GitHub blocks self-approval; posting will fall back to event=COMMENT.
```

Now read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/preview-template.md` and render the local preview in that shape. Fill every section it requires. Review Scope, with each skipped agent and the reason, is never omitted.

**In PR mode**: compute the planned review event using the rule in Step 8 (`REQUEST_CHANGES` if any MUST or Question, otherwise `APPROVE`) and state it explicitly. The computed event then decides **how** the review reaches GitHub — the reviewer is not asked to confirm:

- **`APPROVE`** → **post it yourself, immediately**, using the split format in Step 8. A clean review carries nothing for the reviewer to weigh, so stopping to ask buys nothing. Print the resulting `html_url` and continue to Step 9.
- **anything else** (`REQUEST_CHANGES`, `COMMENT`) → **do not submit.** Create the review as a **pending draft** (`posting-review.md`, *Submitting a pending draft*) and hand it back for checking:

  ```
  Drafted as PENDING — {n} inline comments, {m} thread replies, planned status {event}: {reason it is not APPROVE}.
  Nobody can see it until you submit it: https://github.com/{owner}/{repo}/pull/{pr}/files
  After you submit: {k} reactions to post, {j} threads to resolve — or ask me to submit it and I'll do both.
  ```

  Omit the last line when both counts are 0.

  A pending review is private to its author, so the reviewer reads it on the PR, edits or deletes individual comments there, and submits it with whatever event they settle on.

**Exception — publish immediately.** If the reviewer said up front to publish regardless ("review it and post it", "publish straight away", "don't draft it"), skip the draft and submit with the computed event, whatever it is. Only an explicit instruction counts — silence means draft.

**The interactive gate is still available on request.** If the reviewer asks to see it first ("show me before posting", "let me edit it"), present the preview and ask **"Post this review with status `{event}`? (yes/no/edit)"**
- **yes** → Post using the split format described in Step 8.
- **no** → Stop.
- **edit** → Let the user modify the local output, then post using the split format in Step 8. The `edit` flow MUST collect, for each Question, the reviewer's `k / r / d` choice (Questions marked `r` are dropped from posting and their reasoning is held for Step 9 memory write-back). Recompute the event after edits, since adding or removing MUSTs/Questions flips the verdict.

**In Local mode**: ask **"Would you like me to help fix any of these issues?"**

### Step 8: Post the review (PR mode)

**Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/posting-review.md` now, before you build any payload.** It holds the exact body and comment templates, the diff-line validation, the anchors for general findings, the API calls for a submitted review and for a pending draft, and the error handling.

**If the reviewer later asks to submit or publish a draft**, with or without their own changes, read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/submitting-a-draft.md` and follow it.

#### Choosing the review event

Pick the `event` value based on what's being posted, after the inline/general bucketing in the previous steps:

- **`REQUEST_CHANGES`** — the review contains at least one **[Must]** or **[Question]**, anywhere (inline or general findings). Either category signals the PR isn't ready: a `[Must]` blocks merge, and a `[Question]` means the reviewer needs an answer before they can sign off.
- **`APPROVE`** — there are zero MUSTs and zero Questions across both buckets. Optionals alone are not blocking, so an otherwise-clean review with only suggestions is an approval.
- **`COMMENT`** — only used as a manual escape hatch when the user picks `edit` and explicitly asks to leave the review unsigned. Don't pick this automatically.

Compute this **after** validation/demotion, not before, since a MUST that gets moved to the general bucket (because its line isn't in the diff) still counts toward `REQUEST_CHANGES`.

GitHub forbids self-approving your own PR. If the `gh` user is the PR author and you computed `APPROVE`, the POST will return 422; in that case, retry with `event: COMMENT` and tell the user the review was posted unsigned because GitHub blocks self-approval. Post it rather than drafting it — the draft route exists for reviews the reviewer has to weigh, and this one was computed clean; only the signature is missing.

---

### Step 9: Memory write-back (S3)

After Step 8 posts successfully, compare the **local preview findings** (from Step 7) with the **posted findings**. Anywhere the reviewer made a judgment call worth remembering, offer to save a memory entry.

The two sets differ in two situations. The first is the interactive gate, where the reviewer edits before posting. The second is the draft route, but only later: the reviewer deletes or changes comments on GitHub, changes the event, or tells you what to drop, and then asks you to submit. `submitting-a-draft.md` compares the draft as created with what is left and hands those differences to this step. On the auto-approve route nothing was corrected. A draft the reviewer submits on their own, outside this session, can't be compared. With no differences there are no candidates, so Step 9 produces nothing and says nothing; do not invent signals to fill it.

A reviewer's instruction about **how the skill posts** ("never write a section like that", "react instead of replying") is also a signal. Save it as a feedback memory like the others, and say in the prompt that it belongs in the skill itself if it should hold in every repository.

Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/reviewer-memory-loading.md` § S3 for the signals worth saving, the question to ask for each one (default `no`), and the file format. A failed memory premise (G9) matters most: it is the only signal that fixes a rule instead of adding one, so raise it whenever Section C-bis downgraded a finding.

Default `no`. On yes (or yes-after-edit), write the file to `~/.claude/projects/<encoded_cwd>/memory/feedback_<slug>.md` and append the index line to `MEMORY.md`. Format per `reviewer-memory-loading.md` § Write-back file template.

Memory write-back is **optional** — skipping it doesn't break anything; the reviewer just won't get auto-applied rules on future runs.

---

## Re-review mode (S6)

Triggered when the user runs `/code-review:code-review <PR> --since-last-review` or types something like "re-review thread N" or "re-review this PR's open threads", and when Win 5 (Step 4c) finds author replies on an unchanged PR. Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/re-review-mode.md` and follow it instead of Phases 1 and 2.

---

## Important Rules

- **Never review a merged PR unasked.** Step 1 stops on `state: MERGED`, whatever the base branch. Only an explicit request from the reviewer overrides it.
- **Auto-post a clean approval; draft everything else.** A computed `APPROVE` is posted without asking. Any other event is created as a `PENDING` draft for the reviewer to check and submit — never submitted on their behalf, unless they explicitly asked for immediate publication.
- **Classify every finding.** [Must] / [Optional] / [Question]. Never leave a finding unclassified.
- **Explain WHY for MUST findings.** Every required change needs a reason and a concrete code alternative.
- **Acknowledge good work.** Positive observations matter.
- **Be specific.** Every finding must reference a file and line.
- **Be honest about certainty.** Don't inflate scores. If unsure, score lower. Never raise `certainty` to squeeze a finding past the gate — if it doesn't clear 80, it doesn't post.
- **Respect the 80% threshold.** Don't include findings you aren't sure are factually present. But score `certainty` on *presence*, not on *importance* — a definitely-present nitpick is high-certainty and low-materiality, which makes it an `[Optional]`, not a dropped finding.
- **A reviewer-memory rule is evidence, not proof.** When a memory rule's stated justification is checkable, check it. If the codebase contradicts it, say so plainly in the finding, drop to `[Optional]`, and offer to correct the memory in Step 9 — do not post a `[Must]` built on a false premise, and do not silently discard the rule either.
- **Deduplicate across agents.** Same issue from multiple agents → keep the most detailed, note agreement.
- **Agents disagreeing about a fact is a measurement task, not a voting task.** When two agents assert incompatible things about the repo — a convention is already established, a sibling PR already landed, a symbol exists — go and measure it (`git merge-base --is-ancestor`, `git grep` at an explicit ref, `gh pr view --json baseRefName`), then classify once from the result and put the measurement in the finding. Never let the weakest-wins tiebreak stand in for an answer you could have looked up.
- **Your own measurement is not exempt.** Authoritative *to the agents* is not the same as correct. When yours contradicts a command-backed finding, re-derive it another way before dismissing it — a perfectly clean result is the likeliest to be measuring the wrong thing. See G4-pre in `references/consolidation-rules.md`.
- **Group by ticket, post per PR.** Several requested PRs that share a Work Item / ticket are reviewed in one wave, but each one gets its own findings, discipline verdict, event and review. Sizes are never summed (`multi-pr-grouping.md`).
- **PR discipline comes first.** Scope/size violations are the most important feedback.
- **Don't nitpick style** if the project has a formatter/linter (ECS, PHP-CS-Fixer).
- **State review scope** when not reviewing everything: "Checked only Deptrac files."
- **Surface obstacles, don't hide them.** If a subagent reported a setup issue or workaround, it goes in the "Obstacles Encountered" section so follow-up work doesn't pay the same cost twice.
- **Inline comments belong on lines.** When posting to GitHub, every finding that points at a real file:line in the diff goes as an inline review comment on that line, not in the top-level body. Genuinely PR-level findings are comments too, each on its own fallback anchor. The top-level body holds only the auto-generation notice and the Summary with Reasons for change found (Step 8). Reviewers should see each finding next to the code it's about, not as a wall of file references.
- **Confirmations belong in the thread they're confirming.** When another reviewer (Copilot, a teammate) or an earlier run of this skill has already raised the same point, react with 👍 on that comment if you have nothing to add, or post a short reply inside the thread if there is missing context. Never re-flag it as a new inline finding, and never collect confirmations under a "Confirming existing review threads" heading in the top-level body — there is no exception, not for drafts and not for harness denials (Step 8).
- **Never hide a blocking point in an outdated thread.** GitHub folds outdated threads away. A `[Must]` or `[Question]` that follows up on one gets a fresh inline comment on the current line.
- **Don't argue with your own earlier advice.** If the author changed the code because a prior skill comment asked them to, don't ask them to change it back over a preference. Raise it only when the result is wrong, and then say it corrects our earlier suggestion.
