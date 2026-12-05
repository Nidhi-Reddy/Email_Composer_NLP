import unittest

from app.evaluation.suites import template_cfg
from app.pipeline import compose
from app.verification.nli import NLIBackend
from app.verification.verifier import (repair_draft, variant_consistency, verify_draft_variant)
from tests.helpers import NOW, TEMPLATES, build_store


def core_and_tmpl():
    r = compose("Mail Rahul and ask him to follow up on testing by today.", build_store().scoped("ctx_a"), TEMPLATES,
                now=NOW, cfg=template_cfg())
    return r["factual_core"], r["template_info"]


GOOD = ("Hi Rahul,\n\nI wanted to follow up on testing. Your earlier message said: 45 out of 60 test cases executed.\n\n"
        "Please share the latest progress by 2026-10-25 (Today).\n\nPlease let me know if you need any support.\n\nBest regards,\nAlex Mercer")


class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.core, self.tmpl = core_and_tmpl()

    def v(self, body, subject="Follow-up on testing"):
        return verify_draft_variant({"variant": "Professional", "subject": subject, "body": body}, self.core, [], self.tmpl, now=NOW)

    def test_score_is_not_clamped_and_not_constant(self):
        good = self.v(GOOD)
        self.assertEqual(good["verification_status"], "VERIFIED_FACTUAL")
        self.assertEqual(good["overall_verification_score"], 100.0)
        bad = self.v(GOOD.replace("45 out of 60", "48 out of 60").replace("2026-10-25 (Today)", "2026-11-09"))
        self.assertEqual(bad["verification_status"], "CONTRADICTION_DETECTED")
        self.assertLess(bad["overall_verification_score"], 85)         # the old clamp forced 85-98

    def test_contradiction_count_is_computed(self):
        bad = self.v(GOOD.replace("45 out of 60", "48 out of 60"))
        self.assertGreaterEqual(bad["metrics"]["contradictions_count"], 1)

    def test_invented_amount_name_and_commitment_are_flagged(self):
        for sentence in ["The approved budget is $50,000.", "Marcus Vance has signed off on the plan.",
                         "As we agreed last week, the vendor contract has been approved."]:
            r = self.v(GOOD.replace("Please let me know", sentence + " Please let me know"))
            self.assertIn(r["verification_status"], ("WARNING_UNSUPPORTED_CLAIMS", "CONTRADICTION_DETECTED"), sentence)
            self.assertIn(sentence, r["unsupported_claims"])

    def test_contracted_commitments_are_assertions(self):
        # regression: the cue pattern once required "i 'll" and never matched the contraction "I'll"
        for sentence in ["I'll cover the cost of the external consultants myself.", "We'll deliver the full package early.",
                         "I will cover the cost of the consultants."]:
            r = self.v(GOOD.replace("Please let me know", sentence + " Please let me know"))
            self.assertIn(sentence, r["unsupported_claims"], sentence)

    def test_wrong_recipient_greeting_is_contradiction(self):
        r = self.v(GOOD.replace("Hi Rahul", "Hi Priya"))
        self.assertFalse(r["checks"]["recipient_correct"])
        self.assertEqual(r["verification_status"], "CONTRADICTION_DETECTED")

    def test_checks_are_real_tests(self):
        no_deadline = self.v(GOOD.replace("by 2026-10-25 (Today)", "soon"))
        self.assertFalse(no_deadline["checks"]["deadline_preserved"])         # old check was True unless 'today' missing
        no_signoff = self.v(GOOD.split("Best regards")[0])
        self.assertFalse(no_signoff["checks"]["template_compliant"])           # old check only counted paragraphs

    def test_no_checkable_claims_gives_none_not_100(self):
        r = self.v("Hi Rahul,\n\nPlease let me know.\n\nBest regards,\nAlex Mercer", subject="Hello")
        self.assertIsNone(r["overall_verification_score"])

    def test_repair_removes_flagged_sentence_and_reverifies_clean(self):
        bad_sentence = "The approved budget is $50,000."
        draft = {"variant": "Professional", "subject": "s", "body": GOOD.replace("Please let me know", bad_sentence + " Please let me know")}
        v = verify_draft_variant(draft, self.core, [], self.tmpl, now=NOW)
        fixed = repair_draft(draft, v)
        self.assertNotIn("$50,000", fixed["body"])
        self.assertEqual(verify_draft_variant(fixed, self.core, [], self.tmpl, now=NOW)["verification_status"], "VERIFIED_FACTUAL")

    def test_variant_consistency(self):
        a = {"subject": "x", "body": "Please finish by 2026-10-25."}
        b = {"subject": "x", "body": "Please finish by 2026-10-27."}
        self.assertTrue(variant_consistency([a, a])["consistent"])
        self.assertFalse(variant_consistency([a, b])["consistent"])

    def test_nli_backend_is_used_for_assertions(self):
        class Stub:
            name = "stub-nli"

            def predict(self, premise, hypothesis):
                return {"entailment": 0.05, "neutral": 0.05, "contradiction": 0.9}
        draft = {"variant": "Professional", "subject": "s", "body": GOOD.replace("Please let me know", "The tests have already been completed. Please let me know")}
        r = verify_draft_variant(draft, self.core, [], self.tmpl, nli=Stub(), now=NOW)
        self.assertEqual(r["verification_status"], "CONTRADICTION_DETECTED")
        self.assertIn("stub-nli", r["method"])


if __name__ == "__main__":
    unittest.main()
