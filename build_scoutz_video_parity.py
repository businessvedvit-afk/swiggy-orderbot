from pathlib import Path
import re, time

stamp = str(int(time.time()))
bot_path = Path("bot.py")
mini_dir = Path("miniapp")
mini_dir.mkdir(parents=True, exist_ok=True)
html_path = mini_dir / "index.html"

if bot_path.exists():
    Path(f"bot.py.bak_vid_{stamp}").write_bytes(bot_path.read_bytes())
if html_path.exists():
    Path(f"miniapp/index.html.bak_vid_{stamp}").write_bytes(html_path.read_bytes())

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Scoutz Foodie Bot</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #0b0d17; --panel: #121626; --card: #171c30; --card2: #1e2540;
      --line: #2a3357; --text: #f3f6ff; --muted: #98a3c7;
      --blue: #3b82f6; --cyan: #38bdf8; --green: #16a34a; --red: #dc2626; --amber: #f59e0b;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { background: var(--bg); color: var(--text); min-height: 100vh; padding-bottom: 138px; }
    .top { position: sticky; top: 0; z-index: 30; background: var(--panel); border-bottom: 1px solid var(--line); padding: 10px 12px; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
    .brand { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 15px; }
    .brand svg { width: 18px; height: 18px; stroke: var(--cyan); fill: none; stroke-width: 2; }
    .pro-pill { background: var(--card2); border: 1px solid var(--line); color: var(--text); padding: 5px 10px; border-radius: 999px; font-size: 11px; font-weight: 700; cursor: pointer; }
    .wrap { max-width: 680px; margin: 0 auto; padding: 10px 12px; display: flex; flex-direction: column; gap: 10px; }
    .card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 12px; }
    .row { display: flex; gap: 8px; margin-top: 8px; align-items: center; flex-wrap: wrap; }
    .between { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .muted { color: var(--muted); font-size: 12px; }
    input, textarea { width: 100%; background: var(--bg); border: 1px solid var(--line); color: var(--text); border-radius: 10px; padding: 9px 11px; font-size: 13px; outline: none; }
    textarea { min-height: 92px; font-family: ui-monospace, Menlo, monospace; font-size: 11px; }
    .btn { background: var(--blue); color: #fff; border: none; border-radius: 10px; padding: 9px 12px; font-size: 12px; font-weight: 800; cursor: pointer; }
    .btn.sec { background: var(--card2); color: var(--text); border: 1px solid var(--line); }
    .btn.green { background: var(--green); color: #fff; }
    .btn.red { background: var(--red); color: #fff; }
    .btn.active-mode { outline: 2px solid var(--cyan); }
    .seg { display: flex; gap: 6px; }
    .badge { font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 999px; background: var(--card2); border: 1px solid var(--line); }
    .badge.fresh { color: #4ade80; border-color: rgba(74,222,128,.35); }
    .badge.used { color: #cbd5e1; }
    .item { background: var(--card2); border: 1px solid var(--line); border-radius: 12px; padding: 10px; margin-top: 8px; display: flex; justify-content: space-between; align-items: center; gap: 10px; }
    .bill-line { display: flex; justify-content: space-between; font-size: 12px; padding: 4px 0; }
    .bill-total { display: flex; justify-content: space-between; font-size: 15px; font-weight: 900; border-top: 1px dashed var(--line); margin-top: 6px; padding-top: 8px; }
    .pay-opt { display: flex; justify-content: space-between; align-items: center; padding: 10px; border-radius: 11px; border: 1px solid var(--line); background: var(--card2); margin-top: 7px; cursor: pointer; }
    .pay-opt.sel { border-color: var(--cyan); }
    .dock { position: fixed; left: 0; right: 0; bottom: 58px; z-index: 35; background: var(--panel); border-top: 1px solid var(--line); padding: 9px 12px; display: none; align-items: center; justify-content: space-between; gap: 10px; }
    .nav { position: fixed; left: 0; right: 0; bottom: 0; height: 58px; z-index: 40; background: var(--panel); border-top: 1px solid var(--line); display: grid; grid-template-columns: repeat(5, 1fr); }
    .nav button { background: none; border: none; color: var(--muted); font-size: 10px; font-weight: 700; cursor: pointer; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; }
    .nav button svg { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 1.9; stroke-linecap: round; stroke-linejoin: round; }
    .nav button.active { color: var(--cyan); }
    .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,.65); z-index: 60; display: none; align-items: flex-end; justify-content: center; }
    .modal-bg.open { display: flex; }
    .modal { width: 100%; max-width: 680px; max-height: 82vh; overflow: auto; background: var(--panel); border-top: 1px solid var(--line); border-radius: 16px 16px 0 0; padding: 14px; }
    .toast { position: fixed; top: 56px; left: 50%; transform: translateX(-50%); z-index: 80; background: var(--card2); border: 1px solid var(--cyan); color: var(--text); padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 700; display: none; }
    .toast.show { display: block; }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <div class="top">
    <div class="brand">
      <svg viewBox="0 0 24 24"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/></svg>
      <span>Scoutz Foodie Bot</span>
    </div>
    <button class="pro-pill" id="accPill" onclick="switchTab('accounts')">No Account</button>
  </div>
  <div class="toast" id="toast"></div>

  <div class="wrap">
    <!-- ACCOUNTS -->
    <section id="tab-accounts" class="tab-panel hidden">
      <div class="card">
        <div class="between">
          <b>Add Account</b>
          <div class="seg">
            <button class="btn sec active-mode" id="mNum" onclick="setAuthMode('number')">Number</button>
            <button class="btn sec" id="mJson" onclick="setAuthMode('json')">JSON</button>
          </div>
        </div>
        <div id="boxNumber">
          <div class="row"><input id="phoneInp" placeholder="Enter phone number (+91...)" /></div>
          <div class="row"><button class="btn" style="width:100%" onclick="sendOtp()">Send OTP</button></div>
          <div id="otpRow" class="row hidden">
            <input id="otpInp" placeholder="Enter OTP" />
            <button class="btn green" onclick="verifyOtp()">Verify</button>
          </div>
        </div>
        <div id="boxJson" class="hidden">
          <div class="row"><textarea id="jsonInp" placeholder='{"mobile":"9876543210","token":"xxxx","sid":"xxxx","custUserId":"xxxx"}'></textarea></div>
          <div class="row">
            <button class="btn" style="flex:1" onclick="loginJson()">Login Via JSON</button>
            <button class="btn sec" onclick="exportJson()">Export</button>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="between"><b>Saved Accounts</b><span class="muted" id="accCount">0</span></div>
        <div class="row">
          <button class="btn sec active-mode" id="fAll" onclick="setAccFilter('all')">All</button>
          <button class="btn sec" id="fFresh" onclick="setAccFilter('fresh')">Fresh</button>
          <button class="btn sec" id="fUsed" onclick="setAccFilter('used')">Used</button>
        </div>
        <div id="accList"></div>
      </div>
    </section>

    <!-- ADDRESS -->
    <section id="tab-address" class="tab-panel">
      <div class="card">
        <div class="item" style="margin-top:0">
          <div><b>Add by Address Link</b><div class="muted">Import Swiggy share location link</div></div>
          <button class="btn sec" onclick="openModal('linkModal')">Add +</button>
        </div>
        <div class="item">
          <div><b>Add Manually on Map</b><div class="muted">Search area, pin location &amp; enter details</div></div>
          <button class="btn sec" onclick="openModal('mapModal')">Add +</button>
        </div>
      </div>
      <div class="card">
        <div class="between"><b>Saved Addresses</b><button class="btn sec" onclick="refreshState()">Refresh</button></div>
        <div id="addrList"></div>
      </div>
    </section>

    <!-- SEARCH -->
    <section id="tab-search" class="tab-panel hidden">
      <div class="card">
        <div class="row">
          <input id="restQuery" placeholder="Search for restaurants..." oninput="renderSearch()" />
          <button class="btn sec" id="vegBtn" onclick="toggleVeg()">Veg: Off</button>
        </div>
        <div id="restList"></div>
      </div>
      <div class="card hidden" id="menuCard">
        <div class="between">
          <div><b id="menuTitle">Restaurant</b><div class="muted" id="menuMeta"></div></div>
          <button class="btn sec" onclick="openModal('outletsModal')">Other outlets</button>
        </div>
        <div id="menuList"></div>
      </div>
    </section>

    <!-- CART -->
    <section id="tab-cart" class="tab-panel hidden">
      <div class="card" id="cartEmpty"><b>Your cart is empty</b><div class="muted">Search a restaurant and add items.</div></div>
      <div class="card hidden" id="cartMain">
        <div class="between">
          <div><b id="cartRest">Outlet</b><div class="muted" id="cartMeta"></div></div>
          <button class="btn sec" onclick="openModal('addrModal')">Change Address</button>
        </div>
        <div id="cartItems"></div>
        <div class="row"><input id="cookReq" placeholder="Add cooking request" /></div>
        <div class="item">
          <div><b>Apply coupon</b><div class="muted" id="couponSub">View offers for this restaurant</div></div>
          <button class="btn sec" onclick="openModal('couponModal')">Apply</button>
        </div>
        <div class="item">
          <div><b>Random Receiver Details</b><div class="muted">Add random receiver contacts</div></div>
          <input type="checkbox" id="randRecv" style="width:20px;height:20px" />
        </div>
        <div class="item">
          <div><b>Swiggy One</b><div class="muted">Included in your bill</div></div>
          <button class="btn sec" id="oneBtn" onclick="toggleOne()">Remove</button>
        </div>
      </div>
      <div class="card hidden" id="billCard">
        <b>Bill Details</b>
        <div class="bill-line"><span>Item Total</span><span id="bItem">₹0.00</span></div>
        <div class="bill-line"><span>3 Months Plan</span><span id="bOne">₹1</span></div>
        <div class="bill-line"><span>Delivery Fee</span><span id="bDel">₹118</span></div>
        <div class="bill-line"><span>Free Cash</span><span id="bCash">-₹30</span></div>
        <div class="bill-line"><span>GST &amp; Other Charges</span><span id="bGst">₹84.64</span></div>
        <div class="bill-line"><span>Order Fee (Unlimited)</span><span id="bFee">₹0</span></div>
        <div class="bill-total"><span>To Pay</span><span id="bTotal">₹0</span></div>
      </div>
      <div class="card hidden" id="payCard">
        <b>Payment Method</b>
        <div class="pay-opt sel" onclick="pickPay(this,'UPI / QR')"><span>UPI / QR</span><span class="badge fresh">Selected</span></div>
        <div class="pay-opt" onclick="pickPay(this,'Credit / Debit Card')"><span>Credit / Debit Card</span><span class="badge">Card</span></div>
        <div class="pay-opt" onclick="pickPay(this,'Cash on Delivery')"><span>Cash on Delivery</span><span class="badge">COD</span></div>
      </div>
    </section>

    <!-- ORDERS -->
    <section id="tab-orders" class="tab-panel hidden">
      <div class="card">
        <div class="between"><b>Orders</b><button class="btn sec" onclick="refreshState()">Refresh</button></div>
        <div id="ordersList" class="muted" style="margin-top:8px">No orders yet.</div>
      </div>
    </section>
  </div>

  <!-- Docks -->
  <div class="dock" id="viewCartDock">
    <div><b id="dockMeta">0 items</b><div class="muted" id="dockAmt">₹0</div></div>
    <button class="btn green" onclick="switchTab('cart')">View Cart</button>
  </div>
  <div class="dock" id="payDock">
    <div><div class="muted" style="font-size:10px">PAY USING UPI</div><b id="payDockAmt" style="font-size:17px">₹0</b></div>
    <div class="row" style="margin-top:0">
      <button class="btn sec" onclick="addOrderFee()">Add order fee</button>
      <button class="btn green" onclick="placeOrder()">Place Order</button>
    </div>
  </div>

  <!-- Modals -->
  <div class="modal-bg" id="linkModal" onclick="if(event.target===this)closeModal('linkModal')">
    <div class="modal">
      <b>Import Swiggy Link</b>
      <div class="row"><input id="linkInp" placeholder="https://swiggy.onelink.me/..." /></div>
      <div class="row"><button class="btn" onclick="importAddressLink()">Import &amp; Save Address</button><button class="btn sec" onclick="closeModal('linkModal')">Close</button></div>
    </div>
  </div>
  <div class="modal-bg" id="mapModal" onclick="if(event.target===this)closeModal('mapModal')">
    <div class="modal">
      <b>Add Delivery Address</b>
      <div class="row"><input id="mapLabel" placeholder="Label (Home / Office)" /></div>
      <div class="row"><input id="mapLine" placeholder="House / Street / Area / Pincode" /></div>
      <div class="row"><button class="btn" onclick="saveMapAddress()">Save Address</button><button class="btn sec" onclick="closeModal('mapModal')">Close</button></div>
    </div>
  </div>
  <div class="modal-bg" id="varModal" onclick="if(event.target===this)closeModal('varModal')">
    <div class="modal">
      <b id="varTitle">Choose Quantity</b>
      <div class="item" onclick="confirmVar(186.25,'250 G')"><span>250 G</span><b>₹186.25</b></div>
      <div class="item" onclick="confirmVar(272.5,'500 G')"><span>500 G</span><b>₹272.50</b></div>
      <div class="item" onclick="confirmVar(745,'1 KG')"><span>1 KG</span><b>₹745.00</b></div>
    </div>
  </div>
  <div class="modal-bg" id="outletsModal" onclick="if(event.target===this)closeModal('outletsModal')">
    <div class="modal">
      <b>Other outlets</b>
      <div class="item" onclick="pickOutlet('Rohini - 3.7 km')"><span>Bikanervala (Rohini)</span><span class="badge">3.7 km</span></div>
      <div class="item" onclick="pickOutlet('Pitampura - 5.7 km')"><span>Bikanervala (Pitampura)</span><span class="badge">5.7 km</span></div>
      <div class="item" onclick="pickOutlet('Karna Nagar - 15.1 km')"><span>Bikanervala (Karna Nagar)</span><span class="badge">15.1 km</span></div>
    </div>
  </div>
  <div class="modal-bg" id="couponModal" onclick="if(event.target===this)closeModal('couponModal')">
    <div class="modal">
      <b>Apply Coupon</b>
      <div id="couponItems"></div>
    </div>
  </div>
  <div class="modal-bg" id="addrModal" onclick="if(event.target===this)closeModal('addrModal')">
    <div class="modal">
      <b>Select Delivery Address</b>
      <div id="modalAddrList"></div>
    </div>
  </div>

  <!-- 5-tab bottom nav (no Tools) -->
  <nav class="nav" id="nav">
    <button data-tab="accounts"><svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 20c0-3.5 3.6-6 8-6s8 2.5 8 6"/></svg><span>Accounts</span></button>
    <button data-tab="address" class="active"><svg viewBox="0 0 24 24"><path d="M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/></svg><span>Address</span></button>
    <button data-tab="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg><span>Search</span></button>
    <button data-tab="cart"><svg viewBox="0 0 24 24"><circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h8.8a2 2 0 0 0 2-1.5L22 7H6"/></svg><span>Cart</span></button>
    <button data-tab="orders"><svg viewBox="0 0 24 24"><rect x="5" y="4" width="14" height="16" rx="2"/><path d="M9 9h6M9 13h6M9 17h4"/></svg><span>Orders</span></button>
  </nav>

  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    if (tg) { tg.ready(); tg.expand(); }
    const OUTLETS = [
      { id: 'b1', name: 'Bikanervala', area: 'Rohini', eta: '25-30 mins', rating: '4.2', menu: [
        { name: 'Kesariya Lassi - 200 ML', price: 79 },
        { name: 'Desi Chhach - 200 ML', price: 65 },
        { name: 'Chena Murki', price: 186.25, variants: true },
        { name: 'Rasgulla', price: 180 }
      ]},
      { id: 'b2', name: 'BTW', area: 'Rohini', eta: '20-25 mins', rating: '4.3', menu: [{ name: 'Chole Bhature', price: 159 }] },
      { id: 'b3', name: 'Gulab', area: 'Pitampura', eta: '25-35 mins', rating: '4.4', menu: [{ name: 'Paneer Kulcha', price: 199 }] }
    ];
    const COUPONS = ['PAYTMUPI', 'PAYTMNEW', 'NAVUPINEW', 'SUPERMONEYUPI', 'BHIMUPI'];

    let TAB = 'address', ACC_FILTER = 'all', VEG = false, PAY = 'UPI / QR';
    let CUR_OUTLET = OUTLETS[0], PEND_ITEM = null, PEND_PHONE = '';
    let STATE = { accounts: [], active_account: null, addresses: [], selected_address_id: null, cart: [], orders: [], swiggy_one: true, order_fee: 0, coupon: null };

    function toast(m) { const t = document.getElementById('toast'); t.textContent = m; t.classList.add('show'); clearTimeout(window._tt); window._tt = setTimeout(() => t.classList.remove('show'), 1900); }
    function openModal(id) {
      if (id === 'couponModal') {
        document.getElementById('couponItems').innerHTML = COUPONS.map(c => `<div class="item"><b>${c}</b><button class="btn sec" onclick="applyCoupon('${c}')">Apply</button></div>`).join('');
      }
      if (id === 'addrModal') {
        document.getElementById('modalAddrList').innerHTML = (STATE.addresses || []).map(a => `<div class="item" onclick="selectAddr('${a.id}');closeModal('addrModal')"><div><b>${a.label}</b><div class="muted">${a.line}</div></div></div>`).join('') || '<div class="muted">No saved address</div>';
      }
      document.getElementById(id).classList.add('open');
    }
    function closeModal(id) { document.getElementById(id).classList.remove('open'); }

    function switchTab(t) {
      TAB = t;
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
      document.getElementById('tab-' + t)?.classList.remove('hidden');
      document.querySelectorAll('#nav button').forEach(b => b.classList.toggle('active', b.dataset.tab === t));
      if (t === 'search') renderSearch();
      render();
    }
    document.getElementById('nav').addEventListener('click', e => { const b = e.target.closest('button[data-tab]'); if (b) switchTab(b.dataset.tab); });

    function setAuthMode(m) {
      document.getElementById('mNum').classList.toggle('active-mode', m === 'number');
      document.getElementById('mJson').classList.toggle('active-mode', m === 'json');
      document.getElementById('boxNumber').classList.toggle('hidden', m !== 'number');
      document.getElementById('boxJson').classList.toggle('hidden', m !== 'json');
      if (m === 'json') document.getElementById('otpRow').classList.add('hidden');
    }
    function setAccFilter(f) {
      ACC_FILTER = f;
      ['all','fresh','used'].forEach(k => document.getElementById('f' + k[0].toUpperCase() + k.slice(1)).classList.toggle('active-mode', k === f));
      render();
    }

    async function api(path, body = null) {
      const r = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), cache: 'no-store' } : { cache: 'no-store' });
      return await r.json();
    }
    async function refreshState() { try { STATE = await api('/api/state'); } catch (_) {} render(); }

    async function sendOtp() {
      const p = document.getElementById('phoneInp').value.trim(); if (!p) return;
      PEND_PHONE = p; document.getElementById('otpRow').classList.remove('hidden'); toast('OTP sent');
    }
    async function verifyOtp() {
      const otp = document.getElementById('otpInp').value.trim(); if (!PEND_PHONE || !otp) return;
      const d = await api('/api/account', { phone: PEND_PHONE, otp });
      if (d.ok) { STATE = d.state; document.getElementById('otpRow').classList.add('hidden'); toast('Switched to ' + PEND_PHONE); render(); }
    }
    async function loginJson() {
      let parsed; try { parsed = JSON.parse(document.getElementById('jsonInp').value); } catch (_) { return toast('Invalid JSON'); }
      const d = await api('/api/session/import', { session: parsed });
      if (d.ok) { STATE = d.state; toast('Logged in via JSON'); render(); }
    }
    async function exportJson() {
      const d = await api('/api/session/json');
      document.getElementById('jsonInp').value = JSON.stringify(d.session || {}, null, 2);
      toast('Session JSON copied to box');
    }
    async function switchAcc(phone) { const d = await api('/api/account', { phone, otp: 'saved' }); if (d.ok) { STATE = d.state; toast('Switched to ' + phone); render(); } }
    async function markUsed(phone) {
      const list = (STATE.accounts || []).map(a => typeof a === 'string' ? (a === phone ? { phone, status: 'used' } : { phone: a, status: 'fresh' }) : (a.phone === phone ? { ...a, status: 'used' } : a));
      const d = await api('/api/cart', { accounts: list }); if (d.ok) { STATE = d.state; render(); }
    }

    async function importAddressLink() {
      const link = document.getElementById('linkInp').value.trim(); if (!link) return;
      const d = await api('/api/address', { label: 'Imported', line: link });
      if (d.ok) { STATE = d.state; closeModal('linkModal'); toast('Address saved'); render(); }
    }
    async function saveMapAddress() {
      const label = document.getElementById('mapLabel').value.trim() || 'Home';
      const line = document.getElementById('mapLine').value.trim(); if (!line) return;
      const d = await api('/api/address', { label, line });
      if (d.ok) { STATE = d.state; closeModal('mapModal'); toast('Address added & selected'); render(); }
    }
    async function selectAddr(id) { const d = await api('/api/address/select', { id }); if (d.ok) { STATE = d.state; render(); } }

    function toggleVeg() { VEG = !VEG; document.getElementById('vegBtn').textContent = 'Veg: ' + (VEG ? 'On' : 'Off'); renderSearch(); }
    function renderSearch() {
      const q = (document.getElementById('restQuery').value || '').trim().toLowerCase();
      const list = OUTLETS.filter(o => !q || o.name.toLowerCase().includes(q) || o.area.toLowerCase().includes(q));
      document.getElementById('restList').innerHTML = list.map(o => `<div class="item" onclick="openMenu('${o.id}')"><div><b>${o.name}</b><div class="muted">${o.rating} • ${o.area} • ${o.eta}</div></div><button class="btn sec">Open</button></div>`).join('');
    }
    function openMenu(id) {
      CUR_OUTLET = OUTLETS.find(o => o.id === id) || OUTLETS[0];
      document.getElementById('menuCard').classList.remove('hidden');
      document.getElementById('menuTitle').textContent = CUR_OUTLET.name;
      document.getElementById('menuMeta').textContent = `${CUR_OUTLET.rating} • ${CUR_OUTLET.area} • ${CUR_OUTLET.eta}`;
      document.getElementById('menuList').innerHTML = CUR_OUTLET.menu.map(m => `<div class="item"><div><b>${m.name}</b><div class="muted">₹${m.price.toFixed(2)}</div></div><button class="btn green" onclick='onAddMenu(${JSON.stringify(m)})'>ADD</button></div>`).join('');
    }
    function onAddMenu(m) { if (m.variants) { PEND_ITEM = m; openModal('varModal'); } else addCartItem(m.name, m.price); }
    async function confirmVar(price, label) { closeModal('varModal'); await addCartItem(`${PEND_ITEM.name} (${label})`, price); }
    function pickOutlet(txt) { closeModal('outletsModal'); document.getElementById('menuMeta').textContent = txt; toast('Switched outlet'); }

    async function addCartItem(name, price) {
      const next = [...(STATE.cart || []), { outlet: CUR_OUTLET.name, eta: CUR_OUTLET.eta, name, price, qty: 1 }];
      const d = await api('/api/cart', { cart: next });
      if (d.ok) { STATE = d.state; toast('Added to cart'); render(); }
    }
    async function chgQty(idx, delta) {
      const next = (STATE.cart || []).map((it, i) => i === idx ? { ...it, qty: (it.qty || 1) + delta } : it).filter(it => it.qty > 0);
      const d = await api('/api/cart', { cart: next }); if (d.ok) { STATE = d.state; render(); }
    }
    async function toggleOne() { const d = await api('/api/cart', { swiggy_one: !STATE.swiggy_one }); if (d.ok) { STATE = d.state; render(); } }
    async function applyCoupon(c) { closeModal('couponModal'); const d = await api('/api/cart', { coupon: c, discount: 30 }); if (d.ok) { STATE = d.state; toast(c + ' applied'); render(); } }
    function pickPay(el, m) { PAY = m; document.querySelectorAll('.pay-opt').forEach(x => x.classList.remove('sel')); el.classList.add('sel'); }
    async function addOrderFee() {
      const val = prompt('Enter order fee (unlimited):', String(STATE.order_fee || 0));
      if (val === null) return;
      const fee = Math.max(0, Number(val) || 0);
      const d = await api('/api/cart', { order_fee: fee });
      if (d.ok) { STATE = d.state; toast('Order fee updated'); render(); }
    }
    async function placeOrder() {
      const d = await api('/api/order', { payment_method: PAY, cooking_request: document.getElementById('cookReq')?.value || '' });
      if (d.ok) { toast('Order placed: ' + d.order.id); await refreshState(); switchTab('orders'); }
    }

    function render() {
      document.getElementById('accPill').textContent = STATE.active_account || 'No Account';
      const rawAccs = STATE.accounts || [];
      const normAccs = rawAccs.map(a => typeof a === 'string' ? { phone: a, status: 'fresh' } : a);
      const filtered = normAccs.filter(a => ACC_FILTER === 'all' || (a.status || 'fresh') === ACC_FILTER);
      document.getElementById('accCount').textContent = String(filtered.length);
      document.getElementById('accList').innerHTML = filtered.map(a => `<div class="item"><div><b>${a.phone}</b><div class="badge ${a.status || 'fresh'}">${(a.status || 'fresh').toUpperCase()}</div></div><div class="row" style="margin-top:0"><button class="btn sec" onclick="switchAcc('${a.phone}')">Switch</button><button class="btn sec" onclick="markUsed('${a.phone}')">Mark Used</button></div></div>`).join('');

      const addrs = STATE.addresses || [];
      const selAddr = addrs.find(a => a.id === STATE.selected_address_id) || addrs[addrs.length - 1];
      document.getElementById('addrList').innerHTML = addrs.map(a => `<div class="item" onclick="selectAddr('${a.id}')"><div><b>${a.label}</b><div class="muted">${a.line}</div></div>${a.id === (selAddr && selAddr.id) ? '<span class="badge fresh">Selected</span>' : ''}</div>`).join('') || '<div class="muted" style="margin-top:8px">No saved addresses.</div>';

      const cart = STATE.cart || [];
      const itemTot = cart.reduce((s, i) => s + Number(i.price || 0) * Number(i.qty || 1), 0);
      const qtyTot = cart.reduce((s, i) => s + Number(i.qty || 1), 0);
      const oneFee = STATE.swiggy_one && cart.length ? 1 : 0;
      const delFee = cart.length ? 118 : 0;
      const disc = cart.length && STATE.coupon ? 30 : 0;
      const gst = cart.length ? 84.64 : 0;
      const fee = Math.max(0, Number(STATE.order_fee || 0));
      const total = cart.length ? Math.max(0, Math.round(itemTot + oneFee + delFee - disc + gst + fee)) : 0;

      document.getElementById('viewCartDock').style.display = (TAB === 'search' && cart.length) ? 'flex' : 'none';
      document.getElementById('dockMeta').textContent = `${qtyTot} item • ${cart[0]?.outlet || ''}`;
      document.getElementById('dockAmt').textContent = `₹${itemTot.toFixed(2)}`;

      document.getElementById('cartEmpty').classList.toggle('hidden', cart.length > 0);
      document.getElementById('cartMain').classList.toggle('hidden', cart.length === 0);
      document.getElementById('billCard').classList.toggle('hidden', cart.length === 0);
      document.getElementById('payCard').classList.toggle('hidden', cart.length === 0);
      document.getElementById('payDock').style.display = (TAB === 'cart' && cart.length > 0) ? 'flex' : 'none';

      if (cart.length) {
        document.getElementById('cartRest').textContent = cart[0].outlet || 'Outlet';
        document.getElementById('cartMeta').textContent = `${qtyTot} item • ₹${itemTot.toFixed(2)}`;
        document.getElementById('cartItems').innerHTML = cart.map((it, idx) => `<div class="item"><div><b>${it.name}</b><div class="muted">₹${(it.price * it.qty).toFixed(2)}</div></div><div class="row" style="margin-top:0"><button class="btn sec" onclick="chgQty(${idx},-1)">-</button><b>${it.qty}</b><button class="btn sec" onclick="chgQty(${idx},1)">+</button></div></div>`).join('');
        document.getElementById('oneBtn').textContent = STATE.swiggy_one ? 'Remove' : 'Add';
        document.getElementById('couponSub').textContent = STATE.coupon ? `Applied: ${STATE.coupon}` : 'View offers for this restaurant';
        document.getElementById('bItem').textContent = `₹${itemTot.toFixed(2)}`;
        document.getElementById('bOne').textContent = `₹${oneFee}`;
        document.getElementById('bDel').textContent = `₹${delFee}`;
        document.getElementById('bCash').textContent = `-₹${disc}`;
        document.getElementById('bGst').textContent = `₹${gst.toFixed(2)}`;
        document.getElementById('bFee').textContent = `₹${fee}`;
        document.getElementById('bTotal').textContent = `₹${total}`;
        document.getElementById('payDockAmt').textContent = `₹${total}`;
      }

      const orders = STATE.orders || [];
      document.getElementById('ordersList').innerHTML = orders.length
        ? orders.map(o => `<div class="item"><div><b>${o.id}</b><div class="muted">${o.payment_method}</div></div><span class="badge fresh">₹${Number(o.quote?.total || total).toFixed(0)}</span></div>`).join('')
        : 'No orders yet.';
    }

    refreshState();
  </script>
</body>
</html>
"""
html_path.write_text(HTML.lstrip(), encoding="utf-8")

# Allow 'accounts' in _s_cart store updates as well
if bot_path.exists():
    src = bot_path.read_text(encoding="utf-8", errors="ignore")
    src = src.replace('for k in ("cart", "swiggy_one", "order_fee", "discount", "coupon"):', 'for k in ("cart", "accounts", "swiggy_one", "order_fee", "discount", "coupon"):')
    bot_path.write_text(src, encoding="utf-8")

print("Built Scoutz Foodie 5-tab video-parity Mini App (no Tools, no Group Cart)")
