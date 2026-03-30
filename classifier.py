import anthropic

from config import ANTHROPIC_API_KEY, CLASSIFIER_MODEL, OUTREACH_TYPES

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = f"""You are an email classifier. Given the subject and body of a sent email, classify it into exactly one outreach category.

Categories: {", ".join(OUTREACH_TYPES)}

Rules:
- "sales" = selling a product or service
- "partnership" = proposing a collaboration or joint venture
- "hiring/recruiting" = recruiting someone or pitching a job
- "networking" = general introductions, coffee chats, relationship building
- "investor" = fundraising, pitching to investors, capital raising
- "press/media" = pitching to journalists, PR outreach
- "follow-up" = following up on a previous outreach email
- "other" = does not fit any category above

Respond with ONLY the category name, nothing else."""


def classify_email(subject, body_snippet):
    content = f"Subject: {subject}\n\nBody:\n{body_snippet[:500]}"

    response = client.messages.create(
        model=CLASSIFIER_MODEL,
        max_tokens=20,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )

    result = response.content[0].text.strip().lower()

    if result in OUTREACH_TYPES:
        return result
    return "other"
