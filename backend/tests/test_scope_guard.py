"""Static guard: context-owned tables may only be read through database/repository.py.
Fails if another module queries EmailModel (or contacts/relationships outside the management API)."""
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
ALLOWED_EMAIL = {"database/repository.py", "database/seed_data.py", "database/models.py"}
ALLOWED_CONTACTS = ALLOWED_EMAIL | {"api/contexts.py"}        # management CRUD, always filtered by the path's context id


class ScopeGuard(unittest.TestCase):
    def test_email_table_only_via_repository(self):
        bad = []
        for p in APP.rglob("*.py"):
            rel = p.relative_to(APP).as_posix()
            if rel in ALLOWED_EMAIL:
                continue
            if re.search(r"\bEmailModel\b", p.read_text()):
                bad.append(rel)
        self.assertEqual(bad, [], f"direct EmailModel access outside repository: {bad}")

    def test_contact_tables_only_in_repository_or_management_api(self):
        bad = []
        for p in APP.rglob("*.py"):
            rel = p.relative_to(APP).as_posix()
            if rel in ALLOWED_CONTACTS:
                continue
            if re.search(r"\b(ContactModel|RelationshipModel)\b", p.read_text()):
                bad.append(rel)
        self.assertEqual(bad, [])

    def test_management_api_queries_are_filtered_by_context(self):
        src = (APP / "api/contexts.py").read_text()
        for m in re.finditer(r"db\.query\((ContactModel|RelationshipModel)\)([^\n]*)", src):
            self.assertIn("context_id", m.group(2), f"unfiltered query: {m.group(0)}")

    def test_scoped_repository_requires_context_id(self):
        src = (APP / "database/repository.py").read_text()
        self.assertIn("requires an explicit context id", src)

    def test_no_demo_specific_logic_in_ranking(self):
        src = (APP / "context/ranker.py").read_text().lower()
        for needle in ('"testing" in', "'testing' in", "rahul"):
            self.assertNotIn(needle, src)


if __name__ == "__main__":
    unittest.main()
