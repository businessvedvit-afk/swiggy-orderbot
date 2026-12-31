#!/usr/bin/env python3
import base64, json, logging, os, re, secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import aiohttp
from aiohttp import web
from telegram import ReplyKeyboardRemove, Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters, ConversationHandler

EXTRACTED_APIS = {
    "otp_request": "https://profile.swiggy.com/api/v3/app/sms_otp",
    "otp_verify": "https://profile.swiggy.com/api/v3/app/login/verify",
    "restaurant_search": "https://www.swiggy.com/dapi/restaurants/search/v3",
    "menu_pl": "https://www.swiggy.com/mapi/menu/pl",
    "menu_dapi": "https://www.swiggy.com/dapi/menu/pl",
    "order_place": os.getenv("SWIGGY_ORDER_URL", "https://www.swiggy.com/dapi/order/create"),
}

BOT_TOKEN = os.getenv("BOT_TOKEN", "9153389518:AAGY-qiFOJqL_U16ZYCBzLHeVg4w1kQmBaE").strip()
WEB_PORT = int(os.getenv("MINIAPP_PORT", "8080"))
CODESPACE_NAME = os.getenv("CODESPACE_NAME", "").strip()
DOMAIN_SUFFIX = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev").strip()
AUTO_URL = f"https://{CODESPACE_NAME}-{WEB_PORT}.{DOMAIN_SUFFIX}/?chat_id=" if CODESPACE_NAME else f"http://127.0.0.1:{WEB_PORT}/?chat_id="
MINI_APP_BASE = os.getenv("MINI_APP_URL", AUTO_URL).strip()

SESSIONS_DIR = os.getenv("SESSIONS_DIR", "tg_sessions")
DEFAULT_LAT = os.getenv("SWIGGY_LAT", "28.7385")
DEFAULT_LNG = os.getenv("SWIGGY_LNG", "77.0822")
os.makedirs(SESSIONS_DIR, exist_ok=True)

logging.basicConfig(format="%(asctime)s %(levelname)-8s %(message)s", datefmt="%H:%M:%S", level=logging.INFO)
log = logging.getLogger("swiggy_bot")

SWIGGY_APP_HEADERS = {
    "user-agent": "Swiggy-Android",
    "content-type": "application/json; charset=utf-8",
    "accept": "application/json; charset=utf-8",
    "version-code": "1795",
    "app-version": "4.113.0",
    "manufacturer": "MOTOROLA",
    "model-name": "MOTO G(60)",
    "os-version": "13",
}
SWIGGY_WEB_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "Referer": "https://www.swiggy.com/",
    "Origin": "https://www.swiggy.com",
}

WAITING_OTP, WAITING_JSON, WAITING_SEARCH_QUERY = range(3)
user_pending_otp: Dict[str, Dict[str, Any]] = {}
user_carts: Dict[str, Dict[str, Any]] = {}
user_search_cache: Dict[str, List[Dict[str, Any]]] = {}

def mini_url(chat_id: Any) -> str:
    return MINI_APP_BASE if "chat_id=" in MINI_APP_BASE else f"{MINI_APP_BASE.rstrip('/')}/?chat_id={chat_id}"

def _store_path(key: Any) -> str:
    return os.path.join(SESSIONS_DIR, f"{str(key)}.accounts.json")

def _load_store(key: Any) -> Dict[str, Any]:
    p = _store_path(key)
    if os.path.isfile(p):
        try:
            return json.load(open(p, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"active": None, "accounts": {}}

def _save_store(key: Any, store: Dict[str, Any]) -> None:
    with open(_store_path(key), "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)

def save_session(key: Any, sess: Dict[str, Any]) -> str:
    store = _load_store(key)
    aid = str(sess.get("mobile") or sess.get("userid") or secrets.token_hex(4))
    store["accounts"][aid] = sess
    store["active"] = aid
    _save_store(key, store)
    return aid

def load_session(key: Any) -> Optional[Dict[str, Any]]:
    store = _load_store(key)
    aid = store.get("active")
    return store["accounts"].get(aid) if aid else None

def clear_session(key: Any) -> None:
    store = _load_store(key)
    aid = store.get("active")
    if aid:
        store["accounts"].pop(aid, None)
    store["active"] = next(iter(store["accounts"].keys()), None)
    _save_store(key, store)

def _decode_tid_payload(tid: str) -> Dict[str, Any]:
    try:
        parts = tid.split(".")
        if len(parts) < 2: return {}
        p = parts[1] + "=" * (4 - len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(p).decode("utf-8"))
    except Exception:
        return {}

def _walk(obj: Any, depth: int = 12):
    if depth < 0: return
    if isinstance(obj, dict):
        yield obj
        for v in obj.values(): yield from _walk(v, depth - 1)
    elif isinstance(obj, list):
        for v in obj: yield from _walk(v, depth - 1)

def parse_session_json(raw: str) -> Dict[str, Any]:
    cleaned = re.sub(r"^\s*```[^\n]*\n?|\n?```\s*$", "", (raw or "").strip()).strip()
    data = json.loads(cleaned)
    out: Dict[str, Any] = {}
    aliases = {
        "token": ("token", "secret_token", "access_token"),
        "tid": ("tid",),
        "sid": ("sid",),
        "userid": ("userid", "userId", "user_id"),
        "mobile": ("mobile", "phone"),
        "deviceId": ("deviceId", "device_id", "swuid"),
    }
    for obj in _walk(data, 5):
        low = {str(k).lower(): k for k in obj}
        for target, keys in aliases.items():
            if target in out: continue
            for k in keys:
                if k.lower() in low:
                    val = obj[low[k.lower()]]
                    if isinstance(val, (str, int, float)) and str(val).strip():
                        out[target] = str(val).strip()
                        break
    if not out.get("token") and not out.get("tid"):
        raise ValueError("JSON must contain token or tid.")
    if not out.get("userid") and out.get("tid"):
        uid = _decode_tid_payload(out["tid"]).get("user_id")
        if uid: out["userid"] = str(uid)
    return out

def auth_headers(sess: Optional[Dict[str, Any]]) -> Dict[str, str]:
    h = dict(SWIGGY_WEB_HEADERS)
    s = sess or {}
    if s.get("token"):
        h["Authorization"] = f"Bearer {s['token']}"
        h["token"] = s["token"]
    if s.get("tid"): h["tid"] = s["tid"]
    if s.get("sid"): h["sid"] = s["sid"]
    if s.get("userid"): h["userId"] = s["userid"]
    if s.get("deviceId"): h["deviceId"] = s["deviceId"]
    return h

async def request_otp(phone: str) -> Dict[str, Any]:
    dev = secrets.token_hex(8)
    h = {**SWIGGY_APP_HEADERS, "swuid": dev, "deviceid": dev, "x-device-id": dev}
    async with aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar(unsafe=True), connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.get(EXTRACTED_APIS["otp_request"], params={"mobile": phone}, headers=h, timeout=15) as r:
            try:
                d = await r.json(content_type=None)
            except Exception:
                d = {"raw": (await r.text())[:300]}
            if r.status == 200 and d.get("statusCode") == 0:
                tid = d.get("tid")
                sid = d.get("sid") or (_decode_tid_payload(tid).get("sid") if tid else None)
                return {"ok": True, "pending": {"phone": phone, "deviceId": str(d.get("deviceId") or dev), "tid": tid, "sid": sid}}
            return {"ok": False, "status": r.status, "msg": d.get("statusMessage") or d}

async def verify_otp(pending: Dict[str, Any], otp: str) -> Dict[str, Any]:
    dev = pending.get("deviceId") or secrets.token_hex(8)
    h = {**SWIGGY_APP_HEADERS, "swuid": dev, "deviceid": dev, "x-device-id": dev}
    if pending.get("tid"): h["tid"] = pending["tid"]
    if pending.get("sid"): h["sid"] = str(pending["sid"])
    async with aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar(unsafe=True), connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.post(EXTRACTED_APIS["otp_verify"], params={"otp_source": "Sms-manual"}, json={"otp": otp}, headers=h, timeout=15) as r:
            try:
                d = await r.json(content_type=None)
            except Exception:
                d = {"raw": (await r.text())[:300]}
            if r.status != 200 or d.get("statusCode") != 0:
                return {"ok": False, "status": r.status, "msg": d.get("statusMessage") or d}
            inner = d.get("data") if isinstance(d.get("data"), dict) else {}
            sess = {
                "token": inner.get("token") or d.get("token"),
                "tid": inner.get("tid") or d.get("tid"),
                "sid": inner.get("sid") or d.get("sid"),
                "deviceId": str(d.get("deviceId") or dev),
                "mobile": str(inner.get("mobile") or pending["phone"]),
            }
            uid = _decode_tid_payload(str(sess.get("tid") or "")).get("user_id")
            if uid: sess["userid"] = str(uid)
            return {"ok": True, "session": sess}

async def search_restaurants(query: str, sess: Optional[Dict[str, Any]], lat: str = DEFAULT_LAT, lng: str = DEFAULT_LNG) -> List[Dict[str, Any]]:
    params = {"lat": lat, "lng": lng, "str": query, "trackingId": "undefined", "submitAction": "ENTER"}
    out, seen = [], set()
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.get(EXTRACTED_APIS["restaurant_search"], params=params, headers=auth_headers(sess), timeout=20) as r:
            if r.status != 200: return out
            data = await r.json(content_type=None)
    for obj in _walk(data, 12):
        card = obj.get("card") if isinstance(obj.get("card"), dict) else obj
        info = card.get("info") if isinstance(card.get("info"), dict) else None
        if info and info.get("id") and info.get("name"):
            rid = str(info["id"])
            if rid not in seen and info.get("avgRating") is not None:
                seen.add(rid)
                sla_obj = info.get("sla") if isinstance(info.get("sla"), dict) else {}
                out.append({
                    "id": rid,
                    "name": str(info["name"]),
                    "rating": str(info.get("avgRating", "N/A")),
                    "area": str(info.get("areaName") or info.get("locality") or ""),
                    "sla": str(sla_obj.get("slaString") or ""),
                    "imageId": str(info.get("cloudinaryImageId") or ""),
                    "cuisines": ", ".join(info.get("cuisines") or [])[:55],
                })
        if len(out) >= 10: break
    return out

async def fetch_menu(restaurant_id: str, sess: Optional[Dict[str, Any]], lat: str = DEFAULT_LAT, lng: str = DEFAULT_LNG) -> List[Dict[str, Any]]:
    params = {"page-type": "REGULAR_MENU", "complete-menu": "true", "lat": lat, "lng": lng, "restaurantId": restaurant_id}
    out, seen = [], set()
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
        for url in (EXTRACTED_APIS["menu_pl"], EXTRACTED_APIS["menu_dapi"]):
            async with http.get(url, params=params, headers=auth_headers(sess), timeout=20) as r:
                if r.status != 200: continue
                try:
                    data = await r.json(content_type=None)
                except Exception:
                    continue
                for obj in _walk(data, 14):
                    if isinstance(obj, dict) and obj.get("name") and obj.get("id") and ("price" in obj or "defaultPrice" in obj):
                        iid = str(obj["id"])
                        if iid in seen: continue
                        seen.add(iid)
                        raw = obj.get("price") if obj.get("price") is not None else obj.get("defaultPrice")
                        try:
                            val = float(raw)
                        except Exception:
                            continue
                        price = round(val / 100.0, 2) if val > 500 else val
                        veg = str(obj.get("itemAttribute", {}).get("vegClassifier", "")).upper() == "VEG"
                        out.append({
                            "id": iid,
                            "name": str(obj["name"]),
                            "price": price,
                            "veg": veg,
                            "imageId": str(obj.get("imageId") or ""),
                            "desc": str(obj.get("description") or ""),
                        })
                        if len(out) >= 15:
                            return out
                if out:
                    return out
    return out

def main_kb(chat_id: int) -> ReplyKeyboardMarkup:
    url = mini_url(chat_id)
    return ReplyKeyboardMarkup([
        [KeyboardButton("🍔 Open Swiggy Mini App", web_app=WebAppInfo(url=url))],
        [KeyboardButton("🔍 Search Restaurant"), KeyboardButton("🛒 Cart & Order")],
        [KeyboardButton("🔐 Number Login"), KeyboardButton("📥 JSON Login")],
        [KeyboardButton("📤 Export JSON"), KeyboardButton("🚪 Logout")],
    ], resize_keyboard=True)

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = update.effective_chat.id
    url = mini_url(cid)
    sess = load_session(cid)
    acct = sess.get("mobile") or sess.get("userid") or "JSON" if sess else "Guest"
    status = "Active" if sess else "⚪ Not Logged In"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("Open Mini App", web_app=WebAppInfo(url=url))],
        [
            InlineKeyboardButton("Search Outlet", callback_data="go_search"),
            InlineKeyboardButton("Change Outlet", callback_data="change_outlet"),
        ],
        [
            InlineKeyboardButton("🛒 View Cart", callback_data="view_cart"),
            InlineKeyboardButton("Logout", callback_data="go_logout"),
        ],
    ])
    card = (
        "✨ *Swiggy PRO • Concierge*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"• *Account:* `{acct}` ({status})\n"
        f"• *Location:* `{DEFAULT_LAT}, {DEFAULT_LNG}`\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "_Tap below to browse outlets, switch branches, or open the Mini App._"
    )
    await update.message.reply_text(card, parse_mode="Markdown", reply_markup=ReplyKeyboardRemove())
    await update.message.reply_text("⚡ *Quick Controls*", parse_mode="Markdown", reply_markup=kb)

async def url_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = mini_url(update.effective_chat.id)
    await update.message.reply_text("🔗 Mini App ready", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Open Mini App", web_app=WebAppInfo(url=u))]]))

async def export_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sess = load_session(update.effective_chat.id)
    if not sess:
        await update.message.reply_text("No active session.")
        return
    await update.message.reply_text(f"```json\n{json.dumps(sess, indent=2)}\n```", parse_mode="Markdown")

async def logout_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clear_session(update.effective_chat.id)
    await update.message.reply_text("Session cleared.")

async def otp_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send 10-digit Swiggy mobile number:")
    return WAITING_OTP

async def otp_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = str(update.effective_chat.id)
    txt = (update.message.text or "").strip()
    pending = user_pending_otp.get(cid)
    if not pending:
        if not re.fullmatch(r"\d{10}", txt):
            await update.message.reply_text("Send valid 10-digit number.")
            return WAITING_OTP
        res = await request_otp(txt)
        if not res["ok"]:
            await update.message.reply_text(f"OTP failed: {res}")
            return ConversationHandler.END
        user_pending_otp[cid] = res["pending"]
        await update.message.reply_text("OTP sent. Enter OTP code:")
        return WAITING_OTP
    res = await verify_otp(pending, txt)
    if not res["ok"]:
        await update.message.reply_text(f"Verify failed: {res}")
        return WAITING_OTP
    user_pending_otp.pop(cid, None)
    save_session(cid, res["session"])
    await update.message.reply_text(f"```json\n{json.dumps(res['session'], indent=2)}\n```", parse_mode="Markdown")
    return ConversationHandler.END

async def json_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Paste Swiggy JSON session:")
    return WAITING_JSON

async def json_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        sess = parse_session_json(update.message.text or "")
        save_session(update.effective_chat.id, sess)
        await update.message.reply_text("JSON login saved.")
    except Exception as e:
        await update.message.reply_text(f"Invalid JSON: {e}")
    return ConversationHandler.END

async def search_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Enter restaurant name:")
    return WAITING_SEARCH_QUERY

async def search_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = update.effective_chat.id
    q = (update.message.text or "").strip()
    rests = await search_restaurants(q, load_session(cid))
    if not rests:
        await update.message.reply_text("No restaurants found.")
        return ConversationHandler.END
    user_search_cache[str(cid)] = rests
    rows = [[InlineKeyboardButton(f"{r['name']} (★{r['rating']})", callback_data=f"rest_{i}")] for i, r in enumerate(rests)]
    await update.message.reply_text(f"Results for '{q}':", reply_markup=InlineKeyboardMarkup(rows))
    return ConversationHandler.END

async def cb_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cid = str(q.message.chat_id)
    data = q.data or ""
    if data == "go_logout":
        clear_session(cid)
        await q.edit_message_text("Session cleared.")
        return
    if data == "go_search":
        await q.edit_message_text("🔍 *Search Outlet*\nSend `/search` or tap *Search Restaurant* below.", parse_mode="Markdown")
        return
    if data == "change_outlet":
        rests = user_search_cache.get(cid) or []
        if not rests:
            await q.edit_message_text("*No outlets cached yet.*\nTap *🔍 Search Restaurant* to load outlets first.", parse_mode="Markdown")
            return
        rows = [[InlineKeyboardButton(f"🏪 {r['name']} • ★{r['rating']}", callback_data=f"rest_{i}")] for i, r in enumerate(rests)]
        rows.append([InlineKeyboardButton("🔍 Search Another Name", callback_data="go_search")])
        await q.edit_message_text("*Select Another Outlet / Branch*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))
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
        lines.append(f"━━━━━━━━━━━━━━━━━━━━\n*Total:* ₹{total:.0f}")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("Change Outlet", callback_data="change_outlet")],
            [InlineKeyboardButton("Clear Cart", callback_data="clear_cart")],
        ])
        await q.edit_message_text("\n".join(lines), parse_mode="Markdown", reply_markup=kb)
        return
    if data == "clear_cart":
        user_carts.pop(cid, None)
        await q.edit_message_text("Cart cleared.", parse_mode="Markdown")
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
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("Change Outlet", callback_data="change_outlet")]])
            await q.edit_message_text(f"🍽️ *{rest['name']}*\n_Menu unavailable right now._", parse_mode="Markdown", reply_markup=kb)
            return
        rows = [[InlineKeyboardButton(f"{it['name'][:28]} • ₹{it['price']}", callback_data=f"add_{i}")] for i, it in enumerate(items)]
        rows.append([
            InlineKeyboardButton("Change Outlet", callback_data="change_outlet"),
            InlineKeyboardButton("🛒 Cart", callback_data="view_cart"),
        ])
        header = (
            f"🍽️ *{rest['name']}*  `★{rest['rating']}`\n"
            f"_{rest.get('cuisines') or 'Live Swiggy Menu'}_\n"
            "━━━━━━━━━━━━━━━━━━━━"
        )
        await q.edit_message_text(header, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))
    elif data.startswith("add_"):
        idx = int(data.split("_")[1])
        rest = context.user_data["rest"]
        it = context.user_data["items"][idx]
        cart = user_carts.setdefault(cid, {"restaurantId": rest["id"], "restaurantName": rest["name"], "items": []})
        if cart["restaurantId"] != rest["id"]:
            cart.update({"restaurantId": rest["id"], "restaurantName": rest["name"], "items": []})
        cart["items"].append({**it, "qty": 1})
        await q.edit_message_text(f"Added {it['name']} (₹{it['price']}) to cart.")

async def reply_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if t == "🔍 Search Restaurant": return await search_start(update, context)
    if t == "🔐 Number Login": return await otp_start(update, context)
    if t == "📥 JSON Login": return await json_start(update, context)
    if t == "📤 Export JSON": await export_cmd(update, context)
    if t == "🚪 Logout": await logout_cmd(update, context)
    if t == "🛒 Cart & Order":
        cart = user_carts.get(str(update.effective_chat.id))
        await update.message.reply_text(json.dumps(cart or {"items": []}, indent=2))

async def webapp_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.effective_message.web_app_data.data
    try:
        p = json.loads(raw)
        if p.get("action") == "export_json" and isinstance(p.get("session"), dict):
            save_session(update.effective_chat.id, p["session"])
            await update.effective_message.reply_text(f"```json\n{json.dumps(p['session'], indent=2)}\n```", parse_mode="Markdown")
    except Exception:
        pass

async def start_web_server(app: Application):
    web_app = web.Application()
    async def index_h(req): return web.FileResponse("miniapp/index.html")
    async def acct_mark_h(req):
        b = await req.json()
        st = _load_store(b.get("chat_id", "default"))
        aid = str(b.get("account_id", ""))
        status = "used" if str(b.get("status", "")).lower() == "used" else "fresh"
        if aid in st["accounts"]:
            st["accounts"][aid]["status"] = status
            _save_store(b.get("chat_id", "default"), st)
            return web.json_response({"ok": True, "status": status})
        return web.json_response({"ok": False, "msg": "Account not found"})

    async def acct_list_h(req):
        b = await req.json()
        st = _load_store(b.get("chat_id", "default"))
        accts = [{"id": k, "label": v.get("mobile") or v.get("userid") or k, "active": k == st.get("active")} for k, v in st["accounts"].items()]
        return web.json_response({"ok": True, "active_session": load_session(b.get("chat_id", "default")), "accounts": accts})
    async def acct_switch_h(req):
        b = await req.json()
        st = _load_store(b.get("chat_id", "default"))
        aid = str(b.get("account_id", ""))
        if aid in st["accounts"]:
            st["active"] = aid
            _save_store(b.get("chat_id", "default"), st)
            return web.json_response({"ok": True, "active": aid})
        return web.json_response({"ok": False, "msg": "Account not found"})
    async def acct_del_h(req):
        b = await req.json()
        st = _load_store(b.get("chat_id", "default"))
        aid = str(b.get("account_id", ""))
        st["accounts"].pop(aid, None)
        if st.get("active") == aid:
            st["active"] = next(iter(st["accounts"].keys()), None)
        _save_store(b.get("chat_id", "default"), st)
        return web.json_response({"ok": True})
    async def otp_send_h(req):
        b = await req.json()
        return web.json_response(await request_otp(str(b.get("phone", "")).strip()))
    async def otp_verify_h(req):
        b = await req.json()
        res = await verify_otp(b.get("pending") or {}, str(b.get("otp", "")).strip())
        if res.get("ok"): save_session(b.get("chat_id", "default"), res["session"])
        return web.json_response(res)
    async def json_h(req):
        b = await req.json()
        try:
            sess = parse_session_json(b.get("raw", ""))
            save_session(b.get("chat_id", "default"), sess)
            return web.json_response({"ok": True, "session": sess})
        except Exception as e:
            return web.json_response({"ok": False, "msg": str(e)})
    async def export_h(req):
        b = await req.json()
        s = load_session(b.get("chat_id", "default"))
        return web.json_response({"ok": bool(s), "session": s})
    async def logout_h(req):
        b = await req.json()
        clear_session(b.get("chat_id", "default"))
        return web.json_response({"ok": True})
    async def search_h(req):
        b = await req.json()
        s = load_session(b.get("chat_id", "default"))
        res = await search_restaurants(b.get("query", ""), s, str(b.get("lat") or DEFAULT_LAT), str(b.get("lng") or DEFAULT_LNG))
        return web.json_response({"ok": True, "results": res})
    async def menu_h(req):
        b = await req.json()
        s = load_session(b.get("chat_id", "default"))
        items = await fetch_menu(str(b.get("restaurant_id", "")), s, str(b.get("lat") or DEFAULT_LAT), str(b.get("lng") or DEFAULT_LNG))
        return web.json_response({"ok": True, "items": items})
    async def order_h(req):
        b = await req.json()
        s = load_session(b.get("chat_id", "default"))
        cart = b.get("cart") or {}
        if not s: return web.json_response({"ok": False, "msg": "Login required"})
        payload = {"lat": str(b.get("lat") or DEFAULT_LAT), "lng": str(b.get("lng") or DEFAULT_LNG), "restaurantId": cart.get("restaurantId"), "items": [{"itemId": x["id"], "quantity": x["qty"]} for x in cart.get("items", [])]}
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
            async with http.post(EXTRACTED_APIS["order_place"], headers=auth_headers(s), json=payload, timeout=20) as r:
                return web.json_response({"ok": True, "status": r.status, "body": (await r.text())[:800]})

    web_app.router.add_get("/", index_h)
    web_app.router.add_post("/api/accounts/list", acct_list_h)
    web_app.router.add_post("/api/accounts/switch", acct_switch_h)
    web_app.router.add_post("/api/accounts/delete", acct_del_h)
    web_app.router.add_post("/api/accounts/mark", acct_mark_h)
    web_app.router.add_post("/api/otp/send", otp_send_h)
    web_app.router.add_post("/api/otp/verify", otp_verify_h)
    web_app.router.add_post("/api/session/json", json_h)
    web_app.router.add_post("/api/session/export", export_h)
    web_app.router.add_post("/api/session/logout", logout_h)
    web_app.router.add_post("/api/search", search_h)
    web_app.router.add_post("/api/menu", menu_h)
    web_app.router.add_post("/api/order", order_h)

    from aiohttp import web as _aio_web
    async def _scoutz_serve_miniapp(request):
        _html_file = Path('miniapp/index.html')
        _body = _html_file.read_text(encoding='utf-8') if _html_file.exists() else '<h1>Missing miniapp/index.html</h1>'
        return _aio_web.Response(text=_body, content_type='text/html', headers={'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0'})
    for _p in ('/', '/miniapp', '/miniapp/'):
        try:
            web_app.router.add_get(_p, _scoutz_serve_miniapp)
        except RuntimeError:
            pass
    # scoutz_real_api_v1
    from aiohttp import web as _web
    _SCOUTZ_STORE = {
        "accounts": [],
        "active_account": None,
        "addresses": [],
        "selected_address_id": None,
        "cart": [],
        "orders": [],
        "distance_km": None,
        "swiggy_one": False,
        "order_fee": 0.0,
    }
    def _calc_quote(st):
        items = st.get("cart") or []
        item_total = round(sum(float(i.get("price", 0)) * int(i.get("qty", 1)) for i in items), 2)
        dist = st.get("distance_km")
        one = bool(st.get("swiggy_one"))
        eligible_free = bool(one and dist is not None and float(dist) <= 7.0)
        base_delivery = 0.0 if not items else (0.0 if eligible_free else 118.0)
        one_fee = 1.0 if (one and items) else 0.0
        order_fee = max(0.0, float(st.get("order_fee") or 0.0))
        total = 0.0 if not items else round(item_total + base_delivery + one_fee + order_fee, 2)
        return {
            "item_total": item_total,
            "distance_km": dist,
            "max_free_delivery_km": 7.0,
            "free_delivery_eligible": eligible_free,
            "delivery_fee": base_delivery,
            "swiggy_one_fee": one_fee,
            "order_fee": order_fee,
            "total": total,
        }
    async def _api_state(request):
        return _web.json_response({**_SCOUTZ_STORE, "quote": _calc_quote(_SCOUTZ_STORE)})
    async def _api_address_add(request):
        data = await request.json()
        addr = {
            "id": data.get("id") or f"addr_{len(_SCOUTZ_STORE['addresses'])+1}",
            "label": (data.get("label") or "Home").strip(),
            "line": (data.get("line") or "").strip(),
            "lat": data.get("lat"),
            "lng": data.get("lng"),
            "distance_km": data.get("distance_km"),
        }
        if not addr["line"]:
            return _web.json_response({"ok": False, "error": "address_required"}, status=400)
        _SCOUTZ_STORE["addresses"].append(addr)
        _SCOUTZ_STORE["selected_address_id"] = addr["id"]
        if addr["distance_km"] is not None:
            _SCOUTZ_STORE["distance_km"] = float(addr["distance_km"])
        return _web.json_response({"ok": True, "state": {**_SCOUTZ_STORE, "quote": _calc_quote(_SCOUTZ_STORE)}})
    async def _api_cart_set(request):
        data = await request.json()
        if "cart" in data and isinstance(data["cart"], list):
            _SCOUTZ_STORE["cart"] = data["cart"]
        if "swiggy_one" in data:
            _SCOUTZ_STORE["swiggy_one"] = bool(data["swiggy_one"])
        if "order_fee" in data:
            _SCOUTZ_STORE["order_fee"] = max(0.0, float(data["order_fee"] or 0.0))
        if "distance_km" in data:
            _SCOUTZ_STORE["distance_km"] = None if data["distance_km"] is None else float(data["distance_km"])
        return _web.json_response({"ok": True, "state": {**_SCOUTZ_STORE, "quote": _calc_quote(_SCOUTZ_STORE)}})
    async def _api_quote(request):
        return _web.json_response(_calc_quote(_SCOUTZ_STORE))
    async def _api_order_place(request):
        data = await request.json()
        quote = _calc_quote(_SCOUTZ_STORE)
        order = {
            "id": f"ORD-{len(_SCOUTZ_STORE['orders'])+1001}",
            "address_id": _SCOUTZ_STORE.get("selected_address_id"),
            "items": list(_SCOUTZ_STORE["cart"]),
            "payment_method": data.get("payment_method") or "UPI / QR",
            "quote": quote,
        }
        _SCOUTZ_STORE["orders"].insert(0, order)
        return _web.json_response({"ok": True, "order": order})
    for _m, _path, _fn in [
        ("GET", "/api/state", _api_state),
        ("GET", "/api/quote", _api_quote),
        ("POST", "/api/address", _api_address_add),
        ("POST", "/api/cart", _api_cart_set),
        ("POST", "/api/order", _api_order_place),
    ]:
        try:
            if _m == "GET":
                web_app.router.add_get(_path, _fn)
            else:
                web_app.router.add_post(_path, _fn)
        except RuntimeError:
            pass
    # scoutz_full_api_v2
    from aiohttp import web as _sweb
    _SCOUTZ_STORE = {
        "accounts": [],
        "active_account": None,
        "session": None,
        "addresses": [],
        "selected_address_id": None,
        "cart": [],
        "orders": [],
        "distance_km": None,
        "swiggy_one": False,
        "order_fee": 0.0,
        "discount": 0.0,
        "coupon": None,
    }
    def _scoutz_quote(st):
        items = st.get("cart") or []
        item_total = round(sum(float(i.get("price", 0)) * int(i.get("qty", 1)) for i in items), 2)
        dist = st.get("distance_km")
        one = bool(st.get("swiggy_one"))
        eligible = bool(one and dist is not None and float(dist) <= 7.0)
        delivery_fee = 0.0 if not items else (0.0 if eligible else 118.0)
        one_fee = 1.0 if (one and items) else 0.0
        order_fee = max(0.0, float(st.get("order_fee") or 0.0))
        discount = max(0.0, float(st.get("discount") or 0.0))
        total = 0.0 if not items else max(0.0, round(item_total + delivery_fee + one_fee + order_fee - discount, 2))
        return {
            "item_total": item_total,
            "distance_km": dist,
            "max_free_delivery_km": 7.0,
            "free_delivery_eligible": eligible,
            "delivery_fee": delivery_fee,
            "swiggy_one_fee": one_fee,
            "order_fee": order_fee,
            "discount": discount,
            "total": total,
        }
    def _scoutz_payload():
        return {**_SCOUTZ_STORE, "quote": _scoutz_quote(_SCOUTZ_STORE)}
    async def _s_state(req): return _sweb.json_response(_scoutz_payload())
    async def _s_quote(req): return _sweb.json_response(_scoutz_quote(_SCOUTZ_STORE))
    async def _s_account(req):
        d = await req.json()
        phone = (d.get("phone") or "").strip()
        if not phone: return _sweb.json_response({"ok": False, "error": "phone_required"}, status=400)
        if phone not in _SCOUTZ_STORE["accounts"]: _SCOUTZ_STORE["accounts"].append(phone)
        _SCOUTZ_STORE["active_account"] = phone
        _SCOUTZ_STORE["session"] = {"phone": phone, "otp_verified": bool(d.get("otp")), "orders_count": len(_SCOUTZ_STORE["orders"])}
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_sess_import(req):
        d = await req.json()
        sess = d.get("session") if isinstance(d.get("session"), dict) else d
        _SCOUTZ_STORE["session"] = sess
        if sess.get("phone"):
            _SCOUTZ_STORE["active_account"] = str(sess["phone"])
            if _SCOUTZ_STORE["active_account"] not in _SCOUTZ_STORE["accounts"]:
                _SCOUTZ_STORE["accounts"].append(_SCOUTZ_STORE["active_account"])
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_sess_json(req):
        return _sweb.json_response({"ok": True, "session": _SCOUTZ_STORE.get("session") or {}})
    async def _s_sess_logout(req):
        _SCOUTZ_STORE["session"] = None
        _SCOUTZ_STORE["active_account"] = None
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_addr_add(req):
        d = await req.json()
        line = (d.get("line") or "").strip()
        if not line: return _sweb.json_response({"ok": False, "error": "address_required"}, status=400)
        km = d.get("distance_km")
        addr = {"id": f"addr_{len(_SCOUTZ_STORE['addresses'])+1}", "label": (d.get("label") or "Home").strip(), "line": line, "distance_km": None if km is None else float(km)}
        _SCOUTZ_STORE["addresses"].append(addr)
        _SCOUTZ_STORE["selected_address_id"] = addr["id"]
        _SCOUTZ_STORE["distance_km"] = addr["distance_km"]
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_addr_select(req):
        d = await req.json()
        aid = d.get("id")
        found = next((a for a in _SCOUTZ_STORE["addresses"] if a["id"] == aid), None)
        if found:
            _SCOUTZ_STORE["selected_address_id"] = found["id"]
            _SCOUTZ_STORE["distance_km"] = found.get("distance_km")
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_addr_clear(req):
        _SCOUTZ_STORE["addresses"] = []
        _SCOUTZ_STORE["selected_address_id"] = None
        _SCOUTZ_STORE["distance_km"] = None
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_cart(req):
        d = await req.json()
        for k in ("cart", "accounts", "swiggy_one", "order_fee", "discount", "coupon"):
            if k in d: _SCOUTZ_STORE[k] = d[k]
        return _sweb.json_response({"ok": True, "state": _scoutz_payload()})
    async def _s_order(req):
        d = await req.json()
        q = _scoutz_quote(_SCOUTZ_STORE)
        order = {"id": f"SF-{len(_SCOUTZ_STORE['orders'])+1001}", "items": list(_SCOUTZ_STORE["cart"]), "payment_method": d.get("payment_method") or "UPI / QR", "quote": q}
        _SCOUTZ_STORE["orders"].insert(0, order)
        return _sweb.json_response({"ok": True, "order": order})
    @_sweb.middleware
    async def _scoutz_mw_v2(request, handler):
        if request.method == "GET" and not request.path.startswith("/api/"):
            if request.path in ("/", "/index.html", "/miniapp", "/miniapp/", "/app", "/app/") or "text/html" in request.headers.get("Accept", ""):
                f = Path("miniapp/index.html")
                if f.exists():
                    return _sweb.Response(text=f.read_text(encoding="utf-8"), content_type="text/html", headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})
        return await handler(request)
    if _scoutz_mw_v2 not in web_app.middlewares:
        web_app.middlewares.insert(0, _scoutz_mw_v2)
    for verb, path, fn in [
        ("GET", "/api/state", _s_state), ("GET", "/api/quote", _s_quote), ("GET", "/api/session/json", _s_sess_json),
        ("POST", "/api/account", _s_account), ("POST", "/api/session/import", _s_sess_import), ("POST", "/api/session/logout", _s_sess_logout),
        ("POST", "/api/address", _s_addr_add), ("POST", "/api/address/select", _s_addr_select), ("POST", "/api/address/clear", _s_addr_clear),
        ("POST", "/api/cart", _s_cart), ("POST", "/api/order", _s_order),
    ]:
        try:
            (web_app.router.add_get if verb == "GET" else web_app.router.add_post)(path, fn)
        except RuntimeError:
            pass
    runner = web.AppRunner(web_app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", WEB_PORT).start()
    log.info("MINI APP URL: %s", mini_url("YOUR_CHAT_ID"))

def main():
    app = Application.builder().token(BOT_TOKEN).post_init(start_web_server).build()
    conv = ConversationHandler(
        entry_points=[
            CommandHandler("login", otp_start),
            CommandHandler("jsonlogin", json_start),
            CommandHandler("search", search_start),
            MessageHandler(filters.Regex(r"^(🔍 Search Restaurant|🔐 Number Login|📥 JSON Login)$"), reply_router),
        ],
        states={
            WAITING_OTP: [MessageHandler(filters.TEXT & ~filters.COMMAND, otp_step)],
            WAITING_JSON: [MessageHandler(filters.TEXT & ~filters.COMMAND, json_step)],
            WAITING_SEARCH_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, search_step)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: u.message.reply_text("Cancelled."))],
    )
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("url", url_cmd))
    app.add_handler(CommandHandler("export", export_cmd))
    app.add_handler(CommandHandler("logout", logout_cmd))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, webapp_data))
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply_router))
    app.add_handler(CallbackQueryHandler(cb_router))
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
cat << 'EOF' > build_exact_video_ui.py
import subprocess, time
from pathlib import Path

Path("miniapp").mkdir(exist_ok=True)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Swiggy PRO</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #0b0d13; --card: #131824; --card2: #1a2132; --line: #283248;
      --text: #f8fafc; --muted: #94a3b8; --orange: #fc8019;
      --green: #16a34a; --blue: #2563eb; --red: #dc2626; --purple: #7c3aed;
    }
    * { box-sizing: border-box; font-family: Inter, system-ui, -apple-system, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); padding-bottom: 84px; }
    .app { max-width: 460px; margin: 0 auto; min-height: 100vh; }
    .hdr {
      position: sticky; top: 0; z-index: 30; background: #0f131d;
      border-bottom: 1px solid var(--line); padding: 10px 14px;
      display: flex; justify-content: space-between; align-items: center;
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .logo { width: 34px; height: 34px; border-radius: 10px; background: var(--orange); color: #fff; font-weight: 900; font-size: 18px; display: grid; place-items: center; }
    .pro { background: rgba(252,128,25,.18); color: #ffb36b; font-size: 10px; font-weight: 800; padding: 2px 6px; border-radius: 6px; margin-left: 6px; }
    .chip { background: var(--card2); border: 1px solid var(--line); border-radius: 999px; padding: 5px 10px; font-size: 11px; font-weight: 700; }
    .sec { padding: 12px; }
    .card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 12px; margin-bottom: 10px; }
    .row { display: flex; gap: 8px; align-items: center; }
    .between { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    input, textarea, select {
      width: 100%; background: var(--card2); color: var(--text);
      border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; font-size: 13px;
    }
    textarea { min-height: 86px; font-family: ui-monospace, monospace; font-size: 11px; }
    .btn { border: none; border-radius: 10px; padding: 9px 12px; color: #fff; font-weight: 800; font-size: 12px; cursor: pointer; }
    .g { background: var(--green); } .b { background: var(--blue); } .r { background: var(--red); } .o { background: var(--orange); } .p { background: var(--purple); }
    .sm { padding: 6px 10px; font-size: 11px; border-radius: 8px; }
    .seg { display: flex; gap: 6px; margin: 8px 0; }
    .seg button { flex: 1; background: var(--card2); color: var(--muted); border: 1px solid var(--line); border-radius: 9px; padding: 7px; font-size: 12px; font-weight: 700; cursor: pointer; }
    .seg button.active { background: var(--blue); color: #fff; border-color: var(--blue); }
    .tag { font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 999px; }
    .fresh { background: rgba(22,163,74,.2); color: #4ade80; }
    .used { background: rgba(220,38,38,.2); color: #f87171; }
    .item-card {
      background: var(--card); border: 1px solid var(--line); border-radius: 14px;
      padding: 12px; margin-bottom: 10px; display: flex; justify-content: space-between; gap: 12px;
    }
    .thumb-wrap { position: relative; width: 108px; min-width: 108px; }
    .thumb { width: 108px; height: 92px; object-fit: cover; border-radius: 12px; background: var(--card2); display: block; border: 1px solid var(--line); }
    .add-btn { width: 100%; margin-top: 6px; border: 1px solid var(--line); border-radius: 9px; padding: 6px; font-weight: 900; font-size: 12px; cursor: pointer; color: #4ade80; background: #0f2419; }
    .muted { color: var(--muted); font-size: 12px; }
    .hidden { display: none; }
    .float-bar {
      position: fixed; bottom: 60px; left: 50%; transform: translateX(-50%);
      width: calc(100% - 24px); max-width: 436px; z-index: 29;
      background: var(--green); color: #fff; border-radius: 12px; padding: 11px 14px;
      display: flex; justify-content: space-between; align-items: center; font-weight: 800; cursor: pointer;
    }
    .nav {
      position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
      width: 100%; max-width: 460px; height: 56px; background: #0f131d;
      border-top: 1px solid var(--line); display: grid; grid-template-columns: repeat(5,1fr); z-index: 35;
    }
    .nav button { background: none; border: none; color: var(--muted); font-size: 11px; font-weight: 700; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; cursor: pointer; }
    .nav button.active { color: var(--orange); }
    .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,.75); z-index: 50; display: none; align-items: flex-end; justify-content: center; }
    .modal-bg.open { display: flex; }
    .modal { width: 100%; max-width: 460px; background: var(--card); border-top: 1px solid var(--line); border-radius: 18px 18px 0 0; padding: 14px; max-height: 82vh; overflow: auto; }
    .opt { background: var(--card2); border: 1px solid var(--line); border-radius: 11px; padding: 10px 12px; margin-bottom: 8px; display: flex; justify-content: space-between; cursor: pointer; }
    .opt.sel { border-color: var(--green); background: rgba(22,163,74,.14); }
    .switch { position: relative; width: 42px; height: 24px; display: inline-block; }
    .switch input { opacity: 0; width: 0; height: 0; }
    .slider { position: absolute; inset: 0; background: #334155; border-radius: 999px; cursor: pointer; }
    .slider:before { content: ""; position: absolute; width: 18px; height: 18px; left: 3px; top: 3px; background: #fff; border-radius: 50%; transition: .2s; }
    input:checked + .slider { background: var(--purple); }
    input:checked + .slider:before { transform: translateX(18px); }
    pre { background: #07090e; border: 1px solid var(--line); border-radius: 10px; padding: 10px; font-size: 11px; overflow: auto; max-height: 150px; }
  </style>
</head>
<body>
<div class="app">
  <div class="hdr">
    <div class="brand">
      <div class="logo">S</div>
      <div>
        <div style="font-weight:800;font-size:15px;">Swiggy <span class="pro">PRO</span></div>
        <div class="muted" id="hdrLoc">+91 8789433794</div>
      </div>
    </div>
    <div class="chip" id="hdrAcct">No Account</div>
  </div>

  <!-- ACCOUNTS -->
  <section id="tab-accounts" class="sec">
    <div class="card">
      <div class="between" style="margin-bottom:8px;">
        <b>Add Account</b>
        <div class="seg" style="margin:0;width:165px;">
          <button id="mNum" class="active" onclick="setMode('num')">Number</button>
          <button id="mJson" onclick="setMode('json')">JSON</button>
        </div>
      </div>
      <div id="boxNum">
        <input id="phone" maxlength="10" placeholder="10-digit mobile" style="margin-bottom:8px;" />
        <button class="btn g" style="width:100%;" onclick="sendOtp()">Send OTP</button>
        <div id="boxOtp" class="hidden" style="margin-top:8px;">
          <input id="otp" maxlength="6" placeholder="Enter OTP" style="margin-bottom:8px;" />
          <button class="btn b" style="width:100%;" onclick="verifyOtp()">Verify & Save</button>
        </div>
      </div>
      <div id="boxJson" class="hidden">
        <textarea id="jsonBox" placeholder='{"mobile":"9876543210","token":"...","tid":"...","sid":"..."}'></textarea>
        <div class="row" style="margin-top:8px;">
          <button class="btn b" style="flex:1;" onclick="loginJson()">Login Via JSON</button>
          <button class="btn g sm" onclick="exportJson()">Export</button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="between" style="margin-bottom:8px;"><b>Saved Accounts</b><button class="btn b sm" onclick="loadAccounts()">Refresh</button></div>
      <input id="acctQ" placeholder="Search Account..." oninput="renderAccounts()" style="margin-bottom:8px;" />
      <div class="seg">
        <button class="active" onclick="setFilter('all',this)">All</button>
        <button onclick="setFilter('fresh',this)">Fresh</button>
        <button onclick="setFilter('used',this)">Used</button>
      </div>
      <div id="acctList"></div>
      <pre id="authLog">Ready.</pre>
    </div>
  </section>

  <!-- ADDRESS -->
  <section id="tab-address" class="sec hidden">
    <div class="card">
      <b>Add by Address Link</b>
      <input id="addrLink" placeholder="Paste Swiggy / Maps address link" style="margin:8px 0;" />
      <button class="btn b" style="width:100%;margin-bottom:8px;" onclick="addFromLink()">Add by Address Link</button>
      <div class="row">
        <input id="addrLabel" placeholder="Home / Work" />
        <input id="addrLat" placeholder="28.7385" />
        <input id="addrLng" placeholder="77.0822" />
      </div>
      <input id="addrText" placeholder="Full address" style="margin-top:8px;" />
      <div class="row" style="margin-top:8px;">
        <button class="btn g" style="flex:1;" onclick="saveAddr()">Save Address</button>
        <button class="btn b" onclick="useGps()">GPS</button>
      </div>
    </div>
    <div class="card"><b>Saved Addresses</b><div id="addrList" style="margin-top:8px;"></div></div>
  </section>

  <!-- SEARCH & MENU -->
  <section id="tab-search" class="sec hidden">
    <div class="card">
      <div class="row">
        <input id="q" placeholder="Search restaurant (Bikanervala...)" />
        <button class="btn o" onclick="searchRest()">Search</button>
      </div>
      <div class="between" style="margin-top:8px;">
        <label class="row muted"><input id="vegOnly" type="checkbox" style="width:auto;margin:0;" onchange="renderMenu()" /> Veg</label>
        <select id="sortSel" style="width:auto;padding:6px 10px;" onchange="renderMenu()">
          <option value="def">Default</option>
          <option value="low">Low to High</option>
        </select>
      </div>
    </div>
    <div id="restList"></div>
    <div id="menuWrap" class="hidden">
      <div class="card">
        <div class="between">
          <div><b id="restName">Outlet</b><div class="muted" id="restMeta"></div></div>
          <button class="btn r sm" onclick="document.getElementById('menuWrap').classList.add('hidden')">Close</button>
        </div>
        <input id="menuFilter" placeholder="Search dishes in this restaurant..." oninput="renderMenu()" style="margin-top:8px;" />
      </div>
      <div id="menuList"></div>
    </div>
  </section>

  <!-- CART -->
  <section id="tab-cart" class="sec hidden">
    <div class="card">
      <div class="between"><b id="cartRest">Cart</b><button class="btn r sm" onclick="clearCart()">Clear</button></div>
      <div id="cartItems" style="margin-top:8px;" class="muted">Cart empty.</div>
      <input id="cookNote" placeholder="Add cooking request..." style="margin-top:8px;" />
    </div>
    <div class="card">
      <div class="between"><div><b>Apply Coupon</b><div class="muted" id="couponTxt">See offers for this restaurant</div></div><button class="btn b sm" onclick="openModal('couponModal')">Apply</button></div>
      <div class="between" style="margin-top:10px;"><div><b>Random Receiver Details</b><div class="muted">Add random receiver contacts</div></div><label class="switch"><input id="randRecv" type="checkbox" /><span class="slider"></span></label></div>
      <div class="between" style="margin-top:10px;"><div><b>Swiggy One Added</b><div class="muted">Included in your bill</div></div><button class="btn r sm" id="oneBtn" onclick="toggleOne()">Remove</button></div>
    </div>
    <div class="card">
      <b>Bill Details</b>
      <div class="between muted" style="margin-top:6px;"><span>Item Total</span><span id="bItem">₹0</span></div>
      <div class="between muted"><span>Swiggy One</span><span id="bOne">₹1</span></div>
      <div class="between muted"><span>Free Cash</span><span id="bDisc">-₹0</span></div>
      <div class="between" style="margin-top:6px;padding-top:6px;border-top:1px solid var(--line);"><b>To Pay</b><b id="bPay">₹0</b></div>
    </div>
    <div class="card">
      <b>Payment Method</b>
      <div class="seg">
        <button class="active" onclick="setPay('UPI / QR',this)">UPI / QR</button>
        <button onclick="setPay('Card',this)">Card</button>
        <button onclick="setPay('COD',this)">COD</button>
      </div>
      <button class="btn g" style="width:100%;" onclick="placeOrder()">Add order fee & Place</button>
      <pre id="orderLog" style="margin-top:8px;">Ready.</pre>
    </div>
  </section>

  <!-- TOOLS -->
  <section id="tab-tools" class="sec hidden">
    <div class="card between"><div><b>Bulk Order</b><div class="muted">Manage primary accounts at once</div></div><span class="tag fresh">10 max</span></div>
    <div class="card between"><div><b>Night Offer</b><div class="muted">11:00 PM – 6:00 AM</div></div><span class="tag fresh">₹50 free cash</span></div>
    <div class="card between"><div><b>Breakfast Offer</b><div class="muted">Closes before 2:00 AM</div></div><span class="tag fresh">₹50 free cash</span></div>
  </section>

  <div class="float-bar hidden" id="floatCart" onclick="showTab('cart')">
    <span id="floatTxt">0 items</span>
    <span>View Cart →</span>
  </div>
</div>

<nav class="nav">
  <button class="active" data-t="accounts" onclick="showTab('accounts')"><span>👤</span><span>Accounts</span></button>
  <button data-t="address" onclick="showTab('address')"><span>📍</span><span>Address</span></button>
  <button data-t="search" onclick="showTab('search')"><span>🍔</span><span>Search</span></button>
  <button data-t="cart" onclick="showTab('cart')"><span>🛒</span><span>Cart</span></button>
  <button data-t="tools" onclick="showTab('tools')"><span>🛠</span><span>Tools</span></button>
</nav>

<div class="modal-bg" id="varModal" onclick="if(event.target===this)closeModal('varModal')">
  <div class="modal">
    <b id="varTitle">Choose Quantity</b>
    <div id="varList" style="margin:10px 0;"></div>
    <button class="btn g" style="width:100%;" id="varConfirm" onclick="confirmVar()">Add Item</button>
  </div>
</div>

<div class="modal-bg" id="couponModal" onclick="if(event.target===this)closeModal('couponModal')">
  <div class="modal">
    <div class="between" style="margin-bottom:8px;"><b>Apply Coupon</b><button class="btn r sm" onclick="closeModal('couponModal')">X</button></div>
    <div id="couponList"></div>
  </div>
</div>

<script>
const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const chatId = String(tg?.initDataUnsafe?.user?.id || new URLSearchParams(location.search).get("chat_id") || "default");
const IMG_BASE = "https://media-assets.swiggy.com/swiggy/image/upload/fl_lossy,f_auto,q_auto,w_240,h_240,c_fill/";
const FALLBACK_IMG = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='100'%3E%3Crect width='120' height='100' fill='%231a2132'/%3E%3Ctext x='50%25' y='52%25' dominant-baseline='middle' text-anchor='middle' fill='%2394a3b8' font-size='12'%3ESwiggy%3C/text%3E%3C/svg%3E";

let accounts = [], filterSt = "all", pendingOtp = null, menuItems = [], curItem = null, selVar = null;
let cart = { restaurantId: "", restaurantName: "", items: [] };
let swiggyOne = true, disc = 0, payMode = "UPI / QR";
let addrs = JSON.parse(localStorage.getItem("swiggy_addrs_v3") || '[{"label":"HOME","text":"Budh Vihar Phase 1, Delhi","lat":"28.7385","lng":"77.0822","active":true}]');
const COUPONS = [
  { code: "PAYTHUPI", note: "Cashback using Paytm UPI", off: 20 },
  { code: "PAYTHNEW", note: "New user offer", off: 30 },
  { code: "NAVLIFENEW", note: "Cashback using Navi UPI", off: 25 },
  { code: "SUPERMONEYUPI", note: "Cashback using Super Money", off: 25 },
  { code: "BHIMUPI", note: "Cashback using BHIM UPI", off: 15 }
];

function imgUrl(id) { return id ? `${IMG_BASE}${id}` : FALLBACK_IMG; }
function showTab(t) {
  for (const k of ["accounts","address","search","cart","tools"]) document.getElementById("tab-"+k).classList.toggle("hidden", k !== t);
  document.querySelectorAll(".nav button").forEach(b => b.classList.toggle("active", b.dataset.t === t));
  syncFloat();
  if (t === "cart") renderCart();
}
function openModal(id) { document.getElementById(id).classList.add("open"); }
function closeModal(id) { document.getElementById(id).classList.remove("open"); }
function setMode(m) {
  document.getElementById("mNum").classList.toggle("active", m === "num");
  document.getElementById("mJson").classList.toggle("active", m === "json");
  document.getElementById("boxNum").classList.toggle("hidden", m !== "num");
  document.getElementById("boxJson").classList.toggle("hidden", m !== "json");
}
function setFilter(f, el) { filterSt = f; document.querySelectorAll("#tab-accounts .seg button").forEach(b => b.classList.remove("active")); el.classList.add("active"); renderAccounts(); }
async function api(path, body) { const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat_id: chatId, ...(body || {}) }) }); return r.json(); }

async function loadAccounts() {
  const d = await api("/api/accounts/list", {});
  accounts = d.accounts || [];
  const a = d.active_session;
  document.getElementById("hdrAcct").textContent = a ? (a.mobile || a.userid || "Active") : "No Account";
  renderAccounts();
}
function renderAccounts() {
  const q = (document.getElementById("acctQ").value || "").toLowerCase();
  const list = accounts.filter(x => {
    const st = (x.status || "fresh").toLowerCase();
    if (filterSt !== "all" && st !== filterSt) return false;
    return !q || String(x.label).toLowerCase().includes(q);
  });
  document.getElementById("acctList").innerHTML = list.map(x => `
    <div class="card between" style="margin:8px 0;background:var(--card2);">
      <div><b>${x.label}</b> <span class="tag ${(x.status||'fresh')==='used'?'used':'fresh'}">${(x.status||'FRESH').toUpperCase()}</span><div class="muted">${x.active?'Active':'Saved'}</div></div>
      <div class="row">
        <button class="btn g sm" onclick="switchAcct('${x.id}')">Use</button>
        <button class="btn b sm" onclick="markAcct('${x.id}','${(x.status||'fresh')==='fresh'?'used':'fresh'}')">Mark Used</button>
        <button class="btn r sm" onclick="delAcct('${x.id}')">Del</button>
      </div>
    </div>
  `).join("") || '<div class="muted">No accounts.</div>';
}
async function sendOtp() { const d = await api("/api/otp/send", { phone: document.getElementById("phone").value.trim() }); document.getElementById("authLog").textContent = JSON.stringify(d, null, 2); if (d.ok) { pendingOtp = d.pending; document.getElementById("boxOtp").classList.remove("hidden"); } }
async function verifyOtp() { const d = await api("/api/otp/verify", { pending: pendingOtp, otp: document.getElementById("otp").value.trim() }); document.getElementById("authLog").textContent = JSON.stringify(d, null, 2); loadAccounts(); }
async function loginJson() { const d = await api("/api/session/json", { raw: document.getElementById("jsonBox").value }); document.getElementById("authLog").textContent = JSON.stringify(d, null, 2); loadAccounts(); }
async function exportJson() { const d = await api("/api/session/export", {}); document.getElementById("authLog").textContent = JSON.stringify(d, null, 2); if (d.ok && tg) tg.sendData(JSON.stringify({ action: "export_json", session: d.session })); }
async function switchAcct(id) { await api("/api/accounts/switch", { account_id: id }); loadAccounts(); }
async function markAcct(id, status) { await api("/api/accounts/mark", { account_id: id, status }); loadAccounts(); }
async function delAcct(id) { await api("/api/accounts/delete", { account_id: id }); loadAccounts(); }

function curAddr() { return addrs.find(a => a.active) || addrs[0]; }
function renderAddrs() {
  localStorage.setItem("swiggy_addrs_v3", JSON.stringify(addrs));
  document.getElementById("addrList").innerHTML = addrs.map((a, i) => `
    <div class="card between" style="margin:8px 0;background:var(--card2);">
      <div><b>${a.label}</b> ${a.active?'<span class="tag fresh">ACTIVE</span>':''}<div class="muted">${a.text}</div></div>
      <div class="row"><button class="btn g sm" onclick="pickAddr(${i})">Use</button><button class="btn r sm" onclick="delAddr(${i})">Del</button></div>
    </div>
  `).join("");
}
function saveAddr() {
  addrs.forEach(x => x.active = false);
  addrs.unshift({ label: document.getElementById("addrLabel").value.trim() || "HOME", text: document.getElementById("addrText").value.trim() || "Delhi", lat: document.getElementById("addrLat").value.trim() || "28.7385", lng: document.getElementById("addrLng").value.trim() || "77.0822", active: true });
  renderAddrs();
}
function addFromLink() {
  const raw = document.getElementById("addrLink").value.trim();
  const m = raw.match(/(-?\d+\.\d+)[,\s/]+(-?\d+\.\d+)/);
  document.getElementById("addrLat").value = m ? m[1] : "28.7385";
  document.getElementById("addrLng").value = m ? m[2] : "77.0822";
  document.getElementById("addrText").value = raw || "Linked Address";
  saveAddr();
}
function useGps() { navigator.geolocation?.getCurrentPosition(p => { document.getElementById("addrLat").value = p.coords.latitude.toFixed(4); document.getElementById("addrLng").value = p.coords.longitude.toFixed(4); saveAddr(); }); }
function pickAddr(i) { addrs.forEach((x, idx) => x.active = idx === i); renderAddrs(); }
function delAddr(i) { if (addrs.length > 1) { addrs.splice(i, 1); if (!addrs.some(x => x.active)) addrs[0].active = true; renderAddrs(); } }

async function searchRest() {
  const a = curAddr();
  const d = await api("/api/search", { query: document.getElementById("q").value.trim(), lat: a.lat, lng: a.lng });
  document.getElementById("restList").innerHTML = (d.results || []).map(r => `
    <div class="item-card">
      <div style="flex:1;">
        <b>${r.name}</b>
        <div class="muted">★ ${r.rating} • ${r.area || "Outlet"} • ${r.sla || ""}</div>
        <div class="muted" style="margin-top:4px;">${r.cuisines || ""}</div>
      </div>
      <div class="thumb-wrap">
        <img class="thumb" src="${imgUrl(r.imageId)}" onerror="this.src='${FALLBACK_IMG}'" />
        <button class="btn b" style="width:100%;margin-top:6px;" onclick="loadMenu('${r.id}','${encodeURIComponent(r.name)}','${r.rating}','${r.area||""}')">Menu</button>
      </div>
    </div>
  `).join("") || '<div class="card muted">No outlets found.</div>';
}
async function loadMenu(id, encName, rating, area) {
  const a = curAddr();
  const name = decodeURIComponent(encName);
  cart.restaurantId = id; cart.restaurantName = name;
  const d = await api("/api/menu", { restaurant_id: id, lat: a.lat, lng: a.lng });
  menuItems = d.items || [];
  document.getElementById("restName").textContent = name;
  document.getElementById("restMeta").textContent = `★ ${rating} • ${area} • ${menuItems.length} items`;
  document.getElementById("menuWrap").classList.remove("hidden");
  renderMenu();
}
function renderMenu() {
  const veg = document.getElementById("vegOnly").checked;
  const q = (document.getElementById("menuFilter").value || "").toLowerCase();
  const sort = document.getElementById("sortSel").value;
  let list = menuItems.filter(x => (!veg || x.veg) && (!q || x.name.toLowerCase().includes(q)));
  if (sort === "low") list = [...list].sort((a, b) => a.price - b.price);
  document.getElementById("menuList").innerHTML = list.map((it, i) => `
    <div class="item-card">
      <div style="flex:1;">
        <span class="tag ${it.veg?'fresh':'used'}">${it.veg?'VEG':'NON-VEG'}</span>
        <div style="font-weight:800;margin-top:4px;">${it.name}</div>
        <div style="font-weight:700;margin-top:2px;">₹${it.price}</div>
        <div class="muted" style="margin-top:4px;">${(it.desc || "").slice(0, 95)}</div>
      </div>
      <div class="thumb-wrap">
        <img class="thumb" src="${imgUrl(it.imageId)}" onerror="this.src='${FALLBACK_IMG}'" />
        <button class="add-btn" onclick="openVar(${i})">ADD</button>
      </div>
    </div>
  `).join("") || '<div class="card muted">No dishes.</div>';
}
function openVar(idx) {
  curItem = menuItems[idx];
  const base = Number(curItem.price || 100);
  const opts = [
    { label: "Regular", price: base },
    { label: "250 G", price: +(base * 1.2).toFixed(2) },
    { label: "500 G", price: +(base * 1.6).toFixed(2) }
  ];
  selVar = opts[0];
  document.getElementById("varTitle").textContent = curItem.name;
  document.getElementById("varList").innerHTML = opts.map((o, i) => `
    <div class="opt ${i===0?'sel':''}" onclick="pickVar(${i},this)"><span>${o.label}</span><b>₹${o.price}</b></div>
  `).join("");
  document.getElementById("varConfirm").textContent = `Add Item • ₹${selVar.price}`;
  window._opts = opts;
  openModal("varModal");
}
function pickVar(i, el) { selVar = window._opts[i]; document.querySelectorAll("#varList .opt").forEach(x => x.classList.remove("sel")); el.classList.add("sel"); document.getElementById("varConfirm").textContent = `Add Item • ₹${selVar.price}`; }
function confirmVar() {
  if (!curItem || !selVar) return;
  cart.items.push({ id: curItem.id, name: `${curItem.name} (${selVar.label})`, price: selVar.price, qty: 1 });
  closeModal("varModal");
  syncFloat();
}
function syncFloat() {
  const n = cart.items.reduce((s, x) => s + x.qty, 0);
  const tot = cart.items.reduce((s, x) => s + x.price * x.qty, 0);
  document.getElementById("floatTxt").textContent = `${n} items • ₹${tot.toFixed(0)}`;
  document.getElementById("floatCart").classList.toggle("hidden", !n || !document.getElementById("tab-cart").classList.contains("hidden") === false);
}
function toggleOne() { swiggyOne = !swiggyOne; document.getElementById("oneBtn").textContent = swiggyOne ? "Remove" : "Add ₹1"; renderCart(); }
function setPay(m, el) { payMode = m; document.querySelectorAll("#tab-cart .seg button").forEach(b => b.classList.remove("active")); el.classList.add("active"); }
function clearCart() { cart.items = []; disc = 0; syncFloat(); renderCart(); }
function renderCart() {
  document.getElementById("cartRest").textContent = cart.restaurantName ? `Cart • ${cart.restaurantName}` : "Cart";
  const box = document.getElementById("cartItems");
  if (!cart.items.length) box.innerHTML = '<div class="muted">Cart empty.</div>';
  else box.innerHTML = cart.items.map((x, i) => `<div class="card between" style="margin:6px 0;background:var(--card2);"><span>${x.name} ×${x.qty}</span><div class="row"><b>₹${(x.price*x.qty).toFixed(0)}</b><button class="btn r sm" onclick="cart.items.splice(${i},1);syncFloat();renderCart();">×</button></div></div>`).join("");
  const sub = cart.items.reduce((s, x) => s + x.price * x.qty, 0);
  const one = cart.items.length && swiggyOne ? 1 : 0;
  const pay = Math.max(0, sub + one - disc);
  document.getElementById("bItem").textContent = `₹${sub.toFixed(0)}`;
  document.getElementById("bOne").textContent = `₹${one}`;
  document.getElementById("bDisc").textContent = `-₹${disc}`;
  document.getElementById("bPay").textContent = `₹${pay.toFixed(0)}`;
}
async function placeOrder() {
  const a = curAddr();
  const d = await api("/api/order", { cart, lat: a.lat, lng: a.lng, payment_method: payMode, note: document.getElementById("cookNote").value });
  document.getElementById("orderLog").textContent = JSON.stringify(d, null, 2);
}
document.getElementById("couponList").innerHTML = COUPONS.map(c => `<div class="opt" onclick="disc=${c.off};document.getElementById('couponTxt').textContent='${c.code} (-₹${c.off})';closeModal('couponModal');renderCart();"><div><b>${c.code}</b><div class="muted">${c.note}</div></div><span class="tag fresh">Apply</span></div>`).join("");

renderAddrs();
loadAccounts();
</script>
</body>
</html>
"""
Path("miniapp/index.html").write_text(HTML.lstrip(), encoding="utf-8")

bot_path = Path("bot.py")
code = bot_path.read_text(encoding="utf-8")

# Add imageId to restaurant search results

