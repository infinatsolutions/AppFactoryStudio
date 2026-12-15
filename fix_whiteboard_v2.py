#!/usr/bin/env python3
"""Simulator-safe fixes for AppFactory MVP - Whiteboard Editor.
Fixes: textbox removal, image overflow, single/no-default Specials,
card drag-sort, Loyalty Rewards + registration, hamburger menu.
Does NOT touch simulate()/saveNow()/exitSim(). Aborts without writing on drift."""
from pathlib import Path
import json, sys

p = Path("app.py")
orig = p.read_text(encoding="utf-8")
Path("app.py.whiteboard.bak").write_text(orig, encoding="utf-8")
warn = []

STUDIO_MARK = "# STUDIO — mirrors the whiteboard sketch"
STORE_MARK  = "# STOREFRONT — same data, customer runtime"
if STUDIO_MARK not in orig or STORE_MARK not in orig:
    print("Section markers not found - this is not the Whiteboard Editor file. Aborting."); sys.exit(1)

pre, rest   = orig.split(STUDIO_MARK, 1)
studio, store = rest.split(STORE_MARK, 1)

def sim_block(txt):
    a = txt.find("async function simulate(){")
    b = txt.find("function exitSim()", a)
    return txt[a:b] if a >= 0 and b > a else ""
SIM_BEFORE = sim_block(orig)

def rep(seg, old, new, label):
    if old not in seg:
        warn.append(label); return seg
    return seg.replace(old, new, 1)

# ================= PRE (models/server): no-default Special + loyalty discount field
pre = rep(pre,
 'ticker_items=[Ticker(text="Special — tap an item to shop", target_type="item", target=items[0].name if items else "")]))',
 'ticker_items=[]))', "specials-no-default")
pre = rep(pre,
 '    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0',
 '    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0; loyalty_discount_cents: int = 0',
 "order-loyalty-field")
pre = rep(pre, "def calc_order(store, lines, shipping=0):",
 "def calc_order(store, lines, shipping=0, loyalty_discount=0):", "calc-loyalty-arg")
pre = rep(pre,
 'return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, "total_cents": sub + shipping + tax}',
 'discount = min(max(loyalty_discount, 0), sub + shipping + tax)\n'
 '    return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, '
 '"loyalty_discount_cents": discount, "total_cents": sub + shipping + tax - discount}', "calc-loyalty-total")
pre = rep(pre, "totals = calc_order(st, r.lines, r.shipping_cents)",
 "totals = calc_order(st, r.lines, r.shipping_cents, r.loyalty_discount_cents)", "order-loyalty-pass")

# ================= STUDIO ONLY
# 1) Textbox remove (x) + empty textbox auto-removes
studio = rep(studio, ".htxt.sel .rh{display:block}",
 ".htxt.sel .rh{display:block}\n"
 ".removeText{position:absolute;left:-10px;top:-32px;width:24px;height:24px;border-radius:50%;background:#dc2626;"
 "color:#fff;display:none;place-items:center;font-weight:900;cursor:pointer;z-index:8}\n.htxt.sel .removeText{display:grid}",
 "textbox-css")
studio = rep(studio,
 "el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class=\"rh ${c}\" data-corner=\"${c}\"></span>`).join('');",
 "el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class=\"rh ${c}\" data-corner=\"${c}\"></span>`).join('')"
 "+'<span class=\"removeText\" title=\"Remove textbox\">&times;</span>';", "textbox-x")
studio = rep(studio,
 """ el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;""",
 """ el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;
  if(e.target.classList.contains('removeText')){
   state.header_texts=state.header_texts.filter(x=>x.id!==t.id);selText=null;renderHero();changed();
   announce('Textbox removed');return;}""", "textbox-x-action")
studio = rep(studio,
 "el.addEventListener('blur',()=>{el.contentEditable='false';changed();renderHero();},{once:true});",
 """el.addEventListener('blur',()=>{t.text=el.innerText.trim();el.contentEditable='false';
   if(!t.text){state.header_texts=state.header_texts.filter(x=>x.id!==t.id);announce('Empty textbox removed');}
   changed();renderHero();},{once:true});""", "textbox-empty")

# 2) Item image can never overflow/hide card fields (Studio CSS only)
studio = rep(studio,
 ".itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px}",
 ".itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px;align-items:start}",
 "grid-align")
studio = rep(studio,
 ".imgArea{height:170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative}",
 ".imgArea{height:170px;flex:0 0 170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative;overflow:hidden}",
 "imgarea-fixed")
studio = rep(studio, ".imgArea img{width:100%;height:100%;object-fit:cover}",
 ".imgArea img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}", "imgarea-fit")
studio = rep(studio, ".cardBody{padding:12px}",
 ".cardBody{padding:12px;min-width:0;position:relative;background:#fff}", "cardbody")

# 3) Single Special, none by default (Studio ticker)
studio = rep(studio,
 "track.innerHTML=html+html||'<button>No specials yet — click + Special</button>';",
 "track.innerHTML=html;track.closest('.tickerBar').style.display=state.ticker_items.length?'flex':'none';",
 "ticker-single-studio")
studio = rep(studio, "@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}",
 "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}", "ticker-anim-studio")

# 4) Drag to sort = drag the card itself (no button)
studio = rep(studio,
 '    <button class="light" draggable="true" ondragstart="dragIdx=${i}" ondragover="event.preventDefault()" ondrop="dropItem(${i})">Drag to sort</button>\n',
 '', "drag-button-removed")
studio = rep(studio,
 "||'<p style=\"padding:16px\">No items yet — click + Item.</p>';\n}",
 """||'<p style="padding:16px">No items yet — click + Item.</p>';
 grid.querySelectorAll('.itemCard').forEach(card=>{
  card.addEventListener('mousedown',e=>{
   selItem=+card.dataset.i;
   card.draggable=!e.target.closest('input,textarea,select,button,.imgArea');
   grid.querySelectorAll('.itemCard').forEach(c=>c.classList.remove('sel'));card.classList.add('sel');});
  card.addEventListener('dragstart',()=>{dragIdx=+card.dataset.i;card.style.opacity=.45;});
  card.addEventListener('dragend',()=>{card.style.opacity=1;card.draggable=false;});
  card.addEventListener('dragover',e=>e.preventDefault());
  card.addEventListener('drop',e=>{e.preventDefault();const to=+card.dataset.i;
   if(dragIdx===null||dragIdx===to)return;
   const[m]=state.items.splice(dragIdx,1);state.items.splice(to,0,m);dragIdx=null;
   renderItems();changed();announce('Item moved');});
 });
}""", "drag-card")

# ================= STOREFRONT (additive only; load/data path untouched)
store = rep(store, "@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}",
 "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}", "ticker-anim-store")
store = rep(store,
 "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');$('tick').innerHTML=links+links||'Welcome';",
 "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');"
 "$('tick').innerHTML=links;$('tick').parentElement.style.display=store.ticker_items.length?'block':'none';",
 "ticker-single-store")

# 6) Hamburger menu (inserted into hero after it renders; no load changes)
store = rep(store,
 ".placeholder{height:170px;display:grid;place-items:center;background:#e5e7eb;font-weight:900;color:#475569}",
 ".placeholder{height:170px;display:grid;place-items:center;background:#e5e7eb;font-weight:900;color:#475569}\n"
 ".menuBtn{position:absolute;top:16px;right:16px;z-index:12;background:rgba(0,0,0,.6)}\n"
 ".menuDrop{position:absolute;top:62px;right:16px;z-index:12;background:#fff;border-radius:14px;box-shadow:0 18px 40px rgba(0,0,0,.3);min-width:190px;display:none;overflow:hidden}\n"
 ".menuDrop.open{display:block}.menuDrop a{display:block;padding:13px 16px;color:#111;text-decoration:none}",
 "hamburger-css")
store = rep(store,
 "$('fulfillment').innerHTML=store.fulfillment.map(f=>`<option>${esc(f)}</option>`).join('');render();draw();}",
 "$('fulfillment').innerHTML=store.fulfillment.map(f=>`<option>${esc(f)}</option>`).join('');\n"
 " $('hero').insertAdjacentHTML('beforeend',`<button class=\"menuBtn\" aria-label=\"Menu\" "
 "onclick=\"document.getElementById('menuDrop').classList.toggle('open')\">&#9776; Menu</button>"
 "<nav class=\"menuDrop\" id=\"menuDrop\"><a href=\"#grid\">Catalog</a>"
 "<a href=\"#loyaltySection\">Loyalty Rewards</a>"
 "<a href=\"#\" onclick=\"toggleCart(true);return false\">Cart</a>"
 "<a href=\"#\" onclick=\"openCheckout();return false\">Checkout</a></nav>`);\n"
 " render();draw();renderLoyalty();}", "hamburger-insert")

# 7) Loyalty Rewards: section, registration, points, rewards applied to cart
store = rep(store,
 '<main class="wrap"><h2 id="storeTitle">Catalog</h2><div class="grid" id="grid"></div></main>',
 '<main class="wrap"><section id="loyaltySection" style="background:#fff;border-radius:18px;'
 'box-shadow:0 8px 28px rgba(0,0,0,.07);padding:20px;margin-bottom:20px"><h2 style="margin-top:0">Loyalty Rewards</h2>'
 '<div id="loyaltyBox"></div></section><h2 id="storeTitle">Catalog</h2><div class="grid" id="grid"></div></main>',
 "loyalty-section")
store = rep(store,
 "let store=null,current=null,cart=JSON.parse(localStorage.getItem(CK)||'[]');",
 "let store=null,current=null,cart=(function(){try{return JSON.parse(localStorage.getItem(CK)||'[]')}catch(e){return[]}})();\n"
 "let loyalty=(function(){try{return JSON.parse(localStorage.getItem(LK)||'null')}catch(e){return null}})();\n"
 "let selectedReward=localStorage.getItem(LK+'-reward')||'';\n"
 "const REWARDS=[{id:'r5',name:'$5 off your order',cost:100,discount:500},"
 "{id:'r15',name:'$15 off your order',cost:250,discount:1500},"
 "{id:'freebie',name:'Freebie credit ($25)',cost:500,discount:2500}];", "loyalty-state")
store = rep(store, "function render(){",
 """function renderLoyalty(){
 const box=$('loyaltyBox');if(!box)return;
 if(!loyalty||!loyalty.registered){
  box.innerHTML=`<p>Join free: earn 1 point per $1 spent, plus <b>100 welcome points</b>.</p>
  <div style="display:grid;grid-template-columns:1fr 1fr auto;gap:8px">
  <input id="loyName" placeholder="Your name"><input id="loyEmail" placeholder="Email">
  <button onclick="joinLoyalty()">Join Loyalty</button></div>`;return;}
 box.innerHTML=`<p><b>${esc(loyalty.name||'Member')}</b> &middot; Balance: <b>${loyalty.points} points</b></p>
 ${REWARDS.map(r=>`<div style="display:flex;justify-content:space-between;gap:10px;padding:9px 0;border-top:1px solid #e5e7eb">
  <span>${esc(r.name)}<br><small>${r.cost} points</small></span>
  <button ${loyalty.points<r.cost?'disabled':''} onclick="pickReward('${r.id}')">${selectedReward===r.id?'Applied - tap to remove':'Apply'}</button></div>`).join('')}`;
}
function joinLoyalty(){
 const name=($('loyName')?.value||'').trim(),email=($('loyEmail')?.value||'').trim();
 if(!name||!email.includes('@')){alert('Enter your name and a valid email to join.');return;}
 loyalty={registered:true,name,email,code:'DEMO100',points:100};
 localStorage.setItem(LK,JSON.stringify(loyalty));renderLoyalty();draw();alert('Welcome! 100 points added.');}
function pickReward(id){selectedReward=selectedReward===id?'':id;
 localStorage.setItem(LK+'-reward',selectedReward);renderLoyalty();draw();}
function appliedDiscount(){const r=REWARDS.find(x=>x.id===selectedReward);
 return (r&&loyalty&&loyalty.registered&&loyalty.points>=r.cost)?r.discount:0;}
function render(){""", "loyalty-functions")
store = rep(store,
 "function draw(){const sub=cart.reduce((a,l)=>a+l.unit*l.qty,0),tax=Math.floor((sub*store.tax_rate_bps+5000)/10000);",
 "function draw(){const sub=cart.reduce((a,l)=>a+l.unit*l.qty,0),tax=Math.floor((sub*store.tax_rate_bps+5000)/10000),disc=Math.min(appliedDiscount(),sub+tax);",
 "draw-discount")
store = rep(store, "${money(tax)}<br><b>Total ${money(sub+tax)}</b>",
 "${money(tax)}<br>Loyalty discount -${money(disc)}<br><b>Total ${money(sub+tax-disc)}</b>", "draw-line")
store = rep(store, "shipping_cents:0})});",
 "shipping_cents:0,loyalty_discount_cents:appliedDiscount())});", "pay-discount")
store = rep(store,
 "if(SIM)localStorage.setItem(LK,JSON.stringify({code:$('loyal').value||'DEMO100',points:pts}));",
 """if(loyalty&&loyalty.registered){
  const reward=REWARDS.find(x=>x.id===selectedReward);
  loyalty.points=Math.max(0,(loyalty.points||0)+pts-(reward?reward.cost:0));
  selectedReward='';localStorage.setItem(LK+'-reward','');
  localStorage.setItem(LK,JSON.stringify(loyalty));renderLoyalty();}""", "pay-points")

# ---------- safety gates: refuse to write on any drift; prove simulator untouched
if warn:
    print("ABORTED - nothing written. Patterns not found:", ", ".join(warn)); sys.exit(2)
new = pre + STUDIO_MARK + studio + STORE_MARK + store
if sim_block(new) != SIM_BEFORE:
    print("ABORTED - simulate() would change. Nothing written."); sys.exit(2)

# remove the old seeded placeholder from existing saved stores
dbf = Path("appfactory_mvp.json")
if dbf.exists():
    try:
        db = json.loads(dbf.read_text())
        for st in db.values():
            st["ticker_items"] = [t for t in st.get("ticker_items", [])
                                  if t.get("text") != "Special — tap an item to shop"]
        dbf.write_text(json.dumps(db, indent=2))
    except Exception as e:
        print("Saved-store cleanup skipped:", e)

p.write_text(new, encoding="utf-8")
print("Patched app.py (backup: app.py.whiteboard.bak). simulate() verified unchanged.")