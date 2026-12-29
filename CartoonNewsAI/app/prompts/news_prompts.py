NEWS_CLASSIFICATION_PROMPT = '''
Classify the supplied news using only its headline, summary and source metadata.
Allowed primary categories: INDIA, INTERNATIONAL, TECHNOLOGY, ECONOMY.
If the evidence is insufficient, return NEEDS_REVIEW.
Do not invent facts. Return structured JSON with category, explanation,
potentially_affected_people and uncertainty.
'''

NEWS_IMPORTANCE_PROMPT = '''
Assess potential public impact from 0 to 100 using only supplied evidence.
Consider number of people affected, daily-life impact, economic impact,
public safety and long-term social impact. Explain uncertainty.
A high score does not mean the story is verified.
'''

NEWS_SUMMARY_PROMPT = '''
Explain the supplied, source-linked news in simple conversational Hindi.
Cover: what happened, why it matters, who may be affected, and what is
not yet known. Do not add facts, predictions, quotes or statistics absent
from the supplied evidence. Preserve dates and numbers accurately.
'''
