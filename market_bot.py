import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
TOKEN = os.getenv("TOKEN")
ADMINID = int(os.getenv("ADMINID", "712900929"))
RATE = 0.10
MASTERCARD = os.getenv("MASTERCARD")
CARDHOLDER = os.getenv("CARDHOLDER")
stores = {1: {"name": "متجر النور", "products": [{"id": 1, "name": "ساعة ذكية", "price": 12, "desc": "ساعة ذكية"}, {"id": 2, "name": "سماعات", "price": 8, "desc": "سماعات بلوتوث"}]}, 2: {"name": "متجر بغداد", "products": [{"id": 3, "name": "تيشيرت", "price": 10, "desc": "تيشيرت قطن"}]}}
debts = {}
async def safeEdit(q, t, m=None):
    try: await q.edit_message_text(t, reply_markup=m)
    except:
        try: await q.edit_message_caption(caption=t, reply_markup=m)
        except: await q.message.reply_text(t, reply_markup=m)
async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("🛍️ تصفح المتاجر", callback_data="browse")], [InlineKeyboardButton("📦 سجل كتاجر", callback_data="register")], [InlineKeyboardButton("🆔 اعرف الايدي تبعي", callback_data="myid")]]
    await u.message.reply_text("اهلا بيك بسوقنا", reply_markup=InlineKeyboardMarkup(kb))
async def debtsCmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if u.message.from_user.id != ADMINID:
        await u.message.reply_text("هاي بس للادمن"); return
    if not debts:
        await u.message.reply_text("ماكو ديون، الكل دافع"); return
    txt = "الديون:\n"
    for sid, amount in debts.items():
        txt += stores[sid]["name"] + " - عليه: " + str(round(amount, 2)) + "$\n"
    await u.message.reply_text(txt)
async def delStore(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if u.message.from_user.id != ADMINID:
        await u.message.reply_text("هاي بس للادمن"); return
    if not c.args:
        txt = "اكتب هيج: /delstore رقم المتجر\nالمتاجر الحالية:\n"
        for sid, s in stores.items():
            txt += str(sid) + " - " + s["name"] + "\n"
        await u.message.reply_text(txt); return
    try:
        sid = int(c.args[0]); name = stores[sid]["name"]; del stores[sid]
        if sid in debts: del debts[sid]
        await u.message.reply_text("تم حذف متجر: " + name)
    except: await u.message.reply_text("ماكو هيج متجر")
async def btn(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer(); d = q.data
    if d == "myid":
        await q.message.reply_text("الايدي تبعك هو: " + str(q.from_user.id)); return
    if d == "browse":
        kb = [[InlineKeyboardButton(s["name"], callback_data="store:" + str(sid))] for sid, s in stores.items()]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
        await safeEdit(q, "اختار المتجر:", InlineKeyboardMarkup(kb)); return
    if d == "home":
        kb = [[InlineKeyboardButton("🛍️ تصفح المتاجر", callback_data="browse")], [InlineKeyboardButton("📦 سجل كتاجر", callback_data="register")], [InlineKeyboardButton("🆔 اعرف الايدي تبعي", callback_data="myid")]]
        await safeEdit(q, "اهلا بيك بسوقنا", InlineKeyboardMarkup(kb)); return
    if d == "register":
        await q.message.reply_text("ابعث اسم متجرك:"); c.user_data["ws"] = True; return
    if d.startswith("store:"):
        sid = int(d.split(":")[1]); st = stores[sid]
        kb = [[InlineKeyboardButton(p["name"] + " - " + str(p["price"]) + "$", callback_data="product:" + str(sid) + ":" + str(p["id"]))] for p in st["products"]]
        if q.from_user.id == ADMINID:
            kb.append([InlineKeyboardButton("🗑️ حذف المتجر", callback_data="delask:" + str(sid))])
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="browse")])
        await safeEdit(q, "متجر: " + st["name"], InlineKeyboardMarkup(kb)); return
    if d.startswith("delask:"):
        sid = int(d.split(":")[1]); st = stores[sid]
        kb = [[InlineKeyboardButton("✅ اي احذفه", callback_data="delconfirm:" + str(sid))], [InlineKeyboardButton("❌ لا، الغاء", callback_data="store:" + str(sid))]]
        await safeEdit(q, "متأكد تريد تحذف متجر: " + st["name"] + " ؟", InlineKeyboardMarkup(kb)); return
    if d.startswith("delconfirm:"):
        sid = int(d.split(":")[1]); name = stores[sid]["name"]; del stores[sid]
        if sid in debts: del debts[sid]
        kb = [[InlineKeyboardButton("🛍️ تصفح المتاجر", callback_data="browse")]]
        await safeEdit(q, "تم حذف متجر: " + name, InlineKeyboardMarkup(kb)); return
    if d.startswith("product:"):
        p2 = d.split(":"); sid = int(p2[1]); pid = int(p2[2]); st = stores[sid]; pr = next(p for p in st["products"] if p["id"] == pid)
        kb = [[InlineKeyboardButton("🛒 اطلب الآن", callback_data="buy:" + str(sid) + ":" + str(pid))], [InlineKeyboardButton("🔙 رجوع", callback_data="store:" + str(sid))]]
        await safeEdit(q, pr["name"] + " - " + str(pr["price"]) + "$ - " + pr["desc"], InlineKeyboardMarkup(kb)); return
    if d.startswith("buy:"):
        p2 = d.split(":"); sid = int(p2[1]); pid = int(p2[2]); st = stores[sid]; pr = next(p for p in st["products"] if p["id"] == pid)
        c.user_data["po"] = (sid, pid)
        kb = [[InlineKeyboardButton("💳 دفع بالماستر", callback_data="pay:master")], [InlineKeyboardButton("💵 دفع عند الاستلام", callback_data="pay:cash")]]
        await q.message.reply_text(pr["name"] + " - " + str(pr["price"]) + "$ - اختار الدفع:", reply_markup=InlineKeyboardMarkup(kb)); return
    if d == "pay:master":
        sid, pid = c.user_data.get("po", (0, 0)); pr = next(p for p in stores[sid]["products"] if p["id"] == pid)
        msg = "الدفع بالماستر - المبلغ: " + str(pr["price"]) + "$ - البطاقة: " + str(MASTERCARD) + " - الاسم: " + str(CARDHOLDER) + " - حول وبعث سكرين"
        await q.message.reply_text(msg); c.user_data["wr"] = True; c.user_data["wri"] = (sid, pid); return
    if d == "pay:cash":
        sid, pid = c.user_data.get("po", (0, 0)); pr = next(p for p in stores[sid]["products"] if p["id"] == pid); com = round(pr["price"] * RATE, 2)
        debts[sid] = debts.get(sid, 0) + com
        await q.message.reply_text("تم الطلب! الدفع عند الاستلام - صاحب المتجر رح يحول العمولة")
        await c.bot.send_message(chat_id=ADMINID, text="طلب جديد - دفع عند الاستلام - " + pr["name"] + " - عمولة هالطلب: " + str(com) + "$ - صار دين على المتجر: " + str(round(debts[sid], 2)) + "$"); return
async def msg(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if c.user_data.get("ws"):
        name = u.message.text; nid = max(stores.keys()) + 1; stores[nid] = {"name": name, "products": []}; c.user_data["ws"] = False; await u.message.reply_text("تم تسجيل متجرك: " + name); return
    if c.user_data.get("wr") and u.message.photo:
        sid, pid = c.user_data.get("wri", (0, 0)); pr = next(p for p in stores[sid]["products"] if p["id"] == pid); com = round(pr["price"] * RATE, 2)
        await u.message.reply_text("وصل الايصال! جاري التأكد")
        await c.bot.send_photo(chat_id=ADMINID, photo=u.message.photo[-1].file_id, caption="ايصال جديد - " + pr["name"] + " - عمولتك: " + str(com) + "$")
        c.user_data["wr"] = False; return
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("debts", debtsCmd))
app.add_handler(CommandHandler("delstore", delStore))
app.add_handler(CallbackQueryHandler(btn))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, msg))
app.add_handler(MessageHandler(filters.PHOTO, msg))
print("بوت السوق شغال...")
app.run_polling()
