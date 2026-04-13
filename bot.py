import os
import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)
from scraper import scrape_website
from thread_generator import generate_thread
from formatter import format_thread_output

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# ── State storage (in-memory, replace with Redis/DB for production) ──────────
user_sessions = {}

WELCOME_MSG = """
🧵 *Web3 Thread Generator Bot*

Welcome! This bot creates high-quality Twitter threads from any Web3 project website.

*How to use:*
1. Send a Web3 project website URL
2. Choose your preferred thread style
3. Copy & post to Twitter/X!

*What you'll get:*
✅ Attention-grabbing hook tweet
✅ Clear product explanation
✅ Real-world usage examples
✅ Tokenomics / value proposition
✅ Closing call-to-action

Send /help for more information.

🔗 *Send a URL now to get started!*
"""

HELP_MSG = """
📖 *Full Guide*

*Commands:*
• /start — Start the bot
• /help — Show this help
• /example — See a sample thread

*Supported URL formats:*
• https://projectname.xyz
• https://app.projectname.io
• https://projectname.finance

*Tips for winning thread contests:*
1. Choose "Educational Deep-Dive" for informative content
2. Use "Alpha Hunter" for virality
3. Edit tweets to match your own voice
4. Add screenshots from the platform

*Note:* Some websites with heavy JS/anti-bot protection may take a bit longer.
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        WELCOME_MSG,
        parse_mode="Markdown"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_MSG, parse_mode="Markdown")

async def example_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    example = """
📌 *Sample Thread Output (Uniswap):*

1/ Uniswap just changed how we trade forever 🦄

But 90% of people still don't understand how it actually works...

This thread will make you a DeFi pro 🧵👇

---

2/ Before Uniswap, to buy/sell tokens you needed:
• A centralized exchange (CEX)
• Lengthy KYC verification
• Custodial risk

Uniswap eliminates all of that. You trade directly from your wallet. Zero intermediaries.

---

3/ How it works: *Automated Market Maker (AMM)*

Not an order book like Binance.
Instead, liquidity pools — token reserves provided by the community.

Price is determined by the formula: x * y = k

Simple but revolutionary.

---

4/ Real use cases:
→ Swap ETH to USDC in 15 seconds
→ Provide liquidity, earn 0.3% fee per trade
→ Launch a new token with zero listing fees

Total volume: $2+ Trillion since launch 🤯
"""
    await update.message.reply_text(example, parse_mode="Markdown")

async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    user_id = update.effective_user.id

    # Basic URL validation
    if not (url.startswith("http://") or url.startswith("https://")):
        await update.message.reply_text(
            "⚠️ That doesn't look like a valid URL.\n\nExample of correct format:\n`https://uniswap.org`",
            parse_mode="Markdown"
        )
        return

    # Store URL in session
    user_sessions[user_id] = {"url": url, "step": "style_selection"}

    # Ask for thread style
    keyboard = [
        [
            InlineKeyboardButton("🎓 Educational Deep-Dive", callback_data="style_educational"),
        ],
        [
            InlineKeyboardButton("🚀 Alpha Hunter (Viral)", callback_data="style_alpha"),
        ],
        [
            InlineKeyboardButton("📊 Fundamental Analysis", callback_data="style_fundamental"),
        ],
        [
            InlineKeyboardButton("🛠️ Technical How-It-Works", callback_data="style_technical"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"✅ URL received: `{url}`\n\n*Choose a thread style:*",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def handle_style_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    style = query.data.replace("style_", "")

    if user_id not in user_sessions:
        await query.edit_message_text("❌ Session expired. Please send the URL again!")
        return

    url = user_sessions[user_id]["url"]
    user_sessions[user_id]["style"] = style

    style_names = {
        "educational": "🎓 Educational Deep-Dive",
        "alpha": "🚀 Alpha Hunter",
        "fundamental": "📊 Fundamental Analysis",
        "technical": "🛠️ Technical How-It-Works"
    }

    await query.edit_message_text(
        f"⏳ *Processing...*\n\n"
        f"🔗 URL: `{url}`\n"
        f"🎨 Style: {style_names.get(style, style)}\n\n"
        f"Please wait 15-30 seconds...",
        parse_mode="Markdown"
    )

    # Ask for thread length
    keyboard = [
        [
            InlineKeyboardButton("📝 Short (5-7 tweets)", callback_data="len_short"),
            InlineKeyboardButton("📄 Medium (8-12 tweets)", callback_data="len_medium"),
        ],
        [
            InlineKeyboardButton("📚 Long (13-20 tweets)", callback_data="len_long"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        "*Choose thread length:*",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def handle_length_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    length = query.data.replace("len_", "")

    if user_id not in user_sessions:
        await query.edit_message_text("❌ Session expired. Please send the URL again!")
        return

    user_sessions[user_id]["length"] = length

    url = user_sessions[user_id]["url"]
    style = user_sessions[user_id]["style"]

    await query.edit_message_text(
        f"🔄 *Generating thread...*\n\n"
        f"Currently:\n"
        f"• Scraping website...\n"
        f"• Analyzing content...\n"
        f"• Crafting thread...\n\n"
        f"⏱️ Estimated time: 20-40 seconds",
        parse_mode="Markdown"
    )

    try:
        # Step 1: Scrape website
        website_content = await asyncio.get_event_loop().run_in_executor(
            None, scrape_website, url
        )

        if not website_content:
            await query.message.reply_text(
                "❌ Failed to access the website. Possible reasons:\n"
                "• Website is blocking scrapers\n"
                "• Invalid URL\n"
                "• Website is down\n\n"
                "Try a different URL or try again later."
            )
            return

        # Step 2: Generate thread with Groq API
        thread_tweets = await generate_thread(
            url=url,
            content=website_content,
            style=style,
            length=length
        )

        # Step 3: Format and send
        formatted = format_thread_output(thread_tweets)

        # Send each section
        await query.message.reply_text(
            "✅ *Thread successfully generated!*\n\n"
            "Copy each tweet below to Twitter/X 👇",
            parse_mode="Markdown"
        )

        # Send tweets in chunks (Telegram 4096 char limit)
        for i, chunk in enumerate(formatted):
            await asyncio.sleep(0.5)
            await query.message.reply_text(chunk, parse_mode="Markdown")

        # Send action buttons
        keyboard = [
            [
                InlineKeyboardButton("🔄 Regenerate", callback_data=f"regen_{user_id}"),
                InlineKeyboardButton("🎨 Change Style", callback_data="change_style"),
            ],
            [
                InlineKeyboardButton("📋 Copy All (Plain Text)", callback_data="copy_plain"),
            ]
        ]
        await query.message.reply_text(
            "💡 *Tip:* Edit the tweets to match your own voice for best results!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )

        # Store thread for re-use
        user_sessions[user_id]["thread"] = thread_tweets

    except Exception as e:
        logger.error(f"Error generating thread: {e}")
        await query.message.reply_text(
            f"❌ An error occurred while generating the thread.\n\n"
            f"Error: `{str(e)[:200]}`\n\n"
            f"Please try again with /start",
            parse_mode="Markdown"
        )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data

    if data.startswith("style_"):
        await handle_style_selection(update, context)
    elif data.startswith("len_"):
        await handle_length_selection(update, context)
    elif data == "change_style":
        user_id = query.from_user.id
        if user_id in user_sessions and "url" in user_sessions[user_id]:
            # Reset and ask for style again
            url = user_sessions[user_id]["url"]
            keyboard = [
                [InlineKeyboardButton("🎓 Educational Deep-Dive", callback_data="style_educational")],
                [InlineKeyboardButton("🚀 Alpha Hunter (Viral)", callback_data="style_alpha")],
                [InlineKeyboardButton("📊 Fundamental Analysis", callback_data="style_fundamental")],
                [InlineKeyboardButton("🛠️ Technical How-It-Works", callback_data="style_technical")],
            ]
            await query.answer()
            await query.message.reply_text(
                f"URL: `{url}`\n\n*Choose a new thread style:*",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
    elif data.startswith("regen_"):
        await query.answer("🔄 Regenerating...")
        user_id = query.from_user.id
        if user_id in user_sessions:
            session = user_sessions[user_id]
            await query.message.reply_text("🔄 Regenerating thread...")
    elif data == "copy_plain":
        await query.answer()
        user_id = query.from_user.id
        if user_id in user_sessions and "thread" in user_sessions[user_id]:
            tweets = user_sessions[user_id]["thread"]
            plain = "\n\n---\n\n".join(tweets)
            # Split if too long
            if len(plain) <= 4000:
                await query.message.reply_text(f"```\n{plain}\n```", parse_mode="Markdown")
            else:
                chunks = [plain[i:i+3900] for i in range(0, len(plain), 3900)]
                for chunk in chunks:
                    await query.message.reply_text(f"```\n{chunk}\n```", parse_mode="Markdown")

def main():
    if not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set!")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("example", example_command))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))

    logger.info("Bot started! Waiting for messages...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
