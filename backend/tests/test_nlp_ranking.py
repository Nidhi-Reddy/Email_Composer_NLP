import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from app.auth import token_ok
from app.config import settings
from app.context.index import ScopedIndex
from app.context.ranker import RankingConfig, rank_evidence
from app.core.records import ContactRecord, RelationshipRecord
from app.generation.facts import FactualCoreError, build_facts
from app.nlp import recipient as recip
from app.nlp.analyzer import analyze_user_command
from app.nlp.date_parser import parse_deadline
from tests.helpers import NOW, build_store

SUN = datetime(2026, 10, 25, 11, 0, tzinfo=ZoneInfo("Asia/Kolkata"))      # a Sunday


class DateTests(unittest.TestCase):
    def check(self, text, iso):
        self.assertEqual(parse_deadline(text, SUN)["resolved_date"], iso, text)

    def test_phrases(self):
        for t, iso in [("by today", "2026-10-25"), ("tomorrow", "2026-10-26"), ("this friday", "2026-10-30"),
                       ("by friday", "2026-10-30"), ("next week", "2026-10-26"), ("eow", "2026-10-30"),
                       ("in 2 weeks", "2026-11-08"), ("by Oct 30", "2026-10-30"), ("due 2026-11-02", "2026-11-02"),
                       ("by the 31st of October", "2026-10-31"), ("end of month", "2026-10-31"), ("no date", None)]:
            self.check(t, iso)

    def test_time_of_day_and_slash_guard(self):
        self.assertEqual(parse_deadline("by Friday at 5pm", SUN)["time_of_day"], "17:00")
        self.assertIsNone(parse_deadline("finish 3/4 of it", SUN)["resolved_date"])


class RecipientTests(unittest.TestCase):
    def setUp(self):
        s = build_store()
        self.d = s.scoped("ctx_a")

    def test_exact_not_substring(self):
        r = recip.resolve("Rahul", self.d.contacts, self.d.relationships)
        self.assertEqual(r.status, "resolved")
        self.assertEqual(r.match.contact.name, "Rahul Sharma")            # not 'Rahulan Iyer'
        self.assertEqual(r.role, "Intern")

    def test_ambiguity_is_reported(self):
        cs = [ContactRecord("c", "Sam Lee", "a@x"), ContactRecord("c", "Sam Cole", "b@x")]
        self.assertEqual(recip.resolve("Sam", cs, []).status, "ambiguous")

    def test_pronoun_and_lowercase(self):
        self.assertEqual(recip.resolve("him", self.d.contacts, []).status, "unresolved")
        a = analyze_user_command("ask priya to review the dashboard tomorrow", self.d.contacts, now=SUN)
        self.assertEqual(a["recipient"], "Priya Nair")


class RankerTests(unittest.TestCase):
    def setUp(self):
        self.hits = ScopedIndex("ctx_a", build_store().emails["ctx_a"]).search("testing status", 10)
        self.nlp = {"intent": "Status Request", "topic": "Testing", "keywords": ["testing", "status"], "action": "Share status"}

    def test_unparseable_timestamp_is_omitted_not_defaulted(self):
        import dataclasses
        h = self.hits[0]
        bad = type(h)(dataclasses.replace(h.email, timestamp="not-a-date"), h.rrf, h.semantic, h.components)
        with self.assertLogs("app.context.ranker", level="WARNING"):
            r = rank_evidence(self.nlp, [bad], {}, now=NOW)
        self.assertIsNone(r[0]["signal_breakdown"]["temporal"])

    def test_decay_modes_differ(self):
        out = {}
        for m in ("exponential", "linear", "none"):
            c = RankingConfig(); c.decay = m
            out[m] = rank_evidence(self.nlp, self.hits, {}, now=NOW, cfg=c)[0]["signal_breakdown"]["temporal"]
        self.assertEqual(out["none"], 1.0)
        self.assertNotEqual(out["exponential"], out["linear"])

    def test_signals_not_tied_to_demo_strings(self):
        a = rank_evidence({**self.nlp, "topic": "Budget", "keywords": ["budget"], "action": "Send budget"}, self.hits, {}, now=NOW)
        self.assertTrue(all(r["signal_breakdown"]["thread"] is not None for r in a))
        self.assertNotIn(0.95, [r["signal_breakdown"]["thread"] for r in a])

    def test_invalid_weights_rejected(self):
        with self.assertRaises(ValueError):
            RankingConfig(weights={"semantic": -1}).validate()
        with self.assertRaises(ValueError):
            RankingConfig(weights={"bogus": 1}).validate()


class FactTests(unittest.TestCase):
    def test_no_placeholder_defaults(self):
        nlp = {"topic": "Testing", "action": "Follow up", "raw_command": "x"}
        with self.assertRaises(FactualCoreError):
            build_facts(profile={"id": "c", "user_name": ""}, recipient={"name": "Rahul"}, nlp=nlp, evidence=[])
        with self.assertRaises(FactualCoreError):
            build_facts(profile={"id": "c", "user_name": "Alex"}, recipient={"name": ""}, nlp=nlp, evidence=[])

    def test_facts_carry_provenance(self):
        ev = [{"email_id": "e1", "subject": "S", "sender": "a", "recipient": "b", "timestamp": "2026-10-01T00:00:00",
               "body": "Hi,\n\nBudget is $5,000 due 2026-11-01.\n\nBest"}]
        facts = build_facts(profile={"id": "c", "user_name": "Alex"}, recipient={"name": "Rahul"},
                            nlp={"topic": "Budget", "action": "Review", "raw_command": "x"}, evidence=ev)
        f = [x for x in facts if x.kind == "evidence" and x.relation == "states"][0]
        self.assertEqual((f.source_type, f.source_id), ("evidence", "e1"))
        self.assertIn("$5,000", f.span)


class AuthTests(unittest.TestCase):
    def test_token_ok(self):
        self.assertTrue(token_ok("abc", "abc"))
        self.assertFalse(token_ok("abd", "abc"))
        self.assertFalse(token_ok(None, "abc"))
        old = settings.APP_ENV
        try:
            settings.APP_ENV = "production"
            self.assertFalse(token_ok(None, ""))
            settings.APP_ENV = "development"
            self.assertTrue(token_ok(None, ""))
        finally:
            settings.APP_ENV = old

    def test_production_requires_token_and_no_wildcard_cors(self):
        old = (settings.APP_ENV, settings.API_TOKEN, settings.CORS_ORIGINS)
        try:
            settings.APP_ENV, settings.API_TOKEN = "production", ""
            with self.assertRaises(RuntimeError):
                settings.validate()
            settings.API_TOKEN, settings.CORS_ORIGINS = "t", ["*"]
            with self.assertRaises(RuntimeError):
                settings.validate()
        finally:
            settings.APP_ENV, settings.API_TOKEN, settings.CORS_ORIGINS = old


if __name__ == "__main__":
    unittest.main()
