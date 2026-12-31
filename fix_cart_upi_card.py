import subprocess, time
from pathlib import Path

html_path = Path("miniapp/index.html")
if not html_path.exists():
    raise SystemExit("miniapp/index.html not found")

html = html_path.read_text(encoding="utf-8", errors="ignore")

# 1. Default Swiggy One / Order fee to FREE (0) unless explicitly toggled on
html = html.replace("let swiggyOne = true;", "let swiggyOne = false;")
html = html.replace(
    'const one = cart.items.length && swiggyOne ? 1 : 0;',
    'const one = cart.items.length && swiggyOne ? 1 : 0;',
)
html = html.replace(
    'document.getElementById("oneBtn").textContent = swiggyOne ? "Remove" : "Add ₹1";',
    'document.getElementById("oneBtn").textContent = swiggyOne ? "Remove ₹1" : "Add ₹1 (Free Now)";',
)
html = html.replace(
    '<div class="between muted"><span>Swiggy One</span><span id="bOne">₹1</span></div>',
    '<div class="between muted"><span>Order / Delivery Fee</span><span id="bDel">FREE</span></div>\n      <div class="between muted"><span>Swiggy One</span><span id="bOne">₹0</span></div>',
)

# 2. Add UPI QR + Card form panels inside Payment Method card
old_pay_block = """      <b>Payment Method</b>
      <div class="seg">
        <button class="active" onclick="setPay('UPI / QR',this)">UPI / QR</button>
        <button onclick="setPay('Card',this)">Card</button>
        <button onclick="setPay('COD',this)">COD</button>
      </div>
      <button class="btn g" style="width:100%;" onclick="placeOrder()">Add order fee & Place</button>"""

new_pay_block = """      <div class="between"><b>Payment Method</b><span class="muted" id="payAmtTag">Pay ₹0</span></div>
      <div class="seg">
        <button id="payBtnUpi" class="active" onclick="setPay('UPI / QR',this)">UPI / QR</button>
        <button id="payBtnCard" onclick="setPay('Card',this)">Card</button>
        <button id="payBtnCod" onclick="setPay('COD',this)">COD</button>
      </div>

      <div id="upiPanel" class="card" style="margin:8px 0 10px;background:var(--card2);">
        <div class="between" style="margin-bottom:8px;">
          <b>Swiggy UPI QR</b>
          <button class="btn btn-b sm" onclick="generateUpiQr()">Generate QR</button>
        </div>
        <input id="upiVpa" value="swiggy.order@okaxis" placeholder="Merchant / Payee UPI ID" style="margin-bottom:8px;" />
        <div style="display:flex;gap:10px;align-items:center;">
          <img id="upiQrImg" alt="UPI QR" style="width:116px;height:116px;border-radius:10px;background:#fff;padding:4px;" />
          <div style="flex:1;min-width:0;">
            <div class="muted" id="upiSummary">Amount: ₹0 • Order Fee: FREE</div>
            <div class="muted" id="upiIntentTxt" style="word-break:break-all;margin-top:4px;font-size:10px;"></div>
            <div class="row" style="margin-top:8px;">
              <button class="btn btn-g sm" onclick="copyUpi()">Copy UPI</button>
              <a id="upiAppLink" class="btn btn-b sm" style="text-decoration:none;display:inline-flex;align-items:center;" href="#">Pay App</a>
            </div>
          </div>
        </div>
      </div>

      <div id="cardPanel" class="card hidden" style="margin:8px 0 10px;background:var(--card2);">
        <div class="between" style="margin-bottom:8px;"><b>Card Checkout</b><span class="muted" id="cardAmtTag">₹0</span></div>
        <input id="cardHolder" placeholder="Cardholder Name" style="margin-bottom:8px;" />
        <input id="cardNum" inputmode="numeric" maxlength="19" placeholder="Card Number (XXXX XXXX XXXX XXXX)" style="margin-bottom:8px;" />
        <div class="row">
          <input id="cardExp" maxlength="5" placeholder="MM/YY" />
          <input id="cardCvv" type="password" maxlength="4" placeholder="CVV" />
        </div>
      </div>

      <button class="btn btn-g" id="placeBtn" style="width:100%;" onclick="placeOrder()">Place Order (FREE Fee)</button>"""

if old_pay_block in html:
    html = html.replace(old_pay_block, new_pay_block, 1)

# 3. Wire setPay, renderCart, generateUpiQr, copyUpi, and placeOrder
old_set_pay = """function setPay(m, el) { payMode = m; document.querySelectorAll("#tab-cart .seg button").forEach(b => b.classList.remove("active")); el.classList.add("active"); }"""
new_set_pay = """function currentPayable() {
  const sub = cart.items.reduce((s, x) => s + Number(x.price || 0) * Number(x.qty || 1), 0);
  const one = cart.items.length && swiggyOne ? 1 : 0;
  return Math.max(0, sub + one - disc);
}
function setPay(m, el) {
  payMode = m;
  ["payBtnUpi","payBtnCard","payBtnCod"].forEach(id => document.getElementById(id)?.classList.remove("active"));
  el?.classList.add("active");
  document.getElementById("upiPanel")?.classList.toggle("hidden", m !== "UPI / QR");
  document.getElementById("cardPanel")?.classList.toggle("hidden", m !== "Card");
  if (m === "UPI / QR") generateUpiQr();
  renderCart();
}
function generateUpiQr() {
  const amt = currentPayable().toFixed(2);
  const vpa = (document.getElementById("upiVpa")?.value || "swiggy.order@okaxis").trim();
  const tn = encodeURIComponent(`Swiggy ${cart.restaurantName || "Order"}`);
  const pn = encodeURIComponent("Swiggy");
  const intent = `upi://pay?pa=${encodeURIComponent(vpa)}&pn=${pn}&tn=${tn}&am=${amt}&cu=INR`;
  const img = document.getElementById("upiQrImg");
  if (img) {
    img.src = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(intent)}`;
  }
  const link = document.getElementById("upiAppLink");
  if (link) link.href = intent;
  const sum = document.getElementById("upiSummary");
  if (sum) sum.textContent = `Amount: ₹${amt} • Order Fee: FREE`;
  const txt = document.getElementById("upiIntentTxt");
  if (txt) txt.textContent = intent;
}
function copyUpi() {
  const vpa = (document.getElementById("upiVpa")?.value || "").trim();
  navigator.clipboard?.writeText(vpa).catch(() => {});
  document.getElementById("orderLog").textContent = `Copied UPI ID: ${vpa}`;
}"""

if old_set_pay in html:
    html = html.replace(old_set_pay, new_set_pay, 1)

old_render_cart_end = """  document.getElementById("bPay").textContent = `₹${pay.toFixed(0)}`;
}"""
new_render_cart_end = """  document.getElementById("bPay").textContent = `₹${pay.toFixed(0)}`;
  if (document.getElementById("payAmtTag")) document.getElementById("payAmtTag").textContent = `Pay ₹${pay.toFixed(0)}`;
  if (document.getElementById("cardAmtTag")) document.getElementById("cardAmtTag").textContent = `₹${pay.toFixed(0)}`;
  if (document.getElementById("placeBtn")) document.getElementById("placeBtn").textContent = `Place Order • ₹${pay.toFixed(0)} (FREE Fee)`;
  if (payMode === "UPI / QR") generateUpiQr();
}"""
if old_render_cart_end in html:
    html = html.replace(old_render_cart_end, new_render_cart_end, 1)

old_place = """async function placeOrder() {
  const a = curAddr();
  const d = await api("/api/order", { cart, lat: a.lat, lng: a.lng, payment_method: payMode, note: document.getElementById("cookNote").value });
  document.getElementById("orderLog").textContent = JSON.stringify(d, null, 2);
}"""
new_place = """async function placeOrder() {
  const a = curAddr();
  const amt = currentPayable();
  const payment = payMode === "Card"
    ? {
        method: "Card",
        holder: (document.getElementById("cardHolder")?.value || "").trim(),
        last4: (document.getElementById("cardNum")?.value || "").replace(/\\D/g, "").slice(-4),
        expiry: (document.getElementById("cardExp")?.value || "").trim(),
      }
    : payMode === "UPI / QR"
      ? { method: "UPI / QR", vpa: (document.getElementById("upiVpa")?.value || "").trim(), amount: amt }
      : { method: "COD", amount: amt };
  const d = await api("/api/order", {
    cart,
    lat: a.lat,
    lng: a.lng,
    order_fee: 0,
    payable: amt,
    payment_method: payMode,
    payment,
    note: document.getElementById("cookNote").value
  });
  document.getElementById("orderLog").textContent = JSON.stringify(d, null, 2);
}"""
if old_place in html:
    html = html.replace(old_place, new_place, 1)

html_path.write_text(html, encoding="utf-8")

subprocess.run(["pkill", "-9", "-f", "bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("CART UPI & CARD UPDATED")
print(Path("bot.log").read_text(errors="ignore")[-400:])
