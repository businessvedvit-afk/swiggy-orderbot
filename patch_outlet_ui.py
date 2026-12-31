import subprocess, time
from pathlib import Path

bot_path = Path("bot.py")
code = bot_path.read_text(encoding="utf-8")

# 1. Clean /start message (no raw URL dump) + Change Outlet callback
old_start = '''async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = update.effective_chat.id
    url = mini_url(cid)
    sess = load_session(cid)
    status = f"Logged in ({sess.get('mobile') or sess.get('userid') or 'JSON'})" if sess else "Not logged in"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🟢 Open Swiggy Mini App", web_app=WebAppInfo(url=url))],
        [InlineKeyboardButton("🔵 Search Menu", callback_data="go_search"),
         InlineKeyboardButton("🔴 Clear Session", callback_data="go_logout")],
    ])
    await update.message.reply_text(f"Swiggy Pro Bot\\nStatus: {status}\\nURL: {url}", reply_markup=main_kb(cid))
    await update.message.reply_text("Quick Actions:", reply_markup=kb)'''

new_start = '''async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = update.effective_chat.id
    url = mini_url(cid)
    sess = load_session(cid)
    acct = sess.get("mobile") or sess.get("userid") or "JSON" if sess else "Guest"
    status = "🟢 Active" if sess else "⚪ Not Logged In"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🟢 Open Mini App", web_app=WebAppInfo(url=url))],
        [
            InlineKeyboardButton("🔵 Search Outlet", callback_data="go_search"),
            InlineKeyboardButton("🟡 Change Outlet", callback_data="change_outlet"),
        ],
        [
            InlineKeyboardButton("🛒 View Cart", callback_data="view_cart"),
            InlineKeyboardButton("🔴 Logout", callback_data="go_logout"),
        ],
    ])
    card = (
        "✨ *Swiggy PRO • Concierge*\\n"
        "━━━━━━━━━━━━━━━━━━━━\\n"
        f"• *Account:* `{acct}` ({status})\\n"
        f"• *Location:* `{DEFAULT_LAT}, {DEFAULT_LNG}`\\n"
        "━━━━━━━━━━━━━━━━━━━━\\n"
        "_Tap below to browse outlets, switch branches, or open the Mini App._"
    )
    await update.message.reply_text(card, parse_mode="Markdown", reply_markup=main_kb(cid))
    await update.message.reply_text("⚡ *Quick Controls*", parse_mode="Markdown", reply_markup=kb)'''

if old_start in code:
    code = code.replace(old_start, new_start, 1)

# 2. Enhance cb_router with Change Outlet + View Cart + clean Menu formatting
old_cb = '''    if data == "go_search":
        await q.edit_message_text("Use 🔍 Search Restaurant button or /search.")
        return
    if data.startswith("rest_"):
        idx = int(data.split("_")[1])
        rest = (user_search_cache.get(cid) or [])[idx]
        items = await fetch_menu(rest["id"], load_session(cid))
        context.user_data["rest"] = rest
        context.user_data["items"] = items
        if not items:
            await q.edit_message_text(f"{rest['name']} — real menu empty (try Mini App or login with JSON).")
            return
        rows = [[InlineKeyboardButton(f"🟢 {it['name']} — ₹{it['price']}", callback_data=f"add_{i}")] for i, it in enumerate(items)]
        await q.edit_message_text(f"{rest['name']} (Real Swiggy Menu):", reply_markup=InlineKeyboardMarkup(rows))'''

new_cb = '''    if data == "go_search":
        await q.edit_message_text("🔍 *Search Outlet*\\nSend `/search` or tap *Search Restaurant* below.", parse_mode="Markdown")
        return
    if data == "change_outlet":
        rests = user_search_cache.get(cid) or []
        if not rests:
            await q.edit_message_text("🟡 *No outlets cached yet.*\\nTap *🔍 Search Restaurant* to load outlets first.", parse_mode="Markdown")
            return
        rows = [[InlineKeyboardButton(f"🏪 {r['name']} • ★{r['rating']}", callback_data=f"rest_{i}")] for i, r in enumerate(rests)]
        rows.append([InlineKeyboardButton("🔍 Search Another Name", callback_data="go_search")])
        await q.edit_message_text("🟡 *Select Another Outlet / Branch*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))
        return
    if data == "view_cart":
        cart = user_carts.get(cid) or {"items": []}
        items = cart.get("items") or []
        if not items:
            await q.edit_message_text("🛒 *Your cart is empty.*", parse_mode="Markdown")
            return
        total = sum(float(x.get("price", 0)) * int(x.get("qty", 1)) for x in items)
        lines = [f"🛒 *{cart.get('restaurantName', 'Outlet')}*", "━━━━━━━━━━━━━━━━━━━━"]
        for x in items:
            lines.append(f"• {x['name']} ×{x.get('qty',1)} — ₹{float(x['price'])*int(x.get('qty',1)):.0f}")
        lines.append(f"━━━━━━━━━━━━━━━━━━━━\\n*Total:* ₹{total:.0f}")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🟡 Change Outlet", callback_data="change_outlet")],
            [InlineKeyboardButton("🔴 Clear Cart", callback_data="clear_cart")],
        ])
        await q.edit_message_text("\\n".join(lines), parse_mode="Markdown", reply_markup=kb)
        return
    if data == "clear_cart":
        user_carts.pop(cid, None)
        await q.edit_message_text("🔴 Cart cleared.", parse_mode="Markdown")
        return
    if data.startswith("rest_"):
        idx = int(data.split("_")[1])
        rests = user_search_cache.get(cid) or []
        if idx >= len(rests):
            await q.edit_message_text("Outlet list expired. Search again.")
            return
        rest = rests[idx]
        items = await fetch_menu(rest["id"], load_session(cid))
        context.user_data["rest"] = rest
        context.user_data["items"] = items
        if not items:
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("🟡 Change Outlet", callback_data="change_outlet")]])
            await q.edit_message_text(f"🍽️ *{rest['name']}*\\n_Menu unavailable right now._", parse_mode="Markdown", reply_markup=kb)
            return
        rows = [[InlineKeyboardButton(f"🟢 {it['name'][:28]} • ₹{it['price']}", callback_data=f"add_{i}")] for i, it in enumerate(items)]
        rows.append([
            InlineKeyboardButton("🟡 Change Outlet", callback_data="change_outlet"),
            InlineKeyboardButton("🛒 Cart", callback_data="view_cart"),
        ])
        header = (
            f"🍽️ *{rest['name']}*  `★{rest['rating']}`\\n"
            f"_{rest.get('cuisines') or 'Live Swiggy Menu'}_\\n"
            "━━━━━━━━━━━━━━━━━━━━"
        )
        await q.edit_message_text(header, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))'''

if old_cb in code:
    code = code.replace(old_cb, new_cb, 1)

# 3. Clean /url command response without raw link spam in /start
code = code.replace(
    'await update.message.reply_text(mini_url(update.effective_chat.id))',
    'u = mini_url(update.effective_chat.id)\n    await update.message.reply_text("🔗 Mini App ready", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 Open Mini App", web_app=WebAppInfo(url=u))]]))',
)

bot_path.write_text(code, encoding="utf-8")
subprocess.run(["pkill", "-9", "-f", "bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("PATCHED OK")
print(Path("bot.log").read_text(errors="ignore")[-400:])
