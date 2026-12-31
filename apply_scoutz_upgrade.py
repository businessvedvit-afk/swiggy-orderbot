from pathlib import Path
import re, time

# --- 1. Backup ---
stamp = str(int(time.time()))
bot_path = Path("bot.py")
mini_dir = Path("miniapp")
mini_dir.mkdir(parents=True, exist_ok=True)
html_path = mini_dir / "index.html"

if bot_path.exists():
    Path(f"bot.py.bak_full_{stamp}").write_bytes(bot_path.read_bytes())
if html_path.exists():
    Path(f"miniapp/index.html.bak_full_{stamp}").write_bytes(html_path.read_bytes())

# --- 2. Upgrade miniapp/index.html (White/Black theme, SVG nav, JSON login, 7km rule, unlimited fee) ---
HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Scoutz Foodie Bot</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root[data-theme="dark"] {
      --bg: #090b16;
      --surface: #111528;
      --card: #161b33;
      --card-2: #1d2342;
      --border: #2a325c;
      --text: #f4f6ff;
      --muted: #9aa4cb;
      --accent: #38bdf8;
      --accent-2: #818cf8;
      --green: #10b981;
      --amber: #f59e0b;
      --danger: #ef4444;
      --nav-bg: rgba(9, 11, 22, 0.96);
    }
    :root[data-theme="light"] {
      --bg: #f6f7fb;
      --surface: #ffffff;
      --card: #ffffff;
      --card-2: #f1f4fa;
      --border: #dde3f0;
      --text: #0f172a;
      --muted: #5b6682;
      --accent: #0284c7;
      --accent-2: #4f46e5;
      --green: #059669;
      --amber: #d97706;
      --danger: #dc2626;
      --nav-bg: rgba(255, 255, 255, 0.96);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { background: var(--bg); color: var(--text); min-height: 100vh; padding-bottom: 132px; transition: background .2s, color .2s; }
    .topbar {
      position: sticky; top: 0; z-index: 30;
      background: var(--nav-bg); backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 11px 14px; display: flex; align-items: center; justify-content: space-between; gap: 8px;
    }
    .brand { display: flex; align-items: center; gap: 9px; font-weight: 800; font-size: 16px; letter-spacing: -.01em; }
    .brand-badge {
      width: 30px; height: 30px; border-radius: 10px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      display: grid; place-items: center; color: #fff; font-weight: 900; font-size: 13px;
    }
    .top-actions { display: flex; align-items: center; gap: 6px; }
    .chip {
      background: var(--card-2); border: 1px solid var(--border); color: var(--text);
      padding: 6px 10px; border-radius: 999px; font-size: 11px; font-weight: 700; cursor: pointer;
      display: inline-flex; align-items: center; gap: 5px;
    }
    .wrap { padding: 12px; display: flex; flex-direction: column; gap: 10px; max-width: 680px; margin: 0 auto; }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 14px;
      box-shadow: 0 6px 24px rgba(0,0,0,.06);
    }
    .title { font-size: 14px; font-weight: 800; margin-bottom: 4px; display: flex; align-items: center; justify-content: space-between; }
    .muted { font-size: 12px; color: var(--muted); line-height: 1.45; }
    .row { display: flex; gap: 8px; margin-top: 9px; flex-wrap: wrap; }
    input, textarea, select {
      flex: 1; min-width: 120px;
      background: var(--surface); border: 1px solid var(--border); color: var(--text);
      border-radius: 11px; padding: 10px 12px; font-size: 13px; outline: none;
    }
    textarea { min-height: 110px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; resize: vertical; }
    .btn {
      background: var(--accent); color: #fff; border: none; border-radius: 11px;
      padding: 10px 14px; font-size: 12px; font-weight: 800; cursor: pointer;
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    }
    .btn.secondary { background: var(--card-2); color: var(--text); border: 1px solid var(--border); }
    .btn.green { background: var(--green); color: #fff; }
    .btn.danger { background: var(--danger); color: #fff; }
    .tag { font-size: 10px; font-weight: 800; padding: 3px 8px; border-radius: 999px; background: var(--card-2); border: 1px solid var(--border); }
    .tag.ok { color: var(--green); border-color: color-mix(in srgb, var(--green) 45%, transparent); }
    .tag.warn { color: var(--amber); border-color: color-mix(in srgb, var(--amber) 45%, transparent); }
    .list-item {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 10px; border-radius: 12px; background: var(--card-2); border: 1px solid var(--border); margin-top: 8px;
    }
    .bill-row { display: flex; justify-content: space-between; align-items: center; font-size: 13px; padding: 5px 0; }
    .bill-row.total { border-top: 1px dashed var(--border); margin-top: 6px; padding-top: 10px; font-weight: 900; font-size: 15px; }
    .pay-bar {
      position: fixed; left: 0; right: 0; bottom: 62px; z-index: 35;
      background: var(--nav-bg); backdrop-filter: blur(12px);
      border-top: 1px solid var(--border); padding: 10px 14px;
      display: none; align-items: center; justify-content: space-between; gap: 10px;
    }
    .nav {
      position: fixed; left: 0; right: 0; bottom: 0; height: 62px; z-index: 40;
      background: var(--nav-bg); backdrop-filter: blur(12px);
      border-top: 1px solid var(--border); display: grid; grid-template-columns: repeat(6, 1fr);
    }
    .nav button {
      background: none; border: none; color: var(--muted); font-size: 10px; font-weight: 700;
      cursor: pointer; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
    }
    .nav button svg { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 1.9; stroke-linecap: round; stroke-linejoin: round; }
    .nav button.active { color: var(--accent); }
    .hidden { display: none !important; }
    .toast {
      position: fixed; top: 60px; right: 14px; z-index: 60;
      background: var(--card); border: 1px solid var(--accent); color: var(--text);
      padding: 9px 13px; border-radius: 12px; font-size: 12px; font-weight: 700;
      box-shadow: 0 10px 30px rgba(0,0,0,.22); opacity: 0; transform: translateY(-6px); transition: .2s;
      pointer-events: none;
    }
    .toast.show { opacity: 1; transform: translateY(0); }
    pre.json-box {
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
      padding: 10px; font-size: 11px; overflow: auto; max-height: 220px; margin-top: 8px;
    }
  </style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <div class="brand-badge">SF</div>
      <div>
        <div>Scoutz Foodie</div>
        <div class="muted" style="font-size:10px;" id="ruleSub">Swiggy One free ≤ 7 km • Unlimited fee</div>
      </div>
    </div>
    <div class="top-actions">
      <button class="chip" id="themeBtn" onclick="toggleTheme()">🌙 Dark</button>
      <button class="chip" id="accChip" onclick="switchTab('accounts')">No Account</button>
    </div>
  </div>

  <div class="toast" id="toastBox"></div>

  <div class="wrap">
    <!-- ADDRESS (default active) -->
    <section id="tab-address" class="tab-panel">
      <div class="card">
        <div class="title">
          <span>Delivery Address</span>
          <span class="tag" id="distBadge">No km set</span>
        </div>
        <div class="muted" id="addrSummary">Koi address add nahi hai. Distance ≤ 7 km hone par hi Swiggy One free delivery milegi.</div>
        <div class="row">
          <input id="addrLabel" placeholder="Label (Home / Office / Hostel)" />
          <input id="addrKm" type="number" step="0.1" min="0" placeholder="Distance km (e.g. 5.2)" style="max-width:165px" />
        </div>
        <div class="row"><input id="addrLine" placeholder="Full street address, landmark, pincode" /></div>
        <div class="row">
          <button class="btn" onclick="saveAddress()">Save &amp; Select Address</button>
          <button class="btn secondary" onclick="clearAddresses()">Clear All</button>
        </div>
        <div id="addrList"></div>
      </div>
    </section>

    <!-- ACCOUNTS + JSON LOGIN -->
    <section id="tab-accounts" class="tab-panel hidden">
      <div class="card">
        <div class="title">
          <span>Phone / OTP Account Link</span>
          <span class="tag" id="accTypeTag">Guest</span>
        </div>
        <div class="muted" id="accStatus">No account linked.</div>
        <div class="row">
          <input id="phoneInput" placeholder="+91 98XXXXXXXX" />
          <input id="otpInput" placeholder="OTP (optional)" style="max-width:130px" />
          <button class="btn" onclick="linkPhoneAccount()">Link</button>
        </div>
        <div id="accList"></div>
      </div>

      <div class="card">
        <div class="title">
          <span>JSON Session Login / Import / Export</span>
          <span class="tag ok">Session JSON</span>
        </div>
        <div class="muted">Paste session JSON (token, cookies, phone, orders_count) to login directly or export current session.</div>
        <div class="row">
          <textarea id="jsonSessionInput" placeholder='{"phone":"+919876543210","token":"sess_xxx","orders_count":0}'></textarea>
        </div>
        <div class="row">
          <button class="btn green" onclick="loginWithJson()">Login with JSON</button>
          <button class="btn secondary" onclick="exportSessionJson()">Export JSON</button>
          <button class="btn secondary" onclick="copySessionJson()">Copy</button>
          <button class="btn danger" onclick="logoutSession()">Logout</button>
        </div>
        <pre class="json-box" id="jsonPreview">{}</pre>
      </div>
    </section>

    <!-- SEARCH -->
    <section id="tab-search" class="tab-panel hidden">
      <div class="card">
        <div class="title"><span>Search &amp; Group Cart</span></div>
        <div class="row">
          <input id="searchInput" placeholder="Search outlets or dishes (e.g. Biryani, Pizza, Cafe)" oninput="renderCatalog()" />
          <button class="btn secondary" onclick="importGroupCart()">Import Link</button>
        </div>
        <div class="row">
          <input id="groupCartUrl" placeholder="Paste Swiggy / Blinkit group cart link..." />
        </div>
        <div id="catalogList"></div>
      </div>

      <div class="card">
        <div class="title"><span>Add Custom Item</span></div>
        <div class="row">
          <input id="customName" placeholder="Item name" />
          <input id="customPrice" type="number" step="0.01" min="0" placeholder="Price ₹" style="max-width:120px" />
          <button class="btn" onclick="addCustomItem()">Add</button>
        </div>
      </div>
    </section>

    <!-- CART -->
    <section id="tab-cart" class="tab-panel hidden">
      <div class="card" id="cartEmpty">
        <div class="title">Cart is empty</div>
        <div class="muted">Pehle Address ya Search tab se items add karo. Fake prefilled cart disabled hai.</div>
      </div>

      <div class="card hidden" id="cartBox">
        <div class="title">
          <span>Your Order</span>
          <button class="chip" onclick="clearCart()">Clear Cart</button>
        </div>
        <div id="cartItems"></div>
        <div class="list-item">
          <div>
            <div style="font-size:13px;font-weight:800;">Swiggy One Free Delivery</div>
            <div class="muted" id="oneRuleText">Sirf ≤ 7 km distance par free delivery</div>
          </div>
          <input type="checkbox" id="oneCheckbox" onchange="updateBilling()" style="flex:0 0 auto;width:20px;height:20px;" />
        </div>
        <div class="row" style="align-items:center;">
          <span class="muted" style="font-weight:700;">Order Fee (Unlimited)</span>
          <input id="orderFeeInput" type="number" min="0" step="1" placeholder="0" oninput="updateBilling()" />
        </div>
        <div class="row">
          <input id="couponInput" placeholder="Coupon code (e.g. TRYNEW, SCOUTZ50)" />
          <button class="btn secondary" onclick="applyCoupon()">Apply</button>
        </div>
      </div>

      <div class="card hidden" id="billBox">
        <div class="title"><span>Bill Details</span></div>
        <div class="bill-row"><span>Item Total</span><span id="billItem">₹0.00</span></div>
        <div class="bill-row"><span>Delivery Fee <small class="muted" id="billDist"></small></span><span id="billDel">₹0</span></div>
        <div class="bill-row"><span>Swiggy One Plan</span><span id="billOne">₹0</span></div>
        <div class="bill-row"><span>Coupon Discount</span><span id="billDisc">-₹0</span></div>
        <div class="bill-row"><span>Order Fee (Unlimited)</span><span id="billFee">₹0</span></div>
        <div class="bill-row total"><span>To Pay</span><span id="billTotal">₹0</span></div>
      </div>
    </section>

    <!-- ORDERS -->
    <section id="tab-orders" class="tab-panel hidden">
      <div class="card">
        <div class="title"><span>Orders History</span><button class="chip" onclick="refreshState()">Sync</button></div>
        <div class="muted" id="ordersEmpty">Abhi tak koi order place nahi hua.</div>
        <div id="ordersList"></div>
      </div>
    </section>

    <!-- TOOLS -->
    <section id="tab-tools" class="tab-panel hidden">
      <div class="card">
        <div class="title"><span>Developer &amp; Session Tools</span></div>
        <div class="row">
          <button class="btn" onclick="refreshState()">Reload /api/state</button>
          <button class="btn secondary" onclick="hardReloadWebView()">Force Cache Bust</button>
          <button class="btn secondary" onclick="toggleTheme()">Switch White / Black</button>
        </div>
        <pre class="json-box" id="stateDump">{}</pre>
      </div>
    </section>
  </div>

  <div class="pay-bar" id="payBar">
    <div>
      <div class="muted" style="font-size:10px;font-weight:800;">PAY USING UPI</div>
      <div id="payTotal" style="font-size:18px;font-weight:900;">₹0</div>
    </div>
    <button class="btn green" onclick="placeOrder()">Place Order</button>
  </div>

  <nav class="nav" id="bottomNav">
    <button data-tab="accounts">
      <svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 20c0-3.5 3.6-6 8-6s8 2.5 8 6"/></svg>
      <span>Accounts</span>
    </button>
    <button data-tab="address" class="active">
      <svg viewBox="0 0 24 24"><path d="M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>
      <span>Address</span>
    </button>
    <button data-tab="search">
      <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
      <span>Search</span>
    </button>
    <button data-tab="cart">
      <svg viewBox="0 0 24 24"><circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h8.8a2 2 0 0 0 2-1.5L22 7H6"/></svg>
      <span>Cart</span>
    </button>
    <button data-tab="orders">
      <svg viewBox="0 0 24 24"><rect x="5" y="4" width="14" height="16" rx="2"/><path d="M9 9h6M9 13h6M9 17h4"/></svg>
      <span>Orders</span>
    </button>
    <button data-tab="tools">
      <svg viewBox="0 0 24 24"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>
      <span>Tools</span>
    </button>
  </nav>

  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    if (tg) { tg.ready(); tg.expand(); }

    const CATALOG = [
      { id: 'c1', name: 'Paneer Tikka Bowl', outlet: 'Urban Kitchen', price: 199 },
      { id: 'c2', name: 'Veg Dum Biryani', outlet: 'Royal Handi', price: 249 },
      { id: 'c3', name: 'Cold Coffee + Fries', outlet: 'Cafe Scoutz', price: 149 },
      { id: 'c4', name: 'Classic Margherita', outlet: 'Oven Craft', price: 229 }
    ];

    let CURRENT_TAB = 'address';
    let STATE = {
      accounts: [], active_account: null, session: null,
      addresses: [], selected_address_id: null,
      cart: [], orders: [], distance_km: null,
      swiggy_one: false, order_fee: 0, discount: 0, coupon: null,
      quote: { item_total: 0, delivery_fee: 0, swiggy_one_fee: 0, order_fee: 0, total: 0, free_delivery_eligible: false }
    };

    function applyTheme(t) {
      document.documentElement.setAttribute('data-theme', t);
      localStorage.setItem('scoutz_theme', t);
      document.getElementById('themeBtn').textContent = t === 'dark' ? '☀️ White' : '🌙 Black';
    }
    function toggleTheme() {
      const cur = document.documentElement.getAttribute('data-theme') || 'dark';
      applyTheme(cur === 'dark' ? 'light' : 'dark');
    }
    applyTheme(localStorage.getItem('scoutz_theme') || (tg && tg.colorScheme === 'light' ? 'light' : 'dark'));

    function toast(msg) {
      const el = document.getElementById('toastBox');
      el.textContent = msg;
      el.classList.add('show');
      clearTimeout(window._tTimer);
      window._tTimer = setTimeout(() => el.classList.remove('show'), 2200);
    }

    function switchTab(tab) {
      CURRENT_TAB = tab;
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
      const el = document.getElementById('tab-' + tab);
      if (el) el.classList.remove('hidden');
      document.querySelectorAll('#bottomNav button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
      render();
    }

    document.getElementById('bottomNav').addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-tab]');
      if (!btn) return;
      e.preventDefault();
      switchTab(btn.dataset.tab);
    });

    async function api(path, payload = null) {
      const opts = payload
        ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), cache: 'no-store' }
        : { cache: 'no-store' };
      const res = await fetch(path, opts);
      return await res.json();
    }

    async function refreshState() {
      try {
        const d = await api('/api/state');
        if (d && typeof d === 'object') STATE = d;
      } catch (_) {}
      render();
    }

    async function saveAddress() {
      const label = document.getElementById('addrLabel').value.trim() || 'Home';
      const line = document.getElementById('addrLine').value.trim();
      const kmRaw = document.getElementById('addrKm').value;
      const distance_km = kmRaw === '' ? null : Math.max(0, Number(kmRaw));
      if (!line) return toast('Address line daalo');
      const d = await api('/api/address', { label, line, distance_km });
      if (d.ok) { STATE = d.state; document.getElementById('addrLine').value = ''; toast('Address saved'); switchTab('cart'); }
    }

    async function selectAddress(id) {
      const d = await api('/api/address/select', { id });
      if (d.ok) { STATE = d.state; toast('Address selected'); render(); }
    }

    async function clearAddresses() {
      const d = await api('/api/address/clear', {});
      if (d.ok) { STATE = d.state; toast('Addresses cleared'); render(); }
    }

    async function linkPhoneAccount() {
      const phone = document.getElementById('phoneInput').value.trim();
      const otp = document.getElementById('otpInput').value.trim();
      if (!phone) return toast('Phone number daalo');
      const d = await api('/api/account', { phone, otp });
      if (d.ok) { STATE = d.state; document.getElementById('phoneInput').value = ''; document.getElementById('otpInput').value = ''; toast('Account linked'); render(); }
    }

    async function loginWithJson() {
      const raw = document.getElementById('jsonSessionInput').value.trim();
      if (!raw) return toast('Session JSON paste karo');
      let parsed;
      try { parsed = JSON.parse(raw); } catch (_) { return toast('Invalid JSON format'); }
      const d = await api('/api/session/import', { session: parsed });
      if (d.ok) { STATE = d.state; toast('JSON session login successful'); render(); }
      else toast(d.error || 'JSON login failed');
    }

    async function exportSessionJson() {
      const d = await api('/api/session/json');
      const txt = JSON.stringify(d.session || STATE.session || {}, null, 2);
      document.getElementById('jsonSessionInput').value = txt;
      document.getElementById('jsonPreview').textContent = txt;
      toast('Session JSON exported');
    }

    async function copySessionJson() {
      const txt = document.getElementById('jsonPreview').textContent || '{}';
      try { await navigator.clipboard.writeText(txt); toast('JSON copied'); } catch (_) { toast('Copy not supported'); }
    }

    async function logoutSession() {
      const d = await api('/api/session/logout', {});
      if (d.ok) { STATE = d.state; toast('Logged out'); render(); }
    }

    function renderCatalog() {
      const q = (document.getElementById('searchInput').value || '').toLowerCase();
      const items = CATALOG.filter(i => i.name.toLowerCase().includes(q) || i.outlet.toLowerCase().includes(q));
      document.getElementById('catalogList').innerHTML = items.map(i => `
        <div class="list-item">
          <div>
            <div style="font-size:13px;font-weight:800;">${i.name}</div>
            <div class="muted">${i.outlet} • ₹${i.price}</div>
          </div>
          <button class="btn" onclick='addCatalogItem(${JSON.stringify(i)})'>+ Add</button>
        </div>
      `).join('');
    }

    async function addCatalogItem(item) {
      const next = [...(STATE.cart || []), { ...item, qty: 1 }];
      const d = await api('/api/cart', { cart: next });
      if (d.ok) { STATE = d.state; toast(item.name + ' added'); switchTab('cart'); }
    }

    async function addCustomItem() {
      const name = document.getElementById('customName').value.trim();
      const price = Number(document.getElementById('customPrice').value || 0);
      if (!name || price <= 0) return toast('Name & valid price daalo');
      await addCatalogItem({ id: 'custom_' + Date.now(), name, outlet: 'Custom', price });
      document.getElementById('customName').value = '';
      document.getElementById('customPrice').value = '';
    }

    async function importGroupCart() {
      const url = document.getElementById('groupCartUrl').value.trim();
      if (!url) return toast('Group cart URL daalo');
      toast('Group cart link saved');
    }

    async function updateBilling() {
      const swiggy_one = document.getElementById('oneCheckbox').checked;
      const order_fee = Math.max(0, Number(document.getElementById('orderFeeInput').value || 0));
      const d = await api('/api/cart', { swiggy_one, order_fee });
      if (d.ok) { STATE = d.state; render(); }
    }

    async function applyCoupon() {
      const code = (document.getElementById('couponInput').value || '').trim().toUpperCase();
      if (!code) return toast('Coupon code daalo');
      const discount = code === 'SCOUTZ50' ? 50 : 30;
      const d = await api('/api/cart', { coupon: code, discount });
      if (d.ok) { STATE = d.state; toast(code + ' applied'); render(); }
    }

    async function removeCartItem(idx) {
      const next = (STATE.cart || []).filter((_, i) => i !== idx);
      const d = await api('/api/cart', { cart: next });
      if (d.ok) { STATE = d.state; render(); }
    }

    async function clearCart() {
      const d = await api('/api/cart', { cart: [], discount: 0, coupon: null, order_fee: 0 });
      if (d.ok) { STATE = d.state; render(); }
    }

    async function placeOrder() {
      const d = await api('/api/order', { payment_method: 'UPI / QR' });
      if (d.ok) {
        toast('Order placed: ' + d.order.id);
        await refreshState();
        switchTab('orders');
      } else toast(d.error || 'Order failed');
    }

    function hardReloadWebView() {
      const u = new URL(window.location.href);
      u.searchParams.set('v', Date.now());
      window.location.replace(u.toString());
    }

    function render() {
      const addrs = STATE.addresses || [];
      const activeAddr = addrs.find(a => a.id === STATE.selected_address_id) || addrs[addrs.length - 1];
      const km = activeAddr && activeAddr.distance_km != null ? Number(activeAddr.distance_km) : STATE.distance_km;

      document.getElementById('distBadge').textContent = km == null ? 'No km set' : `${km.toFixed(1)} km`;
      document.getElementById('addrSummary').textContent = activeAddr
        ? `${activeAddr.label}: ${activeAddr.line} (${km == null ? 'km unknown' : km.toFixed(1) + ' km'})`
        : 'Koi address add nahi hai. Distance ≤ 7 km hone par hi Swiggy One free delivery milegi.';
      document.getElementById('addrList').innerHTML = addrs.map(a => `
        <div class="list-item">
          <div>
            <div style="font-size:13px;font-weight:800;">${a.label} ${a.id === STATE.selected_address_id ? '<span class="tag ok">Active</span>' : ''}</div>
            <div class="muted">${a.line} • ${a.distance_km == null ? 'N/A' : a.distance_km + ' km'}</div>
          </div>
          <button class="btn secondary" onclick="selectAddress('${a.id}')">Use</button>
        </div>
      `).join('');

      document.getElementById('accChip').textContent = STATE.active_account || 'No Account';
      document.getElementById('accStatus').textContent = STATE.active_account ? `Active: ${STATE.active_account}` : 'No account linked.';
      const ordersCount = (STATE.orders || []).length;
      document.getElementById('accTypeTag').textContent = STATE.active_account ? (ordersCount ? 'Registered' : 'New (0 orders)') : 'Guest';
      document.getElementById('accList').innerHTML = (STATE.accounts || []).map(acc => `
        <div class="list-item"><span style="font-size:13px;font-weight:700;">${acc}</span><span class="tag ok">Linked</span></div>
      `).join('');

      const sessObj = STATE.session || { active_account: STATE.active_account, accounts: STATE.accounts, orders_count: ordersCount };
      document.getElementById('jsonPreview').textContent = JSON.stringify(sessObj, null, 2);

      const cart = STATE.cart || [];
      const hasCart = cart.length > 0;
      document.getElementById('cartEmpty').classList.toggle('hidden', hasCart);
      document.getElementById('cartBox').classList.toggle('hidden', !hasCart);
      document.getElementById('billBox').classList.toggle('hidden', !hasCart);
      document.getElementById('payBar').style.display = (CURRENT_TAB === 'cart' && hasCart) ? 'flex' : 'none';

      document.getElementById('cartItems').innerHTML = cart.map((it, idx) => `
        <div class="list-item">
          <div><div style="font-size:13px;font-weight:800;">${it.name} × ${it.qty || 1}</div><div class="muted">₹${((it.price || 0) * (it.qty || 1)).toFixed(2)}</div></div>
          <button class="btn danger" onclick="removeCartItem(${idx})">×</button>
        </div>
      `).join('');

      document.getElementById('oneCheckbox').checked = !!STATE.swiggy_one;
      if (document.activeElement !== document.getElementById('orderFeeInput')) {
        document.getElementById('orderFeeInput').value = STATE.order_fee || 0;
      }

      const q = STATE.quote || {};
      const eligible = !!q.free_delivery_eligible;
      document.getElementById('oneRuleText').textContent = km == null
        ? 'Address distance set karo (≤ 7 km = FREE)'
        : (km <= 7 ? `Eligible (${km.toFixed(1)} km ≤ 7 km) — FREE delivery` : `Not eligible (${km.toFixed(1)} km > 7 km) — normal fee`);
      document.getElementById('billItem').textContent = `₹${Number(q.item_total || 0).toFixed(2)}`;
      document.getElementById('billDist').textContent = km == null ? '(no km)' : `(${km.toFixed(1)} km)`;
      document.getElementById('billDel').innerHTML = eligible
        ? `<s class="muted" style="margin-right:5px;">₹118</s><strong style="color:var(--green)">FREE</strong>`
        : `₹${Number(q.delivery_fee || 0).toFixed(0)}`;
      document.getElementById('billOne').textContent = `₹${Number(q.swiggy_one_fee || 0).toFixed(0)}`;
      document.getElementById('billDisc').textContent = `-₹${Number(q.discount || 0).toFixed(0)}`;
      document.getElementById('billFee').textContent = `₹${Number(q.order_fee || 0).toFixed(0)}`;
      document.getElementById('billTotal').textContent = `₹${Number(q.total || 0).toFixed(0)}`;
      document.getElementById('payTotal').textContent = `₹${Number(q.total || 0).toFixed(0)}`;

      const orders = STATE.orders || [];
      document.getElementById('ordersEmpty').classList.toggle('hidden', orders.length > 0);
      document.getElementById('ordersList').innerHTML = orders.map(o => `
        <div class="list-item">
          <div><div style="font-size:13px;font-weight:800;">${o.id}</div><div class="muted">${o.payment_method} • ${(o.items || []).length} items</div></div>
          <span class="tag ok">₹${Number(o.quote?.total || 0).toFixed(0)}</span>
        </div>
      `).join('');

      document.getElementById('stateDump').textContent = JSON.stringify(STATE, null, 2);
    }

    renderCatalog();
    refreshState();
  </script>
</body>
</html>
"""
html_path.write_text(HTML.lstrip(), encoding="utf-8")

# --- 3. Patch bot.py with complete API routes + no-cache HTML middleware ---
if bot_path.exists():
    src = bot_path.read_text(encoding="utf-8", errors="ignore")
    if "scoutz_full_api_v2" not in src:
        m = re.search(r'(?m)^([ \t]*)runner\s*=\s*web\.AppRunner\(web_app\)', src)
        if not m:
            raise SystemExit("runner = web.AppRunner(web_app) not found in bot.py")
        ind = m.group(1)
        api_block = f"""{ind}# scoutz_full_api_v2
{ind}from aiohttp import web as _sweb
{ind}_SCOUTZ_STORE = {{
{ind}    "accounts": [],
{ind}    "active_account": None,
{ind}    "session": None,
{ind}    "addresses": [],
{ind}    "selected_address_id": None,
{ind}    "cart": [],
{ind}    "orders": [],
{ind}    "distance_km": None,
{ind}    "swiggy_one": False,
{ind}    "order_fee": 0.0,
{ind}    "discount": 0.0,
{ind}    "coupon": None,
{ind}}}
{ind}def _scoutz_quote(st):
{ind}    items = st.get("cart") or []
{ind}    item_total = round(sum(float(i.get("price", 0)) * int(i.get("qty", 1)) for i in items), 2)
{ind}    dist = st.get("distance_km")
{ind}    one = bool(st.get("swiggy_one"))
{ind}    eligible = bool(one and dist is not None and float(dist) <= 7.0)
{ind}    delivery_fee = 0.0 if not items else (0.0 if eligible else 118.0)
{ind}    one_fee = 1.0 if (one and items) else 0.0
{ind}    order_fee = max(0.0, float(st.get("order_fee") or 0.0))
{ind}    discount = max(0.0, float(st.get("discount") or 0.0))
{ind}    total = 0.0 if not items else max(0.0, round(item_total + delivery_fee + one_fee + order_fee - discount, 2))
{ind}    return {{
{ind}        "item_total": item_total,
{ind}        "distance_km": dist,
{ind}        "max_free_delivery_km": 7.0,
{ind}        "free_delivery_eligible": eligible,
{ind}        "delivery_fee": delivery_fee,
{ind}        "swiggy_one_fee": one_fee,
{ind}        "order_fee": order_fee,
{ind}        "discount": discount,
{ind}        "total": total,
{ind}    }}
{ind}def _scoutz_payload():
{ind}    return {{**_SCOUTZ_STORE, "quote": _scoutz_quote(_SCOUTZ_STORE)}}
{ind}async def _s_state(req): return _sweb.json_response(_scoutz_payload())
{ind}async def _s_quote(req): return _sweb.json_response(_scoutz_quote(_SCOUTZ_STORE))
{ind}async def _s_account(req):
{ind}    d = await req.json()
{ind}    phone = (d.get("phone") or "").strip()
{ind}    if not phone: return _sweb.json_response({{"ok": False, "error": "phone_required"}}, status=400)
{ind}    if phone not in _SCOUTZ_STORE["accounts"]: _SCOUTZ_STORE["accounts"].append(phone)
{ind}    _SCOUTZ_STORE["active_account"] = phone
{ind}    _SCOUTZ_STORE["session"] = {{"phone": phone, "otp_verified": bool(d.get("otp")), "orders_count": len(_SCOUTZ_STORE["orders"])}}
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_sess_import(req):
{ind}    d = await req.json()
{ind}    sess = d.get("session") if isinstance(d.get("session"), dict) else d
{ind}    _SCOUTZ_STORE["session"] = sess
{ind}    if sess.get("phone"):
{ind}        _SCOUTZ_STORE["active_account"] = str(sess["phone"])
{ind}        if _SCOUTZ_STORE["active_account"] not in _SCOUTZ_STORE["accounts"]:
{ind}            _SCOUTZ_STORE["accounts"].append(_SCOUTZ_STORE["active_account"])
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_sess_json(req):
{ind}    return _sweb.json_response({{"ok": True, "session": _SCOUTZ_STORE.get("session") or {{}}}})
{ind}async def _s_sess_logout(req):
{ind}    _SCOUTZ_STORE["session"] = None
{ind}    _SCOUTZ_STORE["active_account"] = None
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_addr_add(req):
{ind}    d = await req.json()
{ind}    line = (d.get("line") or "").strip()
{ind}    if not line: return _sweb.json_response({{"ok": False, "error": "address_required"}}, status=400)
{ind}    km = d.get("distance_km")
{ind}    addr = {{"id": f"addr_{{len(_SCOUTZ_STORE['addresses'])+1}}", "label": (d.get("label") or "Home").strip(), "line": line, "distance_km": None if km is None else float(km)}}
{ind}    _SCOUTZ_STORE["addresses"].append(addr)
{ind}    _SCOUTZ_STORE["selected_address_id"] = addr["id"]
{ind}    _SCOUTZ_STORE["distance_km"] = addr["distance_km"]
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_addr_select(req):
{ind}    d = await req.json()
{ind}    aid = d.get("id")
{ind}    found = next((a for a in _SCOUTZ_STORE["addresses"] if a["id"] == aid), None)
{ind}    if found:
{ind}        _SCOUTZ_STORE["selected_address_id"] = found["id"]
{ind}        _SCOUTZ_STORE["distance_km"] = found.get("distance_km")
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_addr_clear(req):
{ind}    _SCOUTZ_STORE["addresses"] = []
{ind}    _SCOUTZ_STORE["selected_address_id"] = None
{ind}    _SCOUTZ_STORE["distance_km"] = None
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_cart(req):
{ind}    d = await req.json()
{ind}    for k in ("cart", "swiggy_one", "order_fee", "discount", "coupon"):
{ind}        if k in d: _SCOUTZ_STORE[k] = d[k]
{ind}    return _sweb.json_response({{"ok": True, "state": _scoutz_payload()}})
{ind}async def _s_order(req):
{ind}    d = await req.json()
{ind}    q = _scoutz_quote(_SCOUTZ_STORE)
{ind}    order = {{"id": f"SF-{{len(_SCOUTZ_STORE['orders'])+1001}}", "items": list(_SCOUTZ_STORE["cart"]), "payment_method": d.get("payment_method") or "UPI / QR", "quote": q}}
{ind}    _SCOUTZ_STORE["orders"].insert(0, order)
{ind}    return _sweb.json_response({{"ok": True, "order": order}})
{ind}@_sweb.middleware
{ind}async def _scoutz_mw_v2(request, handler):
{ind}    if request.method == "GET" and not request.path.startswith("/api/"):
{ind}        if request.path in ("/", "/index.html", "/miniapp", "/miniapp/", "/app", "/app/") or "text/html" in request.headers.get("Accept", ""):
{ind}            f = Path("miniapp/index.html")
{ind}            if f.exists():
{ind}                return _sweb.Response(text=f.read_text(encoding="utf-8"), content_type="text/html", headers={{"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}})
{ind}    return await handler(request)
{ind}if _scoutz_mw_v2 not in web_app.middlewares:
{ind}    web_app.middlewares.insert(0, _scoutz_mw_v2)
{ind}for verb, path, fn in [
{ind}    ("GET", "/api/state", _s_state), ("GET", "/api/quote", _s_quote), ("GET", "/api/session/json", _s_sess_json),
{ind}    ("POST", "/api/account", _s_account), ("POST", "/api/session/import", _s_sess_import), ("POST", "/api/session/logout", _s_sess_logout),
{ind}    ("POST", "/api/address", _s_addr_add), ("POST", "/api/address/select", _s_addr_select), ("POST", "/api/address/clear", _s_addr_clear),
{ind}    ("POST", "/api/cart", _s_cart), ("POST", "/api/order", _s_order),
{ind}]:
{ind}    try:
{ind}        (web_app.router.add_get if verb == "GET" else web_app.router.add_post)(path, fn)
{ind}    except RuntimeError:
{ind}        pass
"""
        src = src[:m.start()] + api_block + src[m.start():]
        bot_path.write_text(src, encoding="utf-8")

print("Upgrade complete")
