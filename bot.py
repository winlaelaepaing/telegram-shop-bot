import json
import logging
import os
from dotenv import load_dotenv
from telegram import KeyboardButton, ReplyKeyboardMarkup, Update, WebAppInfo
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://winlaelaepaing.github.io/telegram-shop-bot/").strip()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return

    if not WEB_APP_URL.startswith("https://"):
        await update.message.reply_text(
            "Web App URL (https://...) ကို .env ဖိုင်ထဲမှာ မှန်ကန်စွာ ထည့်သွင်းရန် လိုအပ်ပါသည်။"
        )
        return

    user_name = update.effective_user.first_name if update.effective_user else "Customer"
    keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("💄 Cosmetics Shop ဖွင့်ရန်", web_app=WebAppInfo(url=WEB_APP_URL))]],
        resize_keyboard=True,
    )

    await update.message.reply_text(
        f"မင်္ဂလာပါ {user_name}! ✨\n"
        "အောက်ပါ ခလုတ်ကို နှိပ်ပြီး Cosmetics ပစ္စည်းများ ရွေးချယ်မှာယူနိုင်ပါတယ် -",
        reply_markup=keyboard,
    )


async def handle_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.web_app_data:
        return

    raw_data = update.message.web_app_data.data
    logger.info("Received Web App data: %s", raw_data)

    try:
        order_data = json.loads(raw_data)
    except json.JSONDecodeError:
        await update.message.reply_text("Order data ကို ဖတ်မရပါ။")
        return

    items = order_data.get("items", [])
    phone = str(order_data.get("phone", "")).strip()
    address = str(order_data.get("address", "")).strip()
    total = order_data.get("total", 0)

    if not isinstance(items, list) or not items:
        await update.message.reply_text("ရွေးချယ်ထားတဲ့ ပစ္စည်း မရှိပါ။")
        return

    if not phone or not address:
        await update.message.reply_text("ဖုန်းနံပါတ်နှင့် ပို့ရမယ့် လိပ်စာ ပြည့်စုံစွာ ထည့်သွင်းရန် လိုအပ်ပါသည်။")
        return

    try:
        item_lines = "\n".join(
            f"• {item['name']} x {int(item['qty'])} = {int(item['subtotal']):,} ကျပ်"
            for item in items
        )
        total_int = int(total)
    except (KeyError, TypeError, ValueError):
        await update.message.reply_text("Order အချက်အလက် ပုံစံ မမှန်ပါ။")
        return

    user = update.effective_user
    buyer_name = user.full_name if user else "Unknown"
    buyer_username = f"@{user.username}" if user and user.username else "Username မရှိပါ"
    buyer_id = user.id if user else "N/A"

    await update.message.reply_text(
        "✅ မှာယူမှု လက်ခံရရှိပါပြီ!\n\n"
        f"{item_lines}\n\n"
        f"📞 ဖုန်းနံပါတ်: {phone}\n"
        f"📍 လိပ်စာ: {address}\n"
        f"စုစုပေါင်း: {total_int:,} ကျပ်\n\n"
        "Admin ဘက်မှ အမြန်ဆုံး ဆက်သွယ်အတည်ပြုပေးပါမယ်။"
    )

    if ADMIN_CHAT_ID:
        admin_text = (
            "💄 Cosmetics Order အသစ် ဝင်လာပါတယ်!\n\n"
            f"• ဝယ်သူ: {buyer_name} ({buyer_username})\n"
            f"• User ID: {buyer_id}\n"
            f"• ဖုန်းနံပါတ်: {phone}\n"
            f"• လိပ်စာ: {address}\n\n"
            f"{item_lines}\n\n"
            f"စုစုပေါင်း: {total_int:,} ကျပ်"
        )
        try:
            await context.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=admin_text,
            )
        except Exception as exc:
            logger.error("Failed to send order to admin: %s", exc)


def main() -> None:
    if not TOKEN:
        raise ValueError(".env ဖိုင်ထဲမှာ TELEGRAM_BOT_TOKEN မတွေ့ပါ။")

    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_web_app_data))

    logger.info("Cosmetics Shop Web App Bot is running...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()