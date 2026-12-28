# Local Preview Template

Read this in Step 7, after both pre-passes. Render the preview in this shape. Keep every extra section that `delta-re-review.md` or `multi-pr-grouping.md` adds.

```
## Code Review Results

{self-review banner from pre-pass 7B, if any}

{discipline banner — when Agent A returned FAIL, or `{size_verdict}` is MUST_SPLIT with no
 exception, state it here, before anything else:
 "⚠️ Scope: FAIL — {reason}" / "⚠️ Size: FAIL — {size_verdict}", plus the suggested
 splits. Discipline is the most important feedback, so it leads. It no longer gates the review.}

### Review Scope
- Agents launched: {list}
- Agents skipped: {agent — the certainty that justified it}, or "none"

*(Never omit this section. An undeclared skip is indistinguishable from an agent that found nothing.)*

### Summary Table (S7)
| Severity    | Count | Pattern                                             |
|-------------|-------|-----------------------------------------------------|
| 🔴 [Must]     | {n}   | {pattern1 (locations), pattern2 (locations), ...}   |
| 🟡 [Optional] | {n}   | {pattern1, pattern2, ...}                           |
| 🔵 [Question] | {n}   | {pattern1, pattern2, ...}                           |

*(Omit rows with count 0. Omit the whole table when zero findings posted.)*

_Within **Required Changes**, **Suggestions**, and **Questions**, separate consecutive items with a blank line so the developer can scan findings one at a time before approving the post._

_`{subject}` below is the finding's `description`. It exists only in this preview, so the reviewer can triage a long list one line per finding. The posted comments have no subject line (Step 8)._

### Reasons for change found
- {Agent A's `REASONS_FOR_CHANGE`, one sentence per item — posted as is in the Summary (Step 8)}

### PR Discipline
{Agent A scope verdict and `{size_verdict}` from Step 1 — note the exception when Agent A granted
one — with any suggested splits. Preview only: Step 8 posts no size, and a scope FAIL as a finding}

### Positive Observations
- {things done well, from Agent 8. Omit section if none. Preview only, never posted}

### Required Changes ({count})
Items that must be addressed before merge.

- [{certainty}%] [Must] **{file}:{line}** — {subject}
  {problem — 1–3 sentences}
  **Suggested fix:** {concrete code alternative}
  **Locations:** {from `consolidated_locations`, only when G1 merged this finding}
  *(Why: {first sentence of `why`, or "—" when `why` is null})*
  *(Pattern: {name}, Agents: {which agents agreed}{disagreement annotation if any})*

### Suggestions ({count})
Non-blocking improvements — author's discretion.

- [{certainty}%] [Optional] **{file}:{line}** — {subject}
  {problem — 1–3 sentences}
  **Suggested fix:** {concrete alternative, when there is one}
  *(Pattern: {name})*

### Questions ({count})
Clarification needed from the author. **For each Question, the reviewer can choose:**
  - `[k]` keep — post to author as a question (default)
  - `[r]` resolve in-place with own answer — won't be posted; offered for memory write-back in Step 9
  - `[d]` drop entirely

- [{certainty}%] [Question] **{file}:{line}** — {subject}
  {what is unclear — 1–3 sentences}
  *(Pattern: {name})*
  > [k] keep / [r] resolve / [d] drop

### Confirmations of Existing Threads ({count})
Findings that overlap with existing reviewer comments — handled as reactions or threaded replies, not new findings. Omit this section if empty.

- 👍 react on comment {comment_id} (`{file}:{line}`) — {one-line reason}
- 💬 reply to comment {comment_id} (`{file}:{line}`):
  > {planned reply body, indented as a quote so the user can read what would be posted}

### DDD Assessment
#### Tactical ({count} MUST / {count} Optional)
#### Strategic ({count} MUST / {count} Optional)

### Project Rules Compliance
- {violations or "All checks passed"}

### Historical Context
- {relevant findings or "Nothing notable"}
- {stack-context findings from S4, if any — e.g., "Convention X was established in PR 2/4 of the stack and is followed correctly here"}

### Obstacles Encountered
Issues the review agents hit while doing their work — surfaced so the next step doesn't rediscover them.

- {obstacle 1, verbatim from the agent}
- {obstacle 2, verbatim from the agent}

*(Omit this section entirely if no agent reported any obstacles.)*

### Summary
{1-2 sentences: X required changes, Y suggestions, Z questions}
```
