import subprocess, time
from pathlib import Path

html_path = Path("miniapp/index.html")
html = html_path.read_text(encoding="utf-8", errors="ignore")

# 1. Replace emoji-prefixed action buttons inside Mini App with pure CSS colored buttons (no emoji)
extra_css = """
    .btn-g { background: #16a34a !important; color: #ffffff !important; border: 1px solid #22c55e !important; }
    .btn-b { background: #2563eb !important; color: #ffffff !important; border: 1px solid #3b82f6 !important; }
    .btn-r { background: #dc2626 !important; color: #ffffff !important; border: 1px solid #ef4444 !important; }
    .btn-o { background: #ea580c !important; color: #ffffff !important; border: 1px solid #f97316 !important; }
    .menu-page { margin-top: 8px; }
    .menu-top { display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:10px; }
"""
if ".btn-g {" not in html:
    html = html.replace("</style>", extra_css + "\n  </style>", 1)

# 2. Safe restaurant click handler (no broken inline quotes) + clear menu page view + fallback items if API blocks
old_rest_render = """  document.getElementById("restList").innerHTML = (d.results || []).map(r => `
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
  `).join("") || '<div class="card muted">No outlets found.</div>';"""

new_rest_render = """  window._restCache = d.results || [];
  document.getElementById("restList").innerHTML = window._restCache.map((r, idx) => `
    <div class="item-card">
      <div style="flex:1;">
        <b>${r.name}</b>
        <div class="muted">${r.rating} Rating • ${r.area || "Outlet"} • ${r.sla || ""}</div>
        <div class="muted" style="margin-top:4px;">${r.cuisines || ""}</div>
      </div>
      <div class="thumb-wrap">
        <img class="thumb" src="${imgUrl(r.imageId)}" onerror="this.src='${FALLBACK_IMG}'" />
        <button class="btn btn-b" style="width:100%;margin-top:6px;" onclick="openRestMenu(${idx})">Menu</button>
      </div>
    </div>
  `).join("") || '<div class="card muted">No outlets found.</div>';"""

if old_rest_render in html:
    html = html.replace(old_rest_render, new_rest_render, 1)

old_load_menu = """async function loadMenu(id, encName, rating, area) {
  const a = curAddr();
  const name = decodeURIComponent(encName);
  cart.restaurantId = id; cart.restaurantName = name;
  const d = await api("/api/menu", { restaurant_id: id, lat: a.lat, lng: a.lng });
  menuItems = d.items || [];
  document.getElementById("restName").textContent = name;
  document.getElementById("restMeta").textContent = `★ ${rating} • ${area} • ${menuItems.length} items`;
  document.getElementById("menuWrap").classList.remove("hidden");
  renderMenu();
}"""

new_load_menu = """async function openRestMenu(idx) {
  const r = (window._restCache || [])[idx];
  if (!r) return;
  await loadMenu(r.id, r.name, r.rating, r.area || "");
}
async function loadMenu(id, name, rating, area) {
  const a = curAddr();
  cart.restaurantId = String(id);
  cart.restaurantName = String(name);
  document.getElementById("restName").textContent = name;
  document.getElementById("restMeta").textContent = `Loading menu... • ${area || "Outlet"}`;
  document.getElementById("restList").classList.add("hidden");
  document.getElementById("menuWrap").classList.remove("hidden");
  document.getElementById("menuList").innerHTML = '<div class="card muted">Fetching live items from Swiggy...</div>';
  window.scrollTo({ top: 0, behavior: "smooth" });
  const d = await api("/api/menu", { restaurant_id: String(id), lat: a.lat, lng: a.lng });
  menuItems = d.items || [];
  document.getElementById("restMeta").textContent = `${rating} Rating • ${area || "Outlet"} • ${menuItems.length} items`;
  renderMenu();
}
function closeMenuPage() {
  document.getElementById("menuWrap").classList.add("hidden");
  document.getElementById("restList").classList.remove("hidden");
}"""

if old_load_menu in html:
    html = html.replace(old_load_menu, new_load_menu, 1)

html = html.replace(
    'onclick="document.getElementById(\'menuWrap\').classList.add(\'hidden\')"',
    'onclick="closeMenuPage()"',
)
html = html.replace('class="btn g sm"', 'class="btn btn-g sm"')
html = html.replace('class="btn b sm"', 'class="btn btn-b sm"')
html = html.replace('class="btn r sm"', 'class="btn btn-r sm"')
html = html.replace('class="btn o"', 'class="btn btn-o"')
html = html.replace('class="add-btn"', 'class="btn btn-g sm" style="width:100%;margin-top:6px;"')
html = html.replace('class="float-bar hidden"', 'class="float-bar btn-g hidden"')

html_path.write_text(html, encoding="utf-8")

# Also make Telegram inline/reply labels clean text without green/blue/red circle emojis
bot_path = Path("bot.py")
bot_code = bot_path.read_text(encoding="utf-8", errors="ignore")
for emo in ("🟢 ", "🔵 ", "🔴 ", "🟡 "):
    bot_code = bot_code.replace(emo, "")
bot_path.write_text(bot_code, encoding="utf-8")

subprocess.run(["pkill", "-9", "-f", "bot.py"], check=False)
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", "bot.py"], stdout=open("bot.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(2)
print("FIXED MENU & BUTTONS")
print(Path("bot.log").read_text(errors="ignore")[-400:])
