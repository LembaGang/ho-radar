"""Tests for radar.collect. No test touches the network: every fetch goes
through a fake that serves the de-identified fixtures."""

import contextlib
import copy
import datetime
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from radar import collect, dryrun, sources  # noqa: E402

FIX = ROOT / "tests" / "fixtures"

BANNED_KEYS = {"login", "user", "author", "committer", "email", "name", "body",
               "avatar_url", "gravatar_id", "creator"}
URL_KEYS = {"html_url", "link", "url", "newest_url"}
# an "@" directly after a word character, dot, plus or hyphen looks like an
# email address; "@scope/package" at the start of a word does not
EMAIL_LIKE = re.compile(r"[\w.+-]@")

D1 = "2026-10-22"
D2 = "2026-10-23"
D3 = "2026-10-24"

URL = dict((s["id"], s["url"]) for s in sources.SOURCES)
FILES = {
    "x402-issue-2291": "x402_issue_2291.json",
    "x402-issue-2332": "x402_issue_2332.json",
    "x402-issue-2357": "x402_issue_2357.json",
    "argentum-core-commits": "argentum_commits.json",
    "argentum-core-releases": "argentum_releases.json",
    "mcp-pr-2133": "mcp_pull_2133.json",
    "mcp-commits": "mcp_commits.json",
    "mcp-pulls-updated": "mcp_pulls_updated.json",
    "agt-releases": "agt_releases.json",
    "agt-commits": "agt_commits.json",
    "cf-blog": "cf_blog_rss.xml",
    "cf-changelog": "cf_changelog_rss.xml",
    "ho-record": "ho_record.json",
}
NEWEST_URL = "https://headlessoracle.com/record/2026-10-21"
PAGE_URL = dict((s["id"], s["url"]) for s in sources.SOURCES if s["kind"] == "page")


def page_fixture(url):
    """The hand-written fixture a page source is served from, by what the
    real page is: a PDF, a JSON API, plain text (markdown, a draft, a CSV) or
    HTML."""
    if url.endswith(".pdf"):
        return "page_doc.pdf"
    if "holiday-master" in url or "monthList" in url:
        return "page_data.json"
    if url.endswith((".md", ".txt")) or url.endswith("/csv/"):
        return "page_spec.md"
    return "page_notice.html"


def read_fixture(name):
    return (FIX / name).read_bytes()


def comments_url(sid, page):
    return "%s/comments?per_page=1&page=%d" % (URL[sid], page)


def comment_payload(cid, issue_html_url):
    return [{"id": cid, "created_at": "2026-10-22T09:00:00Z",
             "html_url": "%s#issuecomment-%d" % (issue_html_url, cid)}]


class FakeNet(object):
    """Serves fixtures by URL and records every request."""

    def __init__(self):
        self.calls = []
        self.routes = {}
        for sid, fname in FILES.items():
            self.routes[URL[sid]] = (200, read_fixture(fname))
        self.routes[comments_url("x402-issue-2332", 236)] = (
            200, read_fixture("x402_issue_2332_lastcomment.json"))
        for sid, page in (("x402-issue-2291", 3), ("x402-issue-2357", 27)):
            issue = json.loads(read_fixture(FILES[sid]).decode("ascii"))
            self.set_json(comments_url(sid, page), comment_payload(111, issue["html_url"]))
        self.routes[NEWEST_URL] = (200, b"{}")
        for url in PAGE_URL.values():
            self.routes[url] = (200, read_fixture(page_fixture(url)))

    def fetch(self, url):
        self.calls.append(url)
        route = self.routes.get(url)
        if route is None:
            return 404, b"not routed"
        if isinstance(route, Exception):
            raise route
        return route

    def page_of(self, sid):
        return self.routes[PAGE_URL[sid]][1]

    def set_page(self, sid, body, status=200):
        self.routes[PAGE_URL[sid]] = (status, body)

    def json_of(self, sid_or_url):
        url = URL.get(sid_or_url, sid_or_url)
        return json.loads(self.routes[url][1].decode("utf-8"))

    def set_json(self, sid_or_url, obj, status=200):
        url = URL.get(sid_or_url, sid_or_url)
        self.routes[url] = (status, json.dumps(obj).encode("ascii"))

    def set_raw(self, sid_or_url, body, status=200):
        self.routes[URL.get(sid_or_url, sid_or_url)] = (status, body)

    def set_status(self, sid_or_url, status):
        self.routes[URL.get(sid_or_url, sid_or_url)] = (status, b"")

    def set_record_dates(self, newest, expected):
        rec = self.json_of("ho-record")
        rec["newest"]["date"] = newest
        rec["expected_newest_date"] = expected
        self.set_json("ho-record", rec)

    def count(self, url):
        return len([c for c in self.calls if c == url])

    def follow_date(self, date):
        """Make the record the one a run on `date` should see: newest is the
        previous UTC day, one record per day after the captured one."""
        n = (datetime.date.fromisoformat(date) - datetime.date.fromisoformat(D1)).days
        if n == 0:
            return
        rec = json.loads(read_fixture("ho_record.json").decode("ascii"))
        yesterday = (datetime.date.fromisoformat(date) - datetime.timedelta(days=1)).isoformat()
        rec["newest"]["date"] = yesterday
        rec["expected_newest_date"] = yesterday
        rec["newest"]["sequence"] += n
        rec["chain_head"]["sequence"] += n
        rec["records"] += n
        rec["newest"]["record_sha256"] = "%064x" % n
        self.set_json("ho-record", rec)


def fixture_commit(sha, message, date="2026-10-23T00:00:00Z"):
    return {"sha": sha,
            "html_url": "https://github.com/example/repo/commit/" + sha,
            "commit": {"message": message, "date": date}}


def prepend_commit(net, sid, commit):
    items = net.json_of(sid)
    items = [commit] + items[:-1]
    net.set_json(sid, items)


def rss_add_item(body, title, link, guid):
    item = ('<item><title>%s</title><link>%s</link>'
            '<guid isPermaLink="false">%s</guid>'
            '<pubDate>Thu, 22 Oct 2026 12:00:00 GMT</pubDate></item>\n    '
            % (title, link, guid)).encode("ascii")
    i = body.index(b"<item>")
    return body[:i] + item + body[i:]


class RadarCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ho-radar-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.data = os.path.join(self.tmp, "data")
        self.net = FakeNet()
        self.sleeps = []

    def run_day(self, date, net=None, data=None, now=None, follow=True, clock=None):
        net = net or self.net
        data = data or self.data
        if follow:
            net.follow_date(date)
        argv = ["--data-dir", data, "--date", date,
                "--now", now or (date + "T05:17:00Z")]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = collect.main(argv, fetch=net.fetch, sleep=self.sleeps.append, clock=clock)
        return code, self.summary(date, data)

    def summary(self, date, data=None):
        path = os.path.join(data or self.data, date, "summary.json")
        with open(path, "rb") as fh:
            return json.loads(fh.read().decode("ascii"))

    def snapshot(self, date, data=None):
        path = os.path.join(data or self.data, date, "snapshot.json")
        with open(path, "rb") as fh:
            return json.loads(fh.read().decode("ascii"))

    def verdicts(self, summary):
        return dict((k, v["verdict"]) for k, v in summary["monitors"].items())

    def page_source(self, summary, sid):
        for mon in summary["monitors"].values():
            for src in mon["sources"]:
                if src["id"] == sid and src["id"] in PAGE_URL:
                    return src
        self.fail("page source %s not in any monitor" % sid)

    def source(self, summary, monitor, sid):
        for s in summary["monitors"][monitor]["sources"]:
            if s["id"] == sid:
                return s
        self.fail("source %s not in monitor %s" % (sid, monitor))


class TestVerdicts(RadarCase):
    def test_01_first_run_all_three_monitors_baseline_and_record_ok(self):
        code, s = self.run_day(D1)
        self.assertEqual(self.verdicts(s), {
            "kill-trigger": "BASELINE", "x402-issues": "BASELINE",
            "mcp-registry": "BASELINE", "record": "OK",
            "exchange-notices": "BASELINE", "issuer-specs": "BASELINE"})
        self.assertEqual(code, 0)
        self.assertEqual(s["exit_code"], 0)
        self.assertIsNone(s["previous_date"])
        self.assertEqual(s["generated_at"], D1 + "T05:17:00Z")
        self.assertTrue(all(s["monitors"]["record"]["checks"].values()))
        for name in ("snapshot.json", "summary.json", "SUMMARY.md"):
            self.assertTrue(os.path.isfile(os.path.join(self.data, D1, name)))
        latest = json.loads(Path(self.data, "latest.json").read_text())
        self.assertEqual(latest["date"], D1)
        self.assertEqual(latest["summary"], "data/%s/summary.json" % D1)

    def test_02_second_run_with_identical_payloads_is_quiet(self):
        self.run_day(D1)
        code, s = self.run_day(D2)
        self.assertEqual(self.verdicts(s), {
            "kill-trigger": "QUIET", "x402-issues": "QUIET",
            "mcp-registry": "QUIET", "record": "OK",
            "exchange-notices": "QUIET", "issuer-specs": "QUIET"})
        self.assertEqual(code, 0)
        self.assertEqual(s["previous_date"], D1)
        for mon in ("kill-trigger", "x402-issues", "mcp-registry"):
            for src in s["monitors"][mon]["sources"]:
                self.assertFalse(src["moved"], src["id"])

    def test_03_x402_issue_comment_change_moves_x402_issues_only(self):
        self.run_day(D1)
        issue = self.net.json_of("x402-issue-2332")
        issue["comments"] = 237
        issue["updated_at"] = "2026-10-23T01:00:00Z"
        self.net.set_json("x402-issue-2332", issue)
        self.net.set_json(comments_url("x402-issue-2332", 237),
                          comment_payload(9999999999, issue["html_url"]))
        code, s = self.run_day(D2)
        self.assertEqual(self.verdicts(s), {
            "kill-trigger": "QUIET", "x402-issues": "MOVED",
            "mcp-registry": "QUIET", "record": "OK",
            "exchange-notices": "QUIET", "issuer-specs": "QUIET"})
        self.assertEqual(code, 0)
        moved = self.source(s, "x402-issues", "x402-issue-2332")
        self.assertTrue(moved["moved"])
        self.assertEqual(moved["changes"], ["comments", "last_comment", "updated_at"])
        for sid in ("x402-issue-2291", "x402-issue-2357", "argentum-core-commits",
                    "argentum-core-releases"):
            self.assertFalse(self.source(s, "x402-issues", sid)["moved"], sid)
        snap = self.snapshot(D2)
        entry = [e for e in snap["sources"] if e["id"] == "x402-issue-2332"][0]
        self.assertEqual(entry["data"]["last_comment"]["id"], 9999999999)
        self.assertEqual(entry["data"]["comments"], 237)

    def test_04_agt_commit_hits_only_when_message_matches_keywords(self):
        # a hit: the message line contains "signed receipts"
        self.run_day(D1)
        sha = "a" * 40
        prepend_commit(self.net, "agt-commits",
                       fixture_commit(sha, "feat: signed receipts for tool calls (#9999)"))
        _, s = self.run_day(D2)
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "MOVED")
        res = self.source(s, "kill-trigger", "agt-commits")
        self.assertTrue(res["moved"])
        self.assertEqual([h["sha"] for h in res["hits"]], [sha])
        self.assertEqual(res["hits"][0]["hit_terms"], ["receipt", "signed"])
        self.assertNotIn("message_line", res["hits"][0])
        self.assertNotIn("signed receipts for tool calls",
                         Path(self.data, D2, "snapshot.json").read_text())
        self.assertEqual(res["other_new_count"], 0)
        self.assertEqual(s["monitors"]["x402-issues"]["verdict"], "QUIET")
        self.assertEqual(s["monitors"]["mcp-registry"]["verdict"], "QUIET")

        # not a hit: "fix typo" is counted but not listed
        net = FakeNet()
        data = os.path.join(self.tmp, "data-typo")
        self.run_day(D1, net=net, data=data)
        prepend_commit(net, "agt-commits", fixture_commit("b" * 40, "fix typo"))
        _, s2 = self.run_day(D2, net=net, data=data)
        res2 = self.source(s2, "kill-trigger", "agt-commits")
        self.assertFalse(res2["moved"])
        self.assertEqual(res2["hits"], [])
        self.assertEqual(res2["other_new_count"], 1)
        self.assertEqual(s2["monitors"]["kill-trigger"]["verdict"], "QUIET")

    def test_05_new_cloudflare_blog_item_with_attestation_moves_kill_trigger(self):
        self.run_day(D1)
        body = self.net.routes[URL["cf-blog"]][1]
        self.net.set_raw("cf-blog", rss_add_item(
            body, "Attestation for every request", "https://blog.cloudflare.com/new-post/",
            "01NEWGUID"))
        _, s = self.run_day(D2)
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "MOVED")
        res = self.source(s, "kill-trigger", "cf-blog")
        self.assertTrue(res["moved"])
        self.assertEqual([h["guid"] for h in res["hits"]], ["01NEWGUID"])
        self.assertEqual(res["hits"][0]["title"], "Attestation for every request")
        # a new item that does not match is counted, not listed
        net = FakeNet()
        data = os.path.join(self.tmp, "data-plain")
        self.run_day(D1, net=net, data=data)
        net.set_raw("cf-blog", rss_add_item(
            net.routes[URL["cf-blog"]][1], "Faster images", "https://blog.cloudflare.com/img/", "01X"))
        _, s2 = self.run_day(D2, net=net, data=data)
        res2 = self.source(s2, "kill-trigger", "cf-blog")
        self.assertFalse(res2["moved"])
        self.assertEqual(res2["other_new_count"], 1)
        self.assertEqual(s2["monitors"]["kill-trigger"]["verdict"], "QUIET")

    def test_06_new_mcp_pull_about_registry_moves_mcp_registry(self):
        self.run_day(D1)
        pulls = self.net.json_of("mcp-pulls-updated")
        pulls = [{"number": 9001, "title": "Update registry schema", "state": "open",
                  "updated_at": "2026-10-23T02:00:00Z", "merged_at": None,
                  "html_url": "https://github.com/example/repo/pull/9001"}] + pulls[:-1]
        self.net.set_json("mcp-pulls-updated", pulls)
        _, s = self.run_day(D2)
        self.assertEqual(s["monitors"]["mcp-registry"]["verdict"], "MOVED")
        pr = self.source(s, "mcp-registry", "mcp-pr-2133")
        self.assertFalse(pr["moved"])
        self.assertEqual(pr["changes"], [])
        lst = self.source(s, "mcp-registry", "mcp-pulls-updated")
        self.assertTrue(lst["moved"])
        self.assertEqual([h["number"] for h in lst["hits"]], [9001])
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "QUIET")
        self.assertEqual(s["monitors"]["x402-issues"]["verdict"], "QUIET")

    def test_07_fetch_error_is_error_then_last_ok_carry_forward_gives_quiet(self):
        code, s1 = self.run_day(D1)
        self.assertEqual(code, 0)
        good = [e for e in self.snapshot(D1)["sources"]
                if e["id"] == "argentum-core-commits"][0]["data"]
        url = URL["argentum-core-commits"]
        self.net.set_status("argentum-core-commits", 500)
        self.sleeps[:] = []
        self.net.calls[:] = []
        code, s2 = self.run_day(D2)
        # first day in ERROR: degraded, the run stays green (B-461)
        self.assertEqual(code, 0)
        self.assertEqual(s2["exit_code"], 0)
        self.assertEqual(s2["monitors"]["x402-issues"]["degraded"], ["argentum-core-commits"])
        self.assertEqual(self.verdicts(s2), {
            "kill-trigger": "QUIET", "x402-issues": "ERROR",
            "mcp-registry": "QUIET", "record": "OK",
            "exchange-notices": "QUIET", "issuer-specs": "QUIET"})
        self.assertEqual(self.net.count(url), 3)
        self.assertEqual(self.sleeps, [2, 5])
        res = self.source(s2, "x402-issues", "argentum-core-commits")
        self.assertEqual(res["status"], "ERROR")
        self.assertEqual(res["error"], "HTTP 500")
        entry = [e for e in self.snapshot(D2)["sources"]
                 if e["id"] == "argentum-core-commits"][0]
        self.assertEqual(entry["status"], "ERROR")
        self.assertEqual(entry["http_status"], 500)
        self.assertIsNone(entry["data"])
        self.assertEqual(entry["last_ok_date"], D1)
        self.assertEqual(entry["last_ok_data"], good)

        # the source comes back unchanged against the last good data
        self.net = FakeNet()
        code, s3 = self.run_day(D3)
        self.assertEqual(code, 0)
        self.assertEqual(self.verdicts(s3)["x402-issues"], "QUIET")
        ok = [e for e in self.snapshot(D3)["sources"]
              if e["id"] == "argentum-core-commits"][0]
        self.assertEqual(ok["last_ok_date"], D3)
        self.assertIsNone(ok["last_ok_data"])

    def test_07b_change_during_outage_is_seen_against_last_good_data(self):
        self.run_day(D1)
        self.net.set_status("argentum-core-commits", 500)
        self.run_day(D2)
        self.net = FakeNet()
        sha = "c" * 40
        prepend_commit(self.net, "argentum-core-commits", fixture_commit(sha, "new work"))
        _, s3 = self.run_day(D3)
        self.assertEqual(self.verdicts(s3)["x402-issues"], "MOVED")
        res = self.source(s3, "x402-issues", "argentum-core-commits")
        self.assertEqual([h["sha"] for h in res["hits"]], [sha])

    def test_07c_error_on_the_first_run_is_error_not_baseline(self):
        self.net.set_status("agt-commits", 503)
        code, s = self.run_day(D1)
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["x402-issues"]["verdict"], "BASELINE")
        self.assertEqual(s["monitors"]["kill-trigger"]["degraded"], ["agt-commits"])
        self.assertEqual(code, 0)

    def test_07d_timeouts_and_parse_failures_are_errors(self):
        self.net.routes[URL["cf-blog"]] = TimeoutError("timed out")
        self.net.set_raw("mcp-commits", b"this is not json")
        self.net.set_raw("cf-changelog", b"<rss><channel><item></rss>")
        self.run_day(D1)
        code, s = self.run_day(D2)
        self.assertEqual(code, 1)
        self.assertEqual(self.source(s, "kill-trigger", "cf-blog")["status"], "ERROR")
        self.assertIn("TimeoutError", self.source(s, "kill-trigger", "cf-blog")["error"])
        self.assertEqual(self.net.count(URL["cf-blog"]), 6)
        self.assertEqual(self.source(s, "mcp-registry", "mcp-commits")["status"], "ERROR")
        self.assertEqual(self.source(s, "kill-trigger", "cf-changelog")["status"], "ERROR")
        for src in s["monitors"]["kill-trigger"]["sources"]:
            if src["status"] == "ERROR":
                self.assertLessEqual(len(src["error"]), 300)

    def test_07e_failed_last_comment_fetch_makes_the_issue_source_error(self):
        self.net.set_status(comments_url("x402-issue-2332", 236), 502)
        code, s = self.run_day(D1)
        self.assertEqual(code, 0)
        self.assertEqual(self.source(s, "x402-issues", "x402-issue-2332")["status"], "ERROR")
        self.assertEqual(s["monitors"]["x402-issues"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["x402-issues"]["degraded"], ["x402-issue-2332"])
        self.assertEqual(self.net.count(comments_url("x402-issue-2332", 236)), 3)

    def test_08_record_incidents_name_the_failing_check_and_exit_2(self):
        def late(rec):
            rec["newest"]["late"] = True

        def failed(rec):
            rec["failed_steps"] = ["ots-stamp"]

        def mismatch(rec):
            rec["expected_newest_date"] = "2026-10-20"

        def stale(rec):
            rec["newest"]["date"] = "2026-10-17"
            rec["expected_newest_date"] = "2026-10-17"

        def ots_failed(rec):
            rec["ots_proofs"]["failed"] = 1

        cases = [
            ("late", late, None, "not_late"),
            ("failed_steps", failed, None, "no_failed_steps"),
            ("newest_not_expected", mismatch, None, "newest_is_expected"),
            ("newest_url_404", None, 404, "newest_url_ok"),
            ("newest_five_days_old", stale, None, "newest_is_yesterday"),
            ("ots_failed", ots_failed, None, "no_ots_failed"),
        ]
        for label, mutate, url_status, failing in cases:
            with self.subTest(case=label):
                net = FakeNet()
                data = os.path.join(self.tmp, "data-" + label)
                if mutate is not None:
                    rec = net.json_of("ho-record")
                    mutate(rec)
                    net.set_json("ho-record", rec)
                if url_status is not None:
                    net.set_status(NEWEST_URL, url_status)
                code, s = self.run_day(D1, net=net, data=data)
                record = s["monitors"]["record"]
                self.assertEqual(record["verdict"], "INCIDENT")
                self.assertEqual(code, 2)
                self.assertEqual(s["exit_code"], 2)
                expected = dict((name, name != failing) for name in record["checks"])
                self.assertEqual(sorted(record["checks"]), sorted([
                    "newest_is_expected", "not_late", "no_failed_steps", "no_ots_failed",
                    "newest_is_yesterday", "newest_url_ok"]))
                self.assertEqual(record["checks"], expected)

    def test_08b_record_fetch_failure_is_error(self):
        self.net.set_status("ho-record", 500)
        code, s = self.run_day(D1)
        self.assertEqual(s["monitors"]["record"]["verdict"], "ERROR")
        self.assertNotIn("checks", s["monitors"]["record"])
        self.assertEqual(code, 1)

    def test_08c_error_outranks_incident_in_the_exit_code(self):
        rec = self.net.json_of("ho-record")
        rec["newest"]["late"] = True
        self.net.set_json("ho-record", rec)
        self.net.set_status("agt-commits", 500)
        code, s = self.run_day(D1)
        self.assertEqual(s["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "ERROR")
        # a degraded (first-day) error does not outrank INCIDENT (B-461)
        self.assertEqual(code, 2)
        # the same error in the next snapshot is red and does
        code, s = self.run_day(D2, follow=False)
        self.assertEqual(s["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertEqual(s["monitors"]["kill-trigger"]["degraded"], [])
        self.assertEqual(code, 1)

    def test_09_same_inputs_give_byte_identical_outputs(self):
        outputs = []
        for label in ("a", "b"):
            net = FakeNet()
            data = os.path.join(self.tmp, "det-" + label)
            self.run_day(D1, net=net, data=data)
            prepend_commit(net, "agt-commits",
                           fixture_commit("d" * 40, "verify signature chain (#1)"))
            self.run_day(D2, net=net, data=data)
            files = {}
            for day in (D1, D2):
                for name in ("snapshot.json", "summary.json", "SUMMARY.md"):
                    files[day + "/" + name] = Path(data, day, name).read_bytes()
            files["latest.json"] = Path(data, "latest.json").read_bytes()
            outputs.append(files)
        self.assertEqual(sorted(outputs[0]), sorted(outputs[1]))
        self.assertEqual(len(outputs[0]), 7)
        for name in outputs[0]:
            self.assertEqual(outputs[0][name], outputs[1][name], name)

    def test_09b_rerunning_a_date_overwrites_and_still_compares_with_earlier_date(self):
        self.run_day(D1)
        self.run_day(D2)
        prepend_commit(self.net, "agt-commits",
                       fixture_commit("e" * 40, "tamper evident log"))
        _, again = self.run_day(D2)
        self.assertEqual(again["previous_date"], D1)
        self.assertEqual(again["monitors"]["kill-trigger"]["verdict"], "MOVED")
        _, first = self.run_day(D1)
        self.assertIsNone(first["previous_date"])
        self.assertEqual(first["monitors"]["kill-trigger"]["verdict"], "BASELINE")
        latest = json.loads(Path(self.data, "latest.json").read_text())
        self.assertEqual(latest["date"], D1)

    def test_09c_latest_json_digest_matches_summary_file(self):
        self.run_day(D1)
        latest = json.loads(Path(self.data, "latest.json").read_text())
        import hashlib
        digest = hashlib.sha256(Path(self.data, D1, "summary.json").read_bytes()).hexdigest()
        self.assertEqual(latest["summary_sha256"], digest)

    def test_09d_possibly_truncated_when_all_thirty_commits_are_new(self):
        self.run_day(D1)
        items = [fixture_commit("%040x" % (i + 1), "work %d" % i) for i in range(30)]
        self.net.set_json("argentum-core-commits", items)
        _, s = self.run_day(D2)
        res = self.source(s, "x402-issues", "argentum-core-commits")
        self.assertTrue(res["possibly_truncated"])
        self.assertEqual(len(res["hits"]), 30)
        self.assertEqual(s["monitors"]["x402-issues"]["verdict"], "MOVED")


class TestNormalisation(unittest.TestCase):
    """Real-shaped payloads (with the identifying fields) must come out clean."""

    def fetch_none(self, url):
        raise AssertionError("no fetch expected: " + url)

    def test_commit_payload_keeps_only_allowed_fields(self):
        long_line = "x" * 200
        payload = [{
            "sha": "1" * 40,
            "html_url": "https://github.com/o/r/commit/" + "1" * 40,
            "author": {"login": "someone", "avatar_url": "https://example.invalid/a.png"},
            "committer": {"login": "web-flow"},
            "commit": {
                "author": {"name": "A Person", "email": "a@example.invalid", "date": "2026-10-01T00:00:00Z"},
                "committer": {"name": "GitHub", "email": "noreply@github.com", "date": "2026-10-02T00:00:00Z"},
                "message": long_line + "\n\nCo-authored-by: Someone <s@example.invalid>",
            },
        }, {
            "sha": "2" * 40,
            "html_url": "https://github.com/o/r/commit/" + "2" * 40,
            "commit": {"committer": {"name": "N", "date": "2026-10-03T00:00:00Z"},
                       "message": "first line\r\nsecond line"},
        }]
        payload.append({
            "sha": "3" * 40, "html_url": "https://github.com/o/r/commit/" + "3" * 40,
            "commit": {"committer": {"date": "2026-10-04T00:00:00Z"},
                       "message": "Merge pull request #5 from someone/branch: Signed Receipts, receipt"},
        })
        data = collect.norm_gh_commits({"monitor": "kill-trigger"}, json.dumps(payload).encode(),
                                       self.fetch_none, None)
        self.assertEqual(data["items"][0]["date"], "2026-10-02T00:00:00Z")
        self.assertEqual(data["items"][0]["hit_terms"], [])
        self.assertEqual(data["items"][1]["hit_terms"], [])
        self.assertEqual(data["items"][1]["date"], "2026-10-03T00:00:00Z")
        self.assertEqual(data["items"][2]["hit_terms"], ["receipt", "signed"])
        text = json.dumps(data)
        for banned in ("someone", "A Person", "example.invalid", "Co-authored", "web-flow",
                       "xxxx", "first line", "Merge", "branch", "message"):
            self.assertNotIn(banned, text)
        for item in data["items"]:
            self.assertEqual(sorted(item), ["date", "hit_terms", "html_url", "sha"])
        # a monitor without a keyword filter stores no terms
        plain = collect.norm_gh_commits({"monitor": "x402-issues"}, json.dumps(payload).encode(),
                                        self.fetch_none, None)
        self.assertTrue(all(i["hit_terms"] == [] for i in plain["items"]))

    def test_titles_have_at_handles_replaced(self):
        issue = {"number": 1, "title": "Thanks @octo-cat and @Foo9 for this", "state": "open",
                 "comments": 0, "updated_at": "x", "closed_at": None, "labels": [],
                 "html_url": "https://github.com/o/r/issues/1"}
        data = collect.norm_gh_issue({"url": "u"}, json.dumps(issue).encode(), self.fetch_none, None)
        self.assertEqual(data["title"], "Thanks @[handle] and @[handle] for this")
        pull = {"number": 2, "title": "Bump @scope/pkg", "state": "open", "merged": False,
                "merged_at": None, "updated_at": "x", "comments": 0, "review_comments": 0,
                "html_url": "h"}
        self.assertEqual(collect.norm_gh_pull({}, json.dumps(pull).encode(), self.fetch_none,
                                              None)["title"], "Bump @[handle]/pkg")
        rel = [{"tag_name": "v1", "name": "by @someone", "html_url": "h"}]
        self.assertEqual(collect.norm_gh_releases({}, json.dumps(rel).encode(), self.fetch_none,
                                                  None)["items"][0]["title"], "by @[handle]")
        lst = [{"number": 3, "title": "cc @a-b", "state": "open", "updated_at": "x", "html_url": "h"}]
        self.assertEqual(collect.norm_gh_pulls_list({}, json.dumps(lst).encode(), self.fetch_none,
                                                    None)["items"][0]["title"], "cc @[handle]")
        xml = b"<rss><channel><item><title>Hi @bob</title><link>l</link></item></channel></rss>"
        self.assertEqual(collect.norm_rss({}, xml, self.fetch_none, None)["items"][0]["title"],
                         "Hi @[handle]")

    def test_issue_payload_labels_become_plain_sorted_strings(self):
        payload = {
            "number": 7, "title": "T", "state": "open", "comments": 0,
            "updated_at": "2026-10-01T00:00:00Z", "closed_at": None,
            "labels": [{"name": "zeta", "color": "fff"}, {"name": "alpha"}],
            "html_url": "https://github.com/o/r/issues/7",
            "user": {"login": "someone"}, "body": "secret body text",
        }
        data = collect.norm_gh_issue({"url": "https://api.github.com/x"},
                                     json.dumps(payload).encode(), self.fetch_none, None)
        self.assertEqual(data["labels"], ["alpha", "zeta"])
        self.assertIsNone(data["last_comment"])
        self.assertNotIn("secret", json.dumps(data))
        self.assertNotIn("someone", json.dumps(data))

    def test_release_name_is_stored_as_title(self):
        payload = [{"tag_name": "v1", "name": "First", "published_at": "2026-10-01T00:00:00Z",
                    "prerelease": False, "draft": False, "html_url": "https://github.com/o/r/releases/v1",
                    "author": {"login": "someone"}, "body": "notes"}]
        data = collect.norm_gh_releases({}, json.dumps(payload).encode(), self.fetch_none, None)
        self.assertEqual(data["items"][0]["title"], "First")
        self.assertEqual(data["items"][0]["tag"], "v1")
        self.assertNotIn("someone", json.dumps(data))
        self.assertNotIn("notes", json.dumps(data))

    def test_rss_ignores_authors_and_handles_namespaces(self):
        xml = (
            '<?xml version="1.0"?>'
            '<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            '<atom:link href="x" rel="self"/>'
            '<item><title>One</title><link>https://e.invalid/1</link>'
            '<dc:creator>Some Person</dc:creator><author>a@e.invalid</author>'
            '<description>words</description>'
            '<pubDate>Wed, 21 Oct 2026 14:10:42 GMT</pubDate></item>'
            '</channel></rss>').encode()
        data = collect.norm_rss({}, xml, self.fetch_none, None)
        self.assertEqual(data["items"], [{"title": "One", "link": "https://e.invalid/1",
                                          "guid": None, "pub_date": "Wed, 21 Oct 2026 14:10:42 GMT"}])
        self.assertNotIn("Some Person", json.dumps(data))

    def test_rss_keeps_first_fifty_items_in_document_order(self):
        items = "".join("<item><title>t%d</title><link>l%d</link><guid>g%d</guid></item>" % (i, i, i)
                        for i in range(60))
        xml = ("<rss><channel>%s</channel></rss>" % items).encode()
        data = collect.norm_rss({}, xml, self.fetch_none, None)
        self.assertEqual(len(data["items"]), 50)
        self.assertEqual(data["items"][0]["guid"], "g0")
        self.assertEqual(data["items"][49]["guid"], "g49")

    def test_rss_with_entity_declarations_is_rejected(self):
        xml = b'<!DOCTYPE rss [<!ENTITY a "b">]><rss><channel></channel></rss>'
        with self.assertRaises(ValueError):
            collect.norm_rss({}, xml, self.fetch_none, None)

    def test_fixture_feeds_parse_with_their_namespace_declarations(self):
        for name in ("cf_blog_rss.xml", "cf_changelog_rss.xml"):
            data = collect.norm_rss({}, read_fixture(name), self.fetch_none, None)
            self.assertEqual(len(data["items"]), 10, name)
            for item in data["items"]:
                self.assertTrue(item["title"] and item["link"] and item["guid"], name)


class TestFetching(RadarCase):
    class FakeResp(object):
        def __init__(self, status, body):
            self.status = status
            self._body = body

        def read(self, n=None):
            return self._body if n is None else self._body[:n]

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def run_through_default_fetcher(self, env):
        seen = []
        routes = self.net.routes

        def fake_urlopen(req, timeout=None):
            seen.append((req, timeout))
            status, body = routes.get(req.full_url, (404, b""))
            return TestFetching.FakeResp(status, body)

        buf = io.StringIO()
        with mock.patch.dict(os.environ, env, clear=False):
            if "GITHUB_TOKEN" not in env:
                os.environ.pop("GITHUB_TOKEN", None)
            with mock.patch("urllib.request.urlopen", fake_urlopen):
                with contextlib.redirect_stdout(buf):
                    code = collect.main(["--data-dir", self.data, "--date", D1,
                                         "--now", D1 + "T05:17:00Z"],
                                        sleep=self.sleeps.append)
        return code, seen

    def test_11_token_goes_only_to_api_github_com_and_never_into_output(self):
        token = "tok-SECRET-0123456789"
        code, seen = self.run_through_default_fetcher({"GITHUB_TOKEN": token})
        self.assertEqual(code, 0)
        hosts = set()
        for req, timeout in seen:
            host = urllib.parse.urlsplit(req.full_url).hostname
            hosts.add(host)
            auth = req.get_header("Authorization")
            if host == "api.github.com":
                self.assertEqual(auth, "Bearer " + token, req.full_url)
                self.assertEqual(req.get_header("Accept"), "application/vnd.github+json")
            else:
                self.assertIsNone(auth, req.full_url)
            self.assertEqual(req.get_header("User-agent"),
                             "ho-radar/1 (+https://github.com/LembaGang/ho-radar)")
            self.assertEqual(timeout, 30)
            if auth:
                self.assertIn("Authorization", req.unredirected_hdrs)
                self.assertNotIn("Authorization", req.headers)
        self.assertIn("api.github.com", hosts)
        self.assertTrue(hosts - {"api.github.com"}, "no non-github host was fetched")
        self.assertIn("api.headlessoracle.com", hosts)
        self.assertIn("headlessoracle.com", hosts)
        for path in Path(self.data).rglob("*"):
            if path.is_file():
                self.assertNotIn(token.encode(), path.read_bytes(), str(path))

    def test_11b_without_a_token_no_authorization_header_is_sent(self):
        code, seen = self.run_through_default_fetcher({})
        self.assertEqual(code, 0)
        self.assertTrue(seen)
        for req, _ in seen:
            self.assertIsNone(req.get_header("Authorization"))

    def test_11c_http_error_statuses_are_returned_not_raised(self):
        def boom(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 500, "x", {}, io.BytesIO(b"err"))
        with mock.patch("urllib.request.urlopen", boom):
            self.assertEqual(collect.fetch_default("https://api.github.com/x"), (500, b"err"))


class TestRepository(unittest.TestCase):
    def test_10_privacy_no_banned_keys_or_email_like_strings_in_outputs_or_fixtures(self):
        tmp = tempfile.mkdtemp(prefix="ho-radar-privacy-")
        self.addCleanup(shutil.rmtree, tmp, True)
        data = os.path.join(tmp, "data")
        net = FakeNet()
        sleeps = []
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            collect.main(["--data-dir", data, "--date", D1, "--now", D1 + "T05:17:00Z"],
                         fetch=net.fetch, sleep=sleeps.append)
            prepend_commit(net, "agt-commits", fixture_commit("f" * 40, "signed receipts"))
            net.set_raw("cf-blog", rss_add_item(net.routes[URL["cf-blog"]][1],
                                                "Attestation", "https://blog.cloudflare.com/a/", "G1"))
            collect.main(["--data-dir", data, "--date", D2, "--now", D2 + "T05:17:00Z"],
                         fetch=net.fetch, sleep=sleeps.append)
        outputs = [p for p in Path(data).rglob("*") if p.is_file()]
        self.assertEqual(len(outputs), 7)

        def walk(obj, where, in_url_key=False):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    self.assertNotIn(k, BANNED_KEYS, "%s: banned key %r" % (where, k))
                    walk(v, where, k in URL_KEYS)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v, where, in_url_key)
            elif isinstance(obj, str) and not in_url_key:
                self.assertIsNone(EMAIL_LIKE.search(obj), "%s: email-like string %r" % (where, obj))

        for path in outputs:
            raw = path.read_bytes().decode("ascii")
            if path.suffix == ".json":
                walk(json.loads(raw), str(path))
            else:
                self.assertIsNone(EMAIL_LIKE.search(raw), str(path))
                self.assertNotIn("dc:creator", raw)

        fixtures = [p for p in FIX.iterdir() if p.suffix in (".json", ".xml")]
        self.assertGreaterEqual(len(fixtures), 14)
        for path in fixtures:
            text = path.read_text(encoding="ascii")
            self.assertNotIn("dc:creator", text, str(path))
            self.assertNotIn("<author", text, str(path))
            if path.suffix == ".json":
                walk(json.loads(text), str(path))
            else:
                for el in ET.fromstring(text.encode("ascii")).iter():
                    local = el.tag.rsplit("}", 1)[-1]
                    self.assertNotIn(local, BANNED_KEYS, str(path))

    def test_12_workflow_file_has_the_required_shape(self):
        text = (ROOT / ".github" / "workflows" / "radar.yml").read_text(encoding="ascii")
        self.assertIn("'37 9 * * *'", text)
        self.assertNotIn("17 5 * * *", text)
        self.assertIn("09:01Z", text)
        self.assertIn("          ref: main\n          fetch-depth: 1", text)
        self.assertIn("git pull --rebase -q origin main", text)
        self.assertLess(text.index('git commit -m "radar $d"'), text.index("git pull --rebase"))
        self.assertLess(text.index("git pull --rebase"), text.index("git push"))
        self.assertIn("workflow_dispatch", text)
        self.assertIn("contents: write", text)
        self.assertIn("unittest discover", text)
        self.assertIn("group: radar", text)
        self.assertIn("cancel-in-progress: false", text)
        self.assertIn("ubuntu-24.04", text)
        self.assertIn("timeout-minutes: 15", text)
        self.assertIn("fetch-depth: 1", text)
        self.assertIn("GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}", text)
        self.assertNotIn("pull_request_target", text)
        uses = re.findall(r"^\s*(?:-\s*)?uses:\s*(\S+)", text, re.MULTILINE)
        self.assertEqual(len(uses), 1, uses)
        self.assertTrue(uses[0].startswith("actions/checkout@"), uses)
        ref = uses[0].split("@", 1)[1]
        self.assertEqual(ref, "3d3c42e5aac5ba805825da76410c181273ba90b1")
        self.assertEqual(text.count("uses:"), 1)
        self.assertIn("# v7.0.1, tag commit read from the GitHub API 2026-10-22T13:12Z", text)
        self.assertEqual(len(re.findall(r"secrets\.", text)), 1)

    def test_13_every_file_is_ascii_lf_and_python_has_no_tabs(self):
        count = 0
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
            for fname in filenames:
                path = Path(dirpath, fname)
                raw = path.read_bytes()
                count += 1
                try:
                    raw.decode("ascii")
                except UnicodeDecodeError as exc:
                    self.fail("%s is not ASCII: %s" % (path, exc))
                self.assertNotIn(b"\r", raw, str(path))
                if path.suffix == ".py":
                    self.assertNotIn(b"\t", raw, str(path))
        self.assertGreater(count, 20)
        self.assertEqual((ROOT / ".gitattributes").read_bytes(), b"* text eol=lf\n")

    def test_layout_files_exist(self):
        for rel in ("README.md", "radar/__init__.py", "radar/sources.py", "radar/collect.py",
                    "tests/__init__.py", "tests/test_collect.py", "tests/fixtures/README.md",
                    ".github/workflows/radar.yml", "data/.gitkeep"):
            self.assertTrue((ROOT / rel).is_file(), rel)
        self.assertEqual((ROOT / "radar" / "__init__.py").read_bytes(), b"")
        self.assertEqual((ROOT / "tests" / "__init__.py").read_bytes(), b"")

    def test_sources_match_the_spec_table(self):
        ids = [s["id"] for s in sources.SOURCES]
        self.assertEqual(len(ids), 56)
        self.assertEqual(len(set(ids)), 56)
        self.assertEqual(len(set(s["url"] for s in sources.SOURCES)), 56)
        self.assertEqual(sources.MONITORS, ("kill-trigger", "x402-issues", "mcp-registry", "record",
                                            "exchange-notices", "issuer-specs"))
        per = {}
        for s in sources.SOURCES:
            per[s["monitor"]] = per.get(s["monitor"], 0) + 1
        self.assertEqual(per, {"kill-trigger": 4, "x402-issues": 5, "mcp-registry": 3, "record": 1,
                               "exchange-notices": 32, "issuer-specs": 11})
        by = dict((s["id"], s) for s in sources.SOURCES)
        self.assertEqual(by["ho-record"]["url"], "https://api.headlessoracle.com/record")
        self.assertEqual(by["cf-changelog"]["url"],
                         "https://developers.cloudflare.com/changelog/rss/index.xml")
        self.assertEqual(sorted(set(s["monitor"] for s in sources.SOURCES)),
                         sorted(sources.MONITORS))
        self.assertIsNone(sources.KEYWORDS["x402-issues"])


FROM_OWNER = re.compile(r"\b(?:from|into) [A-Za-z0-9-]+/")
AT_HANDLE = re.compile(r"@[A-Za-z0-9][A-Za-z0-9-]*")


class TestR1Fixes(RadarCase):
    """Tests added after the first adversarial read (fixes F1 to F7)."""

    # F1 ------------------------------------------------------------------
    def test_14_no_person_text_in_any_output_value_or_fixture_text(self):
        net = FakeNet()
        data = os.path.join(self.tmp, "data-f1")
        self.run_day(D1, net=net, data=data)
        prepend_commit(net, "agt-commits", fixture_commit(
            "9" * 40, "Merge pull request #9 from someone/signed-receipts @someone"))
        net.set_raw("cf-blog", rss_add_item(net.routes[URL["cf-blog"]][1],
                                            "Attestation by @someone", "https://blog.cloudflare.com/x/", "G9"))
        self.run_day(D2, net=net, data=data)
        files = [p for p in Path(data).rglob("*") if p.is_file()]
        self.assertEqual(len(files), 7)
        for path in files:
            text = path.read_text(encoding="ascii")
            self.assertIsNone(FROM_OWNER.search(text), str(path))
            self.assertIsNone(AT_HANDLE.search(text), str(path))
            self.assertNotIn("someone", text.replace("@[handle]", ""), str(path))
            if path.suffix == ".json":
                stack = [json.loads(text)]
                while stack:
                    obj = stack.pop()
                    if isinstance(obj, dict):
                        stack.extend(obj.values())
                    elif isinstance(obj, list):
                        stack.extend(obj)
                    elif isinstance(obj, str):
                        self.assertIsNone(FROM_OWNER.search(obj), obj)
                        self.assertIsNone(AT_HANDLE.search(obj), obj)
        fixture_files = [p for p in FIX.iterdir() if p.is_file()]
        self.assertGreaterEqual(len(fixture_files), 15)
        for path in fixture_files:
            text = path.read_text(encoding="ascii")
            self.assertIsNone(FROM_OWNER.search(text), "from owner/ text in " + str(path))
            self.assertIsNone(AT_HANDLE.search(text), "unreplaced handle in " + str(path))

    # F3 ------------------------------------------------------------------
    def test_15_source_without_earlier_observation_makes_monitor_baseline(self):
        self.net.set_status("agt-commits", 503)
        code, s1 = self.run_day(D1)
        self.assertEqual(s1["monitors"]["kill-trigger"]["verdict"], "ERROR")
        self.net.routes[URL["agt-commits"]] = (200, read_fixture("agt_commits.json"))
        code, s2 = self.run_day(D2)
        self.assertEqual(code, 0)
        self.assertEqual(self.verdicts(s2), {
            "kill-trigger": "BASELINE", "x402-issues": "QUIET",
            "mcp-registry": "QUIET", "record": "OK",
            "exchange-notices": "QUIET", "issuer-specs": "QUIET"})
        self.assertTrue(self.source(s2, "kill-trigger", "agt-commits")["baseline"])
        code, s3 = self.run_day(D3)
        self.assertEqual(s3["monitors"]["kill-trigger"]["verdict"], "QUIET")

    def test_15b_error_still_outranks_partial_baseline(self):
        self.net.set_status("agt-commits", 503)
        self.run_day(D1)
        self.net.set_status("cf-blog", 500)
        code, s2 = self.run_day(D2)
        self.assertEqual(s2["monitors"]["kill-trigger"]["verdict"], "ERROR")
        self.assertEqual(code, 1)

    def test_15c_movement_in_one_source_outranks_partial_baseline(self):
        self.net.set_status("agt-commits", 503)
        self.run_day(D1)
        self.net.routes[URL["agt-commits"]] = (200, read_fixture("agt_commits.json"))
        body = self.net.routes[URL["cf-blog"]][1]
        self.net.set_raw("cf-blog", rss_add_item(
            body, "Attestation for every request", "https://blog.cloudflare.com/new-post/",
            "01NEWGUID"))
        code, s2 = self.run_day(D2)
        self.assertEqual(code, 0)
        self.assertEqual(s2["monitors"]["kill-trigger"]["verdict"], "MOVED")
        self.assertTrue(self.source(s2, "kill-trigger", "agt-commits")["baseline"])
        self.assertTrue(self.source(s2, "kill-trigger", "cf-blog")["moved"])

    # F4 ------------------------------------------------------------------
    def test_16_empty_list_where_previous_had_items_is_error(self):
        self.run_day(D1)
        self.net.set_json("agt-commits", [])
        code, s2 = self.run_day(D2)
        res = self.source(s2, "kill-trigger", "agt-commits")
        self.assertEqual(res["status"], "ERROR")
        self.assertEqual(res["error"], "empty where previous had 30")
        self.assertEqual(s2["monitors"]["kill-trigger"]["verdict"], "ERROR")
        self.assertEqual(s2["monitors"]["kill-trigger"]["degraded"], ["agt-commits"])
        self.assertEqual(code, 0)
        # still empty the next day: still an error against the last good data,
        # and now two snapshots running, so red
        code, s3 = self.run_day(D3)
        self.assertEqual(self.source(s3, "kill-trigger", "agt-commits")["error"],
                         "empty where previous had 30")
        self.assertEqual(code, 1)
        # a normal payload returns: compared with the last good observation
        self.net.routes[URL["agt-commits"]] = (200, read_fixture("agt_commits.json"))
        code, s4 = self.run_day("2026-10-25")
        self.assertEqual(s4["monitors"]["kill-trigger"]["verdict"], "QUIET")
        self.assertEqual(code, 0)

    def test_16b_empty_feed_where_previous_had_items_is_error(self):
        self.run_day(D1)
        self.net.set_raw("cf-blog", b"<rss><channel><title>x</title></channel></rss>")
        code, s2 = self.run_day(D2)
        res = self.source(s2, "kill-trigger", "cf-blog")
        self.assertEqual(res["status"], "ERROR")
        self.assertEqual(res["error"], "empty where previous had 10")
        self.assertEqual(code, 0)

    def test_16c_empty_list_on_first_observation_is_not_an_error(self):
        self.net.set_json("agt-releases", [])
        code, s1 = self.run_day(D1)
        self.assertEqual(self.source(s1, "kill-trigger", "agt-releases")["status"], "OK")
        self.assertEqual(code, 0)

    def test_16d_feed_item_without_guid_and_link_is_a_parse_error(self):
        xml = b"<rss><channel><item><title>Signed receipts everywhere</title></item></channel></rss>"
        with self.assertRaises(ValueError):
            collect.norm_rss({}, xml, lambda u: None, None)
        self.run_day(D1)
        self.net.set_raw("cf-blog", xml)
        code, s2 = self.run_day(D2)
        res = self.source(s2, "kill-trigger", "cf-blog")
        self.assertEqual(res["status"], "ERROR")
        self.assertIn("neither guid nor link", res["error"])
        self.assertEqual(code, 0)

    # F5 ------------------------------------------------------------------
    def test_17_record_checks_against_the_previous_observation(self):
        _, s1 = self.run_day(D1)
        self.assertEqual(sorted(s1["monitors"]["record"]["checks"]), sorted([
            "newest_is_expected", "not_late", "no_failed_steps", "no_ots_failed",
            "newest_is_yesterday", "newest_url_ok"]))
        _, s2 = self.run_day(D2)
        checks = s2["monitors"]["record"]["checks"]
        self.assertEqual(sorted(checks), sorted([
            "newest_is_expected", "not_late", "no_failed_steps", "no_ots_failed",
            "newest_is_yesterday", "newest_url_ok", "sequence_not_regressed",
            "advanced_since_previous"]))
        self.assertTrue(all(checks.values()))
        self.assertNotIn("record_not_rewritten", checks)
        self.assertNotIn("expected_is_recent", checks)

    def test_17b_regressed_chain_sequence_is_an_incident(self):
        self.run_day(D1)
        self.net.follow_date(D2)
        rec = self.net.json_of("ho-record")
        rec["chain_head"]["sequence"] = 5
        self.net.set_json("ho-record", rec)
        code, s2 = self.run_day(D2, follow=False)
        checks = s2["monitors"]["record"]["checks"]
        self.assertEqual(s2["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertEqual([k for k, v in checks.items() if not v], ["sequence_not_regressed"])
        self.assertEqual(code, 2)

    def test_17c_rewritten_record_is_an_incident(self):
        self.run_day(D1)
        rec = self.net.json_of("ho-record")
        rec["newest"]["record_sha256"] = "0" * 64
        self.net.set_json("ho-record", rec)
        code, s2 = self.run_day(D2, follow=False)
        checks = s2["monitors"]["record"]["checks"]
        self.assertEqual(s2["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertFalse(checks["record_not_rewritten"])
        self.assertEqual(code, 2)

    def test_17d_frozen_record_did_not_advance(self):
        self.run_day(D1)
        code, s2 = self.run_day(D2, follow=False)
        checks = s2["monitors"]["record"]["checks"]
        self.assertEqual(s2["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertTrue(checks["record_not_rewritten"])
        self.assertFalse(checks["advanced_since_previous"])
        self.assertFalse(checks["newest_is_yesterday"])
        self.assertEqual(code, 2)

    def test_17e_no_previous_good_record_means_no_comparison_checks(self):
        self.net.set_status("ho-record", 500)
        self.run_day(D1)
        _, s2 = self.run_day(D2)
        self.assertEqual(s2["monitors"]["record"]["verdict"], "OK")
        self.assertEqual(len(s2["monitors"]["record"]["checks"]), 6)

    def test_17f_checks_that_do_not_apply_are_absent(self):
        data = {"newest_date": "2026-10-21", "expected_newest_date": "2026-10-21", "late": False,
                "failed_steps_count": 0, "ots_failed": 0, "newest_url_status": 200,
                "chain_head_sequence": 13, "newest_record_sha256": "a"}
        prev = dict(data)
        same_day = collect.record_checks(data, "2026-10-22", prev, "2026-10-22")
        self.assertNotIn("advanced_since_previous", same_day)
        self.assertTrue(same_day["record_not_rewritten"])
        older = dict(prev, newest_date="2026-10-20")
        later = collect.record_checks(data, "2026-10-22", older, "2026-10-21")
        self.assertNotIn("record_not_rewritten", later)
        self.assertTrue(later["advanced_since_previous"])

    # F6 ------------------------------------------------------------------
    def test_18_total_deadline_stops_new_fetches_and_marks_the_rest_error(self):
        class Clock(object):
            t = 0.0

            def __call__(self):
                return self.t

        clock = Clock()
        net = self.net

        class Slow(object):
            def fetch(inner, url):
                clock.t += 100.0
                return net.fetch(url)

        code, s = self.run_day(D1, net=Slow(), follow=False, clock=clock)
        self.assertEqual(len(net.calls), 6)
        self.assertEqual(self.sleeps, [])
        self.assertEqual(code, 1)
        ok_ids = ["agt-commits", "agt-releases", "argentum-core-commits",
                  "argentum-core-releases", "cf-blog", "cf-changelog"]
        for mon in s["monitors"].values():
            for src in mon["sources"]:
                if src["id"] in ok_ids:
                    self.assertEqual(src["status"], "OK", src["id"])
                else:
                    self.assertEqual(src["status"], "ERROR", src["id"])
                    self.assertEqual(src["error"], "deadline", src["id"])
        self.assertEqual(s["monitors"]["record"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "BASELINE")

    # F7 ------------------------------------------------------------------
    def test_19_pull_update_time_alone_is_not_a_hit_but_new_state_is(self):
        def pull(state, updated, merged_at=None):
            return {"number": 9002, "title": "Registry thing", "state": state,
                    "updated_at": updated, "merged_at": merged_at,
                    "html_url": "https://github.com/example/repo/pull/9002"}

        def put(item):
            pulls = [p for p in json.loads(read_fixture("mcp_pulls_updated.json").decode("ascii"))]
            self.net.set_json("mcp-pulls-updated", [item] + pulls[:-1])

        put(pull("open", "2026-10-22T01:00:00Z"))
        self.run_day(D1)
        put(pull("open", "2026-10-23T01:00:00Z"))
        _, s2 = self.run_day(D2)
        res = self.source(s2, "mcp-registry", "mcp-pulls-updated")
        self.assertFalse(res["moved"])
        self.assertEqual(res["hits"], [])
        self.assertEqual(res["other_new_count"], 1)
        self.assertEqual(s2["monitors"]["mcp-registry"]["verdict"], "QUIET")
        put(pull("closed", "2026-10-24T01:00:00Z", "2026-10-24T01:00:00Z"))
        _, s3 = self.run_day(D3)
        res = self.source(s3, "mcp-registry", "mcp-pulls-updated")
        self.assertTrue(res["moved"])
        self.assertEqual([h["number"] for h in res["hits"]], [9002])
        self.assertEqual(s3["monitors"]["mcp-registry"]["verdict"], "MOVED")


class TestB458CommentDrift(unittest.TestCase):
    """B-458: x402#2332's comment counter ran one ahead of the listed comments."""

    def setUp(self):
        self.net = FakeNet()
        self.src = [s for s in sources.SOURCES if s["id"] == "x402-issue-2332"][0]
        self.body = read_fixture(FILES["x402-issue-2332"])
        self.n = json.loads(self.body.decode("ascii"))["comments"]

    def norm(self):
        return collect.norm_gh_issue(self.src, self.body, self.net.fetch, lambda s: None)

    def test_empty_last_page_steps_back_to_the_newest_comment(self):
        self.net.set_json(comments_url("x402-issue-2332", self.n), [])
        self.net.set_raw(comments_url("x402-issue-2332", self.n - 1),
                         read_fixture("x402_issue_2332_lastcomment.json"))
        out = self.norm()
        expected = json.loads(read_fixture("x402_issue_2332_lastcomment.json").decode("ascii"))[0]
        self.assertEqual(out["last_comment"], expected)
        self.assertEqual(out["comments"], self.n)
        self.assertEqual(self.net.calls, [comments_url("x402-issue-2332", self.n),
                                          comments_url("x402-issue-2332", self.n - 1)])

    def test_four_empty_pages_still_raise_after_three_steps_back(self):
        for page in range(self.n - 3, self.n + 1):
            self.net.set_json(comments_url("x402-issue-2332", page), [])
        self.net.set_raw(comments_url("x402-issue-2332", self.n - 4),
                         read_fixture("x402_issue_2332_lastcomment.json"))
        with self.assertRaisesRegex(ValueError, "last comment payload is not a non-empty list"):
            self.norm()
        self.assertEqual(self.net.calls, [comments_url("x402-issue-2332", p)
                                          for p in range(self.n, self.n - 4, -1)])


class TestB461DegradedSource(RadarCase):
    """B-461: a first-day source error is degraded, not red."""

    def summary_md(self, date):
        return Path(self.data, date, "SUMMARY.md").read_text(encoding="ascii")

    def test_one_day_error_is_degraded_and_exits_0(self):
        self.run_day(D1)
        self.net.set_status("agt-commits", 500)
        code, s = self.run_day(D2)
        self.assertEqual(code, 0)
        self.assertEqual(s["exit_code"], 0)
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["kill-trigger"]["degraded"], ["agt-commits"])
        for mon in ("x402-issues", "mcp-registry", "record"):
            self.assertEqual(s["monitors"][mon]["degraded"], [], mon)
        self.assertEqual(s["schema"], "ho-radar-summary/1")
        self.assertIn("- degraded (first day in ERROR): agt-commits\n", self.summary_md(D2))

    def test_two_day_error_exits_1(self):
        self.run_day(D1)
        self.net.set_status("agt-commits", 500)
        self.run_day(D2)
        code, s = self.run_day(D3)
        self.assertEqual(code, 1)
        self.assertEqual(s["monitors"]["kill-trigger"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["kill-trigger"]["degraded"], [])
        self.assertIn("- agt-commits: ERROR (HTTP 500), also ERROR in the previous snapshot\n",
                      self.summary_md(D3))

    def test_every_source_of_a_monitor_in_error_exits_1_on_the_first_day(self):
        self.run_day(D1)
        for sid in ("mcp-pr-2133", "mcp-commits", "mcp-pulls-updated"):
            self.net.set_status(sid, 500)
        code, s = self.run_day(D2)
        self.assertEqual(code, 1)
        self.assertEqual(s["monitors"]["mcp-registry"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["mcp-registry"]["degraded"],
                         ["mcp-commits", "mcp-pr-2133", "mcp-pulls-updated"])

    def test_record_error_exits_1_unchanged(self):
        self.run_day(D1)
        self.net.set_status("ho-record", 500)
        code, s = self.run_day(D2, follow=False)
        self.assertEqual(code, 1)
        self.assertEqual(s["monitors"]["record"]["verdict"], "ERROR")
        self.assertEqual(s["monitors"]["record"]["degraded"], ["ho-record"])
        for mon in ("kill-trigger", "x402-issues", "mcp-registry"):
            self.assertEqual(s["monitors"][mon]["degraded"], [], mon)


class TestLateStartDate(RadarCase):
    """GitHub starts the 09:37Z schedule hours late. A run that starts before
    09:00Z belongs to the previous day's slot and is filed under that day."""

    def at(self, text):
        return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=datetime.timezone.utc)

    def test_late_start_after_midnight_is_filed_under_the_previous_day(self):
        self.assertEqual(collect.default_date(self.at("2026-12-11T02:50:55")), "2026-12-10")
        self.assertEqual(collect.default_date(self.at("2026-12-10T00:18:00")), "2026-12-09")
        self.assertEqual(collect.default_date(self.at("2026-12-11T08:59:59")), "2026-12-10")

    def test_run_from_09_00_utc_is_filed_under_the_same_day(self):
        self.assertEqual(collect.default_date(self.at("2026-12-11T09:00:00")), "2026-12-11")
        self.assertEqual(collect.default_date(self.at("2026-12-11T09:37:00")), "2026-12-11")
        self.assertEqual(collect.default_date(self.at("2026-12-11T23:59:59")), "2026-12-11")

    def test_previous_day_crosses_month_year_and_leap_day(self):
        self.assertEqual(collect.default_date(self.at("2027-01-01T03:00:00")), "2026-12-31")
        self.assertEqual(collect.default_date(self.at("2028-03-01T05:00:00")), "2028-02-29")

    def test_main_without_date_files_the_run_under_default_date(self):
        # What the record API shows at 02:50Z on D3: newest D1, expected D2.
        self.net.follow_date(D2)
        rec = self.net.json_of("ho-record")
        rec["expected_newest_date"] = D2
        self.net.set_json("ho-record", rec)
        buf = io.StringIO()
        with mock.patch.object(collect, "default_date", return_value=D2) as m:
            with contextlib.redirect_stdout(buf):
                code = collect.main(["--data-dir", self.data, "--now", D3 + "T02:50:55Z"],
                                    fetch=self.net.fetch, sleep=self.sleeps.append)
        self.assertEqual(m.call_count, 1)
        self.assertEqual(code, 0)
        s = self.summary(D2)
        self.assertEqual(s["date"], D2)
        self.assertEqual(s["monitors"]["record"]["verdict"], "OK")
        self.assertFalse(os.path.exists(os.path.join(self.data, D3)))

    def test_explicit_date_is_not_changed(self):
        with mock.patch.object(collect, "default_date") as m:
            self.run_day(D1)
        self.assertEqual(m.call_count, 0)


class TestLateStartRecordJudgement(RadarCase):
    """A late run filed under the previous day (see default_date) is judged
    as of that day: the record API's expected_newest_date is one day ahead of
    the slot then, because the API counts from the current UTC day."""

    def late_record(self, slot_date):
        """What the record API shows after midnight but before 09:01Z on the
        day after slot_date: newest is the day before slot_date, and
        expected_newest_date is slot_date itself."""
        self.net.follow_date(slot_date)
        rec = self.net.json_of("ho-record")
        rec["expected_newest_date"] = slot_date
        self.net.set_json("ho-record", rec)

    def test_late_start_after_midnight_is_ok(self):
        self.run_day(D1)
        self.late_record(D2)
        code, s = self.run_day(D2, now=D3 + "T02:46:55Z", follow=False)
        self.assertEqual(s["monitors"]["record"]["verdict"], "OK")
        self.assertTrue(all(s["monitors"]["record"]["checks"].values()))
        self.assertEqual(code, 0)

    def test_same_record_on_the_slot_day_is_still_an_incident(self):
        self.run_day(D1)
        self.late_record(D2)
        code, s = self.run_day(D2, now=D2 + "T10:00:00Z", follow=False)
        checks = s["monitors"]["record"]["checks"]
        self.assertEqual(s["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertEqual([k for k, v in checks.items() if not v], ["newest_is_expected"])
        self.assertEqual(code, 2)

    def test_late_start_with_a_stale_record_is_still_an_incident(self):
        self.run_day(D1)
        rec = self.net.json_of("ho-record")
        rec["expected_newest_date"] = D2
        self.net.set_json("ho-record", rec)
        code, s = self.run_day(D2, now=D3 + "T02:46:55Z", follow=False)
        checks = s["monitors"]["record"]["checks"]
        self.assertEqual(s["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertFalse(checks["newest_is_expected"])
        self.assertFalse(checks["newest_is_yesterday"])
        self.assertEqual(code, 2)

    def test_expected_for_run_date(self):
        f = collect.expected_for_run_date
        self.assertEqual(f("2026-12-11", "2026-12-11", "2026-12-12T02:46:55Z"), "2026-12-10")
        self.assertEqual(f("2026-12-11", "2026-12-12", "2026-12-12T10:00:00Z"), "2026-12-11")
        self.assertEqual(f("2026-12-11", "2026-12-12", None), "2026-12-11")
        self.assertEqual(f("2027-01-01", "2027-01-01", "2027-01-02T03:00:00Z"), "2026-12-31")
        self.assertEqual(f("2026-12-11", "2026-12-12", "2026-12-11T23:00:00Z"), "2026-12-11")


if __name__ == "__main__":
    unittest.main()


class TestPageMonitors(RadarCase):
    """L-01 (exchange-notices) and L-02 (issuer-specs): pages watched whole.
    A page moves when the hash of its normalised text changes, and the new
    lines are stored so the reviewer sees the new notice."""

    NOTICE = "notice-nyse-hours-calendars"
    LIST = "notice-lse-business-days"

    def summary_md(self, date):
        return Path(self.data, date, "SUMMARY.md").read_text(encoding="ascii")

    def test_exchange_notice_quiet_then_moved_with_the_changed_line(self):
        code, s1 = self.run_day(D1)
        self.assertEqual(s1["monitors"]["exchange-notices"]["verdict"], "BASELINE")
        code, s2 = self.run_day(D2)
        self.assertEqual(s2["monitors"]["exchange-notices"]["verdict"], "QUIET")
        self.assertFalse(self.page_source(s2, self.NOTICE)["moved"])
        body = self.net.page_of(self.NOTICE).replace(
            b"<td>Friday, April 3</td>", b"<td>Thursday, April 2</td>")
        self.net.set_page(self.NOTICE, body)
        code, s3 = self.run_day(D3)
        self.assertEqual(code, 0)
        self.assertEqual(s3["monitors"]["exchange-notices"]["verdict"], "MOVED")
        src = self.page_source(s3, self.NOTICE)
        self.assertTrue(src["moved"])
        self.assertEqual(src["changes"], ["sha256"])
        self.assertEqual(src["new_lines"], ["Good Friday | Thursday, April 2 | Friday, March 26"])
        self.assertEqual(src["new_line_count"], 1)
        self.assertEqual(src["gone_line_count"], 1)
        self.assertNotEqual(src["previous_sha256"], src["sha256"])
        moved = [x["id"] for x in s3["monitors"]["exchange-notices"]["sources"] if x["moved"]]
        self.assertEqual(moved, [self.NOTICE])
        md = self.summary_md(D3)
        self.assertIn("## exchange-notices: MOVED\n", md)
        self.assertIn("- %s: OK, moved [sha256]\n" % self.NOTICE, md)
        self.assertIn("  - new: Good Friday | Thursday, April 2 | Friday, March 26\n", md)
        self.assertIn("  - 1 new line(s), 1 line(s) gone; sha256 ", md)

    def test_volatile_markup_and_whitespace_do_not_move_a_page(self):
        self.run_day(D1)
        body = self.net.page_of(self.NOTICE)
        for old, new in ((b"r4nd0m1", b"zz99yy8"), (b"a1b2c3d4e5f6", b"ffffeeee0000"),
                         (b"build-20261220-0912", b"build-20261221-0410"),
                         (b"1766221920", b"1766300000"), (b"c7f00e1a", b"0badc0de"),
                         (b"edge node 17 at 2026-12-20T09:12:00Z", b"edge node 3 at 2026-12-21T04:10:00Z"),
                         (b"icon 2026-12-20T09:12:00Z", b"icon 2026-12-21T04:10:00Z"),
                         (b'class="holiday"', b'class="holiday v2" data-x="9"'),
                         (b"<p>Core trading", b"<p>\n\n   Core   trading")):
            self.assertIn(old, body)
            body = body.replace(old, new)
        self.net.set_page(self.NOTICE, body)
        code, s2 = self.run_day(D2)
        self.assertEqual(s2["monitors"]["exchange-notices"]["verdict"], "QUIET")

    def test_reordered_lines_move_on_the_hash_alone(self):
        # The same set of lines in another order: only the text hash sees it.
        self.run_day(D1)
        body = self.net.page_of(self.NOTICE)
        a = b"<tr><td>Good Friday</td><td>Friday, April 3</td><td>Friday, March 26</td></tr>\n"
        b = b"<tr><td>Christmas Day</td><td>Friday, December 25</td><td>Friday, December 24 (observed)</td></tr>\n"
        self.assertIn(a, body)
        self.assertIn(b, body)
        body = body.replace(a, b"@@A@@").replace(b, a).replace(b"@@A@@", b)
        self.net.set_page(self.NOTICE, body)
        code, s2 = self.run_day(D2)
        src = self.page_source(s2, self.NOTICE)
        self.assertTrue(src["moved"])
        self.assertEqual(src["new_lines"], [])
        self.assertEqual(src["gone_line_count"], 0)
        self.assertEqual(s2["monitors"]["exchange-notices"]["verdict"], "MOVED")

    def test_pdf_notice_moves_on_its_bytes(self):
        sid = "notice-dfm-circular-12-2025"
        code, s1 = self.run_day(D1)
        snap = self.snapshot(D1)
        data = [e for e in snap["sources"] if e["id"] == sid][0]["data"]
        self.assertEqual(data["format"], "pdf")
        self.assertEqual(data["line_count"], 0)
        self.run_day(D2)
        self.net.set_page(sid, self.net.page_of(sid) + b"% revised\n")
        code, s3 = self.run_day(D3)
        src = self.page_source(s3, sid)
        self.assertTrue(src["moved"])
        self.assertEqual(src["new_lines"], [])
        self.assertEqual(s3["monitors"]["exchange-notices"]["verdict"], "MOVED")

    def test_json_page_change_names_the_member_that_changed(self):
        sid = self.LIST
        self.net.set_page(sid, read_fixture("page_data.json"))
        self.run_day(D1)
        self.net.set_page(sid, self.net.page_of(sid).replace(b'"22-Mar-2027"', b'"23-Mar-2027"'))
        code, s2 = self.run_day(D2)
        src = self.page_source(s2, sid)
        self.assertEqual(src["new_lines"], ['"tradingDate": "23-Mar-2027",'])

    def test_page_errors_are_errors_and_a_first_day_error_is_degraded(self):
        self.run_day(D1)
        self.net.set_page(self.NOTICE, b"Forbidden", status=403)
        self.net.set_page(self.LIST, b"<html><body><script>x()</script></body></html>")
        code, s2 = self.run_day(D2)
        self.assertEqual(code, 0)
        self.assertEqual(s2["monitors"]["exchange-notices"]["verdict"], "ERROR")
        self.assertEqual(s2["monitors"]["exchange-notices"]["degraded"], [self.LIST, self.NOTICE])
        self.assertEqual(self.page_source(s2, self.NOTICE)["error"], "HTTP 403")
        self.assertIn("page has no text", self.page_source(s2, self.LIST)["error"])
        self.assertEqual(s2["monitors"]["record"]["verdict"], "OK")
        # the next good fetch compares with the last good observation
        self.net.set_page(self.NOTICE, read_fixture("page_notice.html"))
        self.net.set_page(self.LIST, read_fixture("page_notice.html"))
        code, s3 = self.run_day(D3)
        self.assertEqual(s3["monitors"]["exchange-notices"]["verdict"], "QUIET")

    def test_stored_page_lines_carry_no_email_or_handle(self):
        self.run_day(D1)
        body = self.net.page_of(self.NOTICE).replace(
            b"<p>Questions: contact the market operations desk.</p>",
            b"<p>Write to ops" + b"@" + b"example.com or " + b"@" + b"opsdesk; x" + b"@" + b"</p>")
        self.net.set_page(self.NOTICE, body)
        code, s2 = self.run_day(D2)
        src = self.page_source(s2, self.NOTICE)
        self.assertEqual(src["new_lines"], ["Write to [email] or @[handle]; x(at)"])
        for path in Path(self.data).rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="ascii")
                self.assertIsNone(EMAIL_LIKE.search(text.replace("@[handle]", "")), str(path))

    def test_snapshot_stores_hashes_never_page_text(self):
        self.run_day(D1)
        raw = Path(self.data, D1, "snapshot.json").read_text(encoding="ascii")
        self.assertNotIn("Good Friday", raw)
        self.assertNotIn("_lines", raw)
        data = [e for e in self.snapshot(D1)["sources"] if e["id"] == self.NOTICE][0]["data"]
        self.assertEqual(sorted(data), ["format", "line_count", "line_hashes", "sha256", "size"])
        self.assertEqual(data["format"], "html")
        self.assertEqual(data["line_count"], 11)
        self.assertEqual(len(data["line_hashes"].split()), 11)

    def test_only_new_lines_up_to_the_cap_are_shown_and_the_count_is_whole(self):
        self.run_day(D1)
        rows = b"".join(b"<p>Notice line %d</p>" % i for i in range(collect.MAX_PAGE_LINES_SHOWN + 5))
        self.net.set_page(self.NOTICE, self.net.page_of(self.NOTICE).replace(b"</main>", rows + b"</main>"))
        code, s2 = self.run_day(D2)
        src = self.page_source(s2, self.NOTICE)
        self.assertEqual(src["new_line_count"], collect.MAX_PAGE_LINES_SHOWN + 5)
        self.assertEqual(len(src["new_lines"]), collect.MAX_PAGE_LINES_SHOWN)
        self.assertIn("  - (5 more new line(s) not shown)\n", self.summary_md(D2))

    def test_pages_are_fetched_last_so_they_cannot_starve_the_record(self):
        class Clock(object):
            t = 0.0

            def __call__(self):
                return self.t

        clock = Clock()
        net = self.net
        page_urls = set(PAGE_URL.values())

        class SlowPages(object):
            def fetch(inner, url):
                if url in page_urls:
                    clock.t += 100.0
                return net.fetch(url)

        code, s = self.run_day(D1, net=SlowPages(), follow=False, clock=clock)
        first_page = min(i for i, u in enumerate(net.calls) if u in page_urls)
        self.assertLess(net.calls.index(URL["ho-record"]), first_page)
        self.assertEqual(s["monitors"]["record"]["verdict"], "OK")
        for mon in ("kill-trigger", "x402-issues", "mcp-registry"):
            self.assertEqual(s["monitors"][mon]["verdict"], "BASELINE", mon)
        notices = s["monitors"]["exchange-notices"]["sources"]
        self.assertEqual(len([x for x in notices if x["status"] == "OK"]), 6)
        self.assertTrue(all(x["error"] == "deadline" for x in notices if x["status"] == "ERROR"))
        # the summary the v5 watchdog fetches is written whatever the pages did
        self.assertEqual(s["exit_code"], code)
        self.assertTrue(os.path.isfile(os.path.join(self.data, D1, "summary.json")))
        # output stays in id order whatever the fetch order
        ids = [e["id"] for e in self.snapshot(D1)["sources"]]
        self.assertEqual(ids, sorted(ids))


class TestPageText(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(collect.page_text(b"%PDF-1.7 ...")[0], "pdf")
        self.assertEqual(collect.page_text(b' {"b": 1, "a": [2]}'),
                         ("json", '{\n "a": [\n  2\n ],\n "b": 1\n}'))
        self.assertEqual(collect.page_text(b"{not json")[0], "text")
        self.assertEqual(collect.page_text(b"<!DOCTYPE html><p>x</p>")[0], "html")
        self.assertEqual(collect.page_text(b"# Title\n")[0], "text")
        self.assertEqual(collect.page_text(b"\xef\xbb\xbfplain")[1], "plain")

    def test_html_keeps_title_and_visible_text_only(self):
        text = collect.html_text(
            "<html><head><title>T</title><meta name=x content=y>"
            "<script>var a = '<p>no</p>';</script><body><p>A &amp; B</p>"
            "<template><p>hidden</p></template><table><tr><th>H</th><th>I</th></tr>"
            "<tr><td>1</td><td>2</td></tr></table>")
        self.assertEqual(collect.page_lines(text), ["T", "A & B", "H | I", "1 | 2"])

    def test_unclosed_head_does_not_hide_the_body(self):
        self.assertEqual(collect.page_lines(collect.html_text(
            "<html><head><title>T</title><body><p>Body</p>")), ["T", "Body"])

    def test_non_ascii_lines_are_stored_escaped(self):
        cur = collect.norm_page({}, "<p>\u6625\u8282 2027</p>".encode("utf-8"), None, None)
        prev = collect.norm_page({}, b"<p>old</p>", None, None)
        lines = cur.pop("_lines")
        prev.pop("_lines")
        res = collect.page_moves(cur, prev, lines)
        self.assertEqual(res["new_lines"], ["\u6625\u8282 2027"])
        self.assertIn("\\u6625", collect.dumps(res))


class TestDryRun(RadarCase):
    def run_dry(self, argv, net):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = dryrun.main(argv, fetch=net.fetch, sleep=self.sleeps.append)
        return code, buf.getvalue()

    def test_two_rounds_baseline_then_quiet_and_nothing_written(self):
        before = set(os.listdir(self.tmp))
        code, out = self.run_dry(["--monitor", "exchange-notices", "--pause", "0"], self.net)
        self.assertEqual(code, 0)
        self.assertEqual(set(os.listdir(self.tmp)), before)
        lines = out.splitlines()
        self.assertIn("round 1 %s: BASELINE (html, 11 lines)" % TestPageMonitors.NOTICE, lines)
        self.assertIn("round 2 %s: QUIET" % TestPageMonitors.NOTICE, lines)
        self.assertEqual(len([x for x in lines if x.startswith("round 2 ")]), 32)
        self.assertIn("dry run: 32 source(s); round 1: 32 BASELINE, 0 ERROR; "
                      "round 2: 32 QUIET, 0 MOVED, 0 ERROR", lines)
        self.assertFalse(any(u == URL["ho-record"] for u in self.net.calls))

    def test_an_error_or_a_flap_fails_the_dry_run(self):
        net = self.net

        class Flappy(object):
            n = 0

            def fetch(inner, url):
                if url == PAGE_URL[TestPageMonitors.LIST]:
                    inner.n += 1
                    return 200, b"<p>visit %d</p>" % inner.n
                if url == PAGE_URL[TestPageMonitors.NOTICE]:
                    return 403, b"no"
                return net.fetch(url)

        code, out = self.run_dry(["--monitor", "exchange-notices", "--pause", "0"], Flappy())
        self.assertEqual(code, 1)
        self.assertIn("round 1 %s: ERROR (HTTP 403)" % TestPageMonitors.NOTICE, out)
        self.assertIn("round 2 %s: MOVED (1 new line(s), 1 gone): visit 2"
                      % TestPageMonitors.LIST, out)

    def test_unknown_monitor_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                dryrun.main(["--monitor", "nope"], fetch=self.net.fetch, sleep=self.sleeps.append)


class TestIssuerSpecs(RadarCase):
    """L-02: the issuer spec pages the chirindo purchase mappers cite, and the
    datatracker page of the Skyfire draft."""

    SPEC = "spec-skyfire-kyapay-datatracker"
    NOTICE = TestPageMonitors.NOTICE

    def test_issuer_spec_quiet_then_moved_when_a_new_draft_revision_appears(self):
        self.run_day(D1)
        code, s2 = self.run_day(D2)
        self.assertEqual(s2["monitors"]["issuer-specs"]["verdict"], "QUIET")
        body = self.net.page_of(self.SPEC).replace(
            b"<h1>Holidays and Trading Hours</h1>",
            b"<h1>draft-skyfire-oauth-kyapay-token-05</h1>")
        self.net.set_page(self.SPEC, body)
        code, s3 = self.run_day(D3)
        self.assertEqual(code, 0)
        self.assertEqual(s3["monitors"]["issuer-specs"]["verdict"], "MOVED")
        self.assertEqual(s3["monitors"]["exchange-notices"]["verdict"], "QUIET")
        src = self.page_source(s3, self.SPEC)
        self.assertEqual(src["new_lines"], ["draft-skyfire-oauth-kyapay-token-05"])

    def test_issuer_spec_markdown_claim_rename_moves(self):
        sid = "spec-skyfire-example-pay-token"
        self.run_day(D1)
        self.net.set_page(sid, self.net.page_of(sid).replace(
            b"| tps | the pricing scheme", b"| sps | the pricing scheme"))
        code, s2 = self.run_day(D2)
        src = self.page_source(s2, sid)
        self.assertTrue(src["moved"])
        self.assertEqual(src["new_lines"], ["| sps | the pricing scheme (Section 3.5) |"])

    def test_a_moved_exchange_notice_leaves_issuer_specs_quiet(self):
        self.run_day(D1)
        self.net.set_page(self.NOTICE, self.net.page_of(self.NOTICE).replace(
            b"<td>Friday, April 3</td>", b"<td>Thursday, April 2</td>"))
        code, s2 = self.run_day(D2)
        self.assertEqual(s2["monitors"]["exchange-notices"]["verdict"], "MOVED")
        self.assertEqual(s2["monitors"]["issuer-specs"]["verdict"], "QUIET")

    def test_every_spec_page_failing_is_red_but_the_summary_is_written(self):
        self.run_day(D1)
        for sid, url in PAGE_URL.items():
            if sid.startswith("spec-"):
                self.net.set_page(sid, b"", status=503)
        code, s2 = self.run_day(D2)
        self.assertEqual(code, 1)
        self.assertEqual(s2["monitors"]["issuer-specs"]["verdict"], "ERROR")
        self.assertEqual(len(s2["monitors"]["issuer-specs"]["degraded"]), 11)
        self.assertEqual(s2["monitors"]["record"]["verdict"], "OK")
        self.assertTrue(os.path.isfile(os.path.join(self.data, D2, "summary.json")))

    def test_dry_run_of_issuer_specs(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = dryrun.main(["--monitor", "issuer-specs", "--pause", "0"],
                               fetch=self.net.fetch, sleep=self.sleeps.append)
        self.assertEqual(code, 0)
        self.assertIn("dry run: 11 source(s); round 1: 11 BASELINE, 0 ERROR; "
                      "round 2: 11 QUIET, 0 MOVED, 0 ERROR", buf.getvalue().splitlines())
