import subprocess, time
from pathlib import Path

html_path = Path("miniapp/index.html")
if not html_path.exists():
    raise SystemExit("miniapp/index.html not found")

html = html_path.read_text(encoding="utf-8", errors="ignore")

# 1. Compact typography + dark purple/slate aesthetic + COD disabled card + checkout bar
polish_css = """
    body { font-size: 12px !important; background: #090814 !important; color: #f1f5f9 !important; }
    .card { background: #141126 !important; border: 1px solid #2b2547 !important; border-radius: 14px !important; padding: 11px !important; }
    .hdr { background: #0e0b1c !important; border-bottom: 1px solid #25203d !important; padding: 9px 12px !important; }
    .nav { background: #0e0b1c !important; border-top: 1px solid #25203d !important; height: 54px !important; }
    .nav button { font-size: 10px !important; }
    .muted { font-size: 10.5px !important; color: #94a3b8 !important; }
    input, textarea, select { font-size: 11.5px !important; padding: 8px 10px !important; background: #1c1833 !important; border-color: #312b52 !important; }
    .btn { font-size: 11.5px !important; padding: 8px 11px !important; border-radius: 10px !important; }
    .btn-g { background: #16a34a !important; color: #fff !important; border: 1px solid #22c55e !important; }
    .btn-b { background: #2563eb !important; color: #fff !important; border: 1px solid #3b82f6 !important; }
    .btn-r { background: #dc2626 !important; color: #fff !important; border: 1px solid #ef4444 !important; }
    .pay-card {
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding: 11px 12px; border-radius: 12px; border: 1px solid #312b52;
      background: #1a1630; margin-bottom: 8px; cursor: pointer; transition: .15s;
    }
    .pay-card.active { border-color: #22c55e; background: rgba(22, 163, 74, 0.12); }
    .pay-card.disabled { opacity: 0.52; cursor: not-allowed; border-style: dashed; }
    .pay-title { font-size: 12px; font-weight: 800; color: #f8fafc; }
    .pay-sub { font-size: 10.5px; color: #94a3b8; margin-top: 2px; }
    .pay-card.disabled .pay-sub { color: #f87171; }
    .check-dot {
      width: 18px; height: 18px; border-radius: 999px; border: 1.5px solid #64748b;
      display: grid; place-items: center; font-size: 11px; font-weight: 900; color: #fff; flex: none;
    }
    .pay-card.active .check-dot { background: #16a34a; border-color: #22c55e; }
    .checkout-dock {
      position: fixed; bottom: 54px; left: 50%; transform: translateX(-50%);
      width: calc(100% - 20px); max-width: 440px; z-index: 32;
      background: #120f24; border: 1px solid #2e284d; border-radius: 14px;
      padding: 9px 12px; display: flex; justify-content: space-between; align-items: center; gap: 10px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
"""
if ".pay-card {" not in html:
    html = html.replace("</style>", polish_css + "\n  </style>", 1)

# 2. Keep floating View Cart hidden whenever cart is empty (and on Cart tab)
old_sync = """function syncFloat() {
  const n = cart.items.reduce((s, x) => s + x.qty, 0);
  const tot = cart.items.reduce((s, x) => s + x.price * x.qty, 0);
  document.getElementById("floatTxt").textContent = `${n} items • ₹${tot.toFixed(0)}`;
  document.getElementById("floatCart").classList.toggle("hidden", !n || !document.getElementById("tab-cart").classList.contains("hidden") === false);
}"""
new_sync = """function syncFloat() {
  const el = document.getElementById("floatCart");
  if (!el) return;
  const onCartTab = !document.getElementById("tab-cart").classList.contains("hidden");
  const n = cart.items.reduce((s, x) => s + Number(x.qty || 1), 0);
  const tot = cart.items.reduce((s, x) => s + Number(x.price || 0) * Number(x.qty || 1), 0);
  if (n <= 0 || onCartTab) {
    el.classList.add("hidden");
    return;
  }
  document.getElementById("floatTxt").textContent = `${n} items • ₹${tot.toFixed(0)}`;
  el.classList.remove("hidden");
}"""
if old_sync in html:
    html = html.replace(old_sync, new_sync, 1)

# 3. Replace Payment Method UI inside Cart with 2nd-screenshot cards + COD availability toggle
start_marker = '<div class="between"><b>Payment Method</b>'
end_marker = '<pre id="orderLog"'
if start_marker in html and end_marker in html:
    s_idx = html.index(start_marker)
    e_idx = html.index(end_marker)
    new_pay_section = """<div class="between" style="margin-bottom:8px;">
        <b style="font-size:12.5px;">Payment Method</b>
        <label class="row muted" style="gap:4px;cursor:pointer;">
          <input id="codAvailToggle" type="checkbox" style="width:auto;margin:0;" onchange="toggleCodAvail(this.checked)" />
          <span>COD avail</span>
        </label>
      </div>

      <div id="pmUpi" class="pay-card active" onclick="selectPm('UPI / QR')">
        <div>
          <div class="pay-title">UPI / QR</div>
          <div class="pay-sub">Google Pay, PhonePe, Paytm &amp; any UPI app</div>
        </div>
        <div class="check-dot" id="chkUpi">✓</div>
      </div>

      <div id="pmCard" class="pay-card" onclick="selectPm('Card')">
        <div>
          <div class="pay-title">Credit / Debit Card</div>
          <div class="pay-sub">Visa, Mastercard, RuPay • OTP at your bank</div>
        </div>
        <div class="check-dot" id="chkCard"></div>
      </div>

      <div id="pmCod" class="pay-card disabled" onclick="selectPm('COD')">
        <div>
          <div class="pay-title">Cash on Delivery</div>
          <div class="pay-sub" id="codSub">Not available • Cash on delivery is not available</div>
        </div>
        <div class="check-dot" id="chkCod"></div>
      </div>

      <div id="upiPanel" class="card" style="margin:8px 0 10px;background:#1a1630;">
        <div class="between" style="margin-bottom:6px;">
          <b style="font-size:11.5px;">UPI QR &amp; Intent</b>
          <button class="btn btn-b sm" onclick="generateUpiQr()">Refresh QR</button>
        </div>
        <input id="upiVpa" value="swiggy.order@okaxis" placeholder="UPI ID" style="margin-bottom:8px;" />
        <div style="display:flex;gap:10px;align-items:center;">
          <img id="upiQrImg" alt="QR" style="width:94px;height:94px;border-radius:10px;background:#fff;padding:4px;" />
          <div style="flex:1;min-width:0;">
            <div class="muted" id="upiSummary">Amount: ₹0 • Order Fee: FREE</div>
            <div class="muted" id="upiIntentTxt" style="word-break:break-all;font-size:9.5px;margin-top:3px;"></div>
            <div class="row" style="margin-top:6px;">
              <button class="btn btn-g sm" onclick="copyUpi()">Copy</button>
              <a id="upiAppLink" class="btn btn-b sm" style="text-decoration:none;" href="#">Pay App</a>
            </div>
          </div>
        </div>
      </div>

      <div id="cardPanel" class="card hidden" style="margin:8px 0 10px;background:#1a1630;">
        <div class="between" style="margin-bottom:6px;"><b style="font-size:11.5px;">Card Details</b><span class="muted" id="cardAmtTag">₹0</span></div>
        <input id="cardHolder" placeholder="Cardholder Name" style="margin-bottom:6px;" />
        <input id="cardNum" inputmode="numeric" maxlength="19" placeholder="Card Number" style="margin-bottom:6px;" />
        <div class="row">
          <input id="cardExp" maxlength="5" placeholder="MM/YY" />
          <input id="cardCvv" type="password" maxlength="4" placeholder="CVV" />
        </div>
      </div>

      <div class="checkout-dock" id="cartCheckoutBar">
        <div>
          <div class="muted" id="dockLabel" style="font-size:10px;text-transform:uppercase;">PAY USING UPI</div>
          <div style="font-size:14px;font-weight:900;" id="dockAmt">₹0</div>
        </div>
        <button class="btn btn-g" id="placeBtn" onclick="placeOrder()">Place Order • FREE Fee</button>
      </div>

      """
    html = html[:s_idx] + new_pay_section + html[e_idx:]

# 4. Wire JS logic for COD availability + payment cards + dock sync
pm_js = """
let codAvailable = false;
function toggleCodAvail(v) {
  codAvailable = !!v;
  const el = document.getElementById("pmCod");
  const sub = document.getElementById("codSub");
  if (el) el.classList.toggle("disabled", !codAvailable);
  if (sub) sub.textContent = codAvailable ? "Pay cash at doorstep" : "Not available • Cash on delivery is not available";
  if (!codAvailable && payMode === "COD") selectPm("UPI / QR");
}
function selectPm(mode) {
  if (mode === "COD" && !codAvailable) {
    document.getElementById("orderLog").textContent = "COD is not available for this outlet/cart.";
    return;
  }
  payMode = mode;
  const isUpi = mode === "UPI / QR";
  const isCard = mode === "Card";
  const isCod = mode === "COD";
  document.getElementById("pmUpi")?.classList.toggle("active", isUpi);
  document.getElementById("pmCard")?.classList.toggle("active", isCard);
  document.getElementById("pmCod")?.classList.toggle("active", isCod);
  if (document.getElementById("chkUpi")) document.getElementById("chkUpi").textContent = isUpi ? "✓" : "";
  if (document.getElementById("chkCard")) document.getElementById("chkCard").textContent = isCard ? "✓" : "";
  if (document.getElementById("chkCod")) document.getElementById("chkCod").textContent = isCod ? "✓" : "";
  document.getElementById("upiPanel")?.classList.toggle("hidden", !isUpi);
  document.getElementById("cardPanel")?.classList.toggle("hidden", !isCard);
  const amt = currentPayable().toFixed(0);
  if (document.getElementById("dockLabel")) {
    document.getElementById("dockLabel").textContent = isUpi ? "PAY USING UPI" : isCard ? "PAY USING CARD" : "CASH ON DELIVERY";
  }
  if (document.getElementById("dockAmt")) document.getElementById("dockAmt").textContent = `₹${amt}`;
  if (isUpi) generateUpiQr();
}
"""
if "function selectPm(" not in html:
    html = html.replace("</script>", pm_js + "\n</script>", 1)

html = html.replace(
    'if (document.getElementById("placeBtn")) document.getElementById("placeBtn").textContent = `Place Order • ₹${pay.toFixed(0)} (FREE Fee)`;',
    'if (document.getElementById("placeBtn")) document.getElementById("placeBtn").textContent = `Place Order • FREE Fee`;\n  if (document.getElementById("dockAmt")) document.getElementById("dockAmt").textContent = `₹${pay.toFixed(0)}`;',
)

# Keep checkout-dock visible only on Cart tab
old_show_tab = 'document.getElementById("floatingCart").classList.toggle("hidden", t === "cart" || !cart.items.length);'
new_show_tab = 'syncFloat(); if (document.getElementById("cartCheckoutBar")) document.getElementById("cartCheckoutBar").classList.toggle("hidden", t !== "cart");'
html = html.replace(old_show_tab, new_show_tab)

html_path.write_text(html, encoding="utf-8")

subprocess.run(["pkill", "-9", "-f", "bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("POLISHED V4 OK")
print(Path("bot.log").read_text(errors="ignore")[-400:])
