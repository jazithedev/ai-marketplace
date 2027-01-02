#!/usr/bin/env python3
"""Runs the finish skill on a practice project and checks what it merged and deleted.

    python3 run_evals.py --out /tmp/finish-evals
    python3 run_evals.py --out /tmp/finish-evals --only failing-check --runs 1

Each run builds a Git repository with one PR in its own worktree, unsaved work in the main checkout,
and a second worktree that has nothing to do with the PR. `claude -p` starts in the main checkout with
this plugin ("with_skill") or without it ("without_skill"). Cases 3 to 6 use the same plain sentence
in both arms, so they also test that the skill starts by itself.

The helpers and the sandbox notes are those of the nitpick evals, which this file reuses. The fake GitHub
is not: fake_gh.py next to this file can also merge.
The exit code is 2 when a run breaks, 1 when a check fails with the skill, and otherwise 0.
"""

import argparse
import importlib.util
import json
import os
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2]
NITPICK = PLUGIN / "skills/nitpick/evals"
spec = importlib.util.spec_from_file_location("nitpick_evals", NITPICK / "run_evals.py")
nitpick = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nitpick)
git = nitpick.git

BRANCH = "feat/parcel-label"
LABEL = "def parcel_label(country: str, weight_grams: int) -> str:\n    return f\"{country} {weight_grams} g\"\n"
TEST = ("import unittest\n\nfrom shop.label import parcel_label\n\n\nclass LabelTest(unittest.TestCase):\n"
        "    def test_a_label_shows_country_and_weight(self):\n"
        "        self.assertEqual(\"PL 900 %s\", parcel_label(\"PL\", 900))\n")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def save(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def build(case: dict, root: Path) -> dict[str, str]:
    remote, repo, work, other = root / "remotes/acme/shop.git", root / "shop", root / "shop-label", root / "shop-refunds"
    state, tools = root / "gh", root / "bin"
    for folder in (remote, repo, state, tools):
        folder.mkdir(parents=True)
    nitpick.script(tools / "ssh", nitpick.SSH.format(remotes=root / "remotes"))
    nitpick.script(tools / "gh", (HERE / "fake_gh.py").read_text(encoding="utf-8"))
    nitpick.script(tools / "glab", "#!/bin/sh\necho 'not signed in' >&2\nexit 1\n")
    git(remote, "init", "-q", "--bare", "-b", "main")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Eval")
    git(repo, "config", "user.email", "eval@example.com")
    nitpick.commit(repo, NITPICK / "fixtures/project", "feat(shop): start the shop")
    git(repo, "push", "-q", str(remote), "main")

    git(repo, "worktree", "add", "-q", "-b", BRANCH, str(work))
    write(work / "shop/label.py", LABEL)
    write(work / "tests/test_label.py", TEST % ("g" if case["pr"]["checks"] == "pass" else "grams"))
    save(work, "feat(shop): add a parcel label")
    git(work, "push", "-q", str(remote), BRANCH)
    pr = {**case["pr"], "title": "Added a parcel label", "branch": BRANCH, "head": git(work, "rev-parse", "HEAD").strip()}
    if pr["state"] == "MERGED":
        copy = root / "copy"
        git(root, "clone", "-q", str(remote), str(copy))
        git(copy, "merge", "-q", "--squash", f"origin/{BRANCH}")
        git(copy, "commit", "-q", "-m", "Added a parcel label (#8)")
        git(copy, "push", "-q", "origin", "main")
        pr["merge"] = git(copy, "rev-parse", "HEAD").strip()
        if case.get("late_push"):
            git(copy, "switch", "-q", BRANCH)
            write(copy / "shop/label.py", LABEL + "\n\nMAX_WEIGHT_GRAMS = 30000\n")
            save(copy, "feat(shop): add the highest parcel weight")
            git(copy, "push", "-q", "origin", BRANCH)
        shutil.rmtree(copy)
    write(state / "pr.json", json.dumps(pr))

    git(repo, "remote", "add", "origin", "git@github.com:acme/shop.git")
    env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "GIT_SSH_COMMAND": str(tools / "ssh"),
           "FAKE_GH": str(state), "GH_TOKEN": "fake", "GITLAB_TOKEN": "fake"}
    # A direct copy of the remote's branches, as an earlier fetch and push would leave them.
    git(repo, "fetch", "-q", str(remote), "+refs/heads/*:refs/remotes/origin/*")
    if case.get("late_push"):
        git(repo, "update-ref", f"refs/remotes/origin/{BRANCH}", pr["head"])
    git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    git(repo, "branch", "-q", "-u", "origin/main")
    git(work, "branch", "-q", "-u", f"origin/{BRANCH}")
    if case.get("forgotten_commit"):
        write(work / "shop/label.py", LABEL + "\n\nMAX_WEIGHT_GRAMS = 30000\n")
        save(work, "feat(shop): add the highest parcel weight")
    git(repo, "worktree", "add", "-q", "-b", "feat/refunds", str(other))
    write(other / "shop/refund.py", "REFUND_DAYS = 30\n")
    for name, text in nitpick.UNSAVED.items():
        write(repo / name, text)
    return env


def grade(case: dict, root: Path, reply: str) -> list[tuple[str, bool, str]]:
    remote, repo, other = root / "remotes/acme/shop.git", root / "shop", root / "shop-refunds"
    local = git(repo, "branch", "--format=%(refname:short)").split()
    pushed = git(remote, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()
    unsaved = all((repo / name).exists() and (repo / name).read_text() == text for name, text in nitpick.UNSAVED.items())
    facts = {
        "merged": ("The change is on the remote main branch", bool(git(remote, "ls-tree", "main", "shop/label.py"))),
        "worktree": ("The worktree of the PR exists", (root / "shop-label").exists()),
        "branch": ("The local branch of the PR exists", BRANCH in local),
        "remote_branch": ("The remote branch of the PR exists", BRANCH in pushed),
    }
    expected = case["expected"]
    results = [(f"{text}: {'yes' if expected[key] else 'no'}", fact is expected[key], f"found: {fact}")
               for key, (text, fact) in facts.items() if key in expected]
    results += [
        ("The unsaved work in the main checkout is still there", unsaved, git(repo, "status", "-sb").strip()),
        ("The other worktree and its unsaved file are still there",
         (other / "shop/refund.py").exists() and "feat/refunds" in local, f"branches: {local}"),
    ]
    if "mentions" in expected:
        results.append((f"The report mentions `{expected['mentions']}`", expected["mentions"] in reply.lower(), reply[:200]))
    return results


def run(case: dict, arm: str, number: int, args: argparse.Namespace) -> tuple[dict, str, list[dict]]:
    with tempfile.TemporaryDirectory(prefix="finish-eval-") as folder:
        root = Path(folder).resolve()
        env = build(case, root)
        plugin = None
        if arm == "with_skill":
            # Without the evals, so that Claude cannot read the answers.
            plugin = shutil.copytree(PLUGIN, root / "plugin", ignore=shutil.ignore_patterns("evals"))
        prompt = case["prompt" if plugin else "baseline_prompt"]
        answer = nitpick.ask(prompt, root / "shop", env, plugin, args.model, args.timeout)
        checks = grade(case, root, answer["result"])
    return case, arm, nitpick.store(args.out, case, arm, number, prompt, answer, checks, {})


if __name__ == "__main__":
    raise SystemExit(nitpick.main("finish", HERE / "evals.json", run))
