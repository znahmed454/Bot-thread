import os
import json
import httpx
import logging

logger = logging.getLogger(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"  # Best Groq model for long-form content

STYLE_PROMPTS = {
    "educational": """
You are a top-tier crypto educator known for breaking down complex Web3 concepts clearly.
Create a Twitter thread that is GENUINELY educational and teaches real value.

Thread structure:
- Tweet 1: A powerful hook — surprising stat, bold claim, or compelling question that forces people to keep reading
- Tweet 2-3: The problem this project solves (relatable pain points, why existing solutions fail)
- Tweet 4-6: How it works — use simple analogies, no unnecessary jargon
- Tweet 7-9: Real-world usage examples with step-by-step walkthrough anyone can follow
- Tweet 10-11: Impressive data/stats (TVL, users, volume, growth)
- Tweet 12: Strong CTA + link

Writing style: Like explaining to a smart friend, not a corporate press release.
Use: Bullet points, numbers, relevant emojis (sparingly)
AVOID: Empty hype, claims without data, unexplained jargon
""",

    "alpha": """
You are a crypto researcher who just found serious alpha. Write a viral "hidden gem" Twitter thread.

Thread structure:
- Tweet 1: Explosive hook that creates FOMO but stays credible
- Tweet 2: Why this matters RIGHT NOW (timing, catalysts, upcoming events)
- Tweet 3-4: What makes it uniquely different from every competitor
- Tweet 5-7: Core mechanics explained in simple terms
- Tweet 8-9: Why the market is still sleeping on this / potential upside
- Tweet 10: Risk disclaimer + DYOR
- Tweet 11: Summary + CTA

Style: Confident, insight-driven, feels like insider knowledge.
Use: Power words, urgency, social proof, comparative angles
""",

    "fundamental": """
You are a serious DeFi analyst. Write a Twitter thread in the style of deep fundamental research.

Thread structure:
- Tweet 1: Project overview + key metrics at a glance
- Tweet 2: Problem statement (total addressable market, size of opportunity)
- Tweet 3: Technical solution (how it differs from competitors)
- Tweet 4: Tokenomics breakdown (supply, distribution, utility token vs governance)
- Tweet 5-6: Revenue model and long-term sustainability
- Tweet 7: Team background & notable backers/investors
- Tweet 8: Key risks to be aware of
- Tweet 9: On-chain metrics / traction / growth indicators
- Tweet 10: Analyst conclusion

Style: Objective, data-driven, balanced (acknowledge both pros and cons)
""",

    "technical": """
You are a senior blockchain developer. Write a Twitter thread explaining the technical architecture.

Thread structure:
- Tweet 1: Hook — "Most devs don't understand how [X] actually works under the hood"
- Tweet 2: High-level architecture overview
- Tweet 3-4: Core smart contract / protocol mechanics
- Tweet 5-6: The key technical innovation that sets it apart
- Tweet 7: Security model, audit status, known attack vectors addressed
- Tweet 8: Developer experience — how to build on top of it
- Tweet 9: Integration possibilities / composability
- Tweet 10: Technical roadmap ahead

Style: Technical but accessible, use ASCII diagrams or short pseudocode where helpful
"""
}

LENGTH_SETTINGS = {
    "short":  {"min": 5,  "max": 7,  "max_tokens": 2000},
    "medium": {"min": 8,  "max": 12, "max_tokens": 3000},
    "long":   {"min": 13, "max": 20, "max_tokens": 4500},
}

async def generate_thread(url: str, content: dict, style: str, length: str) -> list[str]:
    """Generate Twitter thread using Groq API (LLaMA 3.3 70B)."""

    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not set")

    length_config = LENGTH_SETTINGS.get(length, LENGTH_SETTINGS["medium"])
    style_instruction = STYLE_PROMPTS.get(style, STYLE_PROMPTS["educational"])

    # Build context from scraped content
    context = f"""
URL: {url}
Title: {content.get('title', 'N/A')}
Description: {content.get('meta_description', 'N/A')}

Main Content:
{content.get('main_content', '')[:2000]}

Features / Product:
{chr(10).join(content.get('features', [])[:10])}

Stats / Metrics:
{', '.join(content.get('stats', []))}

Web3 Keywords: {', '.join(content.get('keywords', []))}

Page Text (excerpt):
{content.get('raw_text', '')[:1500]}
"""

    system_prompt = f"""
{style_instruction}

STRICT RULES:
1. Every tweet MUST be under 280 characters
2. Generate exactly {length_config['min']}-{length_config['max']} tweets
3. Start each tweet with its number: "1/" format (e.g. "1/ Most people don't know...")
4. LANGUAGE: Write EXCLUSIVELY in English. Every single word must be in English.
   Do NOT use any other language. Do NOT mix languages. English only.
5. Use SPECIFIC data from the website — no generic filler
6. Each tweet should stand alone but flow better when read in order
7. No hashtags except on the last tweet (max 2)

OUTPUT FORMAT:
Return ONLY a valid JSON array of strings. Each string = one tweet.
Example: ["1/ Tweet one here...", "2/ Tweet two here...", ...]

CRITICAL: Return ONLY the JSON array. No preamble, no explanation, no markdown fences.
"""

    user_message = f"""
Create a Twitter thread based on this Web3 project:

{context}

Requirements:
- {length_config['min']}-{length_config['max']} tweets
- ENGLISH ONLY — every word must be in English, no exceptions
- JSON array format
- Each tweet < 280 characters
- Use specific info from the website above
"""

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            GROQ_API_URL,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {GROQ_API_KEY}",
            },
            json={
                "model": GROQ_MODEL,
                "max_tokens": length_config["max_tokens"],
                "temperature": 0.75,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_message},
                ],
            }
        )

        response.raise_for_status()
        data = response.json()

        raw_text = data["choices"][0]["message"]["content"].strip()

        # Strip markdown code fences if model added them
        if "```" in raw_text:
            parts = raw_text.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                if part.startswith("["):
                    raw_text = part
                    break

        raw_text = raw_text.strip()

        tweets = json.loads(raw_text)

        if not isinstance(tweets, list):
            raise ValueError("API response is not a list")

        # Validate & truncate just in case
        validated = []
        for tweet in tweets:
            if isinstance(tweet, str):
                tweet = tweet.strip()
                if len(tweet) > 280:
                    tweet = tweet[:277] + "..."
                validated.append(tweet)

        logger.info(f"Generated {len(validated)} tweets for {url} via Groq")
        return validated
