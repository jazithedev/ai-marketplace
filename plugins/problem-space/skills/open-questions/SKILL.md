---
name: open-questions
description: Turns a problem analysis into a short, natural list of the open questions people must answer before work can go ahead — only the decisions and facts the source doesn't already answer or already ask, scoped to that piece of work, written the way a colleague would write them, with a suggested answer where the facts point to one. Use it when the user explicitly asks for it — runs /problem-space:open-questions, or says things like "generate me a set of questions to answer", "what do we still need to ask", "list the open questions for the PM", "what needs answering before refinement". If no problem-analyst analysis exists in the conversation yet, it runs /problem-space:problem-analyst first. Do not use it on your own initiative, for clarifying questions you need before doing a task, or to interview the user one question at a time.
---

# Open questions

Produce the list a thoughtful colleague would send before a piece of work can start: every decision and missing fact that only people can supply, and nothing else, in as few questions as that takes.

The reader is busy and will answer in a thread or a meeting. Each question they skim past because it is vague, rhetorical, already answered somewhere, or a duplicate of another one costs their attention and makes the real ones easier to miss. So the list is short because it is selective, not because it is compressed.

## 1. Start from an analysis

Look for a `/problem-space:problem-analyst` analysis earlier in the conversation. The questions come from it: its assumptions to validate, risks and unknowns, undecided business rules, and anywhere two sources disagree.

If there is none, run `/problem-space:problem-analyst` on whatever the user gave you (ticket, document, description), then continue here in the same turn. Do not write questions from the raw input — the useful questions come from the gaps the analysis finds, especially where the current behaviour differs from what the input assumes.

Do not show that analysis, and do not put a block of findings above the list. Both look generated and bury the questions. Instead, put each finding the reader would not know from the input into the question that needs it, as a short clause, mostly where today's behaviour differs from what the input assumes: "Today admins and billing contacts can export too. Should export stay owners-only, as the ticket says?" Leave out a finding that no question needs. If the user wants the full analysis, they will ask.

## 2. Keep only what is truly open

Most weak lists fail here: they re-ask what the source already says. Re-read the source itself — the ticket, its description, action points and comments, not just the analysis — and test each candidate against it.

**Already answered in the source?** Drop it. If the ticket says who the endpoint is for, or who owns a decision, that is not open, even if the analysis flagged it as an assumption.

**Already listed as open in the source?** Drop it. Action points, open questions, TBDs and "to confirm" items are already being asked; repeating them is noise. This holds even when you would phrase them better. Don't repeat them one by one; step 4 adds a single reminder that they are still open.

**Outside this piece of work?** Drop it. The list serves the work item the source describes: what it delivers and what its acceptance criteria cover. For an API endpoint ticket, how the front end shows an error, undo, success metrics and budget belong to other people's tickets, even though they are real questions.

**Could I find the answer myself**, in the code, the documents, or the ticket's links?

- If yes, find it. Then drop the question, or use the answer as context inside a question that still needs a person ("Today the limit is 50 per customer per day; what should it be?").
- Questions about what exists today ("Do we store X?", "What happens when Y?") are almost always lookups. Check, and if you truly cannot, say what you checked and ask the narrower thing that remains.
- If only a person can decide or knows it — a product choice, a priority, a business rule, a number nobody has set, a fact held by another team — keep it.

Also drop questions that are rhetorical, nice-to-know, or about how to build it. Implementation choices belong to the people building it, later.

## 3. Merge

Merge questions that are parts of one decision, which the same person would answer in one breath. Never join unrelated questions just to shorten the list: "Are guests in scope, and should search cover all workspaces?" is two questions sharing one number. Sub-choices of one decision become one question that names the options: "Write from an instruction, polish the user's draft, or both? If both, are they separate actions?"

There is no target count. Two sharp questions beat ten padded ones. If nothing is left after step 2, say so in one sentence ("Nothing is open beyond what the ticket already lists.") — that is a useful answer, not a failure. Fifteen or more means questions still overlap, can be looked up, or belong to other work.

Merging must not lose anything. Every distinct thing that needs an answer is still asked somewhere, and every fact a reader needs to answer it is still there.

## 4. Group and order

Number the questions so people can reply "2: yes". With five or fewer, use one plain numbered list — headings over two questions look like a form. With six or more, group them by topic under short plain headings (Scope, Limits, Rollout …) and number straight through across groups. If most headings would sit over a single question, drop the headings.

Put first the questions that decide whether the work happens at all, or what it is. Then the ones that shape it. Details last.

If the source has its own section of items still waiting for an answer (Action Points, Open Questions, TBD or similar), make item 1 a short reminder that names that section and how many items are still open, so people answer those too:

> 1. The 3 points under Open Questions in the description are still open, so please answer those as well.

Count only items that the source, its comments or the analysis haven't answered yet. If none are open, leave the reminder out.

### Non-blocking questions

Some questions must not hold up the estimate or the start of the work. A question is non-blocking only if both are true:

- Every reasonable answer changes only a value, a wording or a setting, never the scope, the contract or the amount of work.
- It has a safe default, usually today's behaviour, so the work can start and the answer can come later.

When in doubt, it is blocking. If even one option adds work, the question is blocking. A question wrongly marked non-blocking gets skipped, and the surprise lands mid-work.

Put non-blocking questions at the very end, after any groups, under a separate paragraph that says only "Non-blocking:", followed by their own list. Keep numbering straight through from the blocking questions. End each question with its default, so silence is a valid answer:

> Non-blocking:
>
> 6. Should the confirmation email keep today's subject line, or mention the title? Unless someone says otherwise, I'll keep today's.

Blocking questions get no label or heading. Don't explain the classification anywhere in the output.

## 5. Write it like a person

Read the finished list as if a colleague had written it. If anything looks generated, rewrite it.

- No markers, labels, emoji, owner names, priority tags or "blocking" flags. A person signals what matters by the order. The only exceptions are the "Non-blocking:" paragraph from step 4 and the "Suggestion:" prefix from step 6.
- A suggestion from step 6 is an indented point under its question, never part of the question's text and never in a separate section.
- Each question can be answered as written. When the options are known, name them. When a current value matters, state it in a short clause.
- Use the reader's words, not code identifiers, unless the readers are engineers.
- Put one sentence right before the questions, two only if really needed, saying the way a person would that you have questions. Write a new one each time, fitted to the work, never a fixed phrase. For example: "I went through the current code for this, and a few things still aren't clear to me:", "Before we pick this up, I'd like to check a couple of things:" or, for a single question, "One thing I'm not sure about:".
- Nothing after the list: no closing sentence, no note on which questions matter most, no offers to post, share or expand.

## 6. Suggest an answer when one is clear

Add a suggested answer to a question when the facts point to one answer: the source, the code or today's behaviour, and you can give the reason in one sentence from those facts. If the answer depends on a business priority, a budget, taste, or facts another team holds, add no suggestion and write nothing in its place, not even "no suggestion". Most lists have some questions with a suggestion and some without; that is expected.

If the user says they don't want suggestions, leave them all out.

Keep the question and the suggestion apart, so the reader can tell what is asked from what is proposed. Put the suggestion under the question it answers, as one indented point that starts with "Suggestion:":

> 5. If the patron doesn't borrow in time, does the offer go to the next person automatically?
>    - Suggestion: yes, so copies don't sit idle. I'd also add this to the acceptance criteria; they don't cover it yet.

- Always use the prefix "Suggestion:", in plain text. Never "I suggest", "Our suggestion" or "Recommendation:".
- One point per question, at most. When a question has several parts, answer them all in that point.
- Keep it to the choice and one reason. The question already holds the context.
- If the answer sets behaviour the acceptance criteria don't cover yet, say in the same point that it belongs in them. Skip this when the criteria already cover it or the answer changes nothing they describe.
- Don't suggest answers to the source's own open items. The reminder in item 1 only points to them.
- On a non-blocking question, the default is not a suggestion and is always stated. It stays in the question's text. If your suggestion is the default, write only the default. If it differs, leave the default out of the question and put it in the suggestion: "Suggestion: mention the title, so patrons can tell emails apart. Unless someone says otherwise, I'll go with that."

Show the list in the chat and stop. Posting it anywhere is a separate request.

## 7. Before posting, ask who to mention

When the user asks to post the questions as a comment (on a Jira ticket, a pull request, an issue or similar), ask them first who to mention at the very beginning of the comment. Never pick the people yourself, and never post before they answer.

Build the candidate list from the ticket's description: people it names or mentions, and owners of the decisions it refers to. Give each candidate a short reason taken from the description, such as "named as the decision owner for pricing". Ask with `AskUserQuestion`, `multiSelect: true`, at most 4 candidates, ordered by how many of the questions they can answer. If there are more than 4, list the rest in the question text so the user can pick them through "Other". If the description names nobody, say so in the question and let the user type the names.

Put the chosen people at the very start of the comment, before the opening sentence, as real mentions in that tool's format (a Jira account mention, a GitHub `@login`), so they get notified. Resolve each name to its account first; if a name can't be resolved, tell the user instead of posting it as plain text. If the user picks nobody, post without mentions.

See `references/example.md` for a full before-and-after.
