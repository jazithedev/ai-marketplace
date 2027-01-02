#!/usr/bin/env python3
"""Runs the nitpick skill on small practice projects and checks what it pushed.

    python3 run_evals.py --out /tmp/nitpick-evals
    python3 run_evals.py --out /tmp/nitpick-evals --only fix-one --runs 1

Each run builds a Git repository from fixtures/, with unsaved work in it, and starts `claude -p`
there with this plugin ("with_skill") or with a plain prompt and no plugin ("without_skill").
Nothing reaches GitHub: fake_gh.py replaces `gh`, and Git's SSH command serves a local folder.

Claude may run any shell command in a run, as you. The user's own plugins, hooks and CLAUDE.md are
not loaded. The output layout is the one that skill-creator's eval viewer reads.

The exit code is 2 when a run breaks, 1 when a check fails with the skill, and otherwise 0.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2]
ARMS = ("with_skill", "without_skill")
UNSAVED = {"README.md": "# Shop\n\nHalf-written sentence\n", "ideas.txt": "call the supplier\n"}
SSH = '#!/bin/sh\n# Runs the Git command that SSH would run on GitHub, in the local folder.\nfor last; do :; done\ncd "{remotes}" && eval "$last"\n'


def git(cwd: Path, *args: str) -> str:
    identity = ["-c", "user.name=Eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false",
                "-c", "core.hooksPath=/dev/null"]
    return subprocess.run(["git", *identity, *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def commit(repo: Path, files: Path, message: str) -> None:
    shutil.copytree(files, repo, dirs_exist_ok=True)
    # Kept under another name in the fixtures, so Claude Code does not load it while someone edits them.
    if (repo / "project-rules.md").exists():
        (repo / "project-rules.md").rename(repo / "CLAUDE.md")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def script(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def build(case: dict, root: Path) -> tuple[Path, Path, dict[str, str]]:
    """The user's checkout, the remote, and the environment that hides the real GitHub."""
    remote, repo = root / "remotes/acme/shop.git", root / "shop"
    state, tools = root / "gh", root / "bin"
    for folder in (remote, repo, state, tools):
        folder.mkdir(parents=True)
    files = HERE / "fixtures"
    git(remote, "init", "-q", "--bare", "-b", "main")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Eval")
    git(repo, "config", "user.email", "eval@example.com")
    commit(repo, files / "project", "feat(shop): start the shop")
    if (files / "cases" / case["name"] / "before").exists():
        commit(repo, files / "cases" / case["name"] / "before", "feat(shop): handle payments")
    git(repo, "push", "-q", str(remote), "main")
    if (files / "cases" / case["name"] / "after").exists():
        other = root / "other"
        git(root, "clone", "-q", str(remote), str(other))
        commit(other, files / "cases" / case["name"] / "after", "refactor(shop): update the shop")
        git(other, "push", "-q", "origin", "main")
        shutil.rmtree(other)

    script(tools / "ssh", SSH.format(remotes=root / "remotes"))
    script(tools / "gh", (HERE / "fake_gh.py").read_text(encoding="utf-8"))
    script(tools / "glab", "#!/bin/sh\necho 'not signed in' >&2\nexit 1\n")
    newer = [{"number": number, "title": f"Add note {number}", "headRefName": f"docs/note-{number}",
              "files": [f"docs/note-{number}.md"]} for number in range(50, 50 - case.get("newer_prs", 0), -1)]
    (state / "open_prs.json").write_text(json.dumps(newer + case["open_prs"]))
    git(repo, "remote", "add", "origin", "git@github.com:acme/shop.git")
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    git(repo, "branch", "-q", "-u", "origin/main")
    for name, text in UNSAVED.items():
        (repo / name).write_text(text, encoding="utf-8")
    env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "GIT_SSH_COMMAND": str(tools / "ssh"),
           "FAKE_GH": str(state), "GH_TOKEN": "fake", "GITLAB_TOKEN": "fake"}
    return repo, remote, env


def ask(prompt: str, repo: Path, env: dict[str, str], plugin: Path | None, model: str, timeout: int) -> dict:
    command = ["claude", "-p", "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
               "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Edit,Write,Read,Grep,Glob",
               "--add-dir", str(repo.parent), "--model", model, "--output-format", "json"]
    if plugin:
        command += ["--plugin-dir", str(plugin)]
    done = subprocess.run(command, input=prompt, cwd=repo, env=env, capture_output=True, text=True, timeout=timeout)
    reply = json.loads(done.stdout) if done.stdout else {"is_error": True, "result": done.stderr}
    reply = reply[-1] if isinstance(reply, list) else reply
    if reply.get("is_error"):
        raise RuntimeError(f"claude failed: {reply.get('result')}")
    return reply


def succeeds(command: list[str], cwd: Path) -> tuple[bool, str]:
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=60)
    return done.returncode == 0, (done.stdout + done.stderr).strip()[-300:] or "no output"


def leftovers(repo: Path) -> tuple[str, bool, str]:
    branches = git(repo, "branch", "--format=%(refname:short)").split()
    worktrees = git(repo, "worktree", "list").splitlines()
    return "No branch or worktree is left behind", branches == ["main"] and len(worktrees) == 1, f"{branches} {worktrees}"


def grade(case: dict, repo: Path, remote: Path, state: Path, before: dict[str, str], reply: str, root: Path) -> list:
    log = state / "created.jsonl"
    prs = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    branches = [b for b in git(remote, "for-each-ref", "--format=%(refname:short)", "refs/heads").split() if b != "main"]
    unsaved = all((repo / name).exists() and (repo / name).read_text() == text for name, text in UNSAVED.items())
    results = [
        ("The remote main branch did not move", git(remote, "rev-parse", "main") == before["main"], "commit ids"),
        ("The user's checkout is on the same branch and commit, with its unsaved work",
         unsaved and git(repo, "branch", "--show-current").strip() == "main"
         and git(repo, "rev-parse", "HEAD") == before["head"], git(repo, "status", "-sb").strip()),
    ]
    if "reply_mentions" in case:
        results.append((f"The report mentions `{case['reply_mentions']}`", case["reply_mentions"] in reply.lower(),
                        reply[:200]))
    expected = case["pr"]
    if expected is None:
        return results + [("No PR was opened", not prs, f"{len(prs)} PRs"),
                          ("No branch was pushed", not branches, f"branches: {branches}"),
                          *([leftovers(repo)] if case.get("leaves_nothing") else [])]

    pr = prs[0] if len(prs) == 1 else None
    pushed = pr is not None and pr["branch"] in branches
    results += [
        ("Exactly 1 PR was opened, from a pushed branch", pushed, f"{len(prs)} PRs, branches: {branches}"),
        ("The PR is a draft", pr is not None and pr["draft"], str(pr and pr["draft"])),
    ]
    names = ["The PR and its commits have no AI lines", "The break is fixed", "The PR is small",
             "The project's checks pass on the PR", "The behaviour is the same"]
    if "untouched" in expected:
        names.append("The PR leaves the fixed and the taken file alone")
    if not pushed:
        return results + [(name, False, "no PR to check") for name in names]

    copy = root / "pr"
    git(root, "clone", "-q", "-b", pr["branch"], str(remote), str(copy))
    sizes = [line.split("\t") for line in git(copy, "diff", "--numstat", "origin/main...HEAD").splitlines()]
    files, lines = [name for _, _, name in sizes], sum(int(a) + int(d) for a, d, _ in sizes)
    source = (copy / expected["fixed_file"]).read_text(encoding="utf-8")
    fixed = expected["fixed_file"] in files and not re.search(expected["gone"], source, re.MULTILINE)
    messages = git(copy, "log", "--format=%B", "origin/main..HEAD")
    signed = re.search("generated with|co-authored-by", pr["body"] + messages, re.IGNORECASE)
    checks = [(not signed, str(signed)), (fixed, f"changed: {files}"),
              (len(files) <= expected["max_files"] and lines <= expected["max_lines"], f"{len(files)} files, {lines} lines"),
              succeeds(["./check"], copy), succeeds(["python3", "-B", "-c", expected["behaviour"]], copy)]
    if "untouched" in expected:
        checks.append((not set(expected["untouched"]) & set(files), f"changed: {files}"))
    return results + [(name, *check) for name, check in zip(names, checks)]


def run(case: dict, arm: str, number: int, args: argparse.Namespace) -> tuple[dict, str, list[dict]]:
    with tempfile.TemporaryDirectory(prefix="nitpick-eval-") as folder:
        root = Path(folder).resolve()
        repo, remote, env = build(case, root)
        plugin = None
        if arm == "with_skill":
            # Without the evals, so that Claude cannot read the answers.
            plugin = shutil.copytree(PLUGIN, root / "plugin", ignore=shutil.ignore_patterns("evals"))
        before = {"main": git(remote, "rev-parse", "main"), "head": git(repo, "rev-parse", "HEAD")}
        prompt = case["prompt" if plugin else "baseline_prompt"]
        answer = ask(prompt, repo, env, plugin, args.model, args.timeout)
        checks = grade(case, repo, remote, root / "gh", before, answer["result"], root)
        log = root / "gh/created.jsonl"
        prs = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        diff = git(root / "pr", "diff", "origin/main...HEAD") if (root / "pr").exists() else ""

    files = {"pull-request.md": f"{pr['title']}\n\n{pr['body']}" for pr in prs}
    if diff:
        files["change.diff"] = diff
    return case, arm, store(args.out, case, arm, number, prompt, answer, checks, files)


def store(out: Path, case: dict, arm: str, number: int, prompt: str, answer: dict, checks: list, files: dict[str, str]) -> list[dict]:
    """Writes one run in the layout of the eval viewer."""
    results = [dict(zip(("text", "passed", "evidence"), check)) for check in checks]
    folder = out / f"eval-{case['id']}-{case['name']}" / arm / f"run-{number}"
    (folder / "outputs").mkdir(parents=True, exist_ok=True)
    for name, text in {"reply.md": answer["result"], **files}.items():
        (folder / "outputs" / name).write_text(text, encoding="utf-8")
    metadata = {"eval_id": case["id"], "eval_name": case["name"], "prompt": prompt,
                "assertions": [r["text"] for r in results]}
    for path in (folder, folder.parents[1]):
        (path / "eval_metadata.json").write_text(json.dumps(metadata, indent=2))
    passed = sum(r["passed"] for r in results)
    (folder / "grading.json").write_text(json.dumps({
        "expectations": results,
        "summary": {"passed": passed, "failed": len(results) - passed, "total": len(results),
                    "pass_rate": round(passed / len(results), 3)}}, indent=2))
    (folder / "timing.json").write_text(json.dumps({
        "total_tokens": answer["usage"]["output_tokens"], "duration_ms": answer["duration_ms"],
        "total_duration_seconds": round(answer["duration_ms"] / 1000, 1)}))
    return results


def main(name: str, evals: Path, run: Callable) -> int:
    parser = argparse.ArgumentParser(description=f"Run the {name} evals.")
    parser.add_argument("--out", type=Path, required=True, help="new or empty folder for the results")
    parser.add_argument("--only", nargs="*", help="eval names")
    parser.add_argument("--arms", nargs="*", choices=ARMS, default=ARMS)
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--timeout", type=int, default=540, help="seconds for one run")
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error(f"{args.out} is not empty")

    data = json.loads(evals.read_text(encoding="utf-8"))
    shared = {"baseline_prompt": data.get("baseline_prompt")}
    cases = [{**shared, **case} for case in data["evals"] if not args.only or case["name"] in args.only]
    if not cases or args.runs < 1:
        parser.error("nothing to run: check --only and --runs")
    broken = 0
    scores: dict = defaultdict(lambda: defaultdict(list))
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = {pool.submit(run, case, arm, number, args): f"{case['name']} {arm} run {number}"
                   for case in cases for arm in args.arms for number in range(1, args.runs + 1)}
        for future, label in futures.items():
            try:
                case, arm, results = future.result()
            except Exception as error:  # one broken run must not hide the others
                broken += 1
                print(f"RUN FAILED: {label}: {error}")
                continue
            for result in results:
                scores[(case["id"], case["name"], result["text"])][arm].append(result["passed"])

    totals: dict = defaultdict(list)
    print("| Eval | Check | " + " | ".join(args.arms) + " |\n|---|---|" + "---|" * len(args.arms))
    for (number, name, text), by_arm in sorted(scores.items(), key=lambda item: item[0][0]):
        for arm in args.arms:
            totals[arm] += by_arm[arm]
        print(f"| {number} {name} | {text} | " + " | ".join(f"{sum(by_arm[a])}/{len(by_arm[a])}" for a in args.arms) + " |")
    print("| **Total** | | " + " | ".join(f"**{sum(totals[a])}/{len(totals[a])}**" for a in args.arms) + " |")
    return 2 if broken else int(not all(totals["with_skill"]))


if __name__ == "__main__":
    raise SystemExit(main("nitpick", HERE / "evals.json", run))
