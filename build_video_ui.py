import os, subprocess, time
from pathlib import Path

Path("miniapp").mkdir(exist_ok=True)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Swiggy PRO — Mini App</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #0b0d12;
      --panel: #141821;
      --panel-2: #1b2130;
      --line: #273043;
      --text: #f3f6fb;
      --muted: #94a3b8;
      --orange: #fc8019;
      --green: #16a34a;
      --blue: #2563eb;
      --red: #dc2626;
    }
    * { box-sizing: border-box; font-family: Inter, system-ui, -apple-system, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); padding-bottom: 84px; }
    .app { max-width: 460px; margin: 0 auto; min-height: 100vh; background: var(--bg); }
    .top {
      position: sticky; top: 0; z-index: 30;
      display: flex; align-items: center; justify-content: space-between;
      padding: 12px 14px; background: #10141d; border-bottom: 1px solid var(--line);
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .logo {
      width: 32px; height: 32px; border-radius: 9px; background: var(--orange);
      color: #fff; font-weight: 900; display: grid; place-items: center;
    }
    .pro-pill {
      font-size: 10px; font-weight: 800; padding: 2px 6px; border-radius: 6px;
      background: rgba(252,128,25,.18); color: #ffb36b; margin-left: 6px;
    }
    .acct-chip {
      background: var(--panel-2); border: 1px solid var(--line); border-radius: 999px;
      padding: 6px 10px; font-size: 12px; font-weight: 700;
    }
    .sec { padding: 12px; }
    .card {
      background: var(--panel); border: 1px solid var(--line); border-radius: 14px;
      padding: 12px; margin-bottom: 10px;
    }
    .row { display: flex; gap: 8px; align-items: center; }
    .between { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    input, textarea, select {
      width: 100%; background: var(--panel-2); color: var(--text);
      border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; font-size: 13px;
    }
    textarea { min-height: 92px; font-family: ui-monospace, monospace; font-size: 12px; }
    .btn {
      border: none; border-radius: 10px; padding: 10px 12px; color: #fff;
      font-weight: 800; font-size: 13px; cursor: pointer;
    }
    .btn-green { background: var(--green); }
    .btn-blue { background: var(--blue); }
    .btn-red { background: var(--red); }
    .btn-orange { background: var(--orange); }
    .btn-sm { padding: 6px 10px; font-size: 11px; border-radius: 8px; }
    .seg { display: flex; gap: 6px; margin: 8px 0; }
    .seg button {
      flex: 1; background: var(--panel-2); color: var(--muted); border: 1px solid var(--line);
      border-radius: 9px; padding: 7px; font-size: 12px; font-weight: 700; cursor: pointer;
    }
    .seg button.active { background: var(--blue); color: #fff; border-color: var(--blue); }
    .tag { font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 999px; }
    .tag-fresh { background: rgba(22,163,74,.2); color: #4ade80; }
    .tag-used { background: rgba(220,38,38,.2); color: #f87171; }
    .list-item {
      background: var(--panel-2); border: 1px solid var(--line); border-radius: 12px;
      padding: 10px; margin-bottom: 8px;
    }
    .muted { color: var(--muted); font-size: 12px; }
    .hidden { display: none; }
    .sticky-cart {
      position: fixed; bottom: 58px; left: 50%; transform: translateX(-50%);
      width: calc(100% - 24px); max-width: 436px; z-index: 28;
      background: var(--green); color: #fff; border-radius: 12px; padding: 11px 14px;
      display: flex; justify-content: space-between; align-items: center; font-weight: 800; cursor: pointer;
    }
    .nav {
      position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
      width: 100%; max-width: 460px; height: 56px; background: #10141d;
      border-top: 1px solid var(--line); display: grid; grid-template-columns: repeat(5,1fr); z-index: 35;
    }
    .nav button {
      background: none; border: none; color: var(--muted); font-size: 11px; font-weight: 700;
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; cursor: pointer;
    }
    .nav button.active { color: var(--orange); }
    .modal-bg {
      position: fixed; inset: 0; background: rgba(0,0,0,.72); z-index: 50;
      display: none; align-items: flex-end; justify-content: center;
    }
    .modal-bg.open { display: flex; }
    .modal {
      width: 100%; max-width: 460px; background: var(--panel); border-top: 1px solid var(--line);
      border-radius: 18px 18px 0 0; padding: 14px; max-height: 82vh; overflow: auto;
    }
    .switch { position: relative; width: 42px; height: 24px; display: inline-block; }
    .switch input { opacity: 0; width: 0; height: 0; }
    .slider { position: absolute; inset: 0; background: #334155; border-radius: 999px; cursor: pointer; }
    .slider:before { content: ""; position: absolute; width: 18px; height: 18px; left: 3px; top: 3px; background: #fff; border-radius: 50%; transition: .2s; }
    input:checked + .slider { background: var(--green); }
    input:checked + .slider:before { transform: translateX(18px); }
    pre { background: #090b10; border: 1px solid var(--line); border-radius: 10px; padding: 10px; font-size: 11px; overflow: auto; max-height: 160px; }
  </style>
</head>
<body>
<div class="app">
  <div class="top">
    <div class="brand">
      <div class="logo">S</div>
      <div>
        <div style="font-weight:800;font-size:15px;">Swiggy <span class="pro-pill">PRO</span></div>
        <div class="muted" id="addrSub">Budh Vihar • 28.7385, 77.0822</div>
      </div>
    </div>
    <div class="acct-chip" id="topAcct">No Account</div>
  </div>

  <!-- ACCOUNTS -->
  <section id="tab-accounts" class="sec">
    <div class="card">
      <div class="between" style="margin-bottom:8px;">
        <b>Add Account</b>
        <div class="seg" style="margin:0;width:160px;">
          <button id="modeNumBtn" class="active" onclick="setAuthMode('num')">Number</button>
          <button id="modeJsonBtn" onclick="setAuthMode('json')">JSON</button>
        </div>
      </div>
      <div id="authNum">
        <input id="phone" maxlength="10" placeholder="10-digit mobile number" style="margin-bottom:8px;" />
        <button class="btn btn-green" style="width:100%;" onclick="sendOtp()">Send OTP</button>
        <div id="otpRow" class="hidden" style="margin-top:8px;">
          <input id="otp" maxlength="6" placeholder="Enter OTP" style="margin-bottom:8px;" />
          <button class="btn btn-blue" style="width:100%;" onclick="verifyOtp()">Verify & Save</button>
        </div>
      </div>
      <div id="authJson" class="hidden">
        <textarea id="jsonBox" placeholder='{"mobile":"9876543210","token":"...","tid":"...","sid":"..."}'></textarea>
        <div class="row" style="margin-top:8px;">
          <button class="btn btn-blue" style="flex:1;" onclick="loginJson()">Login Via JSON</button>
          <button class="btn btn-green btn-sm" onclick="exportJson()">Export</button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="between" style="margin-bottom:8px;">
        <b>Saved Accounts</b>
        <button class="btn btn-blue btn-sm" onclick="loadAccounts()">Refresh</button>
      </div>
      <input id="acctFilter" placeholder="Search account..." oninput="renderAccounts()" style="margin-bottom:8px;" />
      <div class="seg">
        <button class="active" data-f="all" onclick="setFilter('all',this)">All</button>
        <button data-f="fresh" onclick="setFilter('fresh',this)">Fresh</button>
        <button data-f="used" onclick="setFilter('used',this)">Used</button>
      </div>
      <div id="acctList"></div>
      <pre id="authLog">Ready.</pre>
    </div>
  </section>

  <!-- ADDRESS -->
  <section id="tab-address" class="sec hidden">
    <div class="card">
      <b>Add Delivery Address</b>
      <input id="addrLink" placeholder="Paste Swiggy/Google Maps address link" style="margin:8px 0;" />
      <button class="btn btn-blue" style="width:100%;margin-bottom:8px;" onclick="addAddrFromLink()">Add by Address Link</button>
      <div class="row">
        <input id="addrLabel" placeholder="Home / Office" />
        <input id="addrLat" placeholder="28.7385" />
        <input id="addrLng" placeholder="77.0822" />
      </div>
      <input id="addrText" placeholder="Full street address" style="margin-top:8px;" />
      <div class="row" style="margin-top:8px;">
        <button class="btn btn-green" style="flex:1;" onclick="saveAddr()">Save Address</button>
        <button class="btn btn-blue" onclick="useGps()">GPS</button>
      </div>
    </div>
    <div class="card">
      <div class="between" style="margin-bottom:8px;"><b>Saved Addresses</b><button class="btn btn-blue btn-sm" onclick="renderAddrs()">Refresh</button></div>
      <div id="addrList"></div>
    </div>
  </section>

  <!-- SEARCH & MENU -->
  <section id="tab-search" class="sec hidden">
    <div class="card">
      <div class="row">
        <input id="q" placeholder="Search restaurant (Bikanervala...)" />
        <button class="btn btn-orange" onclick="searchRest()">Go</button>
      </div>
      <div class="between" style="margin-top:8px;">
        <label class="row muted"><input id="vegOnly" type="checkbox" style="width:auto;margin:0;" onchange="renderMenu()" /> Veg only</label>
        <select id="sortMenu" style="width:auto;padding:6px 10px;" onchange="renderMenu()">
          <option value="default">Default</option>
          <option value="low">Price: Low to High</option>
        </select>
      </div>
    </div>
    <div id="restList"></div>
    <div id="menuCard" class="card hidden">
      <div class="between" style="margin-bottom:8px;">
        <div><b id="menuTitle">Menu</b><div class="muted" id="menuMeta"></div></div>
        <button class="btn btn-red btn-sm" onclick="closeMenu()">Close</button>
      </div>
      <div id="menuList"></div>
    </div>
  </section>

  <!-- CART -->
  <section id="tab-cart" class="sec hidden">
    <div class="card">
      <div class="between"><b>Cart & Checkout</b><button class="btn btn-red btn-sm" onclick="clearCart()">Clear</button></div>
      <div id="cartItems" style="margin-top:8px;" class="muted">Cart empty.</div>
      <input id="cookReq" placeholder="Add cooking request..." style="margin-top:8px;" />
    </div>
    <div class="card">
      <div class="between">
        <div><b>Apply Coupon</b><div class="muted" id="couponLabel">No coupon applied</div></div>
        <button class="btn btn-blue btn-sm" onclick="openModal('couponModal')">Coupons</button>
      </div>
      <div class="between" style="margin-top:10px;">
        <div><b>Random Receiver Details</b><div class="muted">Auto-fill alternate receiver</div></div>
        <label class="switch"><input id="randRecv" type="checkbox" /><span class="slider"></span></label>
      </div>
      <div class="between" style="margin-top:10px;">
        <div><b>Swiggy One</b><div class="muted">Included in your bill</div></div>
        <button class="btn btn-red btn-sm" id="oneBtn" onclick="toggleOne()">Remove</button>
      </div>
    </div>
    <div class="card">
      <b>Bill Details</b>
      <div class="between muted" style="margin-top:6px;"><span>Item Total</span><span id="bItems">₹0</span></div>
      <div class="between muted"><span>Swiggy One</span><span id="bOne">₹1</span></div>
      <div class="between muted"><span>Delivery Fee</span><span id="bDel">FREE</span></div>
      <div class="between" style="margin-top:6px;padding-top:6px;border-top:1px solid var(--line);"><b>To Pay</b><b id="bTotal">₹0</b></div>
    </div>
    <div class="card">
      <b>Payment Method</b>
      <div class="seg">
        <button class="active" onclick="pickPay('UPI / QR',this)">UPI / QR</button>
        <button onclick="pickPay('Card',this)">Card</button>
        <button onclick="pickPay('COD',this)">COD</button>
      </div>
      <button class="btn btn-green" style="width:100%;" onclick="placeOrder()">Place Order</button>
      <pre id="orderOut" style="margin-top:8px;">Ready.</pre>
    </div>
  </section>

  <!-- TOOLS -->
  <section id="tab-tools" class="sec hidden">
    <div class="card"><b>Bulk Order</b><div class="muted">Manage primary accounts at once</div><span class="tag tag-fresh">10 max</span></div>
    <div class="card"><b>Night Offer</b><div class="muted">11:00 PM – 6:00 AM</div><span class="tag tag-fresh">₹50 free cash</span></div>
    <div class="card"><b>Breakfast Offer</b><div class="muted">Closes before 2:00 AM</div><span class="tag tag-fresh">₹50 free cash</span></div>
  </section>

  <div class="sticky-cart hidden" id="floatingCart" onclick="showTab('cart')">
    <span id="floatText">0 items</span>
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

<!-- VARIANT MODAL -->
<div class="modal-bg" id="varModal" onclick="if(event.target===this)closeModal('varModal')">
  <div class="modal">
    <b id="varTitle">Choose Quantity</b>
    <div id="varOpts" style="margin:10px 0;"></div>
    <button class="btn btn-green" style="width:100%;" onclick="confirmVariant()">Add Item</button>
  </div>
</div>

<!-- COUPON MODAL -->
<div class="modal-bg" id="couponModal" onclick="if(event.target===this)closeModal('couponModal')">
  <div class="modal">
    <div class="between" style="margin-bottom:8px;"><b>Apply Coupon</b><button class="btn btn-red btn-sm" onclick="closeModal('couponModal')">X</button></div>
    <div id="couponList"></div>
  </div>
</div>

<script>
const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const chatId = String(tg?.initDataUnsafe?.user?.id || new URLSearchParams(location.search).get("chat_id") || "default");

let accounts = [], acctFilter = "all", pendingOtp = null;
let currentMenu = [], pendingItem = null, selectedPrice = 0, selectedLabel = "Regular";
let cart = { restaurantId: "", restaurantName: "", items: [] };
let swiggyOne = true, couponDisc = 0, payMethod = "UPI / QR";
let addrs = JSON.parse(localStorage.getItem("swiggy_addrs_v2") || '[{"label":"Home","text":"Budh Vihar Phase 1, Delhi","lat":"28.7385","lng":"77.0822","active":true}]');
const COUPONS = [
  { code: "PAYTHUPI", note: "Cashback on UPI", off: 20 },
  { code: "PAYTHNEW", note: "New user offer", off: 30 },
  { code: "SUPERMONEYUPI", note: "SuperMoney UPI", off: 25 },
  { code: "BHIMUPI", note: "BHIM UPI offer", off: 15 }
];

function showTab(t) {
  for (const k of ["accounts","address","search","cart","tools"]) {
    document.getElementById("tab-"+k).classList.toggle("hidden", k !== t);
  }
  document.querySelectorAll(".nav button").forEach(b => b.classList.toggle("active", b.dataset.t === t));
  document.getElementById("floatingCart").classList.toggle("hidden", t === "cart" || !cart.items.length);
  if (t === "cart") renderCart();
}
function openModal(id) { document.getElementById(id).classList.add("open"); }
function closeModal(id) { document.getElementById(id).classList.remove("open"); }
function setAuthMode(m) {
  document.getElementById("modeNumBtn").classList.toggle("active", m === "num");
  document.getElementById("modeJsonBtn").classList.toggle("active", m === "json");
  document.getElementById("authNum").classList.toggle("hidden", m !== "num");
  document.getElementById("authJson").classList.toggle("hidden", m !== "json");
}
function setFilter(f, el) {
  acctFilter = f;
  document.querySelectorAll("#tab-accounts .seg button").forEach(b => b.classList.remove("active"));
  el.classList.add("active");
  renderAccounts();
}
async function api(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat_id: chatId, ...(body || {}) }) });
  return r.json();
}
async function loadAccounts() {
  const d = await api("/api/accounts/list", {});
  accounts = d.accounts || [];
  const active = d.active_session;
  document.getElementById("topAcct").textContent = active ? (active.mobile || active.userid || "Active") : "No Account";
  renderAccounts();
}
function renderAccounts() {
  const q = (document.getElementById("acctFilter").value || "").toLowerCase();
  const rows = accounts.filter(a => {
    const st = (a.status || "fresh").toLowerCase();
    if (acctFilter !== "all" && st !== acctFilter) return false;
    return !q || String(a.label).toLowerCase().includes(q);
  });
  document.getElementById("acctList").innerHTML = rows.map(a => `
    <div class="list-item between">
      <div>
        <b>${a.label}</b> <span class="tag ${(a.status||'fresh')==='used'?'tag-used':'tag-fresh'}">${(a.status||'FRESH').toUpperCase()}</span>
        <div class="muted">${a.active ? "Active Session" : "Saved"}</div>
      </div>
      <div class="row">
        <button class="btn btn-green btn-sm" onclick="switchAcct('${a.id}')">Use</button>
        <button class="btn btn-blue btn-sm" onclick="markAcct('${a.id}','${(a.status||'fresh')==='fresh'?'used':'fresh'}')">Mark</button>
        <button class="btn btn-red btn-sm" onclick="delAcct('${a.id}')">Del</button>
      </div>
    </div>
  `).join("") || '<div class="muted">No accounts match.</div>';
}
async function sendOtp() {
  const d = await api("/api/otp/send", { phone: document.getElementById("phone").value.trim() });
  document.getElementById("authLog").textContent = JSON.stringify(d, null, 2);
  if (d.ok) { pendingOtp = d.pending; document.getElementById("otpRow").classList.remove("hidden"); }
}
async function verifyOtp() {
  const d = await api("/api/otp/verify", { pending: pendingOtp, otp: document.getElementById("otp").value.trim() });
  document.getElementById("authLog").textContent = JSON.stringify(d, null, 2);
  loadAccounts();
}
async function loginJson() {
  const d = await api("/api/session/json", { raw: document.getElementById("jsonBox").value });
  document.getElementById("authLog").textContent = JSON.stringify(d, null, 2);
  loadAccounts();
}
async function exportJson() {
  const d = await api("/api/session/export", {});
  document.getElementById("authLog").textContent = JSON.stringify(d, null, 2);
  if (d.ok && tg) tg.sendData(JSON.stringify({ action: "export_json", session: d.session }));
}
async function switchAcct(id) { await api("/api/accounts/switch", { account_id: id }); loadAccounts(); }
async function markAcct(id, status) { await api("/api/accounts/mark", { account_id: id, status }); loadAccounts(); }
async function delAcct(id) { await api("/api/accounts/delete", { account_id: id }); loadAccounts(); }

function activeAddr() { return addrs.find(a => a.active) || addrs[0]; }
function renderAddrs() {
  const a = activeAddr();
  document.getElementById("addrSub").textContent = `${a.label} • ${a.lat}, ${a.lng}`;
  localStorage.setItem("swiggy_addrs_v2", JSON.stringify(addrs));
  document.getElementById("addrList").innerHTML = addrs.map((x, i) => `
    <div class="list-item between">
      <div><b>${x.label}</b> ${x.active?'<span class="tag tag-fresh">ACTIVE</span>':''}<div class="muted">${x.text} (${x.lat}, ${x.lng})</div></div>
      <div class="row">
        <button class="btn btn-green btn-sm" onclick="pickAddr(${i})">Use</button>
        <button class="btn btn-red btn-sm" onclick="delAddr(${i})">Del</button>
      </div>
    </div>
  `).join("");
}
function saveAddr() {
  addrs.forEach(x => x.active = false);
  addrs.unshift({
    label: document.getElementById("addrLabel").value.trim() || "Saved",
    text: document.getElementById("addrText").value.trim() || "Delhi",
    lat: document.getElementById("addrLat").value.trim() || "28.7385",
    lng: document.getElementById("addrLng").value.trim() || "77.0822",
    active: true
  });
  renderAddrs();
}
function addAddrFromLink() {
  const raw = document.getElementById("addrLink").value.trim();
  const m = raw.match(/(-?\d+\.\d+)[,\s/]+(-?\d+\.\d+)/);
  document.getElementById("addrLat").value = m ? m[1] : "28.7385";
  document.getElementById("addrLng").value = m ? m[2] : "77.0822";
  document.getElementById("addrText").value = raw || "Linked Address";
  saveAddr();
}
function useGps() {
  navigator.geolocation?.getCurrentPosition(p => {
    document.getElementById("addrLat").value = p.coords.latitude.toFixed(4);
    document.getElementById("addrLng").value = p.coords.longitude.toFixed(4);
    saveAddr();
  });
}
function pickAddr(i) { addrs.forEach((x, idx) => x.active = idx === i); renderAddrs(); }
function delAddr(i) { if (addrs.length > 1) { addrs.splice(i, 1); if (!addrs.some(x => x.active)) addrs[0].active = true; renderAddrs(); } }

async function searchRest() {
  const a = activeAddr();
  const d = await api("/api/search", { query: document.getElementById("q").value.trim(), lat: a.lat, lng: a.lng });
  document.getElementById("restList").innerHTML = (d.results || []).map(r => `
    <div class="card between">
      <div><b>${r.name}</b><div class="muted">★ ${r.rating} • ${r.cuisines || "Swiggy Live"}</div></div>
      <button class="btn btn-blue btn-sm" onclick="loadMenu('${r.id}','${encodeURIComponent(r.name)}','${r.rating}')">Menu</button>
    </div>
  `).join("") || '<div class="card muted">No restaurants found.</div>';
}
async function loadMenu(id, encName, rating) {
  const a = activeAddr();
  const name = decodeURIComponent(encName);
  cart.restaurantId = id; cart.restaurantName = name;
  const d = await api("/api/menu", { restaurant_id: id, lat: a.lat, lng: a.lng });
  currentMenu = d.items || [];
  document.getElementById("menuTitle").textContent = name;
  document.getElementById("menuMeta").textContent = `★ ${rating} • ${currentMenu.length} live items`;
  document.getElementById("menuCard").classList.remove("hidden");
  renderMenu();
}
function closeMenu() { document.getElementById("menuCard").classList.add("hidden"); }
function renderMenu() {
  const vegOnly = document.getElementById("vegOnly").checked;
  const sort = document.getElementById("sortMenu").value;
  let list = currentMenu.filter(x => !vegOnly || x.veg);
  if (sort === "low") list = [...list].sort((a, b) => a.price - b.price);
  document.getElementById("menuList").innerHTML = list.map((it, i) => `
    <div class="list-item between">
      <div style="flex:1;">
        <b>${it.name}</b> <span class="tag ${it.veg?'tag-fresh':'tag-used'}">${it.veg?'VEG':'NON-VEG'}</span>
        <div class="muted">₹${it.price}</div>
      </div>
      <button class="btn btn-green btn-sm" onclick="openVariant(${i})">ADD</button>
    </div>
  `).join("") || '<div class="muted">No items.</div>';
}
function openVariant(idx) {
  pendingItem = currentMenu[idx];
  const base = Number(pendingItem.price || 100);
  const opts = [
    { label: "Regular", price: base },
    { label: "Medium (+25%)", price: +(base * 1.25).toFixed(2) },
    { label: "Large (+50%)", price: +(base * 1.5).toFixed(2) }
  ];
  selectedLabel = opts[0].label; selectedPrice = opts[0].price;
  document.getElementById("varTitle").textContent = pendingItem.name;
  document.getElementById("varOpts").innerHTML = opts.map((o, i) => `
    <div class="list-item between" onclick="selOpt('${o.label}',${o.price},this)" style="cursor:pointer;border-color:${i===0?'var(--green)':'var(--line)'}">
      <span>${o.label}</span><b>₹${o.price}</b>
    </div>
  `).join("");
  openModal("varModal");
}
function selOpt(label, price, el) {
  selectedLabel = label; selectedPrice = price;
  document.querySelectorAll("#varOpts .list-item").forEach(x => x.style.borderColor = "var(--line)");
  el.style.borderColor = "var(--green)";
}
function confirmVariant() {
  if (!pendingItem) return;
  cart.items.push({ id: pendingItem.id, name: `${pendingItem.name} (${selectedLabel})`, price: selectedPrice, qty: 1 });
  closeModal("varModal");
  updateFloat();
}
function updateFloat() {
  const n = cart.items.reduce((s, x) => s + x.qty, 0);
  const tot = cart.items.reduce((s, x) => s + x.price * x.qty, 0);
  document.getElementById("floatText").textContent = `${n} items • ₹${tot.toFixed(0)}`;
  document.getElementById("floatingCart").classList.toggle("hidden", !n);
}
function toggleOne() { swiggyOne = !swiggyOne; document.getElementById("oneBtn").textContent = swiggyOne ? "Remove" : "Add ₹1"; renderCart(); }
function pickPay(m, el) { payMethod = m; document.querySelectorAll("#tab-cart .seg button").forEach(b => b.classList.remove("active")); el.classList.add("active"); }
function clearCart() { cart.items = []; couponDisc = 0; updateFloat(); renderCart(); }
function renderCart() {
  const box = document.getElementById("cartItems");
  if (!cart.items.length) { box.innerHTML = '<div class="muted">Cart empty.</div>'; }
  else {
    box.innerHTML = `<b>${cart.restaurantName || "Restaurant"}</b>` + cart.items.map((x, i) => `
      <div class="list-item between">
        <span>${x.name} x${x.qty}</span>
        <div class="row"><b>₹${(x.price*x.qty).toFixed(0)}</b><button class="btn btn-red btn-sm" onclick="cart.items.splice(${i},1);updateFloat();renderCart();">x</button></div>
      </div>
    `).join("");
  }
  const itemsTot = cart.items.reduce((s, x) => s + x.price * x.qty, 0);
  const oneFee = cart.items.length && swiggyOne ? 1 : 0;
  const total = Math.max(0, itemsTot + oneFee - couponDisc);
  document.getElementById("bItems").textContent = `₹${itemsTot.toFixed(0)}`;
  document.getElementById("bOne").textContent = `₹${oneFee}`;
  document.getElementById("bTotal").textContent = `₹${total.toFixed(0)}`;
}
async function placeOrder() {
  const a = activeAddr();
  const d = await api("/api/order", { cart, lat: a.lat, lng: a.lng, payment_method: payMethod, note: document.getElementById("cookReq").value });
  document.getElementById("orderOut").textContent = JSON.stringify(d, null, 2);
}
document.getElementById("couponList").innerHTML = COUPONS.map(c => `
  <div class="list-item between">
    <div><b>${c.code}</b><div class="muted">${c.note} • Save ₹${c.off}</div></div>
    <button class="btn btn-green btn-sm" onclick="couponDisc=${c.off};document.getElementById('couponLabel').textContent='${c.code} (-₹${c.off})';closeModal('couponModal');renderCart();">Apply</button>
  </div>
`).join("");

renderAddrs();
loadAccounts();
</script>
</body>
</html>
"""
Path("miniapp/index.html").write_text(HTML.lstrip(), encoding="utf-8")

bot_path = Path("bot.py")
code = bot_path.read_text(encoding="utf-8")
if "/api/accounts/mark" not in code:
    hook = '    web_app.router.add_post("/api/accounts/delete", acct_del_h)'
    handler = '''    async def acct_mark_h(req):
        b = await req.json()
        st = _load_store(b.get("chat_id", "default"))
        aid = str(b.get("account_id", ""))
        status = "used" if str(b.get("status", "")).lower() == "used" else "fresh"
        if aid in st["accounts"]:
            st["accounts"][aid]["status"] = status
            _save_store(b.get("chat_id", "default"), st)
            return web.json_response({"ok": True, "status": status})
        return web.json_response({"ok": False, "msg": "Account not found"})
'''
    code = code.replace('    async def acct_list_h(req):', handler + '\n    async def acct_list_h(req):')
    code = code.replace(hook, hook + '\n    web_app.router.add_post("/api/accounts/mark", acct_mark_h)')
    code = code.replace(
        '"status": "used" if k != st.get("active") else "fresh"',
        'v.get("status") or ("active" if k == st.get("active") else "fresh")',
    )
    bot_path.write_text(code, encoding="utf-8")

subprocess.run(["pkill", "-9", "-f", "bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("BUILT OK")
print(Path("bot.log").read_text(errors="ignore")[-400:])
