def construct_factual_core(nlp_analysis: dict, context_info: dict, evidence_list: list, template_info: dict) -> dict:
    """
    Constructs the Evidence-Linked Factual Core.
    Locks verifiable facts to prevent LLM hallucinations.
    """
    sender = context_info.get("active_context", {})
    relationship = context_info.get("recipient_relationship", {})

    top_evidence = evidence_list[:2] if evidence_list else []
    evidence_refs = []
    for ev in top_evidence:
        evidence_refs.append({
            "email_id": ev.get("email_id"),
            "subject": ev.get("subject"),
            "key_fact": ev.get("body", "")[:120] + "..." if len(ev.get("body", "")) > 120 else ev.get("body", ""),
            "score": ev.get("overall_score")
        })

    return {
        "sender": {
            "name": sender.get("user_name", "Alex Mercer"),
            "role": sender.get("designation", "Project Manager"),
            "organization": sender.get("organization", "Acme Technologies"),
            "email": sender.get("sender_email", "alex@example.com")
        },
        "recipient": {
            "name": relationship.get("recipient_name", "Rahul"),
            "role_in_context": relationship.get("role", "Intern"),
            "formality_level": relationship.get("formality_level", "Medium")
        },
        "task_details": {
            "intent": nlp_analysis.get("intent", "Follow-up Request"),
            "action_required": nlp_analysis.get("action", "Follow up"),
            "topic": nlp_analysis.get("topic", "Testing"),
            "deadline": nlp_analysis.get("resolved_deadline", "Today"),
            "urgency": nlp_analysis.get("urgency", "Medium")
        },
        "selected_template": template_info.get("name", "Follow-up Request"),
        "evidence_sources": evidence_refs,
        "allowed_facts": [
            f"Sender is {sender.get('user_name')} ({sender.get('designation')}) at {sender.get('organization')}.",
            f"Recipient is {relationship.get('recipient_name')} ({relationship.get('role')}).",
            f"Required action: {nlp_analysis.get('action')} on {nlp_analysis.get('topic')}.",
            f"Deadline constraint: {nlp_analysis.get('resolved_deadline')}.",
            "Offer assistance or support if needed."
        ]
    }
