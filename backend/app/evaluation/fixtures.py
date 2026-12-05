"""Minimal template set used by the evaluation harness and the tests (the product reads templates from the database)."""

TEMPLATES = [
    {"id": "tpl_followup", "name": "Follow-up / Status Request", "scenario": "follow up", "intent": "Follow-up Request",
     "required_slots": '["recipient", "action", "topic"]', "optional_slots": '["deadline"]',
     "supported_tones": '["Professional", "Friendly", "Firm"]',
     "context_compatibility": '["Company", "Business", "Personal"]',
     "structure": "1. Greeting with recipient name\n2. Clear action request specifying topic\n3. Explicit deadline or timeframe\n4. Offer of assistance or query regarding blockers\n5. Sign-off with sender name"},
    {"id": "tpl_meeting", "name": "Meeting Request", "scenario": "meeting", "intent": "Meeting Request",
     "required_slots": '["recipient", "topic"]', "optional_slots": '["deadline"]', "supported_tones": '["Professional"]',
     "context_compatibility": '["Company", "Business"]', "structure": "1. Greeting\n2. Meeting ask\n3. Sign-off with sender name"},
]
