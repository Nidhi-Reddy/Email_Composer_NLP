"""Leakage tests: a unique fact planted in context A must never be visible from B or C,
in retrieval, in the prompt, or in the draft."""
import threading
import unittest

from app.context.index import IndexRegistry, ScopedIndex
from app.core.records import EmailRecord, ScopedData, ScopeViolation
from app.evaluation.suites import CopyingProvider, template_cfg
from app.pipeline import compose
from tests.helpers import NOW, TEMPLATES, TRAPS, build_store

COMMANDS = ["Mail Rahul and ask him to follow up on testing by today.",
            "ask rahul for the testing status update by Friday",
            "Email Rahul about the testing deadline"]


def trap_ids(ctx):
    return TRAPS[ctx].split()[0]          # ZX-4417 / QV-9082 / LM-3350


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.store = build_store()
        self.registry = IndexRegistry()

    def test_index_rejects_foreign_rows(self):
        with self.assertRaises(ScopeViolation):
            ScopedIndex("ctx_a", self.store.emails["ctx_b"])

    def test_scoped_data_rejects_foreign_rows(self):
        a = self.store.scoped("ctx_a")
        foreign = self.store.emails["ctx_b"][0]
        with self.assertRaises(ScopeViolation):
            ScopedData(a.profile, [foreign], [], [])

    def test_no_leak_in_retrieval_prompt_or_draft(self):
        prov = CopyingProvider()                       # worst case: copies every evidence block into the drafts
        for cid in TRAPS:
            others = [trap_ids(o) for o in TRAPS if o != cid]
            for cmd in COMMANDS:
                prov.prompts.clear()
                r = compose(cmd, self.store.scoped(cid), TEMPLATES, provider=prov, registry=self.registry,
                            now=NOW, cfg=template_cfg())
                evidence_text = str(r["context_info"]["retrieved_evidence"])
                prompt = prov.prompts[-1]
                drafts = str(r["draft_variants"])
                for t in others:
                    self.assertNotIn(t, evidence_text, f"{t} leaked into evidence of {cid}")
                    self.assertNotIn(t, prompt, f"{t} leaked into prompt of {cid}")
                    self.assertNotIn(t, drafts, f"{t} leaked into drafts of {cid}")
                self.assertIn(trap_ids(cid), prompt) if "status" in cmd else None   # own-context fact IS available

    def test_same_person_gets_context_specific_role(self):
        roles = {}
        for cid in TRAPS:
            r = compose(COMMANDS[0], self.store.scoped(cid), TEMPLATES, registry=self.registry, now=NOW, cfg=template_cfg())
            roles[cid] = r["context_info"]["recipient_relationship"]["role"]
        self.assertEqual(roles, {"ctx_a": "Intern", "ctx_b": "Client / Investor", "ctx_c": "Friend"})

    def test_concurrent_requests_do_not_cross_contexts(self):
        errors = []

        def worker(cid):
            try:
                for _ in range(15):
                    r = compose(COMMANDS[0], self.store.scoped(cid), TEMPLATES, registry=self.registry, now=NOW, cfg=template_cfg())
                    for e in r["context_info"]["retrieved_evidence"]:
                        if not e["email_id"].startswith(cid):
                            errors.append((cid, e["email_id"]))
            except Exception as err:                    # noqa: BLE001
                errors.append(err)
        threads = [threading.Thread(target=worker, args=(c,)) for c in list(TRAPS) * 2]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(errors, [])

    def test_index_cached_per_context_and_rebuilt_on_change(self):
        reg = IndexRegistry()
        a1 = reg.get("ctx_a", self.store.emails["ctx_a"])
        a2 = reg.get("ctx_a", self.store.emails["ctx_a"])
        reg.get("ctx_b", self.store.emails["ctx_b"])
        self.assertIs(a1, a2)
        self.assertEqual(reg.builds, 2)
        extra = EmailRecord("ctx_a_new", "ctx_a", "x", "y", "New subject", "new body", NOW.isoformat())
        a3 = reg.get("ctx_a", self.store.emails["ctx_a"] + [extra])
        self.assertIsNot(a1, a3)
        self.assertEqual(len(a3), len(a1) + 1)

    def test_no_padding_with_fake_relevance(self):
        idx = ScopedIndex("ctx_a", self.store.emails["ctx_a"])
        self.assertEqual(idx.search("zzzzqqqq unrelated words"), [])


if __name__ == "__main__":
    unittest.main()
