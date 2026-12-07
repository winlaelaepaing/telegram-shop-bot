import json
import os
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://your-username.github.io/shop-webapp/").strip()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return

    user_name = update.effective_user.first_name if update.effective_user else "Customer"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍️ Shop Web App ဖွင့်ရန်", web_app=WebAppInfo(url=WEB_APP_URL))]
    ])

    await update.message.reply_text(
        f"မင်္ဂလာပါ {user_name}! 🛒\n"
        "အောက်ပါ ခလုတ်ကို နှိပ်ပြီး Web App ထဲမှ ပစ္စည်းများ ရွေးချယ်မှာယူနိုင်ပါတယ် -",
        reply_markup=keyboard,
    )


async def handle_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.web_app_data:
        return

    raw_data = update.message.web_app_data.data
    try:
        order_data = json.loads(raw_data)
    except json.JSONDecodeError:
        await update.message.reply_text("Order data ကို ဖတ်မရပါ။")
        return

    items = order_data.get("items", [])
    total = order_data.get("total", 0)

    if not items:
        await update.message.reply_text("ရွေးချယ်ထားတဲ့ ပစ္စည်း မရှိပါ။")
        return

    item_lines = "\n".join(
        f"• {item['name']} x {item['qty']} = {item['subtotal']:,} ကျပ်"
        for item in items
    )

    user = update.effective_user
    buyer_name = user.full_name if user else "Unknown"
    buyer_username = f"@{user.username}" if user and user.username else "Username မရှိပါ"
    buyer_id = user.id if user else "N/A"

    await update.message.reply_text(
        f"✅ **မှာယူမှု လက်ခံရရှိပါပြီ!**\n\n"
        f"{item_lines}\n\n"
        f"**စုစုပေါင်း: {total:,} ကျပ်**\n"
        "Admin ဘက်မှ ဆက်သွယ်အတည်ပြုပေးပါမယ်။",
        parse_mode="Markdown",
    )

    if ADMIN_CHAT_ID:
        admin_text = (
            "📦 **Web App Order အသစ် ဝင်လာပါတယ်!**\n\n"
            f"• ဝယ်သူ: {buyer_name} ({buyer_username})\n"
            f"• User ID: `{buyer_id}`\n\n"
            f"{item_lines}\n\n"
            f"**စုစုပေါင်း: {total:,} ကျပ်**"
        )
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=admin_text,
            parse_mode="Markdown",
        )


def main() -> None:
    if not TOKEN:
        raise ValueError(".env ဖိုင်ထဲမှာ TELEGRAM_BOT_TOKEN မတွေ့ပါ။")

    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_web_app_data))

    print("Shop Web App Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()