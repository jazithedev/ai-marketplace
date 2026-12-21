#!/usr/bin/env python3
"""await — watch a Jira ticket, a GitHub PR or a GitLab MR until it is your turn.

Commands (all print one JSON object on stdout):

  start <url> [--every 10m] [--for 7d] [--jira FILE]
      Save a start snapshot and return the wait id, title, role and cron spec.
  check <id> [--jira FILE]
      Compare the current state with the start snapshot. verdict is one of:
      continue | stop | expired | give_up | error.
  fail <id> <reason>
      Record a failed check made outside the script (a Jira connector error).
  set-job <id> <job-id>
      Remember the cron job that runs the checks, so it can be cancelled.
  stop <id>
      Remove the wait.
  list
      Show the active waits.

GitHub goes through `gh`, GitLab through `glab api` (or curl with $GITLAB_TOKEN).
Jira is read by Claude through the Atlassian connector and passed in as a
normalized JSON file (see references/jira.md), because the connector is not
reachable from a script.

Every check compares with the *start* snapshot, never the previous check, so a
check missed while the computer was off is caught up by the next one.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

STATE_DIR = os.path.expanduser(os.environ.get("AWAIT_STATE_DIR", "~/.claude/await"))
MAX_FAILURES = 3
EXCERPT = 160

GH_URL = re.compile(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)")
GL_URL = re.compile(r"https?://([^/]+)/(.+?)/-/merge_requests/(\d+)")
JIRA_URL = re.compile(r"https?://([^/]+\.atlassian\.net)/(?:jira/(?:software/)?(?:c/)?)?browse/([A-Z][A-Z0-9_]+-\d+)")
JIRA_KEY = re.compile(r"^[A-Z][A-Z0-9_]+-\d+$")


class FetchError(RuntimeError):
    """Reading the watched resource failed."""


# ---------------------------------------------------------------- helpers

def now() -> datetime:
    override = os.environ.get("AWAIT_NOW")
    if override:
        return parse_time(override)
    return datetime.now(timezone.utc)


def parse_time(value: str) -> datetime:
    value = value.strip().replace("Z", "+00:00")
    m = re.match(r"^(.*[+-]\d\d)(\d\d)$", value)  # Jira: +0000
    if m:
        value = f"{m.group(1)}:{m.group(2)}"
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def parse_duration(text: str) -> timedelta:
    m = re.fullmatch(r"(\d+)\s*([mhd])", text.strip().lower())
    if not m:
        raise ValueError(f"bad duration {text!r}: use e.g. 10m, 2h, 7d")
    n, unit = int(m.group(1)), m.group(2)
    if n <= 0:
        raise ValueError("duration must be positive")
    return {"m": timedelta(minutes=n), "h": timedelta(hours=n), "d": timedelta(days=n)}[unit]


def cron_for(every: timedelta, seed: str) -> str:
    """A cron spec for the interval, offset off :00 so many waits don't align."""
    minutes = int(every.total_seconds() // 60)
    offset = int(hashlib.sha1(seed.encode()).hexdigest(), 16)
    if minutes < 60:
        if 60 % minutes:
            raise ValueError("a minute interval must divide 60 (5m, 10m, 15m, 20m, 30m)")
        return f"{offset % minutes}-59/{minutes} * * * *"
    hours = minutes // 60
    if minutes % 60 or 24 % hours:
        raise ValueError("an hour interval must be whole hours that divide 24")
    return f"{offset % 60} */{hours} * * *"


def excerpt(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= EXCERPT else text[: EXCERPT - 1] + "…"


def digest(text: str) -> str:
    return hashlib.sha1((text or "").encode()).hexdigest()[:12]


def mentions_login(body: str, login: str) -> bool:
    return bool(re.search(rf"(?<![\w/.-])@{re.escape(login)}(?![\w-])", body or "", re.I))


def emit(obj: dict) -> None:
    json.dump(obj, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


# ---------------------------------------------------------------- state

def state_path(wait_id: str) -> str:
    return os.path.join(STATE_DIR, f"{wait_id}.json")


def load_state(wait_id: str) -> dict:
    try:
        with open(state_path(wait_id)) as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise SystemExit(f"no active wait with id {wait_id!r}; run `list`")


def save_state(state: dict) -> None:
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = state_path(state["id"]) + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, state_path(state["id"]))


# ---------------------------------------------------------------- targets

def parse_target(url: str) -> dict:
    url = url.strip()
    if m := GH_URL.match(url):
        owner, repo, num = m.groups()
        return {"source": "github", "owner": owner, "repo": repo, "number": int(num),
                "id": f"gh-{owner}-{repo}-{num}".lower(),
                "url": f"https://github.com/{owner}/{repo}/pull/{num}"}
    if m := JIRA_URL.match(url):
        site, key = m.groups()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        focus = (q.get("focusedCommentId") or [None])[0]
        return {"source": "jira", "site": site, "key": key, "focus_comment": focus,
                "id": f"jira-{key}".lower() + (f"-c{focus}" if focus else ""),
                "url": f"https://{site}/browse/{key}" + (f"?focusedCommentId={focus}" if focus else "")}
    if JIRA_KEY.match(url):
        return {"source": "jira", "site": None, "key": url, "focus_comment": None,
                "id": f"jira-{url}".lower(), "url": url}
    if m := GL_URL.match(url):
        host, path, iid = m.groups()
        slug = re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-")
        return {"source": "gitlab", "host": host, "project": path, "iid": int(iid),
                "id": f"gl-{slug}-{iid}",
                "url": f"https://{host}/{path}/-/merge_requests/{iid}"}
    raise SystemExit(f"unsupported URL {url!r}: give a Jira ticket or comment, a GitHub PR or a GitLab MR")


# ---------------------------------------------------------------- GitHub

def _run(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except FileNotFoundError as exc:
        raise FetchError(f"{cmd[0]} not found") from exc
    except subprocess.TimeoutExpired as exc:
        raise FetchError(f"{cmd[0]} timed out") from exc
    if proc.returncode != 0:
        raise FetchError(f"{' '.join(cmd[:3])}: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout


def checks_state(rollup: list[dict]) -> str:
    states = set()
    for c in rollup or []:
        s = (c.get("conclusion") or c.get("state") or c.get("status") or "").upper()
        states.add(s)
    if not states:
        return "none"
    if states & {"FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "FAILED"}:
        return "failing"
    if states & {"PENDING", "QUEUED", "IN_PROGRESS", "EXPECTED", "WAITING", "RUNNING", "CREATED"}:
        return "pending"
    return "passing"


def fetch_github(t: dict) -> dict:
    me = _run(["gh", "api", "user", "--jq", ".login"]).strip()
    fields = ("number,title,url,state,isDraft,author,headRefOid,reviewRequests,"
              "reviews,comments,labels,statusCheckRollup")
    pr = json.loads(_run(["gh", "pr", "view", t["url"], "--json", fields]))
    raw = _run(["gh", "api", "--paginate", "--slurp",
                f"repos/{t['owner']}/{t['repo']}/pulls/{t['number']}/comments"])
    pages = json.loads(raw or "[]")
    review_comments = [c for page in pages for c in (page if isinstance(page, list) else [page])]

    items = []
    for c in pr.get("comments") or []:
        items.append({"id": f"ic{c.get('id')}", "kind": "comment", "thread": None,
                      "author": (c.get("author") or {}).get("login"), "created": c.get("createdAt"),
                      "mentions_me": mentions_login(c.get("body", ""), me),
                      "digest": digest(c.get("body", "")), "excerpt": excerpt(c.get("body", ""))})
    for r in pr.get("reviews") or []:
        if (r.get("state") or "").upper() == "PENDING":
            continue
        items.append({"id": f"rv{r.get('id')}", "kind": "review", "thread": None,
                      "review_state": r.get("state"),
                      "author": (r.get("author") or {}).get("login"), "created": r.get("submittedAt"),
                      "mentions_me": mentions_login(r.get("body", ""), me),
                      "digest": digest(r.get("body", "")), "excerpt": excerpt(r.get("body", ""))})
    for c in review_comments:
        if not c.get("id"):
            continue
        items.append({"id": f"rc{c['id']}", "kind": "review_comment",
                      "thread": f"rc{c.get('in_reply_to_id') or c['id']}",
                      "author": (c.get("user") or {}).get("login"), "created": c.get("created_at"),
                      "mentions_me": mentions_login(c.get("body", ""), me),
                      "digest": digest(c.get("body", "")), "excerpt": excerpt(c.get("body", ""))})

    requested = []
    for rr in pr.get("reviewRequests") or []:
        requested.append(rr.get("login") or rr.get("slug") or rr.get("name"))
    author = (pr.get("author") or {}).get("login")
    return {
        "me": me, "title": pr.get("title"), "author": author,
        "state": pr.get("state"), "draft": pr.get("isDraft"),
        "head": pr.get("headRefOid"), "review_requested_me": me in requested,
        "approvals": sorted({i["author"] for i in items
                             if i.get("review_state") == "APPROVED" and i["author"] != me}),
        "labels": sorted(l.get("name") for l in pr.get("labels") or []),
        "checks": checks_state(pr.get("statusCheckRollup")),
        "items": items,
    }


# ---------------------------------------------------------------- GitLab

def _gitlab(t: dict, path: str) -> object:
    """GET a GitLab API path (all pages). glab first, then curl + $GITLAB_TOKEN."""
    if shutil.which("glab"):
        env_host = ["--hostname", t["host"]] if t["host"] != "gitlab.com" else []
        out = _run(["glab", "api", *env_host, "--paginate", path]).strip()
        # --paginate prints one JSON document per page, back to back.
        docs, pos, dec = [], 0, json.JSONDecoder()
        while pos < len(out):
            doc, pos = dec.raw_decode(out, pos)
            docs.append(doc)
            while pos < len(out) and out[pos].isspace():
                pos += 1
        if docs and all(isinstance(d, list) for d in docs):
            return [x for d in docs for x in d]
        return docs[0] if docs else None
    token = os.environ.get("GITLAB_TOKEN")
    if not token:
        raise FetchError("glab not found and GITLAB_TOKEN not set")
    results, page, paged = [], 1, False
    while True:
        sep = "&" if "?" in path else "?"
        url = f"https://{t['host']}/api/v4/{path}{sep}per_page=100&page={page}"
        req = urllib.request.Request(url, headers={"PRIVATE-TOKEN": token})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode())
                next_page = resp.headers.get("X-Next-Page")
        except Exception as exc:  # noqa: BLE001 — any network error is a failed check
            raise FetchError(f"GitLab API {path}: {exc}") from exc
        if not isinstance(data, list):
            return data
        paged = True
        results.extend(data)
        if not next_page:
            return results if paged else data
        page = int(next_page)


def fetch_gitlab(t: dict) -> dict:
    proj = urllib.parse.quote(t["project"], safe="")
    base = f"projects/{proj}/merge_requests/{t['iid']}"
    me = _gitlab(t, "user")["username"]
    mr = _gitlab(t, base)
    discussions = _gitlab(t, f"{base}/discussions") or []
    try:
        approvals = _gitlab(t, f"{base}/approvals") or {}
    except FetchError:
        approvals = {}

    items, rerequested = [], []
    for d in discussions:
        notes = d.get("notes") or []
        is_diff = any(n.get("type") == "DiffNote" for n in notes)
        for n in notes:
            body = n.get("body", "")
            author = (n.get("author") or {}).get("username")
            if n.get("system"):
                if re.search(rf"requested review from .*@{re.escape(me)}\b", body) and author != me:
                    rerequested.append({"id": f"n{n['id']}", "author": author,
                                        "created": n.get("created_at")})
                continue
            items.append({"id": f"n{n['id']}", "kind": "review_comment" if is_diff else "comment",
                          "thread": f"d{d.get('id')}" if len(notes) > 1 or is_diff or not d.get("individual_note") else None,
                          "author": author, "created": n.get("created_at"),
                          "mentions_me": mentions_login(body, me),
                          "digest": digest(body), "excerpt": excerpt(body)})
    pipeline = (mr.get("head_pipeline") or {}).get("status") or ""
    return {
        "me": me, "title": mr.get("title"), "author": (mr.get("author") or {}).get("username"),
        "state": (mr.get("state") or "").upper(), "draft": mr.get("draft"),
        "head": mr.get("sha"),
        "review_requested_me": any(r.get("username") == me for r in mr.get("reviewers") or []),
        "rerequests": rerequested,
        "approvals": sorted({(a.get("user") or {}).get("username")
                             for a in approvals.get("approved_by") or []} - {me}),
        "labels": sorted(mr.get("labels") or []),
        "checks": {"success": "passing", "failed": "failing", "": "none",
                   "canceled": "failing", "skipped": "passing", "manual": "pending"}.get(pipeline, "pending"),
        "items": items,
    }


# ---------------------------------------------------------------- Jira

def load_jira(path: str, t: dict) -> dict:
    """Read the normalized file Claude wrote from the Atlassian connector."""
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise FetchError(f"cannot read Jira snapshot {path}: {exc}") from exc
    for key in ("me", "status"):
        if key not in data:
            raise FetchError(f"Jira snapshot is missing {key!r}; see references/jira.md")
    me = data["me"]
    items = []
    for c in data.get("comments") or []:
        body = c.get("body") or c.get("excerpt") or ""
        mentions = set(c.get("mentions") or [])
        mentions |= set(re.findall(r'data-user-id="([^"]+)"', body))
        mentions |= set(re.findall(r"\[~accountid:([^\]]+)\]", body))
        items.append({"id": f"c{c['id']}", "kind": "comment",
                      "thread": f"c{c['parent_id']}" if c.get("parent_id") else None,
                      "parent": f"c{c['parent_id']}" if c.get("parent_id") else None,
                      "author": c.get("author_id"), "author_name": c.get("author_name"),
                      "created": c.get("created"), "mentions_me": me in mentions,
                      "digest": c.get("digest") or digest(body), "excerpt": excerpt(body)})
    return {
        "me": me, "title": data.get("title"), "author": None,
        "state": data["status"], "assignee": data.get("assignee"),
        "updated": data.get("updated"),
        "items": items,
    }


def fetch(t: dict, jira_file: str | None) -> dict:
    if t["source"] == "github":
        return fetch_github(t)
    if t["source"] == "gitlab":
        return fetch_gitlab(t)
    return load_jira(jira_file, t)


# ---------------------------------------------------------------- the rules

def role_for(t: dict, snap: dict) -> str:
    if t["source"] == "jira":
        return "comment" if t.get("focus_comment") else "ticket"
    return "author" if snap.get("author") == snap.get("me") else "reviewer"


def compare(state: dict, cur: dict) -> dict:
    """Pure: the start snapshot vs now -> stop reasons and summary lines."""
    base, me, role, src = state["snapshot"], state["snapshot"]["me"], state["role"], state["source"]
    stop, notes = [], []
    who = lambda i: i.get("author_name") or i.get("author") or "someone"  # noqa: E731

    # state / status
    if cur.get("state") != base.get("state"):
        if src == "jira":
            stop.append(f"status {base['state']} → {cur['state']}")
        else:
            stop.append(f"{(cur.get('state') or '').lower()} (was {(base.get('state') or '').lower()})")

    old = {i["id"]: i for i in base["items"]}
    my_threads = {i["thread"] for i in cur["items"] if i.get("thread") and i["author"] == me}
    focus = state.get("focus_comment")

    started = parse_time(state["started_at"]) if state.get("started_at") else None
    for i in cur["items"]:
        if i["author"] == me:
            continue
        if src == "jira" and started and i.get("created") and parse_time(i["created"]) < started:
            continue  # Jira passes only new comments; an older one slipped in
        if src != "jira" and str(i.get("author") or "").endswith("[bot]"):
            if i["id"] not in old:
                notes.append(f"{i['kind'].replace('_', ' ')} by {who(i)}: {i['excerpt']}")
            continue
        if i["id"] in old:
            if old[i["id"]]["digest"] != i["digest"]:
                notes.append(f"{who(i)} edited a {i['kind'].replace('_', ' ')}: {i['excerpt']}")
            continue
        text = f"{who(i)}: {i['excerpt']}" if i["excerpt"] else who(i)
        if i.get("mentions_me"):
            stop.append(f"mention by {text}")
        elif src == "jira" and focus and i.get("parent") == f"c{focus}":
            stop.append(f"reply to the watched comment by {text}")
        elif src != "jira" and i.get("thread") and i["thread"] in my_threads:
            stop.append(f"reply in your thread by {text}")
        elif src != "jira" and role == "author" and i["kind"] in ("review", "review_comment"):
            label = (i.get("review_state") or "review").lower().replace("_", " ")
            stop.append(f"{label} by {text}")
        else:
            notes.append(f"{i['kind'].replace('_', ' ')} by {text}")

    if src == "jira":
        if cur.get("assignee") != base.get("assignee"):
            notes.append(f"assignee {base.get('assignee')} → {cur.get('assignee')}")
        if cur.get("title") != base.get("title"):
            notes.append(f"title changed to {cur.get('title')!r}")
    else:
        new_approvals = sorted(set(cur.get("approvals") or []) - set(base.get("approvals") or []))
        if new_approvals and role == "author" and src == "gitlab":
            stop.append("approved by " + ", ".join(new_approvals))
        elif new_approvals and src == "gitlab":
            notes.append("approved by " + ", ".join(new_approvals))
        if role == "reviewer":
            if cur.get("head") != base.get("head"):
                stop.append("new commits pushed")
            if cur.get("review_requested_me") and not base.get("review_requested_me"):
                stop.append("your review was requested again")
            seen = {r["id"] for r in base.get("rerequests") or []}
            if any(r["id"] not in seen for r in cur.get("rerequests") or []):
                if "your review was requested again" not in stop:
                    stop.append("your review was requested again")
        elif cur.get("head") != base.get("head"):
            notes.append("new commits pushed")
        if cur.get("checks") != base.get("checks"):
            notes.append(f"checks {base.get('checks')} → {cur.get('checks')}")
        if cur.get("labels") != base.get("labels"):
            notes.append(f"labels {base.get('labels')} → {cur.get('labels')}")
        if cur.get("draft") != base.get("draft"):
            notes.append("marked ready for review" if not cur.get("draft") else "marked as draft")

    return {"stop_reasons": stop, "summary": notes}


# ---------------------------------------------------------------- commands

def cmd_start(args) -> None:
    t = parse_target(args.url)
    if t["source"] == "jira" and not args.jira:
        raise SystemExit("Jira needs --jira FILE: read the ticket with the Atlassian connector first")
    every, limit = parse_duration(args.every), parse_duration(getattr(args, "for"))
    try:
        snap = fetch(t, args.jira)
    except FetchError as exc:
        emit({"verdict": "error", "error": str(exc)})
        sys.exit(1)
    if t["source"] != "jira" and snap.get("state") in ("MERGED", "CLOSED"):
        emit({"verdict": "already_closed", "url": t["url"], "title": snap.get("title"),
              "state": snap["state"]})
        return
    started = now()
    state = {**t, "role": role_for(t, snap), "every": args.every, "cron": cron_for(every, t["id"]),
             "started_at": started.isoformat(), "deadline": (started + limit).isoformat(),
             "failures": 0, "checks": 0, "job_id": None, "snapshot": snap}
    save_state(state)
    emit({"id": t["id"], "source": t["source"], "url": t["url"], "title": snap.get("title"),
          "role": state["role"], "state": snap.get("state"), "cron": state["cron"],
          "deadline": state["deadline"], "state_file": state_path(t["id"])})


def _finish(state: dict, verdict: str, extra: dict) -> None:
    emit({"verdict": verdict, "id": state["id"], "url": state["url"],
          "title": state["snapshot"].get("title"), "job_id": state.get("job_id"),
          "started_at": state["started_at"], "checks": state["checks"], **extra})


def cmd_check(args) -> None:
    state = load_state(args.id)
    if state["source"] == "jira" and not args.jira:
        emit({"verdict": "need_jira", "id": state["id"], "key": state["key"], "site": state.get("site"),
              "me": state["snapshot"]["me"], "started_at": state["started_at"],
              "last_updated": state.get("jira_last_updated") or state["snapshot"].get("updated")})
        return
    state["checks"] += 1
    if now() >= parse_time(state["deadline"]):
        save_state(state)
        _finish(state, "expired", {"stop_reasons": [], "summary": []})
        return
    try:
        cur = fetch(state, args.jira)
    except FetchError as exc:
        state["failures"] += 1
        save_state(state)
        verdict = "give_up" if state["failures"] >= MAX_FAILURES else "error"
        _finish(state, verdict, {"error": str(exc), "failures": state["failures"]})
        return
    state["failures"] = 0
    if state["source"] == "jira":
        # Claude reads comments only when the ticket's `updated` moved, so keep
        # every new comment seen so far: the final summary needs all of them.
        seen = {i["id"]: i for i in state.get("jira_items") or []}
        seen.update({i["id"]: i for i in cur["items"]})
        cur["items"] = list(seen.values())
        state["jira_items"] = cur["items"]
        state["jira_last_updated"] = cur.get("updated")
    result = compare(state, cur)
    state["last_check"] = now().isoformat()
    save_state(state)
    _finish(state, "stop" if result["stop_reasons"] else "continue", result)


def cmd_fail(args) -> None:
    state = load_state(args.id)
    state["checks"] += 1
    state["failures"] += 1
    save_state(state)
    verdict = "give_up" if state["failures"] >= MAX_FAILURES else "error"
    _finish(state, verdict, {"error": args.reason, "failures": state["failures"]})


def cmd_set_job(args) -> None:
    state = load_state(args.id)
    state["job_id"] = args.job_id
    save_state(state)
    emit({"id": state["id"], "job_id": args.job_id})


def cmd_stop(args) -> None:
    state = load_state(args.id)
    os.remove(state_path(args.id))
    emit({"id": args.id, "stopped": True, "job_id": state.get("job_id")})


def cmd_list(_args) -> None:
    waits = []
    if os.path.isdir(STATE_DIR):
        for name in sorted(os.listdir(STATE_DIR)):
            if name.endswith(".json"):
                with open(os.path.join(STATE_DIR, name)) as fh:
                    s = json.load(fh)
                waits.append({k: s.get(k) for k in
                              ("id", "url", "role", "started_at", "deadline", "checks", "job_id")}
                             | {"title": s["snapshot"].get("title")})
    emit({"waits": waits})


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="await_check")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("url")
    s.add_argument("--every", default="10m")
    s.add_argument("--for", default="7d")
    s.add_argument("--jira")
    s.set_defaults(func=cmd_start)
    c = sub.add_parser("check")
    c.add_argument("id")
    c.add_argument("--jira")
    c.set_defaults(func=cmd_check)
    f = sub.add_parser("fail")
    f.add_argument("id")
    f.add_argument("reason")
    f.set_defaults(func=cmd_fail)
    j = sub.add_parser("set-job")
    j.add_argument("id")
    j.add_argument("job_id")
    j.set_defaults(func=cmd_set_job)
    st = sub.add_parser("stop")
    st.add_argument("id")
    st.set_defaults(func=cmd_stop)
    sub.add_parser("list").set_defaults(func=cmd_list)
    args = p.parse_args(argv)
    try:
        args.func(args)
    except ValueError as exc:
        raise SystemExit(str(exc))


if __name__ == "__main__":
    main()
