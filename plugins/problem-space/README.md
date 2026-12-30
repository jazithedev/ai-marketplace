# Problem Space

Five skills for understanding a problem before any implementation begins — what needs to be solved and why, never how.

| Skill | Command | Purpose |
|---|---|---|
| Problem Analyst | `/problem-space:problem-analyst` | Analyses the problem in depth: stakeholders, pain points, requirements, business rules, success criteria, assumptions and risks |
| Open Questions | `/problem-space:open-questions` | Turns the analysis into a short list of the questions only people can answer: nothing the source already answers or already asks, nothing outside the work item |
| User Story Writer | `/problem-space:user-story-writer` | Slices a problem or feature into the thinnest end-to-end user stories, each with acceptance criteria, prioritised and sequenced |
| Decision Record | `/problem-space:decision-record` | Drafts a DACI decision record on Confluence from a short brief, or updates an existing one, and publishes only after you approve the preview |
| Decision Record Body | `/problem-space:decision-record-body` | Writes or changes the text of a decision record from the bundled template, without publishing it; Decision Record uses it for every page |

Use them in that order: analyse the problem, ask what is still open, then slice it into stories. Open Questions runs the analysis itself if there is none yet. When an open question needs a decision that is hard to reverse, record it with Decision Record.

## Features

### Problem Analyst

- **Problem understanding** — uncovers the real underlying problem, pain points, objectives and constraints
- **Domain exploration** — stakeholders, current workflows, user journeys, edge cases and business rules
- **Requirements clarification** — functional and non-functional requirements, scope boundaries, assumptions to validate
- **Decomposition** — breaks the problem into problem areas, scenarios, processes and data needs
- **Risk analysis** — business, compliance, performance, security and resource risks

### Open Questions

- **Only what is truly open** — drops what the source already answers, what it already lists as open (action points, TBDs), what belongs to other work, and anything that can be looked up in code or docs
- **Merged, not padded** — parts of one decision become one question; there is no target count, and "nothing is open" is a valid answer
- **Reads like a person wrote it** — numbered, grouped only when long, no markers, owner tags or offers; facts from the code appear as short context inside the questions
- **Suggests answers where the facts point to one** — an indented "Suggestion:" point under the question, none where the answer is a product choice; say "no suggestions" to turn them off
- **Runs on request only** — when you ask for the questions, not on its own
- **Asks who to mention before posting** — offers people named in the ticket's description and puts the chosen ones at the start of the comment

### User Story Writer

- **Elephant Carpaccio** — thinnest vertical slices that still deliver end-to-end value
- **INVEST stories** — independent, negotiable, valuable, estimable, small and testable
- **Structured stories** — "As a / I want / So that", acceptance criteria and a definition of done
- **Prioritised and sequenced** — by risk reduction, user value, dependencies and learning
- **Completeness check** — the set of stories covers the original problem without gaps or overlaps

### Decision Record

- **Gets the text from Decision Record Body** — this skill handles the folder, number, title, approval and publishing
- **Numbered in its folder** — finds the product subfolder and the next free `<prefix> #N`; remembers your Decision Records folder after the first run
- **Preview first** — nothing is created or changed in Confluence until you approve
- **Updates safely** — re-reads the page before each edit, changes only what you asked, and changes the status only on request
- **Not for technical ADRs** — architecture decision records kept as ADRs (MADR-style) are out of scope

Needs the Atlassian MCP server with Confluence access.

### Decision Record Body

- **Works on its own** — gives the record's text as markdown in the chat, or as Confluence page HTML when you ask for it
- **Follows one template** — header table, Background, Required use cases, Relevant data, Options considered, Action items and Outcome, from the bundled `references/template.md`
- **Asks, never guesses** — driver, approver, impact, due date and the source come from you; people become real Confluence mentions in the page HTML
- **Use cases drive the options** — each use case is tagged NOW, IN 6 MONTHS or NEVER, and each option lists the NOW cases it covers
- **Neutral while open** — an open record recommends no option; an already-made decision fills Outcome and drops Options considered

The first three deliberately refuse to suggest implementations, technologies or architecture, and steer back to the problem.

## Installation

Users of this marketplace can install via:

```
/plugin install problem-space@jazis-ai-marketplace
```

Or manually copy `skills/problem-analyst/`, `skills/open-questions/`, `skills/user-story-writer/`, `skills/decision-record/` and `skills/decision-record-body/` to `~/.claude/skills/`.

## Source / Attribution

Problem Analyst and User Story Writer were taken from Andrea Laforgia's public Claude Code agents collection. Open Questions, Decision Record and Decision Record Body were written for this marketplace.

- **Original author:** Andrea Laforgia ([@andrealaforgia](https://github.com/andrealaforgia))
- **Source:** https://github.com/andrealaforgia/claude-code-agents

See each skill's `references/source.md` for full provenance.
