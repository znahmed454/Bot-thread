def format_thread_output(tweets: list[str]) -> list[str]:
    """
    Format tweets into Telegram-friendly message chunks.
    Splits into multiple messages if needed (Telegram 4096 char limit).
    """
    if not tweets:
        return ["❌ No tweets were generated."]

    total = len(tweets)
    chunks = []
    current_chunk = f"🧵 *TWITTER THREAD* ({total} tweets)\n{'─' * 30}\n\n"

    for i, tweet in enumerate(tweets):
        tweet_block = f"*Tweet {i + 1}/{total}*\n`{tweet}`\n\n"

        # Check if adding this tweet would exceed Telegram's limit
        if len(current_chunk) + len(tweet_block) > 3800:
            chunks.append(current_chunk)
            current_chunk = tweet_block
        else:
            current_chunk += tweet_block

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def format_plain_text(tweets: list[str]) -> str:
    """Format tweets as plain text for easy copying."""
    return "\n\n".join(tweets)
