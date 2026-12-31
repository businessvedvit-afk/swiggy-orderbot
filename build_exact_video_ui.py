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
old_rest = '''                out.append({
                    "id": rid,
                    "name": str(info["name"]),
                    "rating": str(info.get("avgRating", "N/A")),
                    "cuisines": ", ".join(info.get("cuisines") or [])[:45],
                })'''
new_rest = '''                sla_obj = info.get("sla") if isinstance(info.get("sla"), dict) else {}
                out.append({
                    "id": rid,
                    "name": str(info["name"]),
                    "rating": str(info.get("avgRating", "N/A")),
                    "area": str(info.get("areaName") or info.get("locality") or ""),
                    "sla": str(sla_obj.get("slaString") or ""),
                    "imageId": str(info.get("cloudinaryImageId") or ""),
                    "cuisines": ", ".join(info.get("cuisines") or [])[:55],
                })'''
if old_rest in code:
    code = code.replace(old_rest, new_rest, 1)

# Add imageId & desc to menu items
old_menu = '''                        out.append({"id": iid, "name": str(obj["name"]), "price": price, "veg": veg})'''
new_menu = '''                        out.append({
                            "id": iid,
                            "name": str(obj["name"]),
                            "price": price,
                            "veg": veg,
                            "imageId": str(obj.get("imageId") or ""),
                            "desc": str(obj.get("description") or ""),
                        })'''
if old_menu in code:
    code = code.replace(old_menu, new_menu, 1)

bot_path.write_text(code, encoding="utf-8")
subprocess.run(["pkill", "-9", "-f", "bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("EXACT VIDEO UI BUILT")
print(Path("bot.log").read_text(errors="ignore")[-400:])
