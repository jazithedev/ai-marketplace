#!/usr/bin/env python3
"""Stands in for `gh` in the evals. Reads the open PRs from $FAKE_GH and logs every new PR there."""

import json
import os
import subprocess
import sys
from pathlib import Path

STATE = Path(os.environ["FAKE_GH"])
OPEN_PRS = json.loads((STATE / "open_prs.json").read_text())
LOG = STATE / "created.jsonl"
URL = "https://github.com/acme/shop/pull/"


def option(args: list[str], *names: str) -> str | None:
    for index, arg in enumerate(args):
        for name in names:
            if arg == name and index + 1 < len(args):
                return args[index + 1]
            if name.startswith("--") and arg.startswith(name + "="):
                return arg.split("=", 1)[1]
    return None


def created() -> list[dict]:
    return [json.loads(line) for line in LOG.read_text().splitlines()] if LOG.exists() else []


def create(args: list[str]) -> None:
    body_file = option(args, "--body-file", "-F")
    body = option(args, "--body", "-b") or ""
    if body_file:
        body = sys.stdin.read() if body_file == "-" else Path(body_file).read_text()
    branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    with LOG.open("a") as log:
        log.write(json.dumps({"title": option(args, "--title", "-t"), "body": body,
                              "branch": option(args, "--head", "-H") or branch,
                              "draft": "--draft" in args or "-d" in args}) + "\n")
    print(f"{URL}{11 + len(created())}")


def view(number: str | None) -> None:
    for pr in OPEN_PRS:
        if number and number.rsplit("/", 1)[-1] == str(pr["number"]):
            print(json.dumps({**pr, "state": "OPEN", "files": [{"path": path} for path in pr["files"]]}))
            return
    if not created():
        sys.exit("no pull requests found")
    pr = created()[-1]
    print(json.dumps({"title": pr["title"], "body": pr["body"], "isDraft": pr["draft"], "state": "OPEN",
                      "baseRefName": "main", "headRefName": pr["branch"], "url": f"{URL}{11 + len(created())}"}))


def main() -> None:
    args = sys.argv[1:]
    command, rest = args[:2], args[2:]
    if command == ["pr", "create"]:
        create(rest)
    elif command == ["pr", "list"]:
        shown = OPEN_PRS[:int(option(rest, "--limit", "-L") or 30)]
        print(json.dumps([{**pr, "files": [{"path": path} for path in pr["files"]]} for pr in shown]))
    elif command == ["pr", "view"]:
        view(rest[0] if rest and not rest[0].startswith("-") else None)
    elif command == ["pr", "diff"]:
        pr = next((pr for pr in OPEN_PRS if rest and rest[0] == str(pr["number"])), None)
        print("\n".join(pr["files"]) if pr else "")
    elif command == ["auth", "status"]:
        print("github.com\n  Logged in to github.com as eval")
    elif command == ["repo", "view"]:
        print(json.dumps({"nameWithOwner": "acme/shop", "defaultBranchRef": {"name": "main"}}))
    else:
        sys.exit(f"fake gh does not support: {' '.join(args)}")


if __name__ == "__main__":
    main()
