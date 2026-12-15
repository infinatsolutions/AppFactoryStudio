#!/usr/bin/env python3
"""Final MVP fixes v4-fixed: upload bar hides, redundant +Textbox removed,
seamless faster ticker, Specials carry a server-validated PROMO CODE.
simulate() is verified byte-identical before anything is written."""
from pathlib import Path
import re, shutil, subprocess, sys, tempfile

p = Path("app.py")
orig = p.read_text(encoding="utf-8")
Path("app.py.before_v4fixed").write_text(orig, encoding="utf-8")
warn = []

STUDIO = "# STUDIO — mirrors the whiteboard sketch"
STORE  = "# STOREFRONT — same data, customer runtime"
if STUDIO not in orig or STORE not in orig:
    print("ABORTED: not the Whiteboard Editor file."); sys.exit(1)
pre, rest = orig.split(STUDIO, 1)
studio, store = rest.split(STORE, 1)

def sim_block(t):
    a = t.find("async function simulate(){"); b = t.find("function exitSim()", a)
    return t[a:b] if a >= 0 and b > a else ""
SIM = sim_block(orig)

def rep(seg, old, new, label):
    if old not in seg: warn.append(label); return seg
    return seg.replace(old, new, 1)

# ---------- Server: Specials gain promo fields; orders accept a code ----------
pre = rep(pre,
 "class Ticker(BaseModel):\n    id: str = \"\"; text: str; target_type: str = \"item\"; target: str = \"\"",
 "class Ticker(BaseModel):\n    id: str = \"\"; text: str; target_type: str = \"item\"; target: str = \"\"\n"
 "    promo_code: str = \"\"; discount_percent: int = 0", "ticker-model")
pre = rep(pre,
 '    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0; loyalty_discount_cents: int = 0',
 '    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0; loyalty_discount_cents: int = 0; promo_code: str = ""',
 "order-promo-field")
pre = rep(pre, "def calc_order(store, lines, shipping=0, loyalty_discount=0):",
 "def calc_order(store, lines, shipping=0, loyalty_discount=0, promo_code=\"\"):", "calc-promo-arg")
pre = rep(pre,
 "    sub = sum(x[\"line_cents\"] for x in calc)\n    tax = (sub * store.tax_rate_bps + 5000) // 10000",
 "    sub = sum(x[\"line_cents\"] for x in calc)\n    tax = (sub * store.tax_rate_bps + 5000) // 10000\n"
 "    promo = next((t for t in store.ticker_items if t.promo_code and "
 "t.promo_code.upper() == (promo_code or \"\").strip().upper()), None)\n"
 "    promo_discount = ((sub * promo.discount_percent + 50) // 100) if promo else 0",
 "calc-promo-lookup")
pre = rep(pre, '"loyalty_discount_cents": discount, "total_cents": sub + shipping + tax - discount}',
 '"loyalty_discount_cents": discount, "promo_discount_cents": promo_discount, '
 '"total_cents": sub + shipping + tax - discount - promo_discount}', "calc-promo-total")
pre = rep(pre, "totals = calc_order(st, r.lines, r.shipping_cents, r.loyalty_discount_cents)",
 "totals = calc_order(st, r.lines, r.shipping_cents, r.loyalty_discount_cents, r.promo_code)", "order-promo-pass")

# ---------- Studio: hide upload bar on success/cancel; drop redundant button ----------
studio = rep(studio, "function cancelUpload(){if(uploadXHR)uploadXHR.abort();$('progressMsg').textContent=' Cancelled';}",
 "function cancelUpload(){if(uploadXHR)uploadXHR.abort();$('progressWrap').style.display='none';}", "upload-cancel")
studio = rep(studio, "if(d.kind!=='video'){state.hero_media=d.url;state.hero_poster='';renderHero();}",
 "if(d.kind!=='video'){state.hero_media=d.url;state.hero_poster='';$('progressWrap').style.display='none';renderHero();}",
 "upload-image-done")
studio = rep(studio,
 "if(d.status==='ready'){state.hero_media=d.url||state.hero_media;state.hero_poster=d.poster||'';\n   state.hero_status=d.message;renderHero();changed();return;}",
 "if(d.status==='ready'){state.hero_media=d.url||state.hero_media;state.hero_poster=d.poster||'';\n"
 "   state.hero_status=d.message;$('progressWrap').style.display='none';renderHero();changed();return;}",
 "upload-video-done")
studio = rep(studio,
 '  <button class="light" onclick="addTextbox()">+ Textbox</button>\n', "", "remove-lower-textbox")

# ---------- Studio: seamless, faster ticker + promo fields on Specials ----------
studio = rep(studio, "animation:tick 20s linear infinite",
 "animation:tick 12s linear infinite", "ticker-speed-studio")
studio = rep(studio, "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}",
 "@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}\n"
 ".tickSeq{display:inline-flex;flex-shrink:0}", "ticker-loop-studio")
studio = rep(studio,
 "track.innerHTML=html;track.closest('.tickerBar').style.display=state.ticker_items.length?'flex':'none';",
 "track.innerHTML='<span class=\"tickSeq\">'+html+'</span><span class=\"tickSeq\" aria-hidden=\"true\">'+html+'</span>';"
 "track.closest('.tickerBar').style.display=state.ticker_items.length?'flex':'none';", "ticker-track-studio")
studio = rep(studio,
 "state.ticker_items.push({id:'sp-'+Date.now(),text:'New special — click to edit',target_type:'item',target:state.items[0]?.name||''});",
 "state.ticker_items.push({id:'sp-'+Date.now(),text:'New special — click to edit',target_type:'item',"
 "target:state.items[0]?.name||'',promo_code:'',discount_percent:10});", "special-defaults")
studio = rep(studio,
 ' <label>Tap target</label><select id="spTarget">${state.items.map(it=>`<option ${s.target===it.name?\'selected\':\'\'}>${esc(it.name)}</option>`).join(\'\')}</select>',
 ' <label>Tap target</label><select id="spTarget">${state.items.map(it=>`<option ${s.target===it.name?\'selected\':\'\'}>${esc(it.name)}</option>`).join(\'\')}</select>\n'
 ' <label>Promo code (injected into the cart when tapped)</label><input id="spPromo" value="${esc(s.promo_code||\'\')}" placeholder="e.g. PIZZA20">\n'
 ' <label>Discount % when code is applied</label><input id="spDiscount" type="number" min="0" max="100" value="${s.discount_percent??10}">',
 "special-promo-fields")
studio = rep(studio,
 "function saveSpecial(i){state.ticker_items[i].text=$('spText').value;state.ticker_items[i].target=$('spTarget').value;",
 "function saveSpecial(i){const sp=state.ticker_items[i];sp.text=$('spText').value;sp.target=$('spTarget').value;\n"
 " sp.promo_code=$('spPromo').value.trim().toUpperCase();"
 "sp.discount_percent=Math.min(100,Math.max(0,parseInt($('spDiscount').value||0)));",
 "special-promo-save")

# ---------- Storefront core: ONLY the ticker line + speed (catalog untouched) ----------
store = rep(store, "animation:tick 22s linear infinite", "animation:tick 12s linear infinite", "ticker-speed-store")
store = rep(store, "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}",
 "@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}\n"
 ".tickSeq{display:inline-flex;flex-shrink:0}", "ticker-loop-store")
store = rep(store,
 "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');$('tick').innerHTML=links;"
 "$('tick').parentElement.style.display=store.ticker_items.length?'block':'none';",
 "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');"
 "$('tick').innerHTML='<span class=\"tickSeq\">'+links+'</span><span class=\"tickSeq\" aria-hidden=\"true\">'+links+'</span>';"
 "$('tick').parentElement.style.display=store.ticker_items.length?'block':'none';", "ticker-track-store")

# ---------- Promo behavior lives in the isolated loyalty overlay (fail-safe) ----------
store = rep(store, "let taxBps=0;",
 "let taxBps=0,specials=[],appliedPromo=null;\n"
 " const promoKey=(sim?'sim-promo-':'promo-')+id;\n"
 " try{appliedPromo=JSON.parse(localStorage.getItem(promoKey)||'null')}catch(e){}\n"
 " function promoDisc(sub){return appliedPromo?Math.round(sub*(appliedPromo.discount_percent||0)/100):0}\n"
 " function toastPromo(msg){let t=document.getElementById('afPromoToast');\n"
 "  if(!t){t=document.createElement('div');t.id='afPromoToast';document.body.appendChild(t)}\n"
 "  t.textContent=msg;t.style.cssText='position:fixed;top:14px;left:50%;transform:translateX(-50%);z-index:99;"
 "background:#111827;color:#fff;padding:11px 18px;border-radius:999px;font-weight:800';\n"
 "  clearTimeout(t._h);t._h=setTimeout(()=>t.remove(),2600)}\n"
 " function applyPromoObj(sp){if(!sp||!sp.promo_code)return;appliedPromo=sp;"
 "localStorage.setItem(promoKey,JSON.stringify(sp));const st=document.getElementById('afPromoStatus');"
 "if(st)st.textContent='Applied: '+sp.promo_code+' ('+sp.discount_percent+'% off)';applyTotals();"
 "toastPromo('Promo '+sp.promo_code+' applied - '+sp.discount_percent+'% off')}\n"
 " document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('.tickerTrack a');"
 "if(!a||!specials.length)return;const links=[...document.querySelectorAll('.tickerTrack a')];"
 "const sp=specials[links.indexOf(a)%specials.length];if(sp)applyPromoObj(sp)});", "promo-vars")

store = rep(store,
 "function applyTotals(){const t=document.getElementById('totals');if(!t||!member)return;const d=disc();if(!d)return;\n"
 "  const sub=subtotal(),tax=Math.floor((sub*taxBps+5000)/10000),dd=Math.min(d,sub+tax);\n"
 "  t.innerHTML='<p>Subtotal '+money(sub)+'<br>Tax '+money(tax)+'<br>Loyalty discount -'+money(dd)+'<br><b>Total '+money(sub+tax-dd)+'</b></p>';",
 """function applyTotals(){const t=document.getElementById('totals');if(!t)return;const d=disc();
  const sub=subtotal(),tax=Math.floor((sub*taxBps+5000)/10000),pd=promoDisc(sub);if(!d&&!pd)return;
  const dd=Math.min(d+pd,sub+tax);const rows=['<p>Subtotal '+money(sub),'Tax '+money(tax)];
  if(d)rows.push('Loyalty discount -'+money(d));
  if(pd)rows.push('Promo discount -'+money(pd));
  rows.push('<b>Total '+money(sub+tax-dd)+'</b></p>');t.innerHTML=rows.join('<br>');""",
 "promo-totals")

store = rep(store,
 "if(u.includes('/api/orders/')&&opts&&opts.body){try{const b=JSON.parse(opts.body);const d=disc();\n"
 "   if(d){b.loyalty_discount_cents=d;a=[url,Object.assign({},opts,{body:JSON.stringify(b)})]}}catch(e){}}",
 "if(u.includes('/api/orders/')&&opts&&opts.body){try{const b=JSON.parse(opts.body);const d=disc();\n"
 "   if(d)b.loyalty_discount_cents=d;if(appliedPromo)b.promo_code=appliedPromo.promo_code;\n"
 "   if(d||appliedPromo)a=[url,Object.assign({},opts,{body:JSON.stringify(b)})]}catch(e){}}", "promo-order")

store = rep(store,
 "  fetch('/api/stores/'+id).then(r=>r.json()).then(st=>{taxBps=st.tax_rate_bps||0;renderLoy();applyTotals()}).catch(()=>renderLoy());",
 "  fetch('/api/stores/'+id).then(r=>r.json()).then(st=>{taxBps=st.tax_rate_bps||0;"
 "specials=(st.ticker_items||[]).filter(x=>x.promo_code&&x.discount_percent>0);"
 "if(appliedPromo&&!specials.some(x=>x.promo_code===appliedPromo.promo_code))appliedPromo=null;"
 "renderLoy();insertPromoUI();applyTotals()}).catch(()=>renderLoy());", "promo-load")

store = rep(store, " function init(n){",
 " function insertPromoUI(){const totals=document.getElementById('totals');\n"
 "  if(!totals||document.getElementById('afPromo'))return;\n"
 "  const d=document.createElement('div');d.id='afPromo';d.style.margin='10px 0';\n"
 "  d.innerHTML='<label style=\"font-weight:700\">Promo code</label><div style=\"display:flex;gap:7px\">'\n"
 "  +'<input id=\"afPromoInput\" placeholder=\"Enter code\" style=\"flex:1\">'\n"
 "  +'<button id=\"afPromoApply\">Apply</button></div><div id=\"afPromoStatus\" style=\"font-size:13px;color:#047857\">'\n"
 "  +(appliedPromo?('Applied: '+appliedPromo.promo_code+' ('+appliedPromo.discount_percent+'% off)'):'')+'</div>';\n"
 "  totals.parentNode.insertBefore(d,totals);\n"
 "  document.getElementById('afPromoApply').onclick=()=>{const code=document.getElementById('afPromoInput').value.trim().toUpperCase();\n"
 "   const sp=specials.find(x=>x.promo_code.toUpperCase()===code);\n"
 "   if(sp)applyPromoObj(sp);else document.getElementById('afPromoStatus').textContent='Code not recognized.'}}\n"
 " function init(n){", "promo-ui")

if warn: print("ABORTED - nothing written:", ", ".join(warn)); sys.exit(2)
new = pre + STUDIO + studio + STORE + store
if sim_block(new) != SIM: print("ABORTED: simulate() would change."); sys.exit(2)

node = shutil.which("node")
if node:
    for i, js in enumerate(re.findall(r"<script>(.*?)</script>", new, re.S)):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(js); tmp = f.name
        r = subprocess.run([node, "--check", tmp], capture_output=True, text=True)
        if r.returncode != 0: print(f"ABORTED: JS block {i} fails syntax check:\n{r.stderr[:800]}"); sys.exit(2)
    print("JavaScript syntax check: PASS")

p.write_text(new, encoding="utf-8")
print("Patched app.py (backup: app.py.before_v4fixed). simulate() verified unchanged.")