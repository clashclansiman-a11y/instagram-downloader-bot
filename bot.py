
import os
import tempfile
import asyncio
from yt_dlp import YoutubeDL
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")  # توکن ربات

MAX_FILE_SIZE_BYTES = 45 * 1024 * 1024  # 45 MB

ydl_opts_template = {
    'format': 'best[ext=mp4]/best',
    'noplaylist': True,
    'quiet': True,
    'no_warnings': True,
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام 👋 لینک اینستاگرام رو بفرست تا دانلود کنم (فقط محتوای مجاز)."
    )

def download_with_ytdlp(url, outdir):
    opts = ydl_opts_template.copy()
    opts['outtmpl'] = os.path.join(outdir, '%(id)s.%(ext)s')
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        return filename, info

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if "instagram.com" not in url:
        await update.message.reply_text("⚠️ فقط لینک اینستاگرام مجازه!")
        return

    await update.message.reply_text("⏳ در حال دانلود...")

    tmpdir = tempfile.mkdtemp(prefix="dl_")
    try:
        loop = asyncio.get_event_loop()
        filename, info = await loop.run_in_executor(None, download_with_ytdlp, url, tmpdir)

        if not os.path.exists(filename):
            await update.message.reply_text("⚠️ دانلود انجام نشد.")
            return

        size = os.path.getsize(filename)
        if size <= MAX_FILE_SIZE_BYTES:
            with open(filename, "rb") as f:
                await update.message.reply_document(f, filename=os.path.basename(filename))
        else:
            await update.message.reply_text(
                f"⚠️ فایل بزرگ است ({size/1024/1024:.1f} MB). نمی‌توانم مستقیم ارسال کنم."
            )
    except Exception as e:
        await update.message.reply_text(f"❌ خطا: {e}")
    finally:
        for f in os.listdir(tmpdir):
            try: os.remove(os.path.join(tmpdir, f))
            except: pass
        try: os.rmdir(tmpdir)
        except: pass

if __name__ == "__main__":
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    app.run_polling()
