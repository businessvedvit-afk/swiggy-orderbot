cat << 'EOF' > bot.py
#!/usr/bin/env python3
import asyncio
import base64
import json
import logging
import os
import re
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiohttp
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
    ConversationHandler,
)

EXTRACTED_APIS = {
    "profile_base": "https://profile.swiggy.com",
    "otp_request": "https://profile.swiggy.com/api/v3/app/sms_otp",
    "otp_verify": "https://profile.swiggy.com/api/v3/app/login/verify",
    "spns_base": "https://spns.swiggy.com",
    "cashloot_create_offers": "/api/v1/proximity-offer/create-offers",
    "cashloot_transactions": "/api/v1/proximity-offer/campaigns/{campaign_id}/transactions",
    "ln_notify": "https://events.swiggy.com/api/notify",
    "web_base": "https://www.swiggy.com",
    "restaurant_search": "https://www.swiggy.com/dapi/restaurants/search/v3",
    "menu_pl": "https://www.swiggy.com/mapi/menu/pl",
    "cart_update": os.getenv("SWIGGY_CART_URL", "https://www.swiggy.com/dapi/cart"),
    "order_place": os.getenv("SWIGGY_ORDER_URL", "https://www.swiggy.com/dapi/order/create"),
}

BOT_TOKEN = os.getenv("BOT_TOKEN", "9153389518:AAGY-qiFOJqL_U16ZYCBzLHeVg4w1kQmBaE").strip()
MINI_APP_URL = os.getenv("MINI_APP_URL", "https://businessvedvit-afk.github.io/swiggy-orderbot/miniapp/").strip()
SESSIONS_DIR = os.getenv("SESSIONS_DIR", "tg_sessions")
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "86400"))
MAX_CONCURRENT_UPDATES = int(os.getenv("MAX_CONCURRENT_UPDATES", "32"))
DEFAULT_LAT = os.getenv("SWIGGY_LAT", "28.7385")
DEFAULT_LNG = os.getenv("SWIGGY_LNG", "77.0822")

os.makedirs(SESSIONS_DIR, exist_ok=True)

logging.basicConfig(
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    level=logging.INFO,
)
log = logging.getLogger("swiggy_order_bot")

SWIGGY_APP_HEADERS = {
    "user-agent": "Swiggy-Android",
    "content-type": "application/json; charset=utf-8",
    "accept": "application/json; charset=utf-8",
    "version-code": "1795",
    "app-version": "4.113.0",
    "manufacturer": "MOTOROLA",
    "model-name": "MOTO G(60)",
}

SWIGGY_WEB_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "Referer": "https://www.swiggy.com/",
    "Origin": "https://www.swiggy.com",
}

WAITING_OTP, WAITING_JSON, WAITING_SEARCH_QUERY = range(3)

user_sessions: Dict[int, Dict[str, Any]] = {}
user_pending_otp: Dict[int, Dict[str, Any]] = {}
user_carts: Dict[int, Dict[str, Any]] = {}
user_search_cache: Dict[int, List[Dict[str, Any]]] = {}

def _atomic_json_write(path: str, payload: Dict[str, Any]) -> None:
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def _session_path(chat_id: int) -> str:
    return os.path.join(SESSIONS_DIR, f"{chat_id}.json")

def _decode_tid_payload(tid: str) -> Dict[str, Any]:
    try:
        parts = tid.split(".")
        if len(parts) < 2:
            return {}
        payload_b64 = parts[1]
        payload_b64 += "=" * (4 - len(payload_b64) % 4)
        return json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
    except Exception:
        return {}

def _userid_from_tid(tid: str) -> Optional[str]:
    uid = _decode_tid_payload(tid).get("user_id")
    return str(uid) if uid else None

def _walk_json_objects(value: Any, max_depth: int = 6):
    if max_depth < 0:
        return
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_json_objects(child, max_depth - 1)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_json_objects(child, max_depth - 1)

def _clean_val(value: Any) -> str:
    if value is None or isinstance(value, (dict, list)):
        return ""
    return str(value).strip()

def parse_session_json(raw: str) -> Dict[str, Any]:
    cleaned = re.sub(r"^\s*```[^\n]*\n?", "", (raw or "").strip())
    cleaned = re.sub(r"\n?```\s*$", "", cleaned).strip()
    if not cleaned:
        raise ValueError("Empty JSON input.")
    session: Dict[str, Any] = {}
    data = json.loads(cleaned)
    aliases = {
        "token": ("token", "secret_token", "secrettoken", "access_token"),
        "tid": ("tid",),
        "sid": ("sid",),
        "x-oztok": ("x-oztok", "oztok"),
        "userid": ("userid", "userId", "user_id"),
        "mobile": ("mobile", "phone", "phoneNumber"),
        "deviceId": ("deviceId", "device_id", "deviceid", "swuid"),
    }
    for obj in _walk_json_objects(data):
        lowered = {str(k).lower(): k for k in obj.keys()}
        for target, keys in aliases.items():
            if target in session:
                continue
            for k in keys:
                actual = lowered.get(k.lower())
                if actual is not None:
                    val = _clean_val(obj.get(actual))
                    if val:
                        session[target] = val
                        break
    if not session.get("token") and not session.get("tid"):
        raise ValueError("Session JSON must contain token or tid.")
    if not session.get("userid") and session.get("tid"):
        uid = _userid_from_tid(str(session["tid"]))
        if uid:
            session["userid"] = uid
    return session

def save_session(chat_id: int, session: Dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).timestamp()
    _atomic_json_write(_session_path(chat_id), {"session": session, "saved_at": now})
    user_sessions[chat_id] = session

def load_session(chat_id: int) -> Optional[Dict[str, Any]]:
    if chat_id in user_sessions:
        return user_sessions[chat_id]
    path = _session_path(chat_id)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        saved_at = float(payload.get("saved_at") or 0)
        if datetime.now(timezone.utc).timestamp() - saved_at > SESSION_TTL_SECONDS:
            os.remove(path)
            return None
        sess = payload.get("session") or {}
        user_sessions[chat_id] = sess
        return sess
    except Exception:
        return None

def clear_session(chat_id: int) -> None:
    user_sessions.pop(chat_id, None)
    user_carts.pop(chat_id, None)
    path = _session_path(chat_id)
    if os.path.isfile(path):
        try:
            os.remove(path)
        except Exception:
            pass

def build_auth_headers(session: Dict[str, Any]) -> Dict[str, str]:
    headers = dict(SWIGGY_WEB_HEADERS)
    if session.get("token"):
        headers["Authorization"] = f"Bearer {session['token']}"
        headers["token"] = str(session["token"])
    if session.get("tid"):
        headers["tid"] = str(session["tid"])
    if session.get("sid"):
        headers["sid"] = str(session["sid"])
    if session.get("userid"):
        headers["userId"] = str(session["userid"])
    if session.get("deviceId"):
        headers["deviceId"] = str(session["deviceId"])
    return headers

async def request_otp(phone: str) -> Dict[str, Any]:
    device_id = secrets.token_hex(8)
    headers = dict(SWIGGY_APP_HEADERS)
    headers["swuid"] = device_id
    headers["deviceid"] = device_id
    async with aiohttp.ClientSession(
        cookie_jar=aiohttp.CookieJar(unsafe=True),
        connector=aiohttp.TCPConnector(ssl=False),
    ) as http:
        async with http.get(
            EXTRACTED_APIS["otp_request"],
            params={"mobile": phone},
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            try:
                data = await resp.json(content_type=None)
            except Exception:
                data = {}
            if resp.status == 200 and data.get("statusCode") == 0:
                tid = data.get("tid")
                sid = data.get("sid") or (_decode_tid_payload(tid).get("sid") if tid else None)
                return {
                    "ok": True,
                    "tid": tid,
                    "sid": sid,
                    "deviceId": str(data.get("deviceId") or device_id),
                    "phone": phone,
                }
            return {"ok": False, "msg": data.get("statusMessage", f"HTTP {resp.status}")}

async def verify_otp(pending: Dict[str, Any], otp: str) -> Dict[str, Any]:
    headers = dict(SWIGGY_APP_HEADERS)
    headers["swuid"] = pending["deviceId"]
    headers["deviceid"] = pending["deviceId"]
    if pending.get("tid"):
        headers["tid"] = pending["tid"]
    if pending.get("sid"):
        headers["sid"] = str(pending["sid"])
    async with aiohttp.ClientSession(
        cookie_jar=aiohttp.CookieJar(unsafe=True),
        connector=aiohttp.TCPConnector(ssl=False),
    ) as http:
        async with http.post(
            EXTRACTED_APIS["otp_verify"],
            params={"otp_source": "Sms-manual"},
            json={"otp": otp},
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            try:
                data = await resp.json(content_type=None)
            except Exception:
                data = {}
            if resp.status != 200 or data.get("statusCode") != 0:
                return {"ok": False, "msg": data.get("statusMessage", f"HTTP {resp.status}")}
            inner = data.get("data") if isinstance(data.get("data"), dict) else {}
            session: Dict[str, Any] = {}
            for k in ("token", "tid", "sid"):
                if inner.get(k):
                    session[k] = inner[k]
                elif data.get(k):
                    session[k] = data[k]
            session["deviceId"] = str(data.get("deviceId") or pending["deviceId"])
            uid = _userid_from_tid(session.get("tid", ""))
            if not uid or uid == "0":
                return {"ok": False, "msg": "No valid userId returned"}
            session["userid"] = uid
            session["mobile"] = str(inner.get("mobile") or pending["phone"])
            return {"ok": True, "session": session}

async def search_restaurants(query: str, session: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    params = {
        "lat": DEFAULT_LAT,
        "lng": DEFAULT_LNG,
        "str": query,
        "trackingId": "undefined",
        "submitAction": "ENTER",
        "queryUniqueId": secrets.token_hex(8),
    }
    headers = build_auth_headers(session or {})
    results: List[Dict[str, Any]] = []
    async with aiohttp.ClientSession(
        cookie_jar=aiohttp.CookieJar(unsafe=True),
        connector=aiohttp.TCPConnector(ssl=False),
    ) as http:
        async with http.get(
            EXTRACTED_APIS["restaurant_search"],
            params=params,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            if resp.status != 200:
                return results
            try:
                data = await resp.json(content_type=None)
            except Exception:
                return results
    seen_ids = set()
    for obj in _walk_json_objects(data, max_depth=10):
        card = obj.get("card") if isinstance(obj.get("card"), dict) else obj
        info = card.get("info") if isinstance(card.get("info"), dict) else None
        if info and info.get("id") and info.get("name"):
            rid = str(info["id"])
            if rid not in seen_ids:
                seen_ids.add(rid)
                results.append({
                    "id": rid,
                    "name": str(info["name"]),
                    "rating": str(info.get("avgRating", "N/A")),
                    "cuisines": ", ".join(info.get("cuisines") or [])[:60],
                    "cost_for_two": str(info.get("costForTwo", "")),
                })
        if len(results) >= 8:
            break
    return results

async def fetch_restaurant_items(restaurant_id: str, session: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    params = {
        "page-type": "REGULAR_MENU",
        "complete-menu": "true",
        "lat": DEFAULT_LAT,
        "lng": DEFAULT_LNG,
        "restaurantId": restaurant_id,
    }
    headers = build_auth_headers(session or {})
    items: List[Dict[str, Any]] = []
    async with aiohttp.ClientSession(
        cookie_jar=aiohttp.CookieJar(unsafe=True),
        connector=aiohttp.TCPConnector(ssl=False),
    ) as http:
        async with http.get(
            EXTRACTED_APIS["menu_pl"],
            params=params,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            if resp.status != 200:
                return items
            try:
                data = await resp.json(content_type=None)
            except Exception:
                return items
    seen = set()
    for obj in _walk_json_objects(data, max_depth=12):
        info = obj.get("itemAttribute")
        if info is not None and obj.get("id") and obj.get("name"):
            iid = str(obj["id"])
            if iid in seen:
                continue
            seen.add(iid)
            price_raw = obj.get("price") or obj.get("defaultPrice") or 0
            price_inr = round(float(price_raw) / 100.0, 2) if float(price_raw) > 500 else float(price_raw)
            items.append({"id": iid, "name": str(obj["name"]), "price": price_inr})
        if len(items) >= 8:
            break
    return items

def main_keyboard() -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton("Swiggy", web_app=WebAppInfo(url=MINI_APP_URL))],
        [KeyboardButton("🔍 Search Restaurant"), KeyboardButton("🛒 Cart & Order")],
        [KeyboardButton("🔐 Number Login"), KeyboardButton("📥 JSON Login")],
        [KeyboardButton("📤 Export JSON"), KeyboardButton("🔌 APIs")],
        [KeyboardButton("🚪 Logout")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    sess = load_session(chat_id)
    status = f"Logged in ({sess.get('mobile') or sess.get('userid') or 'JSON'})" if sess else "Not logged in"
    await update.message.reply_text(
        f"Swiggy Free Order Bot (No Wallet / No Toing)\nStatus: {status}",
        reply_markup=main_keyboard(),
    )

async def apis_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    formatted = "\n".join(f"- {k}: {v}" for k, v in EXTRACTED_APIS.items())
    await update.message.reply_text(f"Extracted Swiggy APIs:\n{formatted}")

async def export_json_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sess = load_session(update.effective_chat.id)
    if not sess:
        await update.message.reply_text("No active session. Login via Number or JSON first.")
        return
    payload = json.dumps(sess, indent=2, ensure_ascii=False)
    await update.message.reply_text(f"```json\n{payload}\n```", parse_mode="Markdown")

async def logout_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clear_session(update.effective_chat.id)
    await update.message.reply_text("Session cleared.", reply_markup=main_keyboard())

async def cart_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    cart = user_carts.get(chat_id)
    if not cart or not cart.get("items"):
        await update.message.reply_text("Cart is empty. Search a restaurant first.", reply_markup=main_keyboard())
        return
    lines = [f"Restaurant: {cart['restaurant_name']} (ID: {cart['restaurant_id']})"]
    total = 0.0
    for item in cart["items"]:
        sub = item["price"] * item["qty"]
        total += sub
        lines.append(f"- {item['name']} x{item['qty']} = Rs.{sub:.2f}")
    lines.append(f"Total: Rs.{total:.2f}")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("Confirm Order", callback_data="confirm_order")],
        [InlineKeyboardButton("Clear Cart", callback_data="clear_cart")],
    ])
    await update.message.reply_text("\n".join(lines), reply_markup=kb)

async def number_login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send 10-digit mobile number for OTP:")
    return WAITING_OTP

async def number_login_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = (update.message.text or "").strip()
    pending = user_pending_otp.get(chat_id)
    if not pending:
        if not re.fullmatch(r"\d{10}", text):
            await update.message.reply_text("Invalid number. Send 10 digits.")
            return WAITING_OTP
        res = await request_otp(text)
        if not res["ok"]:
            await update.message.reply_text(f"OTP failed: {res.get('msg')}")
            return ConversationHandler.END
        user_pending_otp[chat_id] = res
        await update.message.reply_text("OTP sent. Send OTP code:")
        return WAITING_OTP
    res = await verify_otp(pending, text)
    if not res["ok"]:
        await update.message.reply_text(f"Verify failed: {res.get('msg')}")
        return WAITING_OTP
    user_pending_otp.pop(chat_id, None)
    save_session(chat_id, res["session"])
    await update.message.reply_text("OTP login complete.", reply_markup=main_keyboard())
    await export_json_cmd(update, context)
    return ConversationHandler.END

async def json_login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Paste Swiggy session JSON:")
    return WAITING_JSON

async def json_login_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    try:
        sess = parse_session_json(update.message.text or "")
        save_session(chat_id, sess)
        await update.message.reply_text("JSON session saved.", reply_markup=main_keyboard())
    except Exception as exc:
        await update.message.reply_text(f"Invalid JSON: {exc}")
    return ConversationHandler.END

async def search_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Enter restaurant name to search:")
    return WAITING_SEARCH_QUERY

async def search_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    query = (update.message.text or "").strip()
    sess = load_session(chat_id)
    results = await search_restaurants(query, sess)
    if not results:
        await update.message.reply_text("No restaurants returned for that query.", reply_markup=main_keyboard())
        return ConversationHandler.END
    user_search_cache[chat_id] = results
    rows = [
        [InlineKeyboardButton(f"{r['name']} ({r['rating']})", callback_data=f"rest_{idx}")]
        for idx, r in enumerate(results)
    ]
    await update.message.reply_text(f"Results for '{query}':", reply_markup=InlineKeyboardMarkup(rows))
    return ConversationHandler.END

async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id
    data = query.data or ""
    if data.startswith("rest_"):
        idx = int(data.split("_", 1)[1])
        rests = user_search_cache.get(chat_id) or []
        if idx >= len(rests):
            await query.edit_message_text("Search expired.")
            return
        rest = rests[idx]
        sess = load_session(chat_id)
        items = await fetch_restaurant_items(rest["id"], sess)
        context.user_data["active_rest"] = rest
        context.user_data["active_items"] = items
        if not items:
            await query.edit_message_text(f"{rest['name']} — no menu items returned.")
            return
        rows = [
            [InlineKeyboardButton(f"+ {it['name']} (Rs.{it['price']})", callback_data=f"add_{i}")]
            for i, it in enumerate(items)
        ]
        await query.edit_message_text(f"Menu — {rest['name']}:", reply_markup=InlineKeyboardMarkup(rows))
    elif data.startswith("add_"):
        i = int(data.split("_", 1)[1])
        rest = context.user_data.get("active_rest")
        items = context.user_data.get("active_items") or []
        if not rest or i >= len(items):
            await query.edit_message_text("Menu expired.")
            return
        picked = items[i]
        cart = user_carts.setdefault(chat_id, {
            "restaurant_id": rest["id"],
            "restaurant_name": rest["name"],
            "items": [],
        })
        if cart["restaurant_id"] != rest["id"]:
            cart["restaurant_id"] = rest["id"]
            cart["restaurant_name"] = rest["name"]
            cart["items"] = []
        cart["items"].append({"id": picked["id"], "name": picked["name"], "price": picked["price"], "qty": 1})
        await query.edit_message_text(f"Added {picked['name']} to cart for {rest['name']}.")
    elif data == "clear_cart":
        user_carts.pop(chat_id, None)
        await query.edit_message_text("Cart cleared.")
    elif data == "confirm_order":
        sess = load_session(chat_id)
        if not sess:
            await query.edit_message_text("Login required before placing order.")
            return
        cart = user_carts.get(chat_id)
        if not cart or not cart.get("items"):
            await query.edit_message_text("Cart is empty.")
            return
        headers = build_auth_headers(sess)
        payload = {
            "lat": DEFAULT_LAT,
            "lng": DEFAULT_LNG,
            "restaurantId": cart["restaurant_id"],
            "items": [{"itemId": x["id"], "quantity": x["qty"]} for x in cart["items"]],
        }
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
            async with http.post(
                EXTRACTED_APIS["order_place"],
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                body = await resp.text()
        await query.edit_message_text(f"Order response (HTTP {resp.status}):\n{body[:800]}")

async def reply_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if t == "🔍 Search Restaurant":
        return await search_start(update, context)
    if t == "🛒 Cart & Order":
        await cart_cmd(update, context)
        return
    if t == "🔐 Number Login":
        return await number_login_start(update, context)
    if t == "📥 JSON Login":
        return await json_login_start(update, context)
    if t == "📤 Export JSON":
        await export_json_cmd(update, context)
        return
    if t == "🔌 APIs":
        await apis_cmd(update, context)
        return
    if t == "🚪 Logout":
        await logout_cmd(update, context)

def main():
    app = Application.builder().token(BOT_TOKEN).concurrent_updates(MAX_CONCURRENT_UPDATES).build()
    conv = ConversationHandler(
        entry_points=[
            CommandHandler("login", number_login_start),
            CommandHandler("jsonlogin", json_login_start),
            CommandHandler("search", search_start),
            MessageHandler(
                filters.Regex(r"^(🔍 Search Restaurant|🔐 Number Login|📥 JSON Login)$"),
                reply_router,
            ),
        ],
        states={
            WAITING_OTP: [MessageHandler(filters.TEXT & ~filters.COMMAND, number_login_step)],
            WAITING_JSON: [MessageHandler(filters.TEXT & ~filters.COMMAND, json_login_step)],
            WAITING_SEARCH_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, search_step)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: u.message.reply_text("Cancelled."))],
        allow_reentry=True,
    )
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("apis", apis_cmd))
    app.add_handler(CommandHandler("export", export_json_cmd))
    app.add_handler(CommandHandler("cart", cart_cmd))
    app.add_handler(CommandHandler("logout", logout_cmd))
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply_router))
    app.add_handler(CallbackQueryHandler(callback_router))
    log.info("Swiggy Free Order Bot running.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
EOF
