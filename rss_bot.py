import feedparser
import time
import json
import os
import threading
from datetime import datetime
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

RSS_FILE = "rss_list.txt"
SEEN_FILE = "seen.json"

# --- קריאת רשימת RSS ---
def load_rss_list():
    if not os.path.exists(RSS_FILE):
        return []
    with open(RSS_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def save_rss_list(rss_list):
    with open(RSS_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(rss_list))

rss_list = load_rss_list()

# --- שמירת קישורים שנשלחו ---
if os.path.exists(SEEN_FILE):
    seen = json.load(open(SEEN_FILE, "r", encoding="utf-8"))
else:
    seen = {}

# --- בדיקה ושליחה ---
async def check_feeds(app):
    global seen
    for url in rss_list:
        feed = feedparser.parse(url)
        if not feed.entries:
            continue
        for entry in feed.entries[:3]:
            link = entry.link
            title = entry.title
            if link not in seen:
                msg = f"📰 <b>{title}</b>\n{link}"
                await app.bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="HTML")
                seen[link] = datetime.now().isoformat()
    json.dump(seen, open(SEEN_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# --- לולאה נפרדת ---
def start_feed_loop(app):
    async def loop():
        while True:
            await check_feeds(app)
            await asyncio.sleep(600)
    import asyncio
    asyncio.run(loop())

# --- פקודות טלגרם ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_chat.id) != CHAT_ID:
        return
    await update.message.reply_text("👋 הבוט מוכן! השתמש בפקודות:\n/add <url>\n/remove <url>\n/list")

async def add_feed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_chat.id) != CHAT_ID:
        return
    if not context.args:
        await update.message.reply_text("❗ נא לציין כתובת RSS אחרי /add")
        return
    url = context.args[0].strip()
    if url in rss_list:
        await update.message.reply_text("✅ כתובת זו כבר קיימת ברשימה.")
        return
    rss_list.append(url)
    save_rss_list(rss_list)
    await update.message.reply_text(f"➕ נוסף פיד חדש:\n{url}")

async def remove_feed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_chat.id) != CHAT_ID:
        return
    if not context.args:
        await update.message.reply_text("❗ נא לציין כתובת RSS אחרי /remove")
        return
    url = context.args[0].strip()
    if url not in rss_list:
        await update.message.reply_text("⚠️ כתובת זו לא קיימת.")
        return
    rss_list.remove(url)
    save_rss_list(rss_list)
    await update.message.reply_text(f"🗑️ הפיד הוסר:\n{url}")

async def list_feeds(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_chat.id) != CHAT_ID:
        return
    if not rss_list:
        await update.message.reply_text("📭 אין פידים ברשימה.")
        return
    msg = "📡 רשימת הפידים שלך:\n" + "\n".join(f"- {u}" for u in rss_list)
    await update.message.reply_text(msg)

# --- הפעלת הבוט ---
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_feed))
    app.add_handler(CommandHandler("remove", remove_feed))
    app.add_handler(CommandHandler("list", list_feeds))

    # מפעילים את הלולאה ברקע
    threading.Thread(target=start_feed_loop, args=(app,), daemon=True).start()

    print("🚀 הבוט פעיל...")
    app.run_polling()
