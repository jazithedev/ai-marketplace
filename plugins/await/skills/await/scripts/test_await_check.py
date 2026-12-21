import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from await_check import compare, cron_for, parse_duration, parse_target, load_jira  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "await_check.py")
ME = "acc-me"


def item(id_, author, kind="comment", thread=None, mentions_me=False, digest="d", **kw):
    return {"id": id_, "kind": kind, "thread": thread, "author": author, "created": "2026-12-21T10:00:00Z",
            "mentions_me": mentions_me, "digest": digest, "excerpt": f"text {id_}", **kw}


def pr(items=(), **kw):
    base = {"me": "me", "author": "me", "state": "OPEN", "draft": False, "head": "a1",
            "review_requested_me": False, "approvals": [], "labels": [], "checks": "passing",
            "items": list(items)}
    return {**base, **kw}


def state(source, role, snapshot, focus=None):
    return {"source": source, "role": role, "snapshot": snapshot, "focus_comment": focus}


class TargetTest(unittest.TestCase):
    def test_parses_each_source(self):
        gh = parse_target("https://github.com/Acme/Tools/pull/12")
        self.assertEqual((gh["source"], gh["id"]), ("github", "gh-acme-tools-12"))
        gl = parse_target("https://gitlab.com/grp/sub/proj/-/merge_requests/7")
        self.assertEqual((gl["source"], gl["project"], gl["iid"]), ("gitlab", "grp/sub/proj", 7))
        jc = parse_target("https://acme.atlassian.net/browse/BI-5358?focusedCommentId=171622")
        self.assertEqual((jc["key"], jc["focus_comment"], jc["id"]), ("BI-5358", "171622", "jira-bi-5358-c171622"))
        self.assertEqual(parse_target("BI-1")["source"], "jira")
        jb = parse_target("https://acme.atlassian.net/jira/browse/BI-7")
        self.assertEqual((jb["key"], jb["url"]), ("BI-7", "https://acme.atlassian.net/browse/BI-7"))

    def test_rejects_other_urls(self):
        with self.assertRaises(SystemExit):
            parse_target("https://example.com/x")


class ScheduleTest(unittest.TestCase):
    def test_cron_is_off_the_hour_and_stable(self):
        spec = cron_for(timedelta(minutes=10), "gh-x-1")
        self.assertRegex(spec, r"^\d-59/10 \* \* \* \*$")
        self.assertEqual(spec, cron_for(timedelta(minutes=10), "gh-x-1"))
        self.assertRegex(cron_for(timedelta(hours=2), "id"), r"^\d+ \*/2 \* \* \*$")

    def test_rejects_uneven_intervals(self):
        for bad in (timedelta(minutes=7), timedelta(minutes=90)):
            with self.assertRaises(ValueError):
                cron_for(bad, "id")
        with self.assertRaises(ValueError):
            parse_duration("soon")


class JiraRulesTest(unittest.TestCase):
    def snap(self, items=(), **kw):
        return {"me": ME, "state": "In Review", "assignee": "Me", "items": list(items),
                "title": "T", **kw}

    def test_comment_mentioning_me_stops(self):
        s = state("jira", "ticket", self.snap())
        r = compare(s, self.snap([item("c1", "acc-ann", mentions_me=True, author_name="Ann")]))
        self.assertEqual(len(r["stop_reasons"]), 1)
        self.assertIn("Ann", r["stop_reasons"][0])

    def test_comment_without_mention_only_goes_to_summary(self):
        s = state("jira", "ticket", self.snap())
        r = compare(s, self.snap([item("c1", "acc-ann")]))
        self.assertEqual(r["stop_reasons"], [])
        self.assertEqual(len(r["summary"]), 1)

    def test_my_own_comment_is_ignored(self):
        s = state("jira", "ticket", self.snap())
        r = compare(s, self.snap([item("c1", ME, mentions_me=True)]))
        self.assertEqual(r, {"stop_reasons": [], "summary": []})

    def test_any_status_change_stops(self):
        s = state("jira", "ticket", self.snap())
        r = compare(s, self.snap(state="In Testing"))
        self.assertEqual(r["stop_reasons"], ["status In Review → In Testing"])

    def test_assignee_and_title_changes_go_to_summary(self):
        s = state("jira", "ticket", self.snap())
        r = compare(s, self.snap(assignee="Ann", title="New"))
        self.assertEqual(r["stop_reasons"], [])
        self.assertEqual(len(r["summary"]), 2)

    def test_comment_older_than_the_wait_is_ignored(self):
        s = {**state("jira", "ticket", self.snap()), "started_at": "2026-12-21T12:00:00+00:00"}
        r = compare(s, self.snap([item("c1", "acc-ann", mentions_me=True)]))
        self.assertEqual(r["stop_reasons"], [])

    def test_reply_to_watched_comment_stops(self):
        s = state("jira", "comment", self.snap(), focus="100")
        r = compare(s, self.snap([item("c2", "acc-ann", parent="c100")]))
        self.assertEqual(len(r["stop_reasons"]), 1)


class PullRequestAuthorTest(unittest.TestCase):
    def test_review_stops(self):
        s = state("github", "author", pr())
        r = compare(s, pr([item("rv1", "bob", kind="review", review_state="CHANGES_REQUESTED")]))
        self.assertTrue(r["stop_reasons"][0].startswith("changes requested by bob"))

    def test_plain_comment_does_not_stop_but_mention_does(self):
        s = state("github", "author", pr())
        self.assertEqual(compare(s, pr([item("ic1", "bob")]))["stop_reasons"], [])
        self.assertEqual(len(compare(s, pr([item("ic1", "bob", mentions_me=True)]))["stop_reasons"]), 1)

    def test_merge_stops_and_ci_is_summary(self):
        s = state("github", "author", pr())
        r = compare(s, pr(state="MERGED", checks="failing"))
        self.assertEqual(r["stop_reasons"], ["merged (was open)"])
        self.assertEqual(r["summary"], ["checks passing → failing"])

    def test_bot_review_is_summary(self):
        s = state("github", "author", pr())
        r = compare(s, pr([item("rv1", "copilot[bot]", kind="review", review_state="COMMENTED")]))
        self.assertEqual(r["stop_reasons"], [])

    def test_gitlab_approval_stops(self):
        s = state("gitlab", "author", pr())
        self.assertEqual(compare(s, pr(approvals=["bob"]))["stop_reasons"], ["approved by bob"])


class PullRequestReviewerTest(unittest.TestCase):
    def base(self, items=(), **kw):
        return pr(items, author="bob", **kw)

    def test_new_commits_stop(self):
        s = state("github", "reviewer", self.base())
        self.assertEqual(compare(s, self.base(head="b2"))["stop_reasons"], ["new commits pushed"])

    def test_reply_in_my_thread_stops_other_threads_do_not(self):
        mine = item("rc1", "me", kind="review_comment", thread="rc1")
        s = state("github", "reviewer", self.base([mine]))
        reply = item("rc2", "bob", kind="review_comment", thread="rc1")
        other = item("rc3", "bob", kind="review_comment", thread="rc9")
        r = compare(s, self.base([mine, reply, other]))
        self.assertEqual(len(r["stop_reasons"]), 1)
        self.assertIn("reply in your thread", r["stop_reasons"][0])

    def test_rerequest_stops(self):
        s = state("github", "reviewer", self.base())
        r = compare(s, self.base(review_requested_me=True))
        self.assertEqual(r["stop_reasons"], ["your review was requested again"])

    def test_review_by_someone_else_is_summary(self):
        s = state("github", "reviewer", self.base())
        r = compare(s, self.base([item("rv1", "carol", kind="review", review_state="APPROVED")]))
        self.assertEqual(r["stop_reasons"], [])


class JiraFileTest(unittest.TestCase):
    def test_reads_mentions_from_html_body(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"me": ME, "status": "Open", "comments": [
                {"id": "1", "author_id": "a", "body": f'<span data-user-id="{ME}">@Me</span> hi'}]}, fh)
        snap = load_jira(fh.name, {})
        os.unlink(fh.name)
        self.assertTrue(snap["items"][0]["mentions_me"])
        self.assertEqual(snap["items"][0]["excerpt"], "@Me hi")


class CommandLineTest(unittest.TestCase):
    def run_cli(self, *args, now="2026-12-21T10:00:00Z"):
        env = {**os.environ, "AWAIT_STATE_DIR": self.dir, "AWAIT_NOW": now}
        out = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def jira(self, comments=(), status="In Review"):
        path = os.path.join(self.dir, "in.json.txt")
        with open(path, "w") as fh:
            json.dump({"me": ME, "title": "T", "status": status, "comments": list(comments)}, fh)
        return path

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_jira_cycle(self):
        url = "https://acme.atlassian.net/browse/BI-1"
        started = self.run_cli("start", url, "--jira", self.jira(), "--for", "1d")
        self.assertEqual(started["id"], "jira-bi-1")
        self.run_cli("set-job", "jira-bi-1", "job42")
        self.assertEqual(self.run_cli("check", "jira-bi-1")["verdict"], "need_jira")
        self.assertEqual(self.run_cli("check", "jira-bi-1", "--jira", self.jira())["verdict"], "continue")
        note = self.run_cli("check", "jira-bi-1", "--jira",
                            self.jira([{"id": "8", "author_id": "y", "excerpt": "fyi",
                                        "created": "2026-12-21T10:02:00Z"}]))
        self.assertEqual(note["verdict"], "continue")
        hit = self.run_cli("check", "jira-bi-1", "--jira",
                           self.jira([{"id": "9", "author_id": "x", "mentions": [ME], "excerpt": "ping",
                                       "created": "2026-12-21T10:05:00Z"}]))
        self.assertEqual((hit["verdict"], hit["job_id"], hit["checks"]), ("stop", "job42", 3))
        self.assertEqual(hit["summary"], ["comment by y: fyi"])  # kept from the earlier check
        late = self.run_cli("check", "jira-bi-1", "--jira", self.jira(), now="2026-12-23T10:00:00Z")
        self.assertEqual(late["verdict"], "expired")
        self.assertTrue(self.run_cli("stop", "jira-bi-1")["stopped"])
        self.assertEqual(self.run_cli("list")["waits"], [])

    def test_three_failures_give_up(self):
        self.run_cli("start", "BI-2", "--jira", self.jira())
        verdicts = [self.run_cli("fail", "jira-bi-2", "connector down")["verdict"] for _ in range(3)]
        self.assertEqual(verdicts, ["error", "error", "give_up"])


if __name__ == "__main__":
    unittest.main()
