import os
import sqlite3
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}
DB_PATH = os.getenv("DB_PATH", "coupons.db")

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("ayush-coupons")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            title TEXT NOT NULL,
            code TEXT NOT NULL,
            price_paise INTEGER NOT NULL,
            terms TEXT DEFAULT '',
            source TEXT DEFAULT 'admin',
            active INTEGER DEFAULT 1
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            coupon_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            payment_ref TEXT DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

def money(paise):
    return f"₹{paise / 100:.2f}".rstrip("0").rstrip(".")

def is_admin(user_id):
    return user_id in ADMIN_IDS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🛒 Browse coupons", callback_data="browse:all")],
        [InlineKeyboardButton("📦 My purchases", callback_data="purchases")],
        [InlineKeyboardButton("ℹ️ How it works", callback_data="help")]
    ]
    await update.message.reply_text(
        "⚡ AYUSH PREMIUM COUPONS\n\nBrowse listed offers below. "
        "A coupon is delivered only after verified payment.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Coupons are listed with their terms and expiry information. "
        "Only buy coupons that are transferable and permitted to resell. "
        "Payments must be verified by the configured payment provider; "
        "screenshots are not accepted as proof."
    )

async def addcoupon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("This command is for the bot admin only.")
        return
    # /addcoupon platform | title | code | price_rupees | terms
    raw = update.message.text.partition(" ")[2]
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 4:
        await update.message.reply_text(
            "Format:\n/addcoupon platform | title | code | price_rupees | terms\n"
            "Example:\n/addcoupon Blinkit | Sample offer | SAMPLE10 | 10 | "
            "Only for eligible accounts; check expiry in app"
        )
        return
    try:
        platform, title, code, rupees = parts[:4]
        terms = parts[4] if len(parts) > 4 else ""
        price_paise = int(round(float(rupees) * 100))
        if price_paise < 100:
            raise ValueError("Minimum listing price is ₹1")
        with db() as con:
            con.execute(
                "INSERT INTO coupons(platform,title,code,price_paise,terms) VALUES(?,?,?,?,?)",
                (platform, title, code, price_paise, terms)
            )
        await update.message.reply_text("Coupon listing added. Payment/delivery stays disabled until gateway verification is configured.")
    except Exception as exc:
        await update.message.reply_text(f"Could not add coupon: {exc}")

async def browse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    with db() as con:
        rows = con.execute(
            "SELECT id, platform, title, price_paise FROM coupons WHERE active=1 ORDER BY id DESC LIMIT 20"
        ).fetchall()
    if not rows:
        await query.edit_message_text("No coupons listed yet. Please check again later.")
        return
    buttons = [
        [InlineKeyboardButton(
            f"{r['platform']} — {r['title']} ({money(r['price_paise'])})",
            callback_data=f"coupon:{r['id']}"
        )] for r in rows
    ]
    buttons.append([InlineKeyboardButton("⬅️ Main menu", callback_data="home")])
    await query.edit_message_text("Available coupon listings:", reply_markup=InlineKeyboardMarkup(buttons))

async def coupon_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    coupon_id = int(query.data.split(":")[1])
    with db() as con:
        row = con.execute(
            "SELECT id, platform, title, price_paise, terms FROM coupons WHERE id=? AND active=1",
            (coupon_id,)
        ).fetchone()
    if not row:
        await query.edit_message_text("This listing is no longer available.")
        return
    # Do not reveal the code before payment.
    text = (
        f"🎟 {row['platform']}\n{row['title']}\n\n"
        f"Price: {money(row['price_paise'])}\n"
        f"Terms: {row['terms'] or 'Check eligibility and expiry in the app.'}\n\n"
        "Checkout is not enabled yet. The admin must configure a verified merchant payment gateway "
        "before purchases can be accepted."
    )
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(
        [[InlineKeyboardButton("⬅️ Back to coupons", callback_data="browse:all")]]
    ))

async def purchases(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "No completed purchases are available yet. Purchase history will appear here after verified checkout is configured.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Main menu", callback_data="home")]])
    )

async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = update.callback_query.data
    if data.startswith("browse:"):
        await browse(update, context)
    elif data.startswith("coupon:"):
        await coupon_detail(update, context)
    elif data == "purchases":
        await purchases(update, context)
    elif data == "help":
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "Only authorised, transferable coupons should be listed. "
            "Checkout will be enabled after a guardian-managed merchant account and verified gateway are configured.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Main menu", callback_data="home")]])
        )
    elif data == "home":
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "⚡ AYUSH PREMIUM COUPONS\n\nChoose an option:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🛒 Browse coupons", callback_data="browse:all")],
                [InlineKeyboardButton("📦 My purchases", callback_data="purchases")],
                [InlineKeyboardButton("ℹ️ How it works", callback_data="help")]
            ])
        )

def main():
    if not BOT_TOKEN:
        raise SystemExit("Set BOT_TOKEN in your .env file. Never put it in source code.")
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("addcoupon", addcoupon))
    app.add_handler(CallbackQueryHandler(callbacks))
    log.info("Bot is running.")
    app.run_polling()

if __name__ == "__main__":
    main()
