import os, json, re, secrets, base64, subprocess, time
from pathlib import Path

Path("miniapp").mkdir(exist_ok=True)

MINI_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Swiggy Mini App</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root { --bg:#f4f6f9; --card:#fff; --ink:#111827; --muted:#6b7280; --line:#e5e7eb; --swiggy:#fc8019; --blue:#1d8fe1; }
    * { box-sizing:border-box; font-family:system-ui,-apple-system,sans-serif; }
    body { margin:0; background:var(--bg); color:var(--ink); padding-bottom:76px; }
    .wrap { max-width:440px; margin:0 auto; }
    .top { background:linear-gradient(90deg,#1b8ae0,#38a3f1); color:#fff; padding:10px 14px; font-size:12px; font-weight:700; display:flex; justify-content:space-between; }
    .bar { background:#fff; border-bottom:1px solid var(--line); padding:10px 14px; display:flex; align-items:center; justify-content:space-between; position:sticky; top:0; }
    .logo { width:30px; height:30px; border-radius:9px; background:var(--swiggy); color:#fff; font-weight:900; display:grid; place-items:center; }
    .pill { background:#fff3e6; color:#c2410c; border:1px solid #fed7aa; border-radius:999px; padding:4px 10px; font-size:11px; font-weight:700; }
    .card { background:#fff; border:1px solid var(--line); border-radius:16px; padding:14px; margin:12px; }
    input, textarea { width:100%; border:1px solid #cbd5e1; border-radius:12px; padding:10px; margin-bottom:10px; font-size:13px; }
    textarea { min-height:95px; font-family:monospace; }
    .btn { width:100%; border:none; border-radius:12px; padding:11px; font-weight:800; color:#fff; background:var(--swiggy); cursor:pointer; margin-bottom:8px; }
    .btn-blue { background:var(--blue); }
    .row { display:flex; gap:8px; }
    .item { display:flex; justify-content:space-between; align-items:center; padding:8px 0; border-bottom:1px solid var(--line); }
    pre { background:#0f172a; color:#e2e8f0; padding:10px; border-radius:12px; font-size:11px; overflow:auto; max-height:190px; }
    .hidden { display:none; }
    .nav { position:fixed; bottom:0; left:50%; transform:translateX(-50%); width:100%; max-width:440px; background:#fff; border-top:1px solid var(--line); display:grid; grid-template-columns:repeat(3,1fr); padding:8px 0; }
    .nav button { background:none; border:none; font-weight:700; font-size:12px; cursor:pointer; }
  </style>
</head>
<body>
<div class="wrap">
  <div class="top"><span>Swiggy Order Mini App</span><span id="uidBadge">Guest</span></div>
  <div class="bar">
    <div style="display:flex;align-items:center;gap:8px;"><div class="logo">S</div><b>Swiggy</b></div>
    <span class="pill" id="modeBadge">No Session</span>
  </div>

  <section id="tab-login" class="card">
    <h3>OTP Number Login</h3>
    <input id="phone" maxlength="10" placeholder="10-digit mobile number" />
    <button class="btn" onclick="sendOtp()">Send OTP</button>
    <div id="otpBox" class="hidden">
      <input id="otp" maxlength="6" placeholder="Enter OTP" />
      <button class="btn btn-blue" onclick="verifyOtp()">Verify OTP & Save JSON</button>
    </div>
    <hr style="border:none;border-top:1px solid var(--line);margin:12px 0;">
    <h3>JSON Session Login</h3>
    <textarea id="jsonBox" placeholder='{"token":"...","tid":"...","sid":"...","userid":"..."}'></textarea>
    <button class="btn btn-blue" onclick="loginJson()">Login Via JSON</button>
    <div class="row">
      <button class="btn" style="background:#334155;" onclick="exportJson()">Export JSON</button>
      <button class="btn" style="background:#991b1b;" onclick="logout()">Logout</button>
    </div>
    <pre id="authOut">Ready.</pre>
  </section>

  <section id="tab-search" class="card hidden">
    <h3>Search Restaurant</h3>
    <div class="row">
      <input id="q" placeholder="Bikanervala, Burger King..." style="margin:0;" />
      <button class="btn" style="width:95px;margin:0;" onclick="searchRest()">Search</button>
    </div>
    <div id="restOut" style="margin-top:10px;"></div>
    <div id="menuOut" style="margin-top:10px;"></div>
  </section>

  <section id="tab-cart" class="card hidden">
    <h3>Cart</h3>
    <div id="cartOut">Cart empty.</div>
    <button class="btn" style="margin-top:10px;" onclick="placeOrder()">Place Order</button>
    <pre id="orderOut">No order yet.</pre>
  </section>
</div>

<nav class="nav">
  <button onclick="showTab('login')">Login</button>
  <button onclick="showTab('search')">Search</button>
  <button onclick="showTab('cart')">Cart</button>
</nav>

<script>
const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const chatId = tg?.initDataUnsafe?.user?.id || new URLSearchParams(location.search).get("chat_id") || "default";
let pendingOtp = null;
let cart = { restaurantId: null, restaurantName: "", items: [] };

function showTab(t) {
  for (const k of ["login","search","cart"]) {
    document.getElementById("tab-"+k).classList.toggle("hidden", k !== t);
  }
}
function setSessionUI(s) {
  document.getElementById("uidBadge").textContent = s?.mobile || s?.userid || "Guest";
  document.getElementById("modeBadge").textContent = s ? "JSON Active" : "No Session";
  if (s) document.getElementById("jsonBox").value = JSON.stringify(s, null, 2);
}
async function api(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, ...(body || {}) })
  });
  return r.json();
}
async function sendOtp() {
  const phone = document.getElementById("phone").value.trim();
  const d = await api("/api/otp/send", { phone });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok) { pendingOtp = d.pending; document.getElementById("otpBox").classList.remove("hidden"); }
}
async function verifyOtp() {
  const otp = document.getElementById("otp").value.trim();
  const d = await api("/api/otp/verify", { pending: pendingOtp, otp });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok) setSessionUI(d.session);
}
async function loginJson() {
  const raw = document.getElementById("jsonBox").value;
  const d = await api("/api/session/json", { raw });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok) setSessionUI(d.session);
}
async function exportJson() {
  const d = await api("/api/session/export", {});
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok && tg) tg.sendData(JSON.stringify({ action: "export_json", session: d.session }));
}
async function logout() {
  const d = await api("/api/session/logout", {});
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  setSessionUI(null);
}
async function searchRest() {
  const query = document.getElementById("q").value.trim();
  const d = await api("/api/search", { query });
  const box = document.getElementById("restOut");
  if (!d.ok || !d.results?.length) { box.textContent = "No results."; return; }
  box.innerHTML = d.results.map(r =>
    `<div class="item"><div><b>${r.name}</b><br><small>★ ${r.rating}</small></div><button onclick="loadMenu('${r.id}','${encodeURIComponent(r.name)}')">Menu</button></div>`
  ).join("");
}
async function loadMenu(restaurantId, encName) {
  const name = decodeURIComponent(encName);
  const d = await api("/api/menu", { restaurant_id: restaurantId });
  const box = document.getElementById("menuOut");
  if (!d.ok || !d.items?.length) { box.textContent = "No items."; return; }
  box.innerHTML = `<h4>${name}</h4>` + d.items.map((it, i) =>
    `<div class="item"><div><b>${it.name}</b><br><small>₹${it.price}</small></div><button onclick='addCart(${JSON.stringify(restaurantId)},${JSON.stringify(name)},${JSON.stringify(it)})'>+ Add</button></div>`
  ).join("");
}
function addCart(restaurantId, restaurantName, item) {
  if (cart.restaurantId !== restaurantId) cart = { restaurantId, restaurantName, items: [] };
  cart.items.push({ ...item, qty: 1 });
  renderCart();
  showTab("cart");
}
function renderCart() {
  const box = document.getElementById("cartOut");
  if (!cart.items.length) { box.textContent = "Cart empty."; return; }
  const total = cart.items.reduce((s, x) => s + x.price * x.qty, 0);
  box.innerHTML = `<b>${cart.restaurantName}</b>` + cart.items.map(x =>
    `<div class="item"><span>${x.name} x${x.qty}</span><b>₹${(x.price*x.qty).toFixed(2)}</b></div>`
  ).join("") + `<div class="item"><b>Total</b><b>₹${total.toFixed(2)}</b></div>`;
}
async function placeOrder() {
  const d = await api("/api/order", { cart });
  document.getElementById("orderOut").textContent = JSON.stringify(d, null, 2);
}
(async () => {
  const d = await api("/api/session/export", {});
  if (d.ok) setSessionUI(d.session);
})();
</script>
</body>
</html>
"""

Path("miniapp/index.html").write_text(MINI_HTML, encoding="utf-8")

BOT_CODE = r"""#!/usr/bin/env python3
import base64, json, logging, os, re, secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import aiohttp
from aiohttp import web
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters, ConversationHandler

EXTRACTED_APIS = {
    "otp_request": "https://profile.swiggy.com/api/v3/app/sms_otp",
    "otp_verify": "https://profile.swiggy.com/api/v3/app/login/verify",
    "restaurant_search": "https://www.swiggy.com/dapi/restaurants/search/v3",
    "menu_pl": "https://www.swiggy.com/mapi/menu/pl",
    "order_place": os.getenv("SWIGGY_ORDER_URL", "https://www.swiggy.com/dapi/order/create"),
}

BOT_TOKEN = os.getenv("BOT_TOKEN", "9153389518:AAGY-qiFOJqL_U16ZYCBzLHeVg4w1kQmBaE").strip()
WEB_PORT = int(os.getenv("MINIAPP_PORT", "8080"))
CODESPACE_NAME = os.getenv("CODESPACE_NAME", "").strip()
DOMAIN_SUFFIX = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev").strip()
AUTO_URL = f"https://{CODESPACE_NAME}-{WEB_PORT}.{DOMAIN_SUFFIX}/?chat_id=" if CODESPACE_NAME else f"http://127.0.0.1:{WEB_PORT}/?chat_id="
MINI_APP_BASE = os.getenv("MINI_APP_URL", AUTO_URL).strip()

SESSIONS_DIR = os.getenv("SESSIONS_DIR", "tg_sessions")
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "86400"))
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
}
SWIGGY_WEB_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "Referer": "https://www.swiggy.com/",
    "Origin": "https://www.swiggy.com",
}

WAITING_OTP, WAITING_JSON, WAITING_SEARCH_QUERY = range(3)
user_sessions: Dict[str, Dict[str, Any]] = {}
user_pending_otp: Dict[str, Dict[str, Any]] = {}
user_carts: Dict[str, Dict[str, Any]] = {}
user_search_cache: Dict[str, List[Dict[str, Any]]] = {}

def mini_url(chat_id: Any) -> str:
    return MINI_APP_BASE if "chat_id=" in MINI_APP_BASE else f"{MINI_APP_BASE.rstrip('/')}/?chat_id={chat_id}"

def _decode_tid_payload(tid: str) -> Dict[str, Any]:
    try:
        parts = tid.split(".")
        if len(parts) < 2:
            return {}
        p = parts[1] + "=" * (4 - len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(p).decode("utf-8"))
    except Exception:
        return {}

def _walk(obj: Any, depth: int = 8):
    if depth < 0:
        return
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v, depth - 1)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v, depth - 1)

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
            if target in out:
                continue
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
        if uid:
            out["userid"] = str(uid)
    return out

def save_session(key: Any, sess: Dict[str, Any]) -> None:
    k = str(key)
    user_sessions[k] = sess
    path = os.path.join(SESSIONS_DIR, f"{k}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"session": sess, "saved_at": datetime.now(timezone.utc).timestamp()}, f, indent=2)

def load_session(key: Any) -> Optional[Dict[str, Any]]:
    k = str(key)
    if k in user_sessions:
        return user_sessions[k]
    path = os.path.join(SESSIONS_DIR, f"{k}.json")
    if not os.path.isfile(path):
        return None
    try:
        d = json.load(open(path, "r", encoding="utf-8"))
        if datetime.now(timezone.utc).timestamp() - float(d.get("saved_at", 0)) > SESSION_TTL_SECONDS:
            return None
        user_sessions[k] = d.get("session") or {}
        return user_sessions[k]
    except Exception:
        return None

def clear_session(key: Any) -> None:
    k = str(key)
    user_sessions.pop(k, None)
    path = os.path.join(SESSIONS_DIR, f"{k}.json")
    if os.path.isfile(path):
        os.remove(path)

def auth_headers(sess: Optional[Dict[str, Any]]) -> Dict[str, str]:
    h = dict(SWIGGY_WEB_HEADERS)
    s = sess or {}
    if s.get("token"):
        h["Authorization"] = f"Bearer {s['token']}"
        h["token"] = s["token"]
    if s.get("tid"):
        h["tid"] = s["tid"]
    if s.get("sid"):
        h["sid"] = s["sid"]
    if s.get("userid"):
        h["userId"] = s["userid"]
    return h

async def request_otp(phone: str) -> Dict[str, Any]:
    dev = secrets.token_hex(8)
    h = {**SWIGGY_APP_HEADERS, "swuid": dev, "deviceid": dev}
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.get(EXTRACTED_APIS["otp_request"], params={"mobile": phone}, headers=h, timeout=15) as r:
            d = await r.json(content_type=None) if r.status == 200 else {}
            if r.status == 200 and d.get("statusCode") == 0:
                tid = d.get("tid")
                sid = d.get("sid") or (_decode_tid_payload(tid).get("sid") if tid else None)
                return {"ok": True, "pending": {"phone": phone, "deviceId": str(d.get("deviceId") or dev), "tid": tid, "sid": sid}}
            return {"ok": False, "msg": d.get("statusMessage", f"HTTP {r.status}")}

async def verify_otp(pending: Dict[str, Any], otp: str) -> Dict[str, Any]:
    h = {**SWIGGY_APP_HEADERS, "swuid": pending["deviceId"], "deviceid": pending["deviceId"]}
    if pending.get("tid"):
        h["tid"] = pending["tid"]
    if pending.get("sid"):
        h["sid"] = str(pending["sid"])
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.post(EXTRACTED_APIS["otp_verify"], params={"otp_source": "Sms-manual"}, json={"otp": otp}, headers=h, timeout=15) as r:
            d = await r.json(content_type=None) if r.status == 200 else {}
            if r.status != 200 or d.get("statusCode") != 0:
                return {"ok": False, "msg": d.get("statusMessage", f"HTTP {r.status}")}
            inner = d.get("data") if isinstance(d.get("data"), dict) else {}
            sess = {
                "token": inner.get("token") or d.get("token"),
                "tid": inner.get("tid") or d.get("tid"),
                "sid": inner.get("sid") or d.get("sid"),
                "deviceId": str(d.get("deviceId") or pending["deviceId"]),
                "mobile": str(inner.get("mobile") or pending["phone"]),
            }
            uid = _decode_tid_payload(str(sess.get("tid") or "")).get("user_id")
            if uid:
                sess["userid"] = str(uid)
            return {"ok": True, "session": sess}

async def search_restaurants(query: str, sess: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    params = {"lat": DEFAULT_LAT, "lng": DEFAULT_LNG, "str": query, "trackingId": "undefined", "submitAction": "ENTER"}
    out, seen = [], set()
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.get(EXTRACTED_APIS["restaurant_search"], params=params, headers=auth_headers(sess), timeout=20) as r:
            if r.status != 200:
                return out
            data = await r.json(content_type=None)
    for obj in _walk(data, 10):
        card = obj.get("card") if isinstance(obj.get("card"), dict) else obj
        info = card.get("info") if isinstance(card.get("info"), dict) else None
        if info and info.get("id") and info.get("name"):
            rid = str(info["id"])
            if rid not in seen:
                seen.add(rid)
                out.append({"id": rid, "name": str(info["name"]), "rating": str(info.get("avgRating", "N/A"))})
        if len(out) >= 8:
            break
    return out

async def fetch_menu(restaurant_id: str, sess: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    params = {"page-type": "REGULAR_MENU", "complete-menu": "true", "lat": DEFAULT_LAT, "lng": DEFAULT_LNG, "restaurantId": restaurant_id}
    out, seen = [], set()
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
        async with http.get(EXTRACTED_APIS["menu_pl"], params=params, headers=auth_headers(sess), timeout=20) as r:
            if r.status != 200:
                return out
            data = await r.json(content_type=None)
    for obj in _walk(data, 12):
        if obj.get("itemAttribute") is not None and obj.get("id") and obj.get("name"):
            iid = str(obj["id"])
            if iid in seen:
                continue
            seen.add(iid)
            raw = float(obj.get("price") or obj.get("defaultPrice") or 0)
            out.append({"id": iid, "name": str(obj["name"]), "price": round(raw / 100.0, 2) if raw > 500 else raw})
        if len(out) >= 8:
            break
    return out

def main_kb(chat_id: int) -> ReplyKeyboardMarkup:
    url = mini_url(chat_id)
    return ReplyKeyboardMarkup([
        [KeyboardButton("Swiggy Mini App", web_app=WebAppInfo(url=url))],
        [KeyboardButton("🔍 Search Restaurant"), KeyboardButton("🛒 Cart & Order")],
        [KeyboardButton("🔐 Number Login"), KeyboardButton("📥 JSON Login")],
        [KeyboardButton("📤 Export JSON"), KeyboardButton("🚪 Logout")],
    ], resize_keyboard=True)

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = update.effective_chat.id
    url = mini_url(cid)
    sess = load_session(cid)
    status = f"Logged in ({sess.get('mobile') or sess.get('userid') or 'JSON'})" if sess else "Not logged in"
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("Open Swiggy Mini App", web_app=WebAppInfo(url=url))]])
    await update.message.reply_text(f"Status: {status}\nMini App URL: {url}", reply_markup=main_kb(cid))
    await update.message.reply_text("Launch:", reply_markup=kb)

async def url_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(mini_url(update.effective_chat.id))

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
    await update.message.reply_text("Send 10-digit mobile number:")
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
            await update.message.reply_text(f"OTP error: {res.get('msg')}")
            return ConversationHandler.END
        user_pending_otp[cid] = res["pending"]
        await update.message.reply_text("OTP sent. Enter OTP:")
        return WAITING_OTP
    res = await verify_otp(pending, txt)
    if not res["ok"]:
        await update.message.reply_text(f"Verify error: {res.get('msg')}")
        return WAITING_OTP
    user_pending_otp.pop(cid, None)
    save_session(cid, res["session"])
    await update.message.reply_text(f"```json\n{json.dumps(res['session'], indent=2)}\n```", parse_mode="Markdown")
    return ConversationHandler.END

async def json_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Paste JSON session:")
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
    rows = [[InlineKeyboardButton(f"{r['name']} ({r['rating']})", callback_data=f"rest_{i}")] for i, r in enumerate(rests)]
    await update.message.reply_text("Results:", reply_markup=InlineKeyboardMarkup(rows))
    return ConversationHandler.END

async def cb_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cid = str(q.message.chat_id)
    data = q.data or ""
    if data.startswith("rest_"):
        idx = int(data.split("_")[1])
        rest = (user_search_cache.get(cid) or [])[idx]
        items = await fetch_menu(rest["id"], load_session(cid))
        context.user_data["rest"] = rest
        context.user_data["items"] = items
        rows = [[InlineKeyboardButton(f"+ {it['name']} (Rs.{it['price']})", callback_data=f"add_{i}")] for i, it in enumerate(items)]
        await q.edit_message_text(rest["name"], reply_markup=InlineKeyboardMarkup(rows or [[InlineKeyboardButton("Empty", callback_data="noop")]]))
    elif data.startswith("add_"):
        idx = int(data.split("_")[1])
        rest = context.user_data["rest"]
        it = context.user_data["items"][idx]
        cart = user_carts.setdefault(cid, {"restaurantId": rest["id"], "restaurantName": rest["name"], "items": []})
        if cart["restaurantId"] != rest["id"]:
            cart.update({"restaurantId": rest["id"], "restaurantName": rest["name"], "items": []})
        cart["items"].append({**it, "qty": 1})
        await q.edit_message_text(f"Added {it['name']}.")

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
        return web.json_response({"ok": True, "results": await search_restaurants(b.get("query", ""), s)})
    async def menu_h(req):
        b = await req.json()
        s = load_session(b.get("chat_id", "default"))
        return web.json_response({"ok": True, "items": await fetch_menu(str(b.get("restaurant_id", "")), s)})
    async def order_h(req):
        b = await req.json()
        s = load_session(b.get("chat_id", "default"))
        cart = b.get("cart") or {}
        if not s: return web.json_response({"ok": False, "msg": "Login required"})
        payload = {"lat": DEFAULT_LAT, "lng": DEFAULT_LNG, "restaurantId": cart.get("restaurantId"), "items": [{"itemId": x["id"], "quantity": x["qty"]} for x in cart.get("items", [])]}
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as http:
            async with http.post(EXTRACTED_APIS["order_place"], headers=auth_headers(s), json=payload, timeout=20) as r:
                return web.json_response({"ok": True, "status": r.status, "body": (await r.text())[:800]})

    web_app.router.add_get("/", index_h)
    web_app.router.add_post("/api/otp/send", otp_send_h)
    web_app.router.add_post("/api/otp/verify", otp_verify_h)
    web_app.router.add_post("/api/session/json", json_h)
    web_app.router.add_post("/api/session/export", export_h)
    web_app.router.add_post("/api/session/logout", logout_h)
    web_app.router.add_post("/api/search", search_h)
    web_app.router.add_post("/api/menu", menu_h)
    web_app.router.add_post("/api/order", order_h)

    runner = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", WEB_PORT)
    await site.start()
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
    app.add_handler(MessageHandler(filters.StatusType.WEB_APP_DATA, webapp_data))
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply_router))
    app.add_handler(CallbackQueryHandler(cb_router))
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
"""

Path("bot.py").write_text(BOT_CODE.lstrip(), encoding="utf-8")
subprocess.run(["pkill", "-f", "python3 bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
cs = os.getenv("CODESPACE_NAME", "").strip()
dom = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev").strip()
print("MINI_APP_URL:", f"https://{cs}-8080.{dom}/" if cs else "http://127.0.0.1:8080/")
print(Path("bot.log").read_text(errors="ignore")[-600:])
