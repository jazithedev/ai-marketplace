#!/usr/bin/env python3
"""Measures how often one reviewer finds a known problem, with the slim and the old agent type.

    python3 run_evals.py --out /tmp/code-review-evals
    python3 run_evals.py --out /tmp/code-review-evals --only stale-glossary --runs 1

Each case is one small change to an invented shop project, with one known problem. The runner
builds a Git repository and the review workspace, then starts the reviewer that should find the
problem. It uses a `claude -p` session with the default settings: no user plugins, no MCP
servers. The brief copies the prompt pattern from SKILL.md, Step 5.

A second model reads each report and decides whether it raises the known problem. It does not
know which arm wrote the report. The reviewer works on a copy of the plugin without this folder,
so it cannot read the answers.

The exit code is 2 when any run breaks. Otherwise it is 1 when the slim arm finds fewer problems
than the old arm in total, and 0 when it does not.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2]
FIXTURES = HERE / "fixtures"
SKILL = "skills/code-review"
ARMS = {"slim": "code-review:reviewer", "old": "general-purpose"}
BASE = ["--setting-sources", "project", "--strict-mcp-config", "--output-format", "json"]

BRIEF = """Read your instructions from {plugin}/{skill}/agents/{reviewer}.md

PR title: {title}
PR description: {description}
size_verdict: {lines} changed lines - TARGET (200 or fewer)
Repository (run git here, read-only): {repo}
source_ref = HEAD. base_ref = default_branch = main. Not a stacked PR.

Every changed file is on disk, in full, at `{work}/files/<path>`. The diff is at `{work}/pr.diff`.
Read the full versions and not only the hunks. For anything outside the change set use
`git show HEAD:<path>` and `git grep -n <pattern> HEAD -- <pathspec>`.

Verified repo facts: the change is one commit on top of main. The PR has no comments. PHP and
vendor code are not installed, so nothing can be run.

Project rules: {work}/rules.md. Read it before you report a finding about naming, placement,
structure or consistency, and follow section 8 of the output contract at
{plugin}/{skill}/references/agent-output-contract.md. There are no reviewer memory rules.

Do not write to the repository and do not start other agents. Return your findings as text in the
format your instructions require.
"""

LAUNCH = """Start one agent with the Agent tool. Use subagent_type "{agent}", model "{model}" and
description "review". Its prompt is the full text between the markers, copied exactly. Wait until it
has finished, then reply with the word done. Do no review work yourself.
<<<BRIEF
{brief}
BRIEF>>>"""

JUDGE = """A code reviewer wrote the report below. Decide if the report raises this known problem:

{problem}

Answer true only if the report names this problem as a finding, at any severity, or as a question.
It also counts when the problem is one part of a broader finding or question.
Answer false if it is absent, if the report only checked the area and called it fine, or if the
report describes a different problem in the same file.

<report>
{report}
</report>

Reply with JSON only: {{"found": true or false, "evidence": "one short quote or reason"}}"""


def git(repo: Path, *args: str) -> str:
    identity = ["-c", "user.name=Eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false",
                "-c", "core.hooksPath=/dev/null"]
    return subprocess.run(["git", *identity, *args], cwd=repo, capture_output=True, text=True, check=True).stdout


def commit(repo: Path, files: Path, message: str) -> None:
    shutil.copytree(files, repo, dirs_exist_ok=True)
    # Kept under another name in the fixtures, so Claude Code does not load it while someone edits them.
    if (repo / "project-rules.md").exists():
        (repo / "project-rules.md").rename(repo / "CLAUDE.md")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def build(case: dict, project_commits: list[dict], root: Path) -> str:
    repo, work, plugin = root / "repo", root / "work", root / "plugin"
    repo.mkdir()
    (work / "files").mkdir(parents=True)
    shutil.copytree(PLUGIN, plugin, ignore=shutil.ignore_patterns("evals"))
    git(repo, "init", "-q", "-b", "main")
    for step in project_commits:
        commit(repo, FIXTURES / step["files"], step["message"])
    git(repo, "checkout", "-q", "-b", "change")
    commit(repo, FIXTURES / "cases" / case["name"], f'{case["title"]}\n\n{case["description"]}')
    diff = git(repo, "diff", "main", "HEAD")
    (work / "pr.diff").write_text(diff, encoding="utf-8")
    for name in git(repo, "diff", "--name-only", "main", "HEAD").split():
        target = work / "files" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(repo / name, target)
    rules = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    (work / "rules.md").write_text(
        f"# Project rules\n\n## Rule files\n### CLAUDE.md (applies to: whole repository)\n~~~~\n{rules}~~~~\n",
        encoding="utf-8")
    lines = len(re.findall(r"^[+-](?![+-]{2} )", diff, re.MULTILINE))
    return BRIEF.format(plugin=plugin, skill=SKILL, reviewer=case["reviewer"], title=case["title"],
                        description=case["description"], lines=lines, repo=repo, work=work)


def claude(prompt: str, cwd: Path, *args: str, timeout: int) -> dict:
    done = subprocess.run(["claude", "-p", *BASE, *args], input=prompt, cwd=cwd, capture_output=True,
                          text=True, timeout=timeout)
    reply = json.loads(done.stdout) if done.stdout else {"is_error": True, "result": done.stderr}
    reply = reply[-1] if isinstance(reply, list) else reply
    if reply.get("is_error"):
        raise RuntimeError(f"claude failed: {reply.get('result')}")
    return reply


def transcript(session: str, brief: str, model: str) -> tuple[str, dict]:
    """The reviewer's report and its token use. Fails if the launcher changed the brief or the model."""
    files = list((Path.home() / ".claude/projects").glob(f"*/{session}/subagents/*.jsonl"))
    if len(files) != 1:
        raise RuntimeError(f"expected 1 reviewer in session {session}, found {len(files)}")
    meta = json.loads(files[0].with_suffix(".meta.json").read_text(encoding="utf-8"))
    prompt, last_text, handback, usage = None, "", "", {}
    for line in files[0].read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if entry.get("type") == "user" and prompt is None:
            content = entry["message"]["content"]
            prompt = content if isinstance(content, str) else "".join(part.get("text", "") for part in content)
        if entry.get("type") != "assistant":
            continue
        message = entry["message"]
        if model not in message["model"]:
            raise RuntimeError(f"the reviewer ran on {message['model']}, expected {model}")
        usage[message["id"]] = message["usage"]
        for block in message["content"]:
            if block["type"] == "text" and block["text"].strip():
                last_text = block["text"]
            if block["type"] == "tool_use" and block["name"] == "SubagentHandback":
                handback = block["input"]["message"]
    if " ".join(brief.split()) not in " ".join((prompt or "").split()):
        raise RuntimeError("the launcher changed the brief")
    report = handback or last_text
    if not report:
        raise RuntimeError(f"the reviewer in session {session} wrote no report")

    def context(use: dict) -> int:
        return use["input_tokens"] + use["cache_creation_input_tokens"] + use["cache_read_input_tokens"]

    turns = list(usage.values())
    return report, {"agent_type": meta["agentType"], "start_tokens": context(turns[0]),
                    "final_context": context(turns[-1]) + turns[-1]["output_tokens"],
                    "processed_tokens": sum(context(turn) + turn["output_tokens"] for turn in turns),
                    "turns": len(turns)}


def judge(problem: str, report: str, model: str) -> dict:
    with tempfile.TemporaryDirectory() as cwd:
        reply = claude(JUDGE.format(problem=problem, report=report), Path(cwd), "--model", model, "--tools", "",
                       "--no-session-persistence", timeout=180)["result"]
    verdict = json.loads(re.search(r"\{.*\}", reply, re.DOTALL).group(0))
    if not isinstance(verdict.get("found"), bool):
        raise RuntimeError(f"the judge gave no verdict: {reply}")
    return verdict


def run(case: dict, arm: str, number: int, suite: dict, options: argparse.Namespace) -> dict:
    result = {"case": case["name"], "arm": arm, "run": number}
    folder = options.out / case["name"] / arm / f"run-{number}"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="code-review-eval-") as root:
            root = Path(root)
            brief = build(case, suite["project_commits"], root)
            launch = LAUNCH.format(agent=ARMS[arm], model=case["model"], brief=brief)
            session = claude(launch, root / "repo", "--model", options.launcher, "--permission-mode", "auto",
                             "--plugin-dir", str(root / "plugin"), "--add-dir", str(root),
                             timeout=options.timeout)["session_id"]
        report, use = transcript(session, brief, case["model"])
        if use["agent_type"] != ARMS[arm]:
            raise RuntimeError(f"ran as {use['agent_type']}, expected {ARMS[arm]}")
        (folder / "report.md").write_text(report, encoding="utf-8")
        result |= use | judge(case["problem"], report, options.judge)
    except Exception as error:  # one broken run must not lose the others
        result["error"] = f"{type(error).__name__}: {error}"
    (folder / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"{case['name']:24} {arm:5} run {number}: {result.get('error') or result['found']}", flush=True)
    return result


def summary(results: list[dict], arms: list[str]) -> tuple[str, dict]:
    groups = defaultdict(list)
    for result in results:
        if "error" not in result:
            groups[result["case"], result["arm"]].append(result)
    lines = ["| Case | " + " | ".join(arms) + " |", "|---" * (len(arms) + 1) + "|"]
    for name in dict.fromkeys(result["case"] for result in results):
        cells = [f"{sum(r['found'] for r in groups[name, arm])} of {len(groups[name, arm])}" for arm in arms]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    done = {arm: [r for r in results if r["arm"] == arm and "error" not in r] for arm in arms}
    found = {arm: sum(r["found"] for r in rows) for arm, rows in done.items()}
    lines.append("| **Found** | " + " | ".join(f"{found[a]} of {len(done[a])}" for a in arms) + " |")
    for key, label in (("start_tokens", "Start-up context"), ("final_context", "Final context"),
                       ("processed_tokens", "Tokens over all turns, cached included")):
        means = [f"{sum(r[key] for r in done[a]) // max(1, len(done[a])):,}" for a in arms]
        lines.append(f"| {label}, mean | " + " | ".join(means) + " |")
    return "\n".join(lines), found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="*", help="names of the cases to run")
    parser.add_argument("--arms", nargs="*", choices=list(ARMS), default=list(ARMS))
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--launcher", default="haiku", help="model of the session that starts the reviewer")
    parser.add_argument("--judge", default="sonnet")
    parser.add_argument("--timeout", type=int, default=600, help="seconds for one review")
    options = parser.parse_args()

    suite = json.loads((HERE / "evals.json").read_text(encoding="utf-8"))
    cases = [case for case in suite["evals"] if not options.only or case["name"] in options.only]
    if not cases:
        parser.error("no case has that name")
    with ThreadPoolExecutor(options.jobs) as pool:
        futures = [pool.submit(run, case, arm, number, suite, options)
                   for number in range(1, options.runs + 1) for case in cases for arm in options.arms]
        results = [future.result() for future in futures]

    table, found = summary(results, options.arms)
    failed = [result for result in results if "error" in result]
    (options.out / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (options.out / "summary.md").write_text(table + "\n", encoding="utf-8")
    print(f"\n{table}\n\nBroken runs: {len(failed)}")
    if failed:
        return 2
    return int(set(ARMS) <= set(found) and found["slim"] < found["old"])


if __name__ == "__main__":
    sys.exit(main())
