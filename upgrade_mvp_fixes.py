#!/usr/bin/env python3
"""AppFactory MVP fixes: textboxes, images, specials, drag sort, loyalty, hamburger."""
from pathlib import Path
import json, sys

p = Path("app.py")
s = p.read_text(encoding="utf-8")
Path("app.py.before_mvp_fixes").write_text(s, encoding="utf-8")
warn = []

def rep(old, new, label, count=1):
    global s
    if old not in s:
        warn.append(label); return
    s = s.replace(old, new, count)

# ---------- 1. Textboxes: remove button + empty textbox auto-removes ----------
rep(".htxt.sel .rh{display:block}",
    ".htxt.sel .rh{display:block}\n"
    ".removeText{position:absolute;left:-10px;top:-30px;width:24px;height:24px;border-radius:50%;"
    "background:#dc2626;color:#fff;display:none;place-items:center;font-weight:900;cursor:pointer;z-index:8}\n"
    ".htxt.sel .removeText{display:grid}", "textbox-remove-css")

rep("el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class=\"rh ${c}\" data-corner=\"${c}\"></span>`).join('');",
    "el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class=\"rh ${c}\" data-corner=\"${c}\"></span>`).join('')"
    "+'<span class=\"removeText\" title=\"Remove textbox\">&times;</span>';", "textbox-remove-button")

rep(""" el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;""",
    """ el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;
  if(e.target.classList.contains('removeText')){
   state.header_texts=state.header_texts.filter(x=>x.id!==t.id);
   selText=null;renderHero();changed();announce('Textbox removed');return;}""", "textbox-remove-action")

rep("el.addEventListener('blur',()=>{el.contentEditable='false';changed();renderHero();},{once:true});",
    """el.addEventListener('blur',()=>{
   t.text=el.innerText.trim();el.contentEditable='false';
   if(!t.text){state.header_texts=state.header_texts.filter(x=>x.id!==t.id);announce('Empty textbox removed');}
   changed();renderHero();},{once:true});""", "textbox-empty-removes")

rep(""" el.addEventListener('keydown',e=>{
  if(e.key==='ArrowLeft')""",
    """ el.addEventListener('keydown',e=>{
  if(e.key==='Delete'&&el.contentEditable!=='true'){
   state.header_texts=state.header_texts.filter(x=>x.id!==t.id);renderHero();changed();return;}
  if(e.key==='ArrowLeft')""", "textbox-delete-key")

# ---------- 2. Item images can never overflow/hide card content ----------
rep(".itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px}",
    ".itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px;align-items:start}",
    "grid-align")
rep(".imgArea{height:170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative}",
    ".imgArea{height:170px;flex:0 0 170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative;overflow:hidden}",
    "imgarea-fixed")
rep(".imgArea img{width:100%;height:100%;object-fit:cover}",
    ".imgArea img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}",
    "imgarea-fit")
rep(".cardBody{padding:12px}",
    ".cardBody{padding:12px;min-width:0;position:relative;background:#fff}", "cardbody-layer")

# ---------- 3. Specials: none by default, shown exactly once ----------
rep('ticker_items=[Ticker(text="Special — tap an item to shop", target_type="item", target=items[0].name if items else "")]))',
    'ticker_items=[]))', "specials-no-default")
rep("track.innerHTML=html+html||'<button>No specials yet — click + Special</button>';",
    "track.innerHTML=html;track.closest('.tickerBar').style.display=state.ticker_items.length?'flex':'none';",
    "specials-single-studio")
rep("const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');$('tick').innerHTML=links+links||'Welcome';",
    "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');"
    "$('tick').innerHTML=links;$('tick').parentElement.style.display=store.ticker_items.length?'block':'none';",
    "specials-single-store")
rep("@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}",
    "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}",
    "ticker-single-pass", count=2)

# Clean the old seeded placeholder out of existing saved stores
dbf = Path("appfactory_mvp.json")
if dbf.exists():
    try:
        db = json.loads(dbf.read_text())
        for st in db.values():
            st["ticker_items"] = [t for t in st.get("ticker_items", [])
                                  if t.get("text") != "Special — tap an item to shop"]
        dbf.write_text(json.dumps(db, indent=2))
        print("Removed default Special placeholder from saved stores.")
    except Exception as e:
        print("Saved-store cleanup skipped:", e)

# ---------- 4. Drag to sort: whole card, no button ----------
rep('<button class="light" draggable="true" ondragstart="dragIdx=${i}" ondragover="event.preventDefault()" ondrop="dropItem(${i})">Drag to sort</button>',
    '', "drag-button-removed")
rep("||'<p style=\"padding:16px\">No items yet — click + Item.</p>';\n}",
    """||'<p style="padding:16px">No items yet — click + Item.</p>';
 grid.querySelectorAll('.itemCard').forEach(card=>{
  card.addEventListener('mousedown',e=>{
   selItem=+card.dataset.i;
   card.draggable=!e.target.closest('input,textarea,select,button,.imgArea');
   grid.querySelectorAll('.itemCard').forEach(c=>c.classList.remove('sel'));card.classList.add('sel');});
  card.addEventListener('click',e=>{if(!e.target.closest('input,textarea,select,button,.imgArea'))selItem=+card.dataset.i;});
  card.addEventListener('dragstart',()=>{dragIdx=+card.dataset.i;card.style.opacity=.45;});
  card.addEventListener('dragend',()=>{card.style.opacity=1;card.draggable=false;});
  card.addEventListener('dragover',e=>e.preventDefault());
  card.addEventListener('drop',e=>{e.preventDefault();const to=+card.dataset.i;
   if(dragIdx===null||dragIdx===to)return;
   const[m]=state.items.splice(dragIdx,1);state.items.splice(to,0,m);dragIdx=null;
   renderItems();changed();announce('Item moved');});
 });
}""", "drag-card-handlers")

# ---------- 5. Loyalty: server accepts a loyalty discount ----------
rep("    lines: List[LineIn]; token: str; currency: str = \"USD\"; fulfillment: str = \"\"; shipping_cents: int = 0",
    "    lines: List[LineIn]; token: str; currency: str = \"USD\"; fulfillment: str = \"\"; shipping_cents: int = 0; loyalty_discount_cents: int = 0",
    "order-loyalty-field")
rep("def calc_order(store, lines, shipping=0):",
    "def calc_order(store, lines, shipping=0, loyalty_discount=0):", "calc-loyalty-arg")
rep('return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, "total_cents": sub + shipping + tax}',
    'discount = min(max(loyalty_discount, 0), sub + shipping + tax)\n'
    '    return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, '
    '"loyalty_discount_cents": discount, "total_cents": sub + shipping + tax - discount}',
    "calc-loyalty-total")
rep("totals = calc_order(st, r.lines, r.shipping_cents)",
    "totals = calc_order(st, r.lines, r.shipping_cents, r.loyalty_discount_cents)", "order-loyalty-pass")

# ---------- 6. Storefront: hamburger menu + Loyalty Rewards interface ----------
rep(".placeholder{height:170px;display:grid;place-items:center;background:#e5e7eb;font-weight:900;color:#475569}",
    ".placeholder{height:170px;display:grid;place-items:center;background:#e5e7eb;font-weight:900;color:#475569}\n"
    ".menuBtn{position:absolute;top:16px;right:16px;z-index:12;background:rgba(0,0,0,.6)}\n"
    ".menuDrop{position:absolute;top:62px;right:16px;z-index:12;background:#fff;border-radius:14px;box-shadow:0 18px 40px rgba(0,0,0,.3);min-width:190px;display:none;overflow:hidden}\n"
    ".menuDrop.open{display:block}.menuDrop a{display:block;padding:13px 16px;color:#111;text-decoration:none}.menuDrop a:hover{background:#f1f5f9}",
    "hamburger-css")

rep('<main class="wrap"><h2 id="storeTitle">Catalog</h2><div class="grid" id="grid"></div></main>',
    '<main class="wrap"><section id="loyaltySection" style="background:#fff;border-radius:18px;'
    'box-shadow:0 8px 28px rgba(0,0,0,.07);padding:20px;margin-bottom:20px"><h2 style="margin-top:0">Loyalty Rewards</h2>'
    '<div id="loyaltyBox"></div></section><h2 id="storeTitle">Catalog</h2><div class="grid" id="grid"></div></main>',
    "loyalty-section")

rep("let store=null,current=null,cart=JSON.parse(localStorage.getItem(CK)||'[]');",
    "let store=null,current=null,cart=JSON.parse(localStorage.getItem(CK)||'[]');\n"
    "let loyalty=JSON.parse(localStorage.getItem(LK)||'null');\n"
    "let selectedReward=localStorage.getItem(LK+'-reward')||'';\n"
    "const REWARDS=[{id:'r5',name:'$5 off your order',cost:100,discount:500},"
    "{id:'r15',name:'$15 off your order',cost:250,discount:1500},"
    "{id:'freebie',name:'Freebie credit ($25)',cost:500,discount:2500}];", "loyalty-state")

rep("$('fulfillment').innerHTML=store.fulfillment.map(f=>`<option>${esc(f)}</option>`).join('');render();draw();}",
    "$('fulfillment').innerHTML=store.fulfillment.map(f=>`<option>${esc(f)}</option>`).join('');\n"
    " $('hero').insertAdjacentHTML('beforeend',`<button class=\"menuBtn\" aria-label=\"Menu\" "
    "onclick=\"document.getElementById('menuDrop').classList.toggle('open')\">&#9776; Menu</button>"
    "<nav class=\"menuDrop\" id=\"menuDrop\"><a href=\"#grid\">Catalog</a>"
    "<a href=\"#loyaltySection\">Loyalty Rewards</a>"
    "<a href=\"#\" onclick=\"toggleCart(true);return false\">Cart</a>"
    "<a href=\"#\" onclick=\"openCheckout();return false\">Checkout</a></nav>`);\n"
    " render();draw();renderLoyalty();}", "hamburger-insert")

rep("function render(){",
    """function renderLoyalty(){
 const box=$('loyaltyBox');if(!box)return;
 if(!loyalty||!loyalty.registered){
  box.innerHTML=`<p>Join free and earn 1 point for every $1 you spend, plus <b>100 welcome points</b>.</p>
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

rep("function draw(){const sub=cart.reduce((a,l)=>a+l.unit*l.qty,0),tax=Math.floor((sub*store.tax_rate_bps+5000)/10000);",
    "function draw(){const sub=cart.reduce((a,l)=>a+l.unit*l.qty,0),tax=Math.floor((sub*store.tax_rate_bps+5000)/10000),disc=Math.min(appliedDiscount(),sub+tax);",
    "draw-discount")
rep("${money(tax)}<br><b>Total ${money(sub+tax)}</b>",
    "${money(tax)}<br>Loyalty discount -${money(disc)}<br><b>Total ${money(sub+tax-disc)}</b>",
    "draw-discount-line")
rep("shipping_cents:0})});", "shipping_cents:0,loyalty_discount_cents:appliedDiscount())});", "pay-discount")
rep("if(SIM)localStorage.setItem(LK,JSON.stringify({code:$('loyal').value||'DEMO100',points:pts}));",
    """if(SIM||loyalty){
  const reward=REWARDS.find(x=>x.id===selectedReward);
  if(!loyalty||!loyalty.registered)loyalty={registered:true,name:'Demo Member',code:$('loyal').value||'DEMO100',points:0};
  loyalty.points=Math.max(0,(loyalty.points||0)+pts-(reward?reward.cost:0));
  selectedReward='';localStorage.setItem(LK+'-reward','');
  localStorage.setItem(LK,JSON.stringify(loyalty));renderLoyalty();}""", "pay-points")

# ---------- 7. Studio canvas hamburger (preview) ----------
rep('<button class="light" onclick="addTextbox()">+ Textbox</button></div>',
    '<span><button class="light" onclick="addTextbox()">+ Textbox</button> '
    '<button class="light" onclick="document.getElementById(\'studioMenu\').style.display='
    'document.getElementById(\'studioMenu\').style.display===\'block\'?\'none\':\'block\'">&#9776;</button></span></div>'
    '<div id="studioMenu" style="display:none;position:absolute;top:58px;right:16px;z-index:9;background:#fff;'
    'color:#111;border-radius:12px;box-shadow:0 16px 36px rgba(0,0,0,.3);padding:10px 14px">'
    'Home &middot; Catalog &middot; Loyalty &middot; Cart</div>', "studio-hamburger")

p.write_text(s, encoding="utf-8")
print("Patched app.py. Backup: app.py.before_mvp_fixes")
if warn:
    print("WARNING - patterns not found (version drift):", ", ".join(warn))
    sys.exit(2)
print("All fixes applied.")