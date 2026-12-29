#!/usr/bin/env python3
"""Check that every commit in a git range follows Conventional Commits.

Usage: python3 .github/scripts/check_commit_messages.py origin/main..HEAD

Merge commits are skipped, because git and GitHub write their messages.
"""
import re
import subprocess
import sys

TYPES = ("feat", "fix", "docs", "style", "refactor", "test", "chore", "perf", "ci", "build", "revert")
SUBJECT = re.compile(rf"(?:{'|'.join(TYPES)})(?:\([a-z0-9]+(?:-[a-z0-9]+)*\))?!?: \S.*")
BREAKING = re.compile(r"breaking[ -]change\s*:", re.IGNORECASE)


def problems(message):
    """Return what is wrong with one commit message, as a list of sentences."""
    subject, *rest = message.rstrip("\n").split("\n")
    found = []
    if not SUBJECT.fullmatch(subject):
        found.append("the first line is not `<type>(<scope>): <summary>`")
    if rest and rest[0].strip():
        found.append("the second line is not blank")
    for line in rest:
        if BREAKING.match(line) and not re.match(r"BREAKING[ -]CHANGE: \S", line):
            found.append("the breaking change footer is not `BREAKING CHANGE: <text>`")
    return found


def commits(revision_range):
    log = subprocess.run(
        ["git", "log", "-z", "--no-merges", "--reverse", "--format=%h%n%B", "--end-of-options", revision_range],
        check=True, capture_output=True, encoding="utf-8", errors="replace",
    ).stdout
    return [entry.split("\n", 1) for entry in log.split("\0") if entry]


def main(revision_range):
    checked = commits(revision_range)
    failed = 0
    for sha, message in checked:
        found = problems(message)
        failed += bool(found)
        # ascii() keeps a commit message from printing a GitHub Actions command.
        print("FAIL" if found else "ok  ", sha, ascii(message.split("\n", 1)[0]))
        for problem in found:
            print("       -", problem)
    print(f"{len(checked)} commits checked, {failed} failed")
    if failed:
        print("Allowed types:", ", ".join(TYPES))
        print("The scope is optional: lowercase letters, digits and hyphens, never a ticket key.")
        print("See CONTRIBUTING.md, \"Commit messages\".")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
