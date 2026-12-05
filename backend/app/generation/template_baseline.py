"""Hand-written template generator (explicitly labelled as a baseline, never an LLM)."""

def generate_template_drafts(factual_core: dict, nlp_analysis: dict, context_info: dict) -> list:
    """
    Deterministic TEMPLATE BASELINE (not a language model).
    Fills hand-written templates from the factual core. It exists for offline demos and as an
    experimental baseline; it must never be used to support claims about LLM generation.
    """
    sender_name = factual_core["sender"]["name"]
    sender_role = factual_core["sender"]["role"]
    recip_name = factual_core["recipient"]["name"]
    recip_role = factual_core["recipient"]["role_in_context"]
    topic = factual_core["task_details"]["topic"]
    deadline = factual_core["task_details"]["deadline"]

    raw_cmd = (nlp_analysis.get("raw_command") or "").lower()
    intent = nlp_analysis.get("intent", "Follow-up Request")
    action = nlp_analysis.get("action", "Provide update")

    # Clean topic string to prevent "testing and qa activities activities"
    topic_clean = topic.strip()
    if topic_clean.lower().endswith(" activities"):
        topic_clean = topic_clean[:-11].strip()
    if not topic_clean:
        topic_clean = "Project Task"

    ctx_type = context_info.get("active_context", {}).get("type", "Company")

    # Determine core intent branch
    if any(k in raw_cmd for k in ["thank", "congratulat", "appreciat"]) or intent == "Appreciation":
        # Appreciation / Thank You
        if ctx_type == "Company":
            prof_subject = f"Thank You: {topic_clean} Completion"
            prof_body = f"Hi {recip_name},\n\nThank you for completing the {topic_clean.lower()} work. Your effort and thoroughness in getting this wrapped up are greatly appreciated.\n\nPlease let me know if there is anything else needed from my end.\n\nBest regards,\n{sender_name}\n{sender_role}"

            friend_subject = f"Great job on {topic_clean}!"
            friend_body = f"Hi {recip_name},\n\nJust wanted to say a big thank you for completing the {topic_clean.lower()} work! Really appreciate your hard work on this.\n\nCheers,\n{sender_name}"

            firm_subject = f"Acknowledgment: {topic_clean} Completed"
            firm_body = f"Hi {recip_name},\n\nThank you for ensuring the {topic_clean.lower()} deliverable was completed by {deadline}. Good work on wrapping this up on schedule.\n\nRegards,\n{sender_name}\n{sender_role}"

        elif ctx_type == "Business":
            prof_subject = f"Expression of Thanks: {topic_clean} Milestone"
            prof_body = f"Dear {recip_name},\n\nThank you for your dedication and successful execution on the {topic_clean.lower()} milestone. We appreciate your continued partnership.\n\nSincerely,\n{sender_name}\n{sender_role}"

            friend_subject = f"Thank you regarding {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nThanks so much for getting the {topic_clean.lower()} finished! Great working with you as always.\n\nBest,\n{sender_name}"

            firm_subject = f"Formal Acknowledgment: {topic_clean}"
            firm_body = f"Dear {recip_name},\n\nWe formally acknowledge and thank you for completing the {topic_clean.lower()} milestone by {deadline}.\n\nSincerely,\n{sender_name}\n{sender_role}"

        else:
            prof_subject = f"Thank You: {topic_clean}"
            prof_body = f"Hi {recip_name},\n\nThanks a lot for your help with {topic_clean.lower()}. I really appreciate it!\n\nBest,\n{sender_name}"

            friend_subject = f"Thanks {recip_name}!"
            friend_body = f"Hey {recip_name},\n\nThanks so much for taking care of {topic_clean.lower()}!\n\nCheers,\n{sender_name}"

            firm_subject = f"Thank You - {topic_clean}"
            firm_body = f"Hi {recip_name},\n\nAppreciate your timely help with {topic_clean.lower()}.\n\nRegards,\n{sender_name}"

    elif any(k in raw_cmd for k in ["meet", "meeting", "schedule", "sync", "call"]) or intent == "Meeting Request":
        # Meeting / Schedule Sync
        if ctx_type == "Company":
            prof_subject = f"Meeting Request: {topic_clean} Alignment"
            prof_body = f"Hi {recip_name},\n\nI would like to schedule a meeting with you to discuss {topic_clean.lower()}. Please share your availability by {deadline} so that we can align our plans and keep the project timeline on track.\n\nPlease let me know if you need any preliminary details before we connect.\n\nBest regards,\n{sender_name}\n{sender_role}"

            friend_subject = f"Quick sync on {topic_clean}?"
            friend_body = f"Hi {recip_name},\n\nHope your day is going well! Could we set up a quick sync by {deadline} to talk through {topic_clean.lower()}? Let me know what time works best for you.\n\nThanks,\n{sender_name}"

            firm_subject = f"URGENT: Required Meeting for {topic_clean} by {deadline}"
            firm_body = f"Hi {recip_name},\n\nWe need to schedule a priority alignment meeting regarding {topic_clean.lower()} by {deadline}. Please confirm your open time slots as soon as possible.\n\nRegards,\n{sender_name}\n{sender_role}"

        elif ctx_type == "Business":
            prof_subject = f"Executive Sync Request: {topic_clean}"
            prof_body = f"Dear {recip_name},\n\nI am writing to request a meeting to discuss {topic_clean.lower()}. Having an opportunity to sync by {deadline} will ensure our strategic objectives remain aligned.\n\nSincerely,\n{sender_name}\n{sender_role}"

            friend_subject = f"Meeting regarding {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nWould love to schedule a quick meeting to review {topic_clean.lower()} when you have a moment by {deadline}.\n\nBest,\n{sender_name}"

            firm_subject = f"Formal Meeting Request: {topic_clean}"
            firm_body = f"Dear {recip_name},\n\nPlease provide your availability for a formal review of {topic_clean.lower()} by {deadline}.\n\nSincerely,\n{sender_name}\n{sender_role}"

        else:
            prof_subject = f"Regarding {topic_clean} - Meeting Request"
            prof_body = f"Hi {recip_name},\n\nLet's meet to discuss {topic_clean.lower()} by {deadline}. Let me know when you're free.\n\nThanks,\n{sender_name}"

            friend_subject = f"Hey {recip_name} - let's catch up on {topic_clean}"
            friend_body = f"Hey {recip_name},\n\nDo you have time for a quick chat about {topic_clean.lower()} by {deadline}?\n\nCheers,\n{sender_name}"

            firm_subject = f"Meeting Notice: {topic_clean}"
            firm_body = f"Hi {recip_name},\n\nPlease confirm a meeting time for {topic_clean.lower()} by {deadline}.\n\nRegards,\n{sender_name}"

    elif any(k in raw_cmd for k in ["review", "feedback", "check doc"]) or action == "Review deliverable":
        # Review / Feedback
        if ctx_type == "Company":
            prof_subject = f"Review Request: {topic_clean} and Feedback"
            prof_body = f"Hi {recip_name},\n\nPlease review the {topic_clean.lower()} deliverables and provide your feedback by {deadline}. Having your input will allow us to make necessary refinements promptly.\n\nPlease let me know if you need access to any files or background information.\n\nBest regards,\n{sender_name}\n{sender_role}"

            friend_subject = f"Feedback needed on {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nCould you take a look at the {topic_clean.lower()} materials and let me know your thoughts by {deadline}? Appreciate your feedback!\n\nThanks,\n{sender_name}"

            firm_subject = f"URGENT: Review & Feedback Required for {topic_clean} by {deadline}"
            firm_body = f"Hi {recip_name},\n\nPlease complete your review of the {topic_clean.lower()} deliverables and submit your detailed feedback by {deadline}.\n\nRegards,\n{sender_name}\n{sender_role}"

        elif ctx_type == "Business":
            prof_subject = f"Formal Review Request: {topic_clean}"
            prof_body = f"Dear {recip_name},\n\nWe invite your review and feedback regarding the {topic_clean.lower()} proposal. Please share your comments by {deadline} to facilitate our next steps.\n\nSincerely,\n{sender_name}\n{sender_role}"

            friend_subject = f"Reviewing {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nWhen you get a chance, please take a look at {topic_clean.lower()} and give me your thoughts by {deadline}.\n\nBest,\n{sender_name}"

            firm_subject = f"Action Required: Feedback on {topic_clean}"
            firm_body = f"Dear {recip_name},\n\nWe require your formal feedback on {topic_clean.lower()} by {deadline}.\n\nSincerely,\n{sender_name}\n{sender_role}"

        else:
            prof_subject = f"Review Request: {topic_clean}"
            prof_body = f"Hi {recip_name},\n\nPlease take a look at {topic_clean.lower()} and let me know your thoughts by {deadline}.\n\nThanks,\n{sender_name}"

            friend_subject = f"Hey {recip_name} - check out {topic_clean}"
            friend_body = f"Hey {recip_name},\n\nCould you check out {topic_clean.lower()} and give me some feedback by {deadline}?\n\nCheers,\n{sender_name}"

            firm_subject = f"Notice: Feedback needed for {topic_clean}"
            firm_body = f"Hi {recip_name},\n\nPlease provide feedback on {topic_clean.lower()} by {deadline}.\n\nRegards,\n{sender_name}"

    elif any(k in raw_cmd for k in ["report", "bug", "unresolved", "list", "status report"]):
        # Report / Bug List Request
        if ctx_type == "Company":
            prof_subject = f"Request: {topic_clean} Report and Unresolved Items"
            prof_body = f"Hi {recip_name},\n\nPlease send over the latest status report on {topic_clean.lower()} along with details on any unresolved items or bugs by {deadline}. This will help us track progress effectively.\n\nPlease let me know if you need any assistance or resources.\n\nBest regards,\n{sender_name}\n{sender_role}"

            friend_subject = f"Quick report request for {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nHope your day is going well! Could you please share the latest report and list of open items for {topic_clean.lower()} by {deadline}?\n\nThanks,\n{sender_name}"

            firm_subject = f"URGENT: Required Report for {topic_clean} by {deadline}"
            firm_body = f"Hi {recip_name},\n\nThis is a priority request for the complete status report and unresolved bug list for {topic_clean.lower()} by {deadline}. Please send this over immediately.\n\nRegards,\n{sender_name}\n{sender_role}"

        elif ctx_type == "Business":
            prof_subject = f"Status & Report Request: {topic_clean}"
            prof_body = f"Dear {recip_name},\n\nKindly provide the latest report regarding {topic_clean.lower()} by {deadline}. We look forward to reviewing your summary.\n\nSincerely,\n{sender_name}\n{sender_role}"

            friend_subject = f"Report update for {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nWhenever you have a minute, please send through the report on {topic_clean.lower()} by {deadline}.\n\nBest,\n{sender_name}"

            firm_subject = f"Formal Report Required: {topic_clean}"
            firm_body = f"Dear {recip_name},\n\nPlease submit the formal report regarding {topic_clean.lower()} by {deadline}.\n\nSincerely,\n{sender_name}\n{sender_role}"

        else:
            prof_subject = f"Report Request: {topic_clean}"
            prof_body = f"Hi {recip_name},\n\nPlease send me the details and report for {topic_clean.lower()} by {deadline}.\n\nThanks,\n{sender_name}"

            friend_subject = f"Hey {recip_name} - report update?"
            friend_body = f"Hey {recip_name},\n\nCan you send over the report for {topic_clean.lower()} by {deadline}?\n\nCheers,\n{sender_name}"

            firm_subject = f"Notice: Report required for {topic_clean}"
            firm_body = f"Hi {recip_name},\n\nPlease send the report for {topic_clean.lower()} by {deadline}.\n\nRegards,\n{sender_name}"

    else:
        # Standard Task Assignment / Status Follow-up Fallback
        if ctx_type == "Company":
            prof_subject = f"Task Update: {topic_clean} Status"
            prof_body = f"Hi {recip_name},\n\nPlease ensure that {topic_clean.lower()} is completed by {deadline}. Kindly share the latest progress and any blockers so we can keep the project timeline on track.\n\nPlease let me know if you need any support or have any questions.\n\nBest regards,\n{sender_name}\n{sender_role}"

            friend_subject = f"Quick check-in on {topic_clean} today"
            friend_body = f"Hi {recip_name},\n\nHope your day is going well! Could you please give me a quick update on how {topic_clean.lower()} is progressing? If possible, share your findings by {deadline}.\n\nLet me know if you run into any issues!\n\nThanks,\n{sender_name}"

            firm_subject = f"URGENT: {topic_clean} Completion Needed by {deadline}"
            firm_body = f"Hi {recip_name},\n\nThis is a priority request regarding {topic_clean.lower()}. Please ensure this task is completed and confirmed by {deadline}.\n\nPlease prioritize this immediately and confirm once done.\n\nRegards,\n{sender_name}\n{sender_role}"

        elif ctx_type == "Business":
            prof_subject = f"Executive Update: {topic_clean} Milestone"
            prof_body = f"Dear {recip_name},\n\nI hope this email finds you well. Following up on our recent business discussions, I would appreciate an update regarding {topic_clean.lower()}. Having your confirmation by {deadline} will ensure our strategic alignment moving forward.\n\nThank you for your partnership.\n\nSincerely,\n{sender_name}\n{sender_role}"

            friend_subject = f"Checking in regarding {topic_clean}"
            friend_body = f"Hi {recip_name},\n\nHope you are having a productive week! I am reaching out to see if there are any updates on {topic_clean.lower()}. If you could share a brief status by {deadline}, that would be wonderful.\n\nLooking forward to hearing from you!\n\nBest,\n{sender_name}"

            firm_subject = f"Formal Notice: Action Needed on {topic_clean}"
            firm_body = f"Dear {recip_name},\n\nWe require a formal update regarding the {topic_clean.lower()} deliverable by {deadline}. Kindly confirm your team's timeline so we can lock in the schedule.\n\nSincerely,\n{sender_name}\n{sender_role}"

        else:
            prof_subject = f"Regarding {topic_clean}"
            prof_body = f"Hi {recip_name},\n\nI am following up regarding {topic_clean.lower()}. Please check the latest details and share an update by {deadline}.\n\nThanks,\n{sender_name}"

            friend_subject = f"Hey {recip_name} - quick check-in!"
            friend_body = f"Hey {recip_name},\n\nHope all is good! Just wanted to ask if you had a chance to look at {topic_clean.lower()}? Let me know by {deadline} whenever you get a minute.\n\nCheers,\n{sender_name}"

            firm_subject = f"Notice: Action needed for {topic_clean}"
            firm_body = f"Hi {recip_name},\n\nPlease make sure to address {topic_clean.lower()} by {deadline}. Prompt confirmation is appreciated.\n\nRegards,\n{sender_name}"

    return [
        {
            "variant": "Professional",
            "subject": prof_subject,
            "body": prof_body,
            "tone_description": "Polished, balanced, formal tone suitable for standard workplace communication."
        },
        {
            "variant": "Friendly",
            "subject": friend_subject,
            "body": friend_body,
            "tone_description": "Warm, collaborative, approachable tone maintaining clear intent."
        },
        {
            "variant": "Firm",
            "subject": firm_subject,
            "body": firm_body,
            "tone_description": "Direct, urgency-driven, deadline-oriented tone."
        }
    ]
