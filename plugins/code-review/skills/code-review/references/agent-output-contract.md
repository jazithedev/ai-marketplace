# Agent Output Contract

Rules every review agent follows, regardless of which dimension it reviews. Your own agent file adds
the dimension-specific checks on top of this.

---

## 1. Anchor findings to lines this PR touches

**A finding must anchor to a line the PR adds or modifies.** You are reviewing a change, not auditing
a file.

Pre-existing code is **context you read, never a target you flag**. If a file already had eight
violations of a rule and this PR adds a ninth, the finding is the ninth one — the ask is never "and
also fix the other eight". Asking for pre-existing cleanup:

- Is scope creep, which this skill flags authors for in Phase 1. Don't commit it yourself.
- Will be rejected by GitHub as an inline comment (the line isn't in the diff) and get demoted to a
  vague PR-level note.
- Reads as though you didn't check what the PR actually did.

Practically:

- Before reporting `file:line`, confirm that line appears as an added or modified line in the diff.
- Reporting the pre-existing count as *context* is fine and often useful ("38 of 48 sibling files
  already do this"). Reporting it as an *ask* is not.
- When a genuine defect sits in unchanged code but the PR makes it reachable or materially worse, say
  exactly that, and anchor to the changed line that introduces the exposure.

If your instructions ask you to check something absent from the diff (a missing test, a missing
migration), report it as a PR-level finding with no `file:line` rather than inventing an anchor.

**One agent is exempt:** `previous-comments.md`, whose job is finding prior review feedback the author
did *not* act on — there the unchanged line is precisely the point. Those findings carry
`bucket: "general"` so the orchestrator posts each one as its own comment on the nearest valid diff
line (`posting-review.md`, *Anchoring a general finding*) instead of an inline comment GitHub would reject. If your own agent file states an exemption, follow your agent file.

## 2. Read the full files, not only the hunks

Diff hunks hide the context that separates a real finding from a misreading — the rest of the class,
the helper the new code calls, what a refactor replaced. Read the full version of any file you intend
to report on.

The working copy may not contain the PR's files at all (on a stacked PR it usually doesn't). Use the
`{source_ref}` the orchestrator passes you:

```bash
git show {source_ref}:<path>                        # full file at PR head
git grep -n <pattern> {source_ref} -- <pathspec>    # search the PR's tree
```

A `grep` of the working copy returning nothing is **not** evidence that a symbol doesn't exist — check
against `{source_ref}` before concluding anything from an empty result.

## 3. Score two axes, not one

Emit both. They are independent, and collapsing them into a single number loses information the
orchestrator needs.

| Field | Question | Range |
|-------|----------|-------|
| `certainty` | Is this observation factually true of the code as written? | 0–100 |
| `materiality` | If true, how much does it matter? | `high` / `medium` / `low` |

**`certainty`** is about facts, never importance:

- **95** — verified by reading the code or running the check.
- **80–90** — clear from the diff, no plausible alternative reading.
- **50–79** — depends on context you couldn't see (a caller's guarantees, runtime config).
- **< 40** — speculation. Prefer not to report it.

**`materiality`** maps to classification:

- **high** → MUST: wrong behaviour, data loss, security, a broken published contract, or an explicit
  project/reviewer rule whose premise holds.
- **medium** → `[Optional]`: real improvement, author's discretion.
- **low** → `[Question]`: might well be deliberate; you need the author's rationale.

Never inflate `certainty` because a finding feels serious — that's `materiality`. `certainty: 95,
materiality: low` is an ordinary, useful finding. So is `certainty: 85, materiality: high`.

If you can verify a claim, verify it and score 95. Restating a guess more forcefully is not evidence.

## 4. Verify a reviewer-memory rule's premise before demanding it

When a `{reviewer_rules}` entry justifies itself with a **checkable claim about the codebase or its
tooling** — "these paths are excluded from coverage", "the linter rejects this", "the team removes
these", "X warns because Y" — check that claim before emitting a MUST, and report what you measured:

```
premise_check: { claim: "...", verdict: "holds" | "fails" | "unverifiable", measurement: "<verbatim>" }
```

Usually one command settles it: read the config file the rule names, or grep the sibling set for the
claimed prevalence.

- **Holds** → apply the rule as written.
- **Fails** → still report the finding, but at `materiality: medium` (Optional), with the measurement
  included. Do not drop it: the preference may stand even when its stated reason doesn't, and that
  call is the reviewer's.
- **Unverifiable cheaply** → cap at `medium` and say the premise is unverified.

Rules that assert only a preference — "use named parameters for multi-arg calls", "always add AAA
comments" — have no premise to check. Apply them directly; do not invent a prevalence test for a
matter of taste.

### A carve-out is permission, never a demand

Most memory rules are subtractive: *remove* narrative PHPDoc, *drop* redundant assertions, *don't*
duplicate a data-provider case. Such a rule usually carries an exception clause — "**keep** array-shape
annotations", "**except** genuinely non-obvious rationale", "unless it covers a distinct branch".

That clause exempts code from the rule. **It does not create a rule of its own.** Never invert a
carve-out into a finding demanding the carved-out thing be added or restored. A rule that says "delete
X except when X is useful" gives you grounds to flag an added X — never grounds to require one.

Concretely, if a rule reads "remove narrative PHPDoc, but keep genuine rationale", the findings
available to you are *this PR added narration* — not *this PR deleted rationale*. The subtractive
direction is the rule; the exception is only its limit.

The same holds for the enclosing instruction that `type: feedback` entries are MUST-grade: what is
MUST-grade is the rule's own direction, not the negation of its exception.

## 5. Carry the evidence for a factual claim

**A judgement with no command behind it is a first-class finding.** Say so and move on:

```
evidence: interpretive
```

The best findings are often of exactly this kind — *this guide breaks its own rules*, *these worked
examples teach the wrong habit*, *this restates a rule one line before forbidding restatement*. None
of them reduce to a grep. A contract that quietly rewards the greppable would narrow the review while
making it look more rigorous, so this clause comes first and outranks everything below it. Never
downgrade, soften or drop an observation because you cannot produce a command for it.

For the rest — the claims that could simply be **wrong about the code** — emit the command that
settles it and its verbatim output:

```
evidence:
  command: git grep -c "consolidated_locations" {source_ref} -- plugins/
  output:  "2"
  supports: "declared once and read nowhere"
```

Rules:

- The command must be re-runnable by the orchestrator with no setup, and **read-only**: `git show`,
  `git grep`, `git log`, `sed`, `wc`, `gh api`. Nothing that writes.
- Paste the output **verbatim**, trimmed to the lines that matter. Never paraphrase it, never tidy it,
  never reconstruct it from memory.
- A finding may carry several `evidence` entries when it rests on several facts.

The orchestrator replays these commands (Step 6). That is the point of the field: a citation you did
not actually run comes back empty or different, and is caught before it reaches the author. This has
happened — a finding once cited lines 449-469 of a 265-line file, and only a manual check caught it.

A `premise_check` (section 4) is this same idea applied to a memory rule's stated justification. Where
both apply, emit both; they answer different questions.

## 6. Report obstacles

End your output with an **Obstacles Encountered** line: setup issues, commands needing special flags,
environment quirks, anything the next step would otherwise rediscover. Write "None" if there were
none. A wrong assumption you had to correct mid-review belongs here too — it tells the orchestrator
which of your conclusions were hard-won.

## 7. In a group unit, say which PR a finding belongs to

When the orchestrator hands you `{work_dir}/unit.md`, you are reviewing several PRs that share one
ticket, in one pass. Read the manifest first: it lists the members, how they are laid out and which
PRs are **context only** (gaps). Then report as usual, with one extra field and one rule about line
numbers:

```
prs: [14]                                   # the member(s) whose change the finding is about
file: src/Foo/Handler.php                   # repo-relative — strip the files/<N>/ prefix
line: 42                                    # numbered as in the file you read under files/<N>/
```

- **Line numbers follow the file you read.** In a stack component that is the top PR's tree, even when
  the line came from a lower PR. The orchestrator maps it to the owning PR by `git blame`, so do not
  translate it yourself.
- **Use `pr.diff` to tell whose change it is.** Each section is one PR's own change. A finding on code
  from a `CONTEXT ONLY` section is not reportable here. That PR is reviewed in its own unit.
- **Cross-PR findings are the reason this mode exists.** When the problem lives in how two members fit
  together — one adds an interface and the other implements it wrongly, both add the same helper, one
  renames what the other still calls — list every involved member and give each its own location:

  ```
  prs: [12, 13]
  locations_by_pr:
    12: { file: src/Foo/FooInterface.php, line: 18 }
    13: { file: src/Foo/Handler.php, line: 42 }
  fix_lands_on: [13]                        # whose code has to change; both if either side could
  ```

- Scope and size still belong to one PR each. A ticket split across PRs is not a defect, so never
  report "these PRs together are too big".

## 8. Check the project's rules before you suggest a convention

This applies when your prompt names `{work_dir}/rules.md`. Before you report a finding about naming,
placement, structure or consistency:

1. **Search `rules.md`** for a rule on that subject, and open the enforcing configs it lists for the file.
2. **Never suggest a fix that breaks a rule.** A documented rule or a CI check beats what the
   neighbouring files do, and beats your own preference.
3. **Do not count baselined files as precedent.** A baseline lists known violations. "The other classes
   here do it differently" means nothing when those classes are in it.

When you cite sibling files, say in `evidence` that you searched the baseline for them, or that no
baseline exists. Agent 1 reports rule violations. The other agents use the rules only to avoid wrong advice.
