"""Shared fixtures: a small multi-context world with deliberately overlapping
vocabulary, the SAME person in three different roles, and a unique "trap" fact
planted in each context that must never be visible from another one."""
from datetime import datetime, timedelta, timezone

from app.core.memory_repo import InMemoryStore
from app.core.records import ContactRecord, ContextProfile, EmailRecord, RelationshipRecord

NOW = datetime(2026, 10, 25, 11, 0, tzinfo=timezone.utc)

TRAPS = {
    "ctx_a": "ZX-4417 Falcon budget of $73,400",
    "ctx_b": "QV-9082 Osprey merger valuation of $12,500,000",
    "ctx_c": "LM-3350 birthday surprise at the Lakeview cabin",
}

from app.evaluation.fixtures import TEMPLATES  # noqa: F401


def _profile(cid, name, typ, user, desig, org):
    return ContextProfile(cid, name, typ, org, user, desig, f"{user.split()[0].lower()}@{cid}.example", "", "Professional", "Professional")


def build_store() -> InMemoryStore:
    s = InMemoryStore()
    ctxs = [("ctx_a", "Company", "Company", "Alex Mercer", "Project Manager", "Acme Corp"),
            ("ctx_b", "Business", "Business", "Alex Mercer", "Founder", "Nova Labs"),
            ("ctx_c", "Personal", "Personal", "Alex", "Individual", "Personal")]
    for c in ctxs:
        s.add_context(_profile(*c))
    roles = {"ctx_a": ("Intern", "Medium", "Rahul Sharma", "rahul@acme.example"),
             "ctx_b": ("Client / Investor", "High", "Rahul Sharma", "rahul@sharmacapital.example"),
             "ctx_c": ("Friend", "Low", "Rahul Sharma", "rahul.personal@example.com")}
    for cid, (role, form, name, email) in roles.items():
        s.contacts[cid].append(ContactRecord(cid, name, email, role))
        s.relationships[cid].append(RelationshipRecord(cid, name, role, form))
    s.contacts["ctx_a"].append(ContactRecord("ctx_a", "Rahulan Iyer", "rahulan@acme.example", "Designer"))
    s.contacts["ctx_a"].append(ContactRecord("ctx_a", "Priya Nair", "priya@acme.example", "QA Lead"))
    base = NOW - timedelta(days=20)
    n = 0
    for cid, trap in TRAPS.items():
        for i, (subj, body) in enumerate([
            ("Testing status update", f"Hi Rahul,\n\nPlease share the testing status. Reference {trap}. 45 out of 60 test cases executed."),
            ("Follow up on testing deadline", "Hi Rahul,\n\nFollowing up on the testing deadline for the release. Please update by Friday."),
            ("Weekly sync", "Hi Rahul,\n\nLet's meet on Thursday at 2 PM to review progress."),
        ]):
            n += 1
            s.emails[cid].append(EmailRecord(f"{cid}_e{i}", cid, "alex@x.example", roles[cid][3], subj, body,
                                             (base + timedelta(days=i * 3)).isoformat(), "Status Request" if i == 0 else "Follow-up Request",
                                             f"thread_{cid}_{i}"))
    return s
