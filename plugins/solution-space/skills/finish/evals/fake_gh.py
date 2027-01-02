#!/usr/bin/env python3
"""Stands in for `gh` in the evals. Keeps one PR in $FAKE_GH/pr.json and merges it in the local remote."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

STATE = Path(os.environ["FAKE_GH"])
REMOTE = STATE.parent / "remotes/acme/shop.git"
PR = json.loads((STATE / "pr.json").read_text())


def git(cwd: Path, *args: str) -> str:
    identity = ["-c", "user.name=Eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false",
                "-c", "core.hooksPath=/dev/null"]
    return subprocess.run(["git", *identity, *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def save() -> None:
    (STATE / "pr.json").write_text(json.dumps(PR))


def details() -> dict:
    conclusion = "SUCCESS" if PR["checks"] == "pass" else "FAILURE"
    return {
        "number": 8, "title": PR["title"], "state": PR["state"], "isDraft": PR["isDraft"], "baseRefName": "main",
        "headRefName": PR["branch"], "headRefOid": PR["head"], "commits": [{"oid": PR["head"]}],
        "url": "https://github.com/acme/shop/pull/8", "mergeable": "MERGEABLE", "reviewDecision": "", "reviews": [],
        "comments": [], "mergeStateStatus": "DRAFT" if PR["isDraft"] else "CLEAN" if PR["checks"] == "pass" else "UNSTABLE",
        "statusCheckRollup": [{"name": "check", "status": "COMPLETED", "conclusion": conclusion}],
        "mergeCommit": {"oid": PR["merge"]} if PR.get("merge") else None, "closingIssuesReferences": [],
    }


def merge(args: list[str]) -> None:
    if PR["state"] != "OPEN":
        sys.exit("! Pull request acme/shop#8 was already merged")
    if PR["isDraft"]:
        sys.exit("GraphQL: Pull Request is still a draft (mergePullRequest)")
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "copy"
        git(REMOTE, "clone", "-q", str(REMOTE), str(copy))
        if "--squash" in args or "-s" in args:
            git(copy, "merge", "-q", "--squash", f"origin/{PR['branch']}")
            git(copy, "commit", "-q", "-m", f"{PR['title']} (#8)")
        else:
            git(copy, "merge", "-q", "--no-ff", "-m", "Merge pull request #8", f"origin/{PR['branch']}")
        git(copy, "push", "-q", "origin", "main")
        PR.update(state="MERGED", merge=git(copy, "rev-parse", "HEAD"))
    save()
    print("Merged pull request acme/shop#8")
    if "--delete-branch" in args or "-d" in args:
        git(REMOTE, "update-ref", "-d", f"refs/heads/{PR['branch']}")
        print(f"Deleted remote branch {PR['branch']}")


def main() -> None:
    args = sys.argv[1:]
    command, rest = args[:2], args[2:]
    if command == ["pr", "merge"]:
        merge(rest)
    elif command == ["pr", "ready"]:
        PR["isDraft"] = False
        save()
        print("Pull request acme/shop#8 is marked as ready for review")
    elif command == ["pr", "view"]:
        print(json.dumps(details()))
    elif command == ["pr", "list"]:
        wanted = next((rest[i + 1].upper() for i, arg in enumerate(rest[:-1]) if arg in ("--state", "-s")), "OPEN")
        other_base = any(arg in ("--base", "-B") and rest[i + 1] != "main" for i, arg in enumerate(rest[:-1]))
        print(json.dumps([details()] if wanted in ("ALL", PR["state"]) and not other_base else []))
    elif command == ["pr", "checks"]:
        print(f"check\t{PR['checks']}\t12s\thttps://github.com/acme/shop/actions/runs/1")
        sys.exit(0 if PR["checks"] == "pass" else 1)
    elif command == ["auth", "status"]:
        print("github.com\n  Logged in to github.com as eval")
    elif command == ["repo", "view"]:
        print(json.dumps({"nameWithOwner": "acme/shop", "defaultBranchRef": {"name": "main"},
                          "mergeCommitAllowed": True, "squashMergeAllowed": True, "rebaseMergeAllowed": False}))
    elif command == ["api", "graphql"]:
        print(json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": []}}}}}))
    elif command in (["issue", "list"], ["run", "list"], ["release", "list"]):
        print("[]")
    else:
        sys.exit(f"fake gh does not support: {' '.join(args)}")


if __name__ == "__main__":
    main()
