# Say less

A tone of voice for Claude. Every output is cut to the least text the reader needs: short, plain and easy to read for non-native English speakers, while keeping every decision, risk and next step.

## Features

- **Always on**: a session-start hook loads the voice and the banned-word list into every session, a short reminder is added to every prompt so the budgets don't fade in long sessions, and a Stop hook asks for one rewrite when a chat reply is over 120 prose words (`SAY_LESS_REPLY_CAP` changes it). The hook needs `python3`.
- **Word budgets for every output**: progress 12 words, answers 40, reports 60, walkthroughs 120, PR bodies 80, commit bodies 40, ticket sections 40, plans 300, notes 150. Lists count toward the budget (at most 7 items of 10 words); the rest goes behind "N more: say if you want them".
- **Wins over other skills**: other skills decide which sections and facts exist; this voice decides how many words they get.
- **Real cuts**: shortening existing text aims for 50% fewer words, and the before and after counts are reported in 1 line.
- **Plain English**: short active sentences, common words, no idioms or AI-writing filler ("delve", "It's worth noting that").
- **Complete sentences**: cuts facts, not grammar. One term per thing, short noun strings, the condition before the instruction, 1 instruction per sentence.
- **Respects templates**: required sections stay, each within its budget. Code, commands, quotes and error messages are never changed.

## Installation

```
/plugin install say-less@jazis-ai-marketplace
```

Or copy `skills/say-less/` to `~/.claude/skills/say-less/`. Without the plugin hook, the skill only loads when Claude decides it fits the task.

## Usage

Nothing to run. Once installed, the voice applies from the next session.

To switch it:

```
/say-less:say-less off
/say-less:say-less on
```

`off` stops it for the current session and every new one, until you run `on`. The switch is a flag file at `~/.claude/say-less/off`.

## Evals

8 test requests check the budgets, the kept facts and the sentence rules. Each one runs with and without the plugin, 3 times by default. The script needs the `claude` CLI and uses your own account.

```
python3 skills/say-less/evals/run_evals.py --out /tmp/say-less-evals
```

Add `--arm old_skill=<path to another copy of the plugin>` to compare versions, and `--only 2 4` to run some of the evals.

## Source / Attribution

Written for this marketplace, informed by Alex Walters' [writing-editing-skill.md](https://github.com/alexwalters75/working_with_claude/blob/main/writing-editing-skill.md), a company tone-of-voice guide with all company details removed, and ideas from ASD-STE100 Simplified Technical English. See [`skills/say-less/references/source.md`](skills/say-less/references/source.md).
