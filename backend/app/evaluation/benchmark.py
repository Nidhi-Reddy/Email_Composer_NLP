"""Synthetic multi-context benchmark.

What it contains (all generated from a seed, so it is reproducible and releasable):
  * N contexts that share vocabulary (the same topics appear in every context)
  * the SAME person in several contexts with a different role, email and formality
  * per context, one email thread per (topic, project), each carrying unique
    identifiers, amounts and dates; every identifier is unique to its context, so a
    retrieved email from another context is a leak that can be counted
  * labelled commands (intent, recipient, topic, deadline) with graded relevance
    labels for retrieval: 2 = the targeted thread, 1 = same topic other thread
    in the same context, 0 = everything else

Limitation (stated in every results file): the corpus and the phrasing are synthetic.
A public corpus (e.g. Enron, via `load_enron`) and human-written commands are needed
for claims about real-world performance.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from app.core.memory_repo import InMemoryStore
from app.core.records import ContactRecord, ContextProfile, EmailRecord, RelationshipRecord

NOW = datetime(2026, 10, 25, 11, 0, tzinfo=timezone.utc)      # a Sunday

TOPICS = {   # topic key -> (phrase used in commands, email intent, body template)
    "budget": ("budget review", "Information Request", "Please send the {proj} budget figures. The approved amount is {money} and the review is on {date}."),
    "testing": ("testing", "Follow-up Request", "Checking on {proj} testing. {n} out of {m} test cases are done; the remaining ones are due {date}."),
    "release": ("release readiness", "Status Request", "Status of the {proj} release? Build {ident} is staged and sign-off is expected {date}."),
    "contract": ("contract review", "Review Request", "Please review the {proj} contract draft ({ident}). The value is {money}; signature target {date}."),
    "onboarding": ("onboarding plan", "Task Assignment", "Please prepare the {proj} onboarding plan for {n} new joiners starting {date}. Reference {ident}."),
    "migration": ("database migration", "Status Request", "Where are we on the {proj} database migration? Cutover window is {date}, ticket {ident}."),
    "audit": ("audit preparation", "Deadline Reminder", "Reminder: the {proj} audit pack ({ident}) is due {date}. Findings so far: {n} open items."),
    "hiring": ("hiring pipeline", "Information Request", "Share the {proj} hiring pipeline numbers: {n} candidates interviewed, offer budget {money}, decision by {date}."),
    "invoice": ("invoice approval", "Follow-up Request", "Following up on invoice {ident} for {proj}, amount {money}, payment due {date}."),
    "dashboard": ("dashboard rollout", "Status Request", "How is the {proj} dashboard rollout? {n} of {m} teams are live; target {date}."),
}
PROJECT_WORDS = ["Falcon", "Osprey", "Kestrel", "Merlin", "Heron", "Condor", "Harrier", "Peregrine", "Lark", "Swift",
                 "Raven", "Egret", "Kite", "Ibis", "Plover", "Tern", "Wren", "Finch", "Shrike", "Pipit"]
FIRST = ["Rahul", "Priya", "David", "Sarah", "Marcus", "Elena", "Vikram", "Chloe", "Maya", "Carlos", "Samantha",
         "Liam", "Jonathan", "Aisha", "Tomas", "Nora", "Kenji", "Lucia", "Omar", "Freya", "Dmitri", "Hana", "Ivan", "Zara"]
LAST = ["Sharma", "Nair", "Chen", "Jenkins", "Vance", "Rostova", "Patel", "Bennett", "Mercer", "Rodriguez", "Reed",
        "OConnor", "Blake", "Khan", "Novak", "Lindqvist", "Tanaka", "Moreno", "Haddad", "Larsen", "Petrov", "Sato", "Kozlov", "Ali"]
ROLE_POOL = {
    "Company": [("Intern", "Medium"), ("QA Lead", "Medium"), ("Engineering Manager", "High"), ("Product Manager", "Medium")],
    "Business": [("Client / Investor", "High"), ("Vendor Partner", "Medium"), ("Procurement Director", "High")],
    "Personal": [("Friend", "Low"), ("Sister", "Low"), ("Gym Partner", "Low")],
    "University": [("Teaching Assistant", "Medium"), ("Faculty Advisor", "High"), ("Lab Partner", "Medium")],
    "Organization": [("Program Coordinator", "Medium"), ("Volunteer", "Low"), ("Board Member", "High")],
    "Project": [("Client Sponsor", "High"), ("Contractor", "Medium"), ("Designer", "Medium")],
}
CTX_TYPES = list(ROLE_POOL)

# (intent, family, template). Families: "common" phrasings and "indirect" phrasings.
PHRASINGS = [
    ("Follow-up Request", "common", "Mail {r} and ask them to follow up on {t} {d}"),
    ("Follow-up Request", "common", "Follow up with {r} about the {t} {d}"),
    ("Follow-up Request", "common", "email {r} to check on {t}, {d}"),
    ("Follow-up Request", "indirect", "Could you nudge {r} regarding {t} {d}"),
    ("Status Request", "common", "Ask {r} for a status update on {t} {d}"),
    ("Status Request", "common", "Email {r} and ask how the {t} is going {d}"),
    ("Status Request", "indirect", "I need to know where {t} stands, drop {r} a line {d}"),
    ("Deadline Reminder", "common", "Remind {r} about the {t} deadline {d}"),
    ("Deadline Reminder", "common", "Mail {r}: the {t} is due {d}"),
    ("Deadline Reminder", "indirect", "Let {r} know the {t} is overdue {d}"),
    ("Meeting Request", "common", "Schedule a meeting with {r} to discuss {t} {d}"),
    ("Meeting Request", "common", "Email {r} to set up a call about {t} {d}"),
    ("Meeting Request", "indirect", "Find time to sync with {r} on {t} {d}"),
    ("Task Assignment", "common", "Assign {r} the {t} {d}"),
    ("Task Assignment", "common", "Tell {r} to handle the {t} {d}"),
    ("Task Assignment", "indirect", "Can you ask {r} to take care of {t} {d}"),
    ("Information Request", "common", "Ask {r} for the details on {t} {d}"),
    ("Information Request", "common", "Email {r} and request the {t} report {d}"),
    ("Review Request", "common", "Ask {r} to review the {t} {d}"),
    ("Review Request", "indirect", "I'd like {r}'s feedback on the {t} {d}"),
    ("Appreciation", "common", "Thank {r} for the {t} work"),
    ("Appreciation", "common", "Email {r} to appreciate the effort on {t}"),
]
DEADLINES = ["by today", "by tomorrow", "by Friday", "by next Monday", "in 3 days", "by Oct 30", "by end of week",
             "by 2026-11-02", "by the 31st of October", ""]
_DEADLINE_ISO = {"by today": "2026-10-25", "by tomorrow": "2026-10-26", "by Friday": "2026-10-30",
                 "by next Monday": "2026-10-26", "in 3 days": "2026-10-28", "by Oct 30": "2026-10-30",
                 "by end of week": "2026-10-30", "by 2026-11-02": "2026-11-02",
                 "by the 31st of October": "2026-10-31", "": None}


@dataclass
class Query:
    id: str
    context_id: str
    command: str
    intent: str
    recipient_gold: Optional[str]          # full contact name; None when the command only says "him/her"
    recipient_surface: str                 # how the name was written in the command
    topic_key: str
    topic_phrase: str
    deadline_expr: str
    deadline_iso: Optional[str]
    family: str
    relevance: dict = field(default_factory=dict)      # email_id -> grade
    gold_role: Optional[str] = None


@dataclass
class Benchmark:
    seed: int
    store: InMemoryStore
    queries: list
    shared_people: list
    now: datetime = NOW

    @property
    def n_emails(self) -> int:
        return len(self.store.all_emails())


def _money(rng):
    return f"${rng.randint(5, 950) * 100:,}"


def generate_benchmark(seed: int = 0, n_contexts: int = 6, emails_per_context: int = 120,
                       queries_per_context: int = 60) -> Benchmark:
    rng = random.Random(seed)
    store = InMemoryStore()
    shared = ["Rahul Sharma", "Priya Nair"]               # appear in every context with different roles
    topic_keys = list(TOPICS)
    queries = []
    used_idents: set = set()
    for ci in range(n_contexts):
        ctype = CTX_TYPES[ci % len(CTX_TYPES)]
        cid = f"ctx{ci}_{ctype.lower()}"
        user = "Alex Mercer"
        store.add_context(ContextProfile(cid, f"{ctype} Context {ci}", ctype, f"{ctype} Org {ci}", user,
                                         "Lead", f"alex@{cid}.example", "", "Professional", "Professional"))
        # contacts: the shared people (distinct role per context) + local people
        roles = rng.sample(ROLE_POOL[ctype], k=min(len(shared), len(ROLE_POOL[ctype])))
        people = {}
        for j, name in enumerate(shared):
            role, form = roles[j % len(roles)]
            email = f"{name.split()[0].lower()}.{cid}@example.com"
            store.contacts[cid].append(ContactRecord(cid, name, email, role))
            store.relationships[cid].append(RelationshipRecord(cid, name, role, form))
            people[name] = (email, role)
        locals_ = set()
        while len(locals_) < 4:
            n = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if n not in shared and n.split()[0] not in {s.split()[0] for s in shared} and n.split()[0] not in {x.split()[0] for x in locals_}:
                locals_.add(n)
        for name in sorted(locals_):
            role, form = rng.choice(ROLE_POOL[ctype])
            email = f"{name.split()[0].lower()}@{cid}.example.com"
            store.contacts[cid].append(ContactRecord(cid, name, email, role))
            store.relationships[cid].append(RelationshipRecord(cid, name, role, form))
            people[name] = (email, role)
        # a name-collision contact in context 0: "Rahulan Iyer" (placed before Rahul in the table order)
        if ci == 0:
            store.contacts[cid].insert(0, ContactRecord(cid, "Rahulan Iyer", f"rahulan@{cid}.example.com", "Designer"))
            store.relationships[cid].insert(0, RelationshipRecord(cid, "Rahulan Iyer", "Designer", "Medium"))
            people["Rahulan Iyer"] = (f"rahulan@{cid}.example.com", "Designer")

        # threads: one per (topic, project) until the email budget is used
        threads = []        # (topic_key, project, [email ids], partner)
        e_count = 0
        t_i = 0
        while e_count < emails_per_context:
            tk = topic_keys[t_i % len(topic_keys)]
            proj = f"{rng.choice(PROJECT_WORDS)}{ci}{t_i // len(topic_keys)}"      # unique within the benchmark
            partner = rng.choice(sorted(people))
            n_msgs = rng.randint(3, 5)
            ids = []
            ident = None
            while ident is None or ident in used_idents:
                ident = f"{rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}-{rng.randint(1000, 9999)}"
            used_idents.add(ident)
            intent, tpl = TOPICS[tk][1], TOPICS[tk][2]
            t0 = NOW - timedelta(days=rng.randint(2, 80))
            for m in range(n_msgs):
                eid = f"{cid}_t{t_i}_m{m}"
                due = (NOW + timedelta(days=rng.randint(1, 40))).date().isoformat()
                body = tpl.format(proj=proj, ident=ident, money=_money(rng), date=due,
                                  n=rng.randint(3, 60), m=rng.randint(61, 99))
                mine = (m % 2 == 0)
                email, _ = people[partner]
                store.emails[cid].append(EmailRecord(
                    eid, cid, f"alex@{cid}.example" if mine else email, email if mine else f"alex@{cid}.example",
                    f"{'Re: ' if m else ''}{proj} {TOPICS[tk][0]}", f"Hi,\n\n{body}\n\nRegards", (t0 + timedelta(days=m * 2)).isoformat(),
                    intent, f"thread_{cid}_{t_i}"))
                ids.append(eid)
            threads.append((tk, proj, ids, partner))
            e_count += n_msgs
            t_i += 1

        # queries
        by_topic: dict = {}
        for th in threads:
            by_topic.setdefault(th[0], []).append(th)
        for qi in range(queries_per_context):
            intent, family, tpl = rng.choice(PHRASINGS)
            tk, proj, ids, partner = rng.choice(threads)
            dl = rng.choice(DEADLINES) if intent != "Appreciation" else ""
            surface_kind = rng.choices(["full", "first", "lower_first", "pronoun"], weights=[3, 4, 2, 1])[0]
            gold = partner
            first = partner.split()[0]
            # first-name surface forms must be unambiguous inside the context
            ambiguous_first = sum(1 for n in people if n.split()[0] == first) > 1
            if surface_kind == "pronoun":
                surface, gold_name = "him", None
            else:
                if surface_kind in ("first", "lower_first") and ambiguous_first:
                    surface_kind = "full"
                surface = {"full": partner, "first": first, "lower_first": first.lower()}[surface_kind]
                gold_name = gold
            topic_phrase = TOPICS[tk][0]
            cmd = tpl.format(r=surface, t=topic_phrase, d=dl).replace("  ", " ").strip().replace(" ,", ",")
            if surface_kind == "pronoun":
                cmd = cmd.replace(f"{surface}'s", "his")
            rel = {}
            for th in by_topic[tk]:
                for eid in th[2]:
                    rel[eid] = 1
            for eid in ids:
                rel[eid] = 2
            queries.append(Query(f"q{ci}_{qi}", cid, cmd, intent, gold_name, surface, tk, topic_phrase, dl,
                                 _DEADLINE_ISO[dl], family, rel, people[partner][1] if gold_name else None))
    return Benchmark(seed, store, queries, shared)


def load_enron(maildir: Path, n_contexts: int = 6, max_emails: int = 5000):
    """Optional: build contexts from a local Enron maildir (not bundled; download from
    https://www.cs.cmu.edu/~enron/). Each mailbox owner becomes one context. Commands and
    relevance labels still have to be written/annotated; this only provides the email rows."""
    import email
    from email.utils import parsedate_to_datetime
    store = InMemoryStore()
    owners = sorted(p for p in Path(maildir).iterdir() if p.is_dir())[:n_contexts]
    total = 0
    for owner in owners:
        cid = f"enron_{owner.name}"
        store.add_context(ContextProfile(cid, owner.name, "Company", "Enron", owner.name, "", "", "", "Professional", "Professional"))
        for f in owner.rglob("*"):
            if not f.is_file() or total >= max_emails:
                continue
            try:
                msg = email.message_from_bytes(f.read_bytes())
                body = msg.get_payload(decode=True)
                body = body.decode("utf-8", "ignore") if body else ""
                ts = parsedate_to_datetime(msg["Date"]).isoformat() if msg["Date"] else ""
            except Exception:
                continue
            store.emails[cid].append(EmailRecord(f"{cid}:{f.name}", cid, msg["From"] or "", msg["To"] or "",
                                                 msg["Subject"] or "", body, ts, "", msg["Message-ID"] or ""))
            total += 1
    return store
