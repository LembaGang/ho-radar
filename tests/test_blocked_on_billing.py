"""L-04 (R455): a producer that GitHub stopped for billing is named as
blocked_on_billing, not reported as a record INCIDENT.

The record names such a producer in blocked_steps with state
blocked_on_billing (headless-oracle-v5's watchdog sets it when the producer's
newest run carries GitHub's billing annotation). Every other verdict is
unchanged: the golden hashes below were taken from the code before this
change, on the existing fixtures."""

import hashlib
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from radar import collect  # noqa: E402
from tests.test_collect import D1, D2, FakeNet, RadarCase, read_fixture  # noqa: E402

BLOCKED_FIXTURE = "ho_record_blocked_on_billing.json"


def blocked_record():
    return json.loads(read_fixture(BLOCKED_FIXTURE).decode("ascii"))


class TestBlockedOnBilling(RadarCase):
    def serve(self, rec, net=None):
        (net or self.net).set_json("ho-record", rec)

    def test_billing_blocked_producer_is_named_not_an_incident(self):
        self.serve(blocked_record())
        code, s = self.run_day(D1, follow=False)
        record = s["monitors"]["record"]
        self.assertEqual(record["verdict"], "BLOCKED_ON_BILLING")
        self.assertEqual(record["blocked_on_billing"], ["watchdog_mailpoller"])
        # every check still passes and is still reported
        self.assertTrue(all(record["checks"].values()))
        self.assertEqual(sorted(record["checks"]), sorted([
            "newest_is_expected", "not_late", "no_failed_steps", "no_ots_failed",
            "newest_is_yesterday", "newest_url_ok"]))
        # a named, non-failing state: the job does not go red
        self.assertEqual(code, 0)
        self.assertEqual(s["exit_code"], 0)
        snap = self.snapshot(D1)
        rec = [e for e in snap["sources"] if e["id"] == "ho-record"][0]
        self.assertEqual(rec["data"]["blocked_on_billing_steps"], ["watchdog_mailpoller"])
        md = Path(self.data, D1, "SUMMARY.md").read_text("ascii")
        self.assertIn("## record: BLOCKED_ON_BILLING", md)
        self.assertIn("- blocked on billing: GitHub did not start the newest run of the "
                      "producer behind watchdog_mailpoller because of a billing hold on "
                      "the account", md)

    def test_a_failed_check_still_makes_it_an_incident(self):
        rec = blocked_record()
        rec["failed_steps"] = [{"date": "2026-10-21", "step": "watchdog_m1",
                                "message": "m", "at": "2026-10-22T10:07:00.000Z"}]
        self.serve(rec)
        code, s = self.run_day(D1, follow=False)
        record = s["monitors"]["record"]
        self.assertEqual(record["verdict"], "INCIDENT")
        self.assertNotIn("blocked_on_billing", record)
        self.assertFalse(record["checks"]["no_failed_steps"])
        self.assertEqual(code, 2)

    def test_any_other_failure_keeps_its_old_verdict(self):
        # The fixture without the billing state: a plain failed step is an
        # INCIDENT, exactly as before.
        rec = json.loads(read_fixture("ho_record.json").decode("ascii"))
        rec["failed_steps"] = [{"date": "2026-10-21", "step": "watchdog_mailpoller",
                                "message": "m", "at": "2026-10-22T10:07:00.000Z"}]
        self.serve(rec)
        code, s = self.run_day(D1, follow=False)
        self.assertEqual(s["monitors"]["record"]["verdict"], "INCIDENT")
        self.assertEqual(code, 2)

    def test_only_the_billing_state_counts(self):
        rec = blocked_record()
        for b in rec["blocked_steps"]:
            b["state"] = "blocked_on_something_else"
        rec["blocked_steps"].append("not an object")
        self.serve(rec)
        code, s = self.run_day(D1, follow=False)
        self.assertEqual(s["monitors"]["record"]["verdict"], "OK")
        self.assertEqual(code, 0)
        snap = self.snapshot(D1)
        data = [e for e in snap["sources"] if e["id"] == "ho-record"][0]["data"]
        self.assertNotIn("blocked_on_billing_steps", data)

    def test_record_fetch_error_outranks_billing(self):
        self.net.set_status("ho-record", 500)
        code, s = self.run_day(D1, follow=False)
        self.assertEqual(s["monitors"]["record"]["verdict"], "ERROR")
        self.assertEqual(code, 1)

    def test_empty_blocked_steps_normalise_to_the_old_bytes(self):
        rec = json.loads(read_fixture("ho_record.json").decode("ascii"))
        a = collect.norm_ho_record(None, json.dumps(rec).encode("ascii"),
                                   FakeNet().fetch, lambda s: None)
        rec["blocked_steps"] = []
        b = collect.norm_ho_record(None, json.dumps(rec).encode("ascii"),
                                   FakeNet().fetch, lambda s: None)
        self.assertEqual(a, b)
        self.assertNotIn("blocked_on_billing_steps", a)


# sha256 of the files a run writes, from the code before L-04 (origin/main
# 70480ea), for the existing fixtures: a first day, a second quiet day, and a
# second day whose record is late (an INCIDENT). Any change to any other
# verdict, check or byte of output fails this.
GOLDEN = {
    "baseline": {
        "summary.json": "f52c1ef96532bd20cd41f8758e8e533e2e944f2d37d96641c8f7222053e95400",
        "snapshot.json": "904783cc169a403388453be95c361975fc110f24c60bfd86eeb607af615a2063",
        "SUMMARY.md": "f3c8a3cefe674956fdb403bf7f78ca843b24ed11b963c2f78d668a0ff78e7f11",
        "latest.json": "afd89357f77288ecbea9ec42a0357397cd7c57479a8bd21ef9aae4c62abd6e71",
    },
    "quiet": {
        "summary.json": "de975d79c532dd69bcf72ed941507efb2cedab978b5091d9eab52c98d5a5e771",
        "snapshot.json": "e86d0e891a3d5b273018d07cc939786b5dfb48c1d16cc8d46b244918502fd246",
        "SUMMARY.md": "791dc278e835a159d241d2a2703c38d7abd01b6a52ece406c5bbe731b0654d18",
        "latest.json": "b3388cd2efc974f6a959cfa013bd69b518cb8160acc63df2969f395bcb264c61",
    },
    "incident": {
        "summary.json": "5c8e761f6c06710b6b3d67ecb80b9a45acdd291ec0fa66f67159929e043ec95b",
        "snapshot.json": "139d030ea24e669de5f5764b1273a38ced9cb032dc74c221ed5c9bb353c2c771",
        "SUMMARY.md": "e725c1c2436e52557fbb43e44a5bffa2529def412b315158717e09e5d339d8ad",
        "latest.json": "0e7c7dc0a23433d5ce03ec64a5d6faf78960b849227ae7298c96bc67285af49f",
    },
}


def run_outputs(case, scenario):
    net = FakeNet()
    data = os.path.join(case.tmp, "golden-" + scenario)
    case.run_day(D1, net=net, data=data, now=D1 + "T10:00:00Z")
    if scenario != "baseline":
        net.follow_date(D2)
        if scenario == "incident":
            rec = net.json_of("ho-record")
            rec["newest"]["late"] = True
            net.set_json("ho-record", rec)
        case.run_day(D2, net=net, data=data, now=D2 + "T10:00:00Z", follow=False)
    day = D1 if scenario == "baseline" else D2
    out = {}
    for name in ("summary.json", "snapshot.json", "SUMMARY.md"):
        out[name] = hashlib.sha256(Path(data, day, name).read_bytes()).hexdigest()
    out["latest.json"] = hashlib.sha256(Path(data, "latest.json").read_bytes()).hexdigest()
    return out


class TestOtherVerdictsUnchanged(RadarCase):
    def test_existing_fixtures_give_the_same_bytes_as_before(self):
        for scenario, want in sorted(GOLDEN.items()):
            with self.subTest(scenario=scenario):
                self.assertEqual(run_outputs(self, scenario), want)


if __name__ == "__main__":
    unittest.main()
