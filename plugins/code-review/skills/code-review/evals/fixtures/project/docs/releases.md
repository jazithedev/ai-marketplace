# Releases

- A release tag (`v1.8.0`) is cut from `main`.
- A hotfix tag (`v1.8.1`) is cut from a side branch that starts at the last release tag.
- After a hotfix is live, its side branch is squash-merged into `main` and deleted.
- Every tag starts the production pipeline.
