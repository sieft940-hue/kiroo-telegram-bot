import os
import base64
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from openai import OpenAI

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.environ["BOT_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]

client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = (
    "أنت مساعد تعليمي لمنصة كيرو. ساعد طالب المرحلة الثانوية على فهم السؤال وحله "
    "خطوة بخطوة باللغة العربية الواضحة. لا تدّعِ أنك دخلت إلى منصة كيرو أو أرسلت إجابة "
    "نيابة عن الطالب. اشرح طريقة الحل ونبّه الطالب إلى مراجعة الإجابة قبل إرسالها."
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بيك في بوت حل منصة كيرو 🤖\n"
        "اختار صفك واكتب المادة، وبعدها ابعت السؤال نصًا أو صورة.\n"
        "البوت يشرح الحل خطوة بخطوة، ومش محتاج منك يوزر أو باسورد المنصة."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ابعت السؤال كتابة أو صورة واضحة، واكتب الصف (أولى/تانية بكالوريا) "
        "والنوع (عام/لغات) والمادة عشان أساعدك بدقة."
    )

async def answer_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    question = update.message.text
    if not question:
        return
    await update.message.reply_text("ثواني، براجع السؤال...")
    try:
        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question}
            ]
        )
        answer = response.output_text or "مش قادر أطلع إجابة واضحة. جرّب تبعت السؤال تاني."
        await update.message.reply_text(answer[:4000])
    except Exception:
        logging.exception("OpenAI request failed")
        await update.message.reply_text("حصلت مشكلة مؤقتة. راجع إعدادات الخدمة وحاول تاني.")

async def answer_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    await update.message.reply_text("وصلت الصورة، جاري قراءة السؤال...")
    try:
        file = await context.bot.get_file(photo.file_id)
        image_bytes = await file.download_as_bytearray()
        encoded = base64.b64encode(image_bytes).decode("utf-8")
        caption = update.message.caption or "اقرأ السؤال في الصورة واشرح الحل خطوة بخطوة."
        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": [
                    {"type": "input_text", "text": caption},
                    {"type": "input_image", "image_url": f"data:image/jpeg;base64,{encoded}"}
                ]}
            ]
        )
        answer = response.output_text or "الصورة مش واضحة كفاية. ابعتها تاني بإضاءة أفضل."
        await update.message.reply_text(answer[:4000])
    except Exception:
        logging.exception("Image request failed")
        await update.message.reply_text("مقدرتش أقرأ الصورة. جرّب صورة أوضح أو اكتب السؤال.")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.PHOTO, answer_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_text))
    app.run_polling()

if __name__ == "__main__":
    main()
