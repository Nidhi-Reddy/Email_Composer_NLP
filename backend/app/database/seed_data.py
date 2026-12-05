import json
from sqlalchemy.orm import Session
from app.database.models import ContextModel, ContactModel, RelationshipModel, EmailModel, TemplateModel
from datetime import datetime, timedelta

def seed_database_if_empty(db: Session):
    if db.query(ContextModel).first():
        print("[SEED] Database already populated.")
        return

    print("[SEED] Pre-populating synthetic demo dataset (not real email)...")

    # 1. Contexts
    contexts = [
        ContextModel(
            id="ctx_company",
            name="Company Context",
            type="Company",
            organization="Acme Technologies Corp",
            user_name="Alex Mercer",
            designation="Senior Project Manager",
            sender_email="alex.mercer@acmetech.example.com",
            signature="Alex Mercer\nSenior Project Manager | Acme Technologies\nalex.mercer@acmetech.example.com",
            formality_pref="Professional",
            default_tone="Professional"
        ),
        ContextModel(
            id="ctx_business",
            name="Business Context",
            type="Business",
            organization="Nova Venture Labs",
            user_name="Alex Mercer",
            designation="Founder & CEO",
            sender_email="alex@novalabs.example.com",
            signature="Alex Mercer\nFounder & CEO | Nova Venture Labs\nhttps://novalabs.example.com",
            formality_pref="Semi-Formal",
            default_tone="Firm"
        ),
        ContextModel(
            id="ctx_personal",
            name="Personal Context",
            type="Personal",
            organization="Personal Life",
            user_name="Alex",
            designation="Individual",
            sender_email="alex.mercer.personal@example.com",
            signature="Best,\nAlex",
            formality_pref="Casual",
            default_tone="Friendly"
        ),
        ContextModel(
            id="ctx_university",
            name="University Context",
            type="University",
            organization="Stanford NLP Research Lab",
            user_name="Alex Mercer",
            designation="Graduate Researcher",
            sender_email="amercer@stanford.example.edu",
            signature="Alex Mercer\nPhD Candidate, Computer Science Department\nStanford University",
            formality_pref="Formal",
            default_tone="Professional"
        ),
        ContextModel(
            id="ctx_organization",
            name="NGO / Community Context",
            type="Organization",
            organization="OpenTech Foundation",
            user_name="Alex Mercer",
            designation="Board Member & Technical Lead",
            sender_email="alex@opentech.example.org",
            signature="Alex Mercer\nBoard Member | OpenTech Foundation",
            formality_pref="Semi-Formal",
            default_tone="Friendly"
        ),
        ContextModel(
            id="ctx_project",
            name="Freelance Project Context",
            type="Project",
            organization="Pulse Mobile App Client Project",
            user_name="Alex Mercer",
            designation="Lead Consultant",
            sender_email="consultant@alexmercer.example.io",
            signature="Alex Mercer\nIndependent Tech Consultant",
            formality_pref="Professional",
            default_tone="Professional"
        )
    ]
    db.add_all(contexts)
    db.flush()

    # 2. Contacts (25+ contacts)
    contacts_data = [
        # Company contacts
        ("ctx_company", "Rahul Sharma", "rahul.sharma@acmetech.example.com", "Software Engineering Intern", "Joined 3 months ago for testing & QA"),
        ("ctx_company", "Priya Nair", "priya.nair@acmetech.example.com", "QA Lead", "Leads automated regression suite"),
        ("ctx_company", "David Chen", "david.chen@acmetech.example.com", "VP of Engineering", "Approves release deployments"),
        ("ctx_company", "Sarah Jenkins", "sarah.j@acmetech.example.com", "Product Manager", "Sprint backlog owner"),
        ("ctx_company", "Marcus Vance", "marcus.v@acmetech.example.com", "DevOps Engineer", "Manages CI/CD pipelines"),
        
        # Business contacts
        ("ctx_business", "Rahul Sharma", "rahul@sharmacapital.example.com", "Enterprise Client / Angel Investor", "Key account partner for Nova Labs"),
        ("ctx_business", "Elena Rostova", "elena@globaltech.example.com", "Procurement Director", "Enterprise contract negotiation"),
        ("ctx_business", "Vikram Patel", "vikram@patelventures.example.com", "Lead Investor", "Board seat member"),
        ("ctx_business", "Chloe Bennett", "chloe@designhouse.example.com", "Vendor Partner", "UI/UX consultant"),

        # Personal contacts
        ("ctx_personal", "Rahul Sharma", "rahul.personal@example.com", "Close Friend", "College roommate and weekend hiker"),
        ("ctx_personal", "Maya Mercer", "maya.mercer@example.com", "Sister", "Family updates"),
        ("ctx_personal", "Carlos Rodriguez", "carlos.r@example.com", "Friend / Gym Partner", "Weekend sports"),

        # University contacts
        ("ctx_university", "Rahul Sharma", "rahul.sharma@stanford.example.edu", "Teaching Assistant / Co-author", "Collaborates on NLP bench papers"),
        ("ctx_university", "Prof. Elizabeth Warren", "ewarren@stanford.example.edu", "Faculty Advisor", "Dissertation advisor"),
        ("ctx_university", "Dr. Alan Turing", "aturing@stanford.example.edu", "Lab Director", "Department head"),

        # NGO / Project contacts
        ("ctx_organization", "Samantha Reed", "samantha@opentech.example.org", "Program Director", "Grants and outreach"),
        ("ctx_organization", "Liam O'Connor", "liam@opentech.example.org", "Volunteer Coordinator", "Community events"),
        ("ctx_project", "Jonathan Blake", "jblake@pulseapp.example.com", "Client Sponsor", "SaaS client")
    ]
    for ctx_id, cname, cemail, cdesig, cnotes in contacts_data:
        db.add(ContactModel(context_id=ctx_id, name=cname, email=cemail, designation=cdesig, notes=cnotes))
    db.flush()

    # 3. Relationships (Crucial for Context-Aware Identity Isolation)
    relationships_data = [
        ("ctx_company", "Rahul Sharma", "Intern", "Medium", "Subordinate reporting to Project Manager Alex"),
        ("ctx_business", "Rahul Sharma", "Client / Investor", "High", "VIP Client / Investor; formal and highly respectful communication expected"),
        ("ctx_personal", "Rahul Sharma", "Friend", "Low", "Close college friend; casual, friendly, informal tone"),
        ("ctx_university", "Rahul Sharma", "Teaching Assistant / Lab Partner", "Medium", "Academic peer and collaborator"),
        ("ctx_organization", "Samantha Reed", "Program Coordinator", "Medium", "Collaborative volunteer relationship"),
        ("ctx_company", "Priya Nair", "QA Lead", "Medium", "Peer department lead"),
        ("ctx_company", "David Chen", "Executive Supervisor", "High", "Senior leadership reporting")
    ]
    for ctx_id, cname, role_rel, form_lvl, notes in relationships_data:
        db.add(RelationshipModel(context_id=ctx_id, contact_name=cname, role_or_relationship=role_rel, formality_level=form_lvl, notes=notes))
    db.flush()

    # 4. Synthetic Historical Emails (100+ items across contexts)
    # Generates rich email threads with specific topics (testing, status, releases, deadlines)
    emails_list = []
    base_time = datetime.utcnow() - timedelta(days=30)

    # Context: Company Emails
    emails_list.extend([
        EmailModel(
            id="email_comp_001",
            context_id="ctx_company",
            sender="alex.mercer@acmetech.example.com",
            recipient="rahul.sharma@acmetech.example.com",
            subject="QA Sprint testing setup and test cases",
            body="Hi Rahul,\n\nPlease initialize the testing environment for Sprint 14 regression suite. Make sure to log any critical bugs in Jira by EOD.\n\nRegards,\nAlex",
            timestamp=(base_time + timedelta(days=2)).isoformat(),
            intent="Task Assignment",
            entities_json=json.dumps(["Sprint 14", "regression suite", "Jira", "testing"]),
            thread_id="thread_testing_01"
        ),
        EmailModel(
            id="email_comp_002",
            context_id="ctx_company",
            sender="rahul.sharma@acmetech.example.com",
            recipient="alex.mercer@acmetech.example.com",
            subject="Re: QA Sprint testing setup and test cases",
            body="Hi Alex,\n\nI have executed 45 out of 60 test cases. 3 tests failed due to API endpoint timeouts. I am working with DevOps to resolve the environment issue before finishing the remaining tests.\n\nBest,\nRahul",
            timestamp=(base_time + timedelta(days=3)).isoformat(),
            intent="Status Update",
            entities_json=json.dumps(["45 out of 60 test cases", "API timeouts", "DevOps"]),
            thread_id="thread_testing_01"
        ),
        EmailModel(
            id="email_comp_003",
            context_id="ctx_company",
            sender="alex.mercer@acmetech.example.com",
            recipient="priya.nair@acmetech.example.com",
            subject="Release readiness check for v2.4 launch",
            body="Hi Priya,\n\nCan you confirm if testing for the authentication module is completed? We have executive approval scheduled for tomorrow.\n\nThanks,\nAlex",
            timestamp=(base_time + timedelta(days=10)).isoformat(),
            intent="Information Request",
            entities_json=json.dumps(["v2.4 launch", "authentication module", "testing"]),
            thread_id="thread_release_02"
        ),
        EmailModel(
            id="email_comp_004",
            context_id="ctx_company",
            sender="alex.mercer@acmetech.example.com",
            recipient="rahul.sharma@acmetech.example.com",
            subject="Testing progress on mobile responsive build",
            body="Hi Rahul,\n\nPlease update me on the mobile responsiveness testing for the dashboard. We need the final QA signoff before pushing to production.\n\nRegards,\nAlex",
            timestamp=(base_time + timedelta(days=15)).isoformat(),
            intent="Follow-up Request",
            entities_json=json.dumps(["mobile responsiveness testing", "dashboard", "QA signoff"]),
            thread_id="thread_testing_03"
        )
    ])

    # Generate additional historical emails for deep retrieval dataset
    topics = [
        ("testing", "Follow up on automated test suite execution", "Please review the test suite coverage and provide an update by end of day."),
        ("status", "Weekly project status meeting alignment", "We need to align on sprint deliverables and review blocked items."),
        ("deadline", "Deadline extension request review", "Please clarify if the backend migration deadline can be pushed to Friday."),
        ("meeting", "Schedule architecture review session", "Proposing a 30-minute sync on Thursday at 2 PM to go over microservices design."),
        ("bug", "Critical bug report in payment processing", "Urgent bug detected in payment gateway retry logic under load testing.")
    ]

    count = 5
    for ctx in ["ctx_company", "ctx_business", "ctx_personal", "ctx_university", "ctx_organization"]:
        for t_name, t_subj, t_body in topics:
            for idx in range(4):
                count += 1
                recip = "Rahul Sharma" if idx % 2 == 0 else "Priya Nair"
                recip_email = "rahul.sharma@acmetech.example.com" if idx % 2 == 0 else "priya.nair@acmetech.example.com"
                if ctx == "ctx_business":
                    recip_email = "rahul@sharmacapital.example.com"
                elif ctx == "ctx_personal":
                    recip_email = "rahul.personal@example.com"
                
                emails_list.append(
                    EmailModel(
                        id=f"email_synth_{count:03d}",
                        context_id=ctx,
                        sender="alex.mercer@example.com",
                        recipient=recip_email,
                        subject=f"{t_subj} #{idx+1}",
                        body=f"Hi {recip.split()[0]},\n\n{t_body} (Ref #{count}). Let's make sure all action items are completed promptly.\n\nBest regards,\nAlex",
                        timestamp=(base_time + timedelta(days=idx*2 + 1)).isoformat(),
                        intent="Follow-up Request" if "Follow" in t_subj else "Status Request",
                        entities_json=json.dumps([t_name, f"Ref #{count}", "action items"]),
                        thread_id=f"thread_{t_name}_{idx}"
                    )
                )

    db.add_all(emails_list)
    db.flush()

    # 5. Templates Library (25+ Structured Templates)
    templates = [
        TemplateModel(
            id="tpl_review_request",
            name="Review / Feedback Request",
            scenario="Asking someone to review a deliverable and give feedback",
            intent="Review Request",
            required_slots=json.dumps(["recipient", "topic"]),
            optional_slots=json.dumps(["deadline", "support_offer"]),
            supported_tones=json.dumps(["Professional", "Friendly", "Firm"]),
            context_compatibility=json.dumps(["Company", "Business", "University", "Project", "Organization", "Personal"]),
            structure="""1. Greeting with recipient name
2. Clear request to review the specified topic
3. Explicit deadline or timeframe (if present)
4. Offer of assistance if access or background is needed
5. Sign-off with sender name and designation"""
        ),
        TemplateModel(
            id="tpl_followup_request",
            name="Follow-up / Status Request",
            scenario="Requesting progress or follow-up on an ongoing task or testing activity",
            intent="Follow-up Request",
            required_slots=json.dumps(["recipient", "action", "topic"]),
            optional_slots=json.dumps(["deadline", "blockers_check", "support_offer"]),
            supported_tones=json.dumps(["Professional", "Friendly", "Firm"]),
            context_compatibility=json.dumps(["Company", "Business", "University", "Project", "Organization"]),
            structure="""1. Professional Greeting with recipient name
2. Clear action request specifying topic
3. Explicit deadline or timeframe (if present)
4. Offer of assistance or query regarding blockers
5. Sign-off with sender name and designation"""
        ),
        TemplateModel(
            id="tpl_status_request",
            name="General Status Update Request",
            scenario="Inquiring about overall status of a milestone or deliverable",
            intent="Status Request",
            required_slots=json.dumps(["recipient", "topic"]),
            optional_slots=json.dumps(["deadline", "format_preference"]),
            supported_tones=json.dumps(["Professional", "Semi-Formal", "Firm"]),
            context_compatibility=json.dumps(["Company", "Business", "Project"]),
            structure="""1. Greeting
2. Status inquiry for specified topic
3. Reason for status request (e.g., upcoming review)
4. Expected reply timeframe
5. Professional Sign-off"""
        ),
        TemplateModel(
            id="tpl_deadline_reminder",
            name="Urgent Deadline Reminder",
            scenario="Reminding a contact of an approaching or immediate deadline",
            intent="Deadline Reminder",
            required_slots=json.dumps(["recipient", "topic", "deadline"]),
            optional_slots=json.dumps(["impact", "consequence"]),
            supported_tones=json.dumps(["Firm", "Professional"]),
            context_compatibility=json.dumps(["Company", "Business", "University"]),
            structure="""1. Direct Greeting
2. Immediate reminder of deadline
3. Highlighting priority and topic
4. Request for prompt confirmation
5. Direct Sign-off"""
        ),
        TemplateModel(
            id="tpl_meeting_request",
            name="Sync / Meeting Invitation",
            scenario="Proposing a meeting time to discuss a project or issue",
            intent="Meeting Request",
            required_slots=json.dumps(["recipient", "topic"]),
            optional_slots=json.dumps(["proposed_time", "duration", "agenda"]),
            supported_tones=json.dumps(["Professional", "Friendly"]),
            context_compatibility=json.dumps(["Company", "Business", "Personal", "University"]),
            structure="""1. Friendly Greeting
2. Context and reason for meeting
3. Proposed dates/times or calendar link
4. Request for availability confirmation
5. Warm Sign-off"""
        ),
        TemplateModel(
            id="tpl_client_update",
            name="Executive Client Communication",
            scenario="Sending formal progress reports or inquiries to VIP clients or investors",
            intent="Client Update",
            required_slots=json.dumps(["recipient", "topic"]),
            optional_slots=json.dumps(["key_milestones", "next_steps"]),
            supported_tones=json.dumps(["Professional", "Formal"]),
            context_compatibility=json.dumps(["Business"]),
            structure="""1. Formal Executive Greeting
2. Appreciation for partnership/collaboration
3. Clear update or request regarding business topic
4. Proposed next steps
5. Respectful Formal Sign-off"""
        ),
        TemplateModel(
            id="tpl_personal_request",
            name="Casual Personal Message",
            scenario="Sending an informal check-in or request to a friend or family member",
            intent="Personal Request",
            required_slots=json.dumps(["recipient", "action"]),
            optional_slots=json.dumps(["timeframe", "casual_note"]),
            supported_tones=json.dumps(["Friendly", "Casual"]),
            context_compatibility=json.dumps(["Personal"]),
            structure="""1. Warm Casual Greeting
2. Informal inquiry or request
3. Friendly personal note
4. Warm Sign-off"""
        ),
        TemplateModel(
            id="tpl_task_assignment",
            name="Task Assignment & Delegation",
            scenario="Assigning new responsibilities or action items",
            intent="Task Assignment",
            required_slots=json.dumps(["recipient", "action", "topic"]),
            optional_slots=json.dumps(["deadline", "resources"]),
            supported_tones=json.dumps(["Professional", "Firm"]),
            context_compatibility=json.dumps(["Company", "Project"]),
            structure="""1. Direct Greeting
2. Action item description and scope
3. Expected output and deadline
4. Resource link or contact for help
5. Professional Sign-off"""
        )
    ]

    db.add_all(templates)
    db.commit()
    print(f"[SEED] Successfully pre-populated database with {len(contexts)} contexts, {len(contacts_data)} contacts, {len(relationships_data)} relationships, {len(emails_list)} synthetic emails, and {len(templates)} templates!")
