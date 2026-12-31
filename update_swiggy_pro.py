import os, subprocess, time
from pathlib import Path

Path("miniapp").mkdir(exist_ok=True)

MINI_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Swiggy Pro — Mini App</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #f3f4f6;
      --surface: #ffffff;
      --ink: #0f172a;
      --muted: #64748b;
      --line: #e2e8f0;
      --swiggy: #fc8019;
      --green: #16a34a;
      --blue: #2563eb;
      --red: #dc2626;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--ink); padding-bottom: 78px; }
    .shell { max-width: 460px; margin: 0 auto; min-height: 100vh; }

    .topbar {
      background: linear-gradient(135deg, #fc8019, #ea580c);
      color: #fff; padding: 14px 16px;
      display: flex; align-items: center; justify-content: space-between;
      position: sticky; top: 0; z-index: 20;
      box-shadow: 0 2px 10px rgba(234, 88, 12, 0.25);
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .logo {
      width: 34px; height: 34px; border-radius: 10px; background: #fff; color: #ea580c;
      font-weight: 900; font-size: 19px; display: grid; place-items: center;
    }
    .brand-title { font-weight: 800; font-size: 16px; line-height: 1.1; }
    .brand-sub { font-size: 11px; opacity: 0.9; }
    .badge {
      background: rgba(255,255,255,0.2); border: 1px solid rgba(255,255,255,0.35);
      border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 700;
    }

    .card {
      background: var(--surface); border: 1px solid var(--line); border-radius: 16px;
      padding: 14px; margin: 12px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .card-title { font-size: 15px; font-weight: 800; margin: 0; }
    .muted { font-size: 12px; color: var(--muted); }

    input, textarea {
      width: 100%; border: 1px solid #cbd5e1; border-radius: 11px; padding: 10px 12px;
      font-size: 13px; background: #fff; color: var(--ink); margin-bottom: 8px;
    }
    textarea { min-height: 88px; font-family: ui-monospace, monospace; font-size: 12px; }

    .btn-row { display: flex; gap: 8px; margin-top: 4px; }
    .btn {
      flex: 1; border: none; border-radius: 11px; padding: 11px 12px;
      font-size: 13px; font-weight: 800; color: #fff; cursor: pointer;
    }
    .btn-green { background: var(--green); }
    .btn-blue { background: var(--blue); }
    .btn-red { background: var(--red); }
    .btn-orange { background: var(--swiggy); }
    .btn-sm { padding: 7px 11px; font-size: 12px; border-radius: 9px; flex: none; }

    .acct-item, .addr-item, .rest-item, .menu-item {
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding: 10px; border: 1px solid var(--line); border-radius: 12px;
      margin-bottom: 8px; background: #f8fafc;
    }
    .acct-item.active { border-color: var(--green); background: #f0fdf4; }
    .menu-meta { flex: 1; }
    .menu-name { font-size: 13px; font-weight: 700; }
    .menu-desc { font-size: 11px; color: var(--muted); margin-top: 2px; }

    pre {
      background: #0f172a; color: #e2e8f0; border-radius: 11px; padding: 10px;
      font-size: 11px; overflow: auto; max-height: 170px; margin: 8px 0 0;
    }
    .hidden { display: none; }

    .nav {
      position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
      width: 100%; max-width: 460px; background: #fff; border-top: 1px solid var(--line);
      display: grid; grid-template-columns: repeat(4, 1fr); padding: 7px 2px; z-index: 25;
    }
    .nav button {
      background: none; border: none; color: var(--muted); font-size: 11px; font-weight: 700;
      display: flex; flex-direction: column; align-items: center; gap: 2px; cursor: pointer;
    }
    .nav button.active { color: var(--swiggy); }
  </style>
</head>
<body>
<div class="shell">
  <div class="topbar">
    <div class="brand">
      <div class="logo">S</div>
      <div>
        <div class="brand-title">Swiggy Pro</div>
        <div class="brand-sub" id="activeAddrLabel">Delhi • 28.7385, 77.0822</div>
      </div>
    </div>
    <div class="badge" id="activeAcctBadge">No Account</div>
  </div>

  <!-- ACCOUNTS TAB -->
  <section id="tab-accounts" class="card">
    <div class="card-head">
      <h3 class="card-title">Manage Accounts</h3>
      <button class="btn btn-red btn-sm" onclick="logout()">Logout</button>
    </div>

    <div class="btn-row" style="margin-bottom:10px;">
      <button class="btn btn-green" onclick="toggleAuth('otp')">OTP Login</button>
      <button class="btn btn-blue" onclick="toggleAuth('json')">JSON Login</button>
    </div>

    <div id="authOtpBox">
      <input id="phone" type="tel" maxlength="10" placeholder="10-digit Swiggy mobile number" />
      <button class="btn btn-green" style="width:100%;" onclick="sendOtp()">Send Real OTP</button>
      <div id="otpVerifyBox" class="hidden" style="margin-top:8px;">
        <input id="otp" type="text" maxlength="6" placeholder="Enter 6-digit OTP" />
        <button class="btn btn-blue" style="width:100%;" onclick="verifyOtp()">Verify OTP & Save</button>
      </div>
    </div>

    <div id="authJsonBox" class="hidden">
      <textarea id="jsonBox" placeholder='{"token":"...","tid":"...","sid":"...","userid":"...","mobile":"..."}'></textarea>
      <button class="btn btn-blue" style="width:100%;" onclick="loginJson()">Login Via JSON</button>
    </div>

    <div class="btn-row" style="margin-top:8px;">
      <button class="btn btn-blue" onclick="exportJson()">Export JSON</button>
      <button class="btn btn-green" onclick="loadAccounts()">Refresh List</button>
    </div>

    <div id="acctList" style="margin-top:12px;"></div>
    <pre id="authOut">Ready.</pre>
  </section>

  <!-- ADDRESSES TAB -->
  <section id="tab-addresses" class="card hidden">
    <div class="card-head">
      <h3 class="card-title">Manage Addresses</h3>
      <span class="muted">Used for Search & Menu</span>
    </div>
    <input id="addrLabel" placeholder="Label (Home, Work, PG)" />
    <input id="addrFull" placeholder="Full address line" />
    <div class="btn-row">
      <input id="addrLat" placeholder="Latitude (28.7385)" />
      <input id="addrLng" placeholder="Longitude (77.0822)" />
    </div>
    <button class="btn btn-green" style="width:100%;" onclick="saveAddress()">Save Address</button>
    <div id="addrList" style="margin-top:12px;"></div>
  </section>

  <!-- SEARCH & MENU TAB -->
  <section id="tab-search" class="card hidden">
    <div class="card-head">
      <h3 class="card-title">Search Restaurant & Menu</h3>
      <span class="muted">Live Swiggy API</span>
    </div>
    <div class="btn-row" style="margin-bottom:10px;">
      <input id="q" placeholder="Bikanervala, Domino's, Burger King..." style="margin:0;flex:1;" />
      <button class="btn btn-orange btn-sm" onclick="searchRest()">Search</button>
    </div>
    <div id="restOut"></div>
    <div id="menuOut" style="margin-top:10px;"></div>
  </section>

  <!-- CART TAB -->
  <section id="tab-cart" class="card hidden">
    <div class="card-head">
      <h3 class="card-title">Cart & Order</h3>
      <button class="btn btn-red btn-sm" onclick="clearCart()">Clear</button>
    </div>
    <div id="cartOut" class="muted">Cart is empty.</div>
    <div class="btn-row" style="margin-top:10px;">
      <button class="btn btn-green" onclick="placeOrder()">Place Order</button>
    </div>
    <pre id="orderOut">No order placed yet.</pre>
  </section>
</div>

<nav class="nav">
  <button class="active" data-t="accounts" onclick="showTab('accounts')"><span>👤</span><span>Accounts</span></button>
  <button data-t="addresses" onclick="showTab('addresses')"><span>📍</span><span>Address</span></button>
  <button data-t="search" onclick="showTab('search')"><span>🍔</span><span>Menu</span></button>
  <button data-t="cart" onclick="showTab('cart')"><span>🛒</span><span>Cart</span></button>
</nav>

<script>
const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const chatId = String(tg?.initDataUnsafe?.user?.id || new URLSearchParams(location.search).get("chat_id") || "default");
let pendingOtp = null;
let cart = { restaurantId: null, restaurantName: "", items: [] };
let activeAddr = JSON.parse(localStorage.getItem("swiggy_addr") || '{"label":"Default","full":"Budh Vihar, Delhi","lat":"28.7385","lng":"77.0822"}');
let savedAddrs = JSON.parse(localStorage.getItem("swiggy_addrs") || JSON.stringify([activeAddr]));

function showTab(t) {
  for (const k of ["accounts","addresses","search","cart"]) {
    document.getElementById("tab-" + k).classList.toggle("hidden", k !== t);
  }
  document.querySelectorAll(".nav button").forEach(b => b.classList.toggle("active", b.dataset.t === t));
  if (t === "addresses") renderAddresses();
  if (t === "accounts") loadAccounts();
}
function toggleAuth(mode) {
  document.getElementById("authOtpBox").classList.toggle("hidden", mode !== "otp");
  document.getElementById("authJsonBox").classList.toggle("hidden", mode !== "json");
}
async function api(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, ...(body || {}) })
  });
  return r.json();
}
function updateHeaderAddr() {
  document.getElementById("activeAddrLabel").textContent = `${activeAddr.label} • ${activeAddr.lat}, ${activeAddr.lng}`;
}
function renderAddresses() {
  const box = document.getElementById("addrList");
  box.innerHTML = savedAddrs.map((a, i) => `
    <div class="addr-item">
      <div><b>${a.label}</b><div class="muted">${a.full} (${a.lat}, ${a.lng})</div></div>
      <div style="display:flex;gap:6px;">
        <button class="btn btn-green btn-sm" onclick="useAddr(${i})">Use</button>
        <button class="btn btn-red btn-sm" onclick="delAddr(${i})">Del</button>
      </div>
    </div>
  `).join("");
}
function saveAddress() {
  const label = document.getElementById("addrLabel").value.trim() || "Home";
  const full = document.getElementById("addrFull").value.trim() || "Saved Address";
  const lat = document.getElementById("addrLat").value.trim() || "28.7385";
  const lng = document.getElementById("addrLng").value.trim() || "77.0822";
  const a = { label, full, lat, lng };
  savedAddrs.unshift(a);
  activeAddr = a;
  localStorage.setItem("swiggy_addrs", JSON.stringify(savedAddrs));
  localStorage.setItem("swiggy_addr", JSON.stringify(activeAddr));
  updateHeaderAddr();
  renderAddresses();
}
function useAddr(i) {
  activeAddr = savedAddrs[i];
  localStorage.setItem("swiggy_addr", JSON.stringify(activeAddr));
  updateHeaderAddr();
  renderAddresses();
}
function delAddr(i) {
  savedAddrs.splice(i, 1);
  localStorage.setItem("swiggy_addrs", JSON.stringify(savedAddrs));
  renderAddresses();
}

async function loadAccounts() {
  const d = await api("/api/accounts/list", {});
  const box = document.getElementById("acctList");
  if (!d.ok) { box.innerHTML = ""; return; }
  const active = d.active_session;
  document.getElementById("activeAcctBadge").textContent = active ? (active.mobile || active.userid || "Active") : "No Account";
  if (active) document.getElementById("jsonBox").value = JSON.stringify(active, null, 2);
  box.innerHTML = (d.accounts || []).map(a => `
    <div class="acct-item ${a.active ? 'active' : ''}">
      <div><b>${a.label}</b><div class="muted">${a.active ? 'Active' : 'Saved'}</div></div>
      <div style="display:flex;gap:6px;">
        <button class="btn btn-green btn-sm" onclick="switchAcct('${a.id}')">Use</button>
        <button class="btn btn-red btn-sm" onclick="delAcct('${a.id}')">Del</button>
      </div>
    </div>
  `).join("") || '<div class="muted">No saved accounts yet.</div>';
}
async function switchAcct(id) {
  const d = await api("/api/accounts/switch", { account_id: id });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  loadAccounts();
}
async function delAcct(id) {
  const d = await api("/api/accounts/delete", { account_id: id });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  loadAccounts();
}
async function sendOtp() {
  const phone = document.getElementById("phone").value.trim();
  const d = await api("/api/otp/send", { phone });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok) { pendingOtp = d.pending; document.getElementById("otpVerifyBox").classList.remove("hidden"); }
}
async function verifyOtp() {
  const otp = document.getElementById("otp").value.trim();
  const d = await api("/api/otp/verify", { pending: pendingOtp, otp });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok) loadAccounts();
}
async function loginJson() {
  const raw = document.getElementById("jsonBox").value;
  const d = await api("/api/session/json", { raw });
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok) loadAccounts();
}
async function exportJson() {
  const d = await api("/api/session/export", {});
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  if (d.ok && tg) tg.sendData(JSON.stringify({ action: "export_json", session: d.session }));
}
async function logout() {
  const d = await api("/api/session/logout", {});
  document.getElementById("authOut").textContent = JSON.stringify(d, null, 2);
  loadAccounts();
}

async function searchRest() {
  const query = document.getElementById("q").value.trim();
  if (!query) return;
  document.getElementById("restOut").innerHTML = '<div class="muted">Searching Swiggy...</div>';
  const d = await api("/api/search", { query, lat: activeAddr.lat, lng: activeAddr.lng });
  const box = document.getElementById("restOut");
  if (!d.ok || !d.results?.length) { box.innerHTML = `<div class="muted">No restaurants found (${d.msg || 'try another name'}).</div>`; return; }
  box.innerHTML = d.results.map(r => `
    <div class="rest-item">
      <div class="menu-meta">
        <div class="menu-name">${r.name}</div>
        <div class="menu-desc">★ ${r.rating} • ${r.cuisines || 'Swiggy Live'}</div>
      </div>
      <button class="btn btn-blue btn-sm" onclick="loadMenu('${r.id}','${encodeURIComponent(r.name)}')">Menu</button>
    </div>
  `).join("");
}
async function loadMenu(restaurantId, encName) {
  const name = decodeURIComponent(encName);
  const box = document.getElementById("menuOut");
  box.innerHTML = `<div class="muted">Loading real menu for ${name}...</div>`;
  const d = await api("/api/menu", { restaurant_id: restaurantId, lat: activeAddr.lat, lng: activeAddr.lng });
  if (!d.ok || !d.items?.length) {
    box.innerHTML = `<div class="muted">Menu items unavailable for ${name}.</div>`;
    return;
  }
  box.innerHTML = `<h4 style="margin:6px 0 8px;">${name} (${d.items.length} real items)</h4>` + d.items.map(it => `
    <div class="menu-item">
      <div class="menu-meta">
        <div class="menu-name">${it.name}</div>
        <div class="menu-desc">₹${it.price} ${it.veg ? '• Veg' : ''}</div>
      </div>
      <button class="btn btn-green btn-sm" onclick='addCart(${JSON.stringify(restaurantId)},${JSON.stringify(name)},${JSON.stringify(it)})'>+ Add</button>
    </div>
  `).join("");
}
function addCart(restaurantId, restaurantName, item) {
  if (cart.restaurantId !== restaurantId) cart = { restaurantId, restaurantName, items: [] };
  cart.items.push({ ...item, qty: 1 });
  renderCart();
  showTab("cart");
}
function clearCart() { cart = { restaurantId: null, restaurantName: "", items: [] }; renderCart(); }
function renderCart() {
  const box = document.getElementById("cartOut");
  if (!cart.items.length) { box.innerHTML = '<div class="muted">Cart is empty.</div>'; return; }
  const total = cart.items.reduce((s, x) => s + Number(x.price) * x.qty, 0);
  box.innerHTML = `<b>${cart.restaurantName}</b>` + cart.items.map(x => `
    <div class="menu-item"><span>${x.name} x${x.qty}</span><b>₹${(x.price * x.qty).toFixed(2)}</b></div>
  `).join("") + `<div class="menu-item"><b>Total</b><b>₹${total.toFixed(2)}</b></div>`;
}
async function placeOrder() {
  const d = await api("/api/order", { cart, lat: activeAddr.lat, lng: activeAddr.lng });
  document.getElementById("orderOut").textContent = JSON.stringify(d, null, 2);
}

updateHeaderAddr();
loadAccounts();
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
                out.append({
                    "id": rid,
                    "name": str(info["name"]),
                    "rating": str(info.get("avgRating", "N/A")),
                    "cuisines": ", ".join(info.get("cuisines") or [])[:45],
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
                        out.append({"id": iid, "name": str(obj["name"]), "price": price, "veg": veg})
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
    status = f"Logged in ({sess.get('mobile') or sess.get('userid') or 'JSON'})" if sess else "Not logged in"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🟢 Open Swiggy Mini App", web_app=WebAppInfo(url=url))],
        [InlineKeyboardButton("🔵 Search Menu", callback_data="go_search"),
         InlineKeyboardButton("🔴 Clear Session", callback_data="go_logout")],
    ])
    await update.message.reply_text(f"Swiggy Pro Bot\nStatus: {status}\nURL: {url}", reply_markup=main_kb(cid))
    await update.message.reply_text("Quick Actions:", reply_markup=kb)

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
    rows = [[InlineKeyboardButton(f"🔵 {r['name']} (★{r['rating']})", callback_data=f"rest_{i}")] for i, r in enumerate(rests)]
    await update.message.reply_text(f"Results for '{q}':", reply_markup=InlineKeyboardMarkup(rows))
    return ConversationHandler.END

async def cb_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cid = str(q.message.chat_id)
    data = q.data or ""
    if data == "go_logout":
        clear_session(cid)
        await q.edit_message_text("🔴 Session cleared.")
        return
    if data == "go_search":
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
        await q.edit_message_text(f"{rest['name']} (Real Swiggy Menu):", reply_markup=InlineKeyboardMarkup(rows))
    elif data.startswith("add_"):
        idx = int(data.split("_")[1])
        rest = context.user_data["rest"]
        it = context.user_data["items"][idx]
        cart = user_carts.setdefault(cid, {"restaurantId": rest["id"], "restaurantName": rest["name"], "items": []})
        if cart["restaurantId"] != rest["id"]:
            cart.update({"restaurantId": rest["id"], "restaurantName": rest["name"], "items": []})
        cart["items"].append({**it, "qty": 1})
        await q.edit_message_text(f"🟢 Added {it['name']} (₹{it['price']}) to cart.")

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
"""

Path("bot.py").write_text(BOT_CODE.lstrip(), encoding="utf-8")
subprocess.run(["pkill", "-f", "python3 bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("UPDATED OK")
print(Path("bot.log").read_text(errors="ignore")[-500:])
