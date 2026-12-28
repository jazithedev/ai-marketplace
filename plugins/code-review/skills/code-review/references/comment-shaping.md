# Shaping Comment Bodies (Pre-pass 7A)

Read this in Step 7, before rendering the preview, whenever Step 6 left at least one finding.

Read `${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/comment-style.md` before running this pass. Agents hand you a finding as one block of argument, which is the right shape for an agent and the wrong shape for a reader. This pass turns each one into the four parts the reader actually uses, and rewrites the prose so a developer whose first language is not English understands it on one pass.

For each finding:
- If G1 appended a `Locations to fix:` list to `body`, **remove it before splitting**. It is an instruction, not an argument, and it renders outside the fold from the finding's `consolidated_locations` array. Left in `body` it would be folded away, which `comment-style.md` § 2 forbids.
- Split the remaining `body` into **`problem`** and **`why`**. `comment-style.md` § 2 sets what belongs in each and how long the problem may run; it is the only place those limits are written, so they cannot drift from the guide.
- Rewrite both under the plain-English rules in `comment-style.md` § 3.
- Return `suggested_fix` as well. Keep it as code wherever code says it, and compress a block over 10 lines with `// …`. It renders outside the fold, so its length is what the reader pays.
- Set `why` to `null` when it would only restate the problem or the fix. An empty fold is worse than no fold.
- The posted comment has no subject line. The finding's `description` is passed in as `subject` only as a guide: the first sentence of `problem` must state that same finding (a `[Question]`: ask the question), because the badge is followed directly by it. Nothing may be dropped on the grounds that the subject already says it — the author never sees the subject.

**This pass restructures; it does not compress.** Every file path, identifier, number, measurement and quoted string in the input body must still appear in the output, most of it inside `why`. Do not compress bodies by a percentage. That deletes exactly the evidence an author needs when they push back on a finding. The reading burden is solved by folding the argument away, not by throwing it out, so a fenced code block inside `body` is kept whole: the fold makes its length free. What may legitimately go is padding — greetings, softeners ("I think", "It seems", "perhaps"), and sentences that restate the sentence above them.

**Win 4 — single batched call.** Invoke one Haiku sub-agent for the entire findings array (not one call per finding). It receives a JSON array of `{id, subject, body, suggested_fix}` objects, where `subject` is the finding's `description` field, and returns a JSON array of `{id, problem, why, suggested_fix}` objects. The `id` field maps back to the candidate finding.

Prompt template (substitute the resolved plugin path, as the Step 5 agent prompts do):

```
Read ${CLAUDE_PLUGIN_ROOT}/skills/code-review/references/comment-style.md, sections 2 and 3, before you start. Section 3 holds ten plain-English rules; they are the standard your output must meet. They live in that file alone so they cannot drift from the guide the reviewer reads.

You are reformatting code-review findings. Each arrives as one block of argument. Split it so the reader gets the verdict immediately and the evidence only if they want it.

For each input finding return:
- "problem": what is wrong, and what happens because of it, within the length section 2 sets. Its first sentence states the finding that "subject" names - the verdict, not background. For a finding whose subject is a question, the first sentence is that question, ending in "?". The subject is never shown to the reader, so "problem" must stand alone: a reader who sees only this still knows what is broken. No call chains, no measurements, no prior-review history, no rejected alternatives - those are evidence.
- "why": everything else from the body, rewritten. Use null if nothing is left that problem or suggested_fix has not already said.
- "suggested_fix": the input fix, kept as code wherever code says it. Compress a fenced block over 10 lines with `// ...`. Return it unchanged when there is nothing to compress. When a snippet itself contains a fenced block, open the outer fence with four backticks - a three-backtick outer fence is closed early and swallows everything after it.

If the body ends with a `Locations to fix:` bullet list, drop it entirely. It is rendered separately, outside the fold, and must not appear in "why".

Preserve every concrete claim. Every file path, identifier, number, measurement and quoted string in the input body must still appear in "problem" or "why". Do not shorten by deleting evidence - only padding, softeners ("I think", "It seems", "perhaps") and sentences that restate the previous sentence may go. Keep fenced code blocks inside the body whole.

Apply every rule in section 3 to "problem" and "why". Keep markdown formatting inside the text (code spans, fenced blocks, block quotes, lists).

Input (JSON):
{findings_array}

Return: JSON array with the same `id` values and the `problem`, `why` and `suggested_fix` fields. Output must be valid JSON, nothing else.
```

**Validation.** For each returned finding, check that every backtick-quoted token and every number present in the input `body` also appears across `problem` + `why` + `suggested_fix` combined. Check all three, not only the two this pass rewrites: the prompt lets the model drop from `why` whatever the fix already said, so a check scoped to `problem` + `why` would fail a correct split. Do not count `subject`: it is never posted, so a token that survives only there never reaches the author. A miss means the pass dropped evidence, so treat that finding as failed.

**Fallback, in order.** If the batched response is not valid JSON, or the `id` set doesn't match, or a finding fails validation: retry those findings with per-finding Haiku calls. If that fails too, put the original body in `why` and set `problem` to the finding's `description` as a sentence, so the badge is still followed by the verdict and the fold still holds on the degraded path — never put an unshaped body in `problem`, which always renders unfolded and would reproduce the wall of text this pass exists to remove. When it is the whole batched response that is unparseable there are no `id` values to retry individually, so retry the batch once before falling through. Never block the preview on this pass — a comment in the old shape still gets read; a review that never posts does not.

Keep each finding's original body as `body_raw` so the reviewer can request the unshaped version during `edit`.
