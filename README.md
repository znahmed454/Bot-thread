# 🧵 Web3 Twitter Thread Generator Bot

A Telegram bot that generates high-quality English Twitter threads from any Web3 project website, powered by **Groq API** (LLaMA 3.3 70B).

---

## ✨ Features

- 🔍 **Auto-scrapes** any Web3 project website
- 🤖 **AI-powered** thread generation via Groq (free & fast)
- 🎨 **4 thread styles**: Educational, Alpha Hunter, Fundamental Analysis, Technical
- 📏 **3 length options**: Short (5-7), Medium (8-12), Long (13-20 tweets)
- 🌐 **English-only output** — every tweet generated in fluent English
- 📋 Copy-ready format for Twitter/X

---

## 🚀 Quick Start

### 1. Clone & install dependencies

```bash
git clone <your-repo>
cd web3-thread-bot
pip install -r requirements.txt
```

### 2. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Get your keys:**
- Telegram Bot Token: Talk to [@BotFather](https://t.me/BotFather) on Telegram
- Groq API Key: Sign up free at [console.groq.com](https://console.groq.com)

### 3. Run the bot

```bash
python bot.py
```

---

## 📁 File Structure

```
├── bot.py                 # Telegram bot logic & UI
├── thread_generator.py    # Groq API integration (LLaMA 3.3 70B)
├── scraper.py             # Website content scraper
├── formatter.py           # Output formatting for Telegram
├── requirements.txt       # Python dependencies
└── .env.example           # Environment variable template
```

---

## 🎨 Thread Styles

| Style | Best For |
|-------|----------|
| 🎓 Educational Deep-Dive | Teaching how a protocol works |
| 🚀 Alpha Hunter | Viral "hidden gem" threads |
| 📊 Fundamental Analysis | Data-driven research threads |
| 🛠️ Technical How-It-Works | Developer-focused breakdowns |

---

## ⚙️ Configuration

The Groq model and other settings can be adjusted in `thread_generator.py`:

```python
GROQ_MODEL = "llama-3.3-70b-versatile"  # Best model for long-form content
```

---

## 📝 Notes

- All generated threads are in **English only**
- Some websites with heavy JavaScript or anti-bot protection may take longer to scrape
- Tweet length is validated to stay under 280 characters
- This bot uses Groq's free tier — no credit card required to get started
