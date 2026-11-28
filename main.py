
import os
import logging
import requests
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    "models/gemini-3.5-flash-lite:generateContent"
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome = (
        "👋 Welcome to WordFix!\n\n"
        "I'm your personal writing assistant.\n\n"
        "Simply send me any word, sentence, or paragraph, "
        "and I'll correct its spelling, grammar, and punctuation.\n\n"
        "✨ No complicated commands. Just send your text!"
    )
    await update.message.reply_text(welcome)

async def correct_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text

    if not user_text or not user_text.strip():
        return

    await update.message.reply_text("✍️ Correcting your text...")

    prompt = (
        "You are WordFix, a professional English proofreading assistant. "
        "Correct spelling, grammar, punctuation, and capitalization. "
        "Preserve the original meaning, tone, and language. "
        "Do not unnecessarily rewrite the user's text.\n\n"

        "Return your response in this exact format:\n\n"

        "✅ Corrected text:\n"
        "[Write the complete corrected text here]\n\n"

        "📝 What I corrected:\n"
        "[List the important corrections and briefly explain each one.]\n\n"

        "If no corrections were needed, say: "
        "'No corrections needed. Your text looks good!'\n\n"

        "Do not invent corrections. Keep explanations short and simple.\n\n"

        f"Text to correct:\n{user_text}"
    )

    try:
        response = requests.post(
            GEMINI_URL,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_API_KEY,
            },
            json={
                "contents": [
                    {
                        "parts": [{"text": prompt}]
                    }
                ]
            },
            timeout=60,
        )

        response.raise_for_status()
        result = response.json()

        corrected = result["candidates"][0]["content"]["parts"][0]["text"]

        await update.message.reply_text(
            corrected,
            disable_web_page_preview=True
        )

    except requests.exceptions.RequestException:
        logging.exception("Gemini API request failed")
        await update.message.reply_text(
            "Sorry! I couldn't correct your text right now. Please try again."
        )

    except (KeyError, IndexError, TypeError):
        logging.exception("Unexpected Gemini response")
        await update.message.reply_text(
            "I couldn't process that text. Please try again."
        )

async def main():
    if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
        raise ValueError("Missing required environment variables.")

    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, correct_text)
    )

    print("WordFix is running!")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    try:
        import asyncio
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
