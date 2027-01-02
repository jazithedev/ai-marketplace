---
name: finish
description: Finishes work that is ready — merges the pull request (PR) or merge request, deletes the worktree and branches it leaves behind, and says what is still left to do. Use it when the user says "merge it", "merge the MR", "merge it and clean up", "clean up", "do a local cleanup", "delete the worktree and branches", "is anything left to do here?", "is everything done?", or runs /solution-space:finish. Never use it on your own initiative, because it merges and deletes; an approved review or a green pipeline is not a request to merge.
argument-hint: "[PR number or URL]"
---

# Finish

Bring finished work to a real end: merged, cleaned up, and with nothing forgotten.

## 1. See what was asked

| The user said | Do |
|---|---|
| The command alone, or "merge it and clean up" | Merge, clean up, say what is left |
| "merge it" | Merge, say what is left, offer the cleanup in one line |
| "clean up" | Clean up, say what is left |
| "is anything left?" | Only say what is left |

Those words are the approval for that part, so do not ask again. A cleanup includes deleting the merged remote branch, even if the project's docs say to ask before a push. If the user says "local cleanup", keep the remote branch and mention it.

They approve nothing more: if the user asks for a cleanup and the PR is still open, do not merge it. Keep its worktree and branches too, because the work is still in use, and ask if they want it merged.

Take the PR from the input (`$ARGUMENTS`), else from the conversation, else from the current branch. If more than one could be meant, ask which one.

Read the project's rules for merging and cleanup. If the project has its own script for them, use it: it knows things that this skill does not.

## 2. Merge

Check first that the PR is safe to merge:

- It is open and has no conflicts.
- Its checks pass. If they still run, wait for them. If the project has no pipeline, run its checks yourself.
- No reviewer asked for changes, and no review thread is open.
- The branch has no work that is not committed or not pushed.

If one of these fails, stop. Say what blocks the merge and what would fix it. Never go around a blocker with an admin merge, a skipped check or a force-push: the blocker is there for a reason, and the user may not know about it.

If the PR is a draft, mark it as ready. Merge it with the method that the project uses. Then confirm on the remote that the PR's base branch has the change, because a merge can be queued or refused.

## 3. Clean up

Delete only what belongs to the merged PR: its worktree, its local branch, its remote branch, and the containers and temporary files made for it. Other worktrees and branches may be someone's running work, so leave them alone and do not list them as rubbish.

Before you delete, look at what is there:

- **Worktree**: are there uncommitted changes, or ignored files that a person wrote, such as notes or plans? Keep the worktree and say what is in it, unless the project says where to copy them.
- **Local branch**: is every commit in the merged PR? After a squash merge Git says "not fully merged" even when it is, so compare the tip of the branch with the last commit of the PR. Use `git branch -D` only when they are the same.
- **Remote branch**: did someone push to it after the merge? Read its tip with `git ls-remote` and compare it with the last commit of the PR in the same way. If they differ, keep the remote branch and say which commits are not merged.
- **Base branch**: does another open PR target this branch? Then keep the remote branch and say so.

Leave the worktree before you delete it. If deleting something would also delete a database or other data, ask first.

## 4. Say what is left

Look for work that the merge did not finish: a release or deployment, an issue that is still open, a local default branch that is behind, follow-ups that came up in the conversation, and anything you kept in step 3.

Report in this order: what you merged, what you deleted, what you kept and why, what is left. If nothing is left, say exactly that. Do not start on the leftovers.
