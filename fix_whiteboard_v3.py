#!/usr/bin/env python3
"""Whiteboard fixes v3: simulator core is never edited.
Studio fixes + single/no-default Specials in the editor; Loyalty and
hamburger are an isolated overlay script in the storefront."""
from pathlib import Path
import json, re, shutil, subprocess, sys, tempfile

p = Path("app.py")
bak = Path("app.py.whiteboard.bak")
orig = (bak if bak.exists() else p).read_text(encoding="utf-8")
Path("app.py.before_v3").write_text(orig, encoding="utf-8")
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

# ---- server: no default Special; loyalty discount field (server-only) ----
pre = rep(pre, 'ticker_items=[Ticker(text="Special — tap an item to shop", target_type="item", target=items[0].name if items else "")]))',
          'ticker_items=[]))', "specials-default")
pre = rep(pre, '    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0',
          '    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0; loyalty_discount_cents: int = 0', "loyalty-field")
pre = rep(pre, "def calc_order(store, lines, shipping=0):",
          "def calc_order(store, lines, shipping=0, loyalty_discount=0):", "calc-arg")
pre = rep(pre, 'return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, "total_cents": sub + shipping + tax}',
          'discount = min(max(loyalty_discount, 0), sub + shipping + tax)\n'
          '    return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, '
          '"loyalty_discount_cents": discount, "total_cents": sub + shipping + tax - discount}', "calc-total")
pre = rep(pre, "totals = calc_order(st, r.lines, r.shipping_cents)",
          "totals = calc_order(st, r.lines, r.shipping_cents, r.loyalty_discount_cents)", "order-pass")

# ---- STUDIO ONLY: textbox removal, image containment, single Special, drag-sort ----
studio = rep(studio, ".htxt.sel .rh{display:block}",
 ".htxt.sel .rh{display:block}\n.removeText{position:absolute;left:-10px;top:-32px;width:24px;height:24px;border-radius:50%;"
 "background:#dc2626;color:#fff;display:none;place-items:center;font-weight:900;cursor:pointer;z-index:8}\n.htxt.sel .removeText{display:grid}", "tb-css")
studio = rep(studio, "el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class=\"rh ${c}\" data-corner=\"${c}\"></span>`).join('');",
 "el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class=\"rh ${c}\" data-corner=\"${c}\"></span>`).join('')"
 "+'<span class=\"removeText\" title=\"Remove textbox\">&times;</span>';", "tb-x")
studio = rep(studio, """ el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;""",
 """ el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;
  if(e.target.classList.contains('removeText')){state.header_texts=state.header_texts.filter(x=>x.id!==t.id);selText=null;renderHero();changed();announce('Textbox removed');return;}""", "tb-x-action")
studio = rep(studio, "el.addEventListener('blur',()=>{el.contentEditable='false';changed();renderHero();},{once:true});",
 """el.addEventListener('blur',()=>{t.text=el.innerText.trim();el.contentEditable='false';
   if(!t.text){state.header_texts=state.header_texts.filter(x=>x.id!==t.id);announce('Empty textbox removed');}
   changed();renderHero();},{once:true});""", "tb-empty")
studio = rep(studio, ".itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px}",
 ".itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px;align-items:start}", "grid-align")
studio = rep(studio, ".imgArea{height:170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative}",
 ".imgArea{height:170px;flex:0 0 170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative;overflow:hidden}", "img-fixed")
studio = rep(studio, ".imgArea img{width:100%;height:100%;object-fit:cover}",
 ".imgArea img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}", "img-fit")
studio = rep(studio, ".cardBody{padding:12px}", ".cardBody{padding:12px;min-width:0;position:relative;background:#fff}", "cardbody")
studio = rep(studio, "track.innerHTML=html+html||'<button>No specials yet — click + Special</button>';",
 "track.innerHTML=html;track.closest('.tickerBar').style.display=state.ticker_items.length?'flex':'none';", "ticker-studio")
studio = rep(studio, "@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}",
 "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}", "ticker-anim-studio")
studio = rep(studio, '    <button class="light" draggable="true" ondragstart="dragIdx=${i}" ondragover="event.preventDefault()" ondrop="dropItem(${i})">Drag to sort</button>\n', '', "drag-btn")
studio = rep(studio, "||'<p style=\"padding:16px\">No items yet — click + Item.</p>';\n}",
 """||'<p style="padding:16px">No items yet — click + Item.</p>';
 grid.querySelectorAll('.itemCard').forEach(card=>{
  card.addEventListener('mousedown',e=>{selItem=+card.dataset.i;
   card.draggable=!e.target.closest('input,textarea,select,button,.imgArea');
   grid.querySelectorAll('.itemCard').forEach(c=>c.classList.remove('sel'));card.classList.add('sel');});
  card.addEventListener('dragstart',()=>{dragIdx=+card.dataset.i;card.style.opacity=.45;});
  card.addEventListener('dragend',()=>{card.style.opacity=1;card.draggable=false;});
  card.addEventListener('dragover',e=>e.preventDefault());
  card.addEventListener('drop',e=>{e.preventDefault();const to=+card.dataset.i;
   if(dragIdx===null||dragIdx===to)return;
   const[m]=state.items.splice(dragIdx,1);state.items.splice(to,0,m);dragIdx=null;renderItems();changed();announce('Item moved');});
 });
}""", "drag-card")

# ---- STOREFRONT core: ONLY the single-ticker line changes ----
store = rep(store, "@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}",
 "@keyframes tick{from{transform:translateX(100%)}to{transform:translateX(-100%)}}", "ticker-anim-store")
store = rep(store, "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');$('tick').innerHTML=links+links||'Welcome';",
 "const links=store.ticker_items.map(s=>`<a href=\"#grid\">${esc(s.text)}</a>`).join('');$('tick').innerHTML=links;"
 "$('tick').parentElement.style.display=store.ticker_items.length?'block':'none';", "ticker-store")

# ---- Loyalty + hamburger: SEPARATE script, cannot break the catalog ----
OVERLAY = r"""
<script>
(()=>{try{
 const sim=new URLSearchParams(location.search).get('sim')==='1';
 const id=location.pathname.split('/').pop();
 const cartKey=(sim?'sim-cart-':'cart-')+id;
 const memKey=(sim?'sim-loyalty-':'loyalty-')+id+'-afmember';
 const rewKey=memKey+'-reward';
 const REWARDS=[{id:'r5',name:'$5 off your order',cost:100,discount:500},
                {id:'r15',name:'$15 off your order',cost:250,discount:1500},
                {id:'freebie',name:'Freebie credit ($25)',cost:500,discount:2500}];
 let member=null; try{member=JSON.parse(localStorage.getItem(memKey)||'null')}catch(e){}
 let rewardId=localStorage.getItem(rewKey)||''; let taxBps=0;
 const money=c=>'$'+(c/100).toFixed(2);
 function save(){localStorage.setItem(memKey,JSON.stringify(member));localStorage.setItem(rewKey,rewardId)}
 function disc(){const r=REWARDS.find(x=>x.id===rewardId);return(member&&r&&member.points>=r.cost)?r.discount:0}
 function subtotal(){try{return JSON.parse(localStorage.getItem(cartKey)||'[]').reduce((a,l)=>a+(l.unit||0)*(l.qty||0),0)}catch(e){return 0}}
 function renderLoy(){const box=document.getElementById('afLoyaltyBox');if(!box)return;
  if(!member){box.innerHTML='<p>Join free: earn 1 point per $1 spent, plus <b>100 welcome points</b>.</p>'
   +'<div style="display:grid;grid-template-columns:1fr 1fr auto;gap:8px"><input id="afName" placeholder="Your name">'
   +'<input id="afEmail" placeholder="Email"><button id="afJoin">Join Loyalty</button></div>';
   document.getElementById('afJoin').onclick=()=>{const n=document.getElementById('afName').value.trim(),
    e=document.getElementById('afEmail').value.trim();
    if(!n||!e.includes('@')){alert('Enter your name and a valid email to join.');return}
    member={name:n,email:e,points:100};save();renderLoy();alert('Welcome! 100 points added.')};return}
  box.innerHTML='<p><b>'+member.name+'</b> &middot; Balance: <b>'+member.points+' points</b></p>'
   +REWARDS.map(r=>'<div style="display:flex;justify-content:space-between;padding:9px 0;border-top:1px solid #e5e7eb">'
    +'<span>'+r.name+'<br><small>'+r.cost+' points</small></span>'
    +'<button data-rw="'+r.id+'" '+(member.points<r.cost?'disabled':'')+'>'+(rewardId===r.id?'Applied':'Apply')+'</button></div>').join('');
  box.querySelectorAll('[data-rw]').forEach(b=>b.onclick=()=>{rewardId=rewardId===b.dataset.rw?'':b.dataset.rw;save();renderLoy();applyTotals()})}
 function applyTotals(){const t=document.getElementById('totals');if(!t||!member)return;const d=disc();if(!d)return;
  const sub=subtotal(),tax=Math.floor((sub*taxBps+5000)/10000),dd=Math.min(d,sub+tax);
  t.innerHTML='<p>Subtotal '+money(sub)+'<br>Tax '+money(tax)+'<br>Loyalty discount -'+money(dd)+'<br><b>Total '+money(sub+tax-dd)+'</b></p>';
  const cb=document.getElementById('cartBtn');if(cb)cb.textContent='Cart \u00b7 '+money(sub+tax-dd)}
 const of=window.fetch.bind(window);
 window.fetch=async(...a)=>{let[url,opts]=a;const u=typeof url==='string'?url:'';let orderData=null;
  if(u.includes('/api/orders/')&&opts&&opts.body){try{const b=JSON.parse(opts.body);const d=disc();
   if(d){b.loyalty_discount_cents=d;a=[url,Object.assign({},opts,{body:JSON.stringify(b)})]}}catch(e){}}
  const res=await of(...a);
  if(u.includes('/api/orders/')&&res.ok){try{orderData=await res.clone().json()}catch(e){}}
  if(orderData&&member){setTimeout(()=>{const earned=Math.floor((orderData.totals.total_cents||0)/100);
   const r=REWARDS.find(x=>x.id===rewardId);member.points=Math.max(0,member.points+earned-(r?r.cost:0));
   rewardId='';save();renderLoy()},800)}
  return res};
 function init(n){const hero=document.getElementById('hero'),main=document.querySelector('main.wrap'),
  grid=document.getElementById('grid');
  if(!hero||!main||!grid||!grid.children.length){if(n<40)setTimeout(()=>init(n+1),300);return}
  if(!document.getElementById('afMenuBtn')){
   const b=document.createElement('button');b.id='afMenuBtn';b.textContent='\u2630 Menu';
   b.style.cssText='position:absolute;top:16px;right:16px;z-index:12;background:rgba(0,0,0,.6)';
   const nav=document.createElement('nav');nav.id='afMenuDrop';
   nav.style.cssText='position:absolute;top:62px;right:16px;z-index:12;background:#fff;border-radius:14px;box-shadow:0 18px 40px rgba(0,0,0,.3);min-width:190px;display:none;overflow:hidden';
   nav.innerHTML='<a href="#grid" style="display:block;padding:13px 16px;color:#111;text-decoration:none">Catalog</a>'
    +'<a href="#afLoyalty" style="display:block;padding:13px 16px;color:#111;text-decoration:none">Loyalty Rewards</a>';
   b.onclick=()=>{nav.style.display=nav.style.display==='block'?'none':'block'};
   hero.appendChild(b);hero.appendChild(nav)}
  if(!document.getElementById('afLoyalty')){
   const sec=document.createElement('section');sec.id='afLoyalty';
   sec.style.cssText='background:#fff;border-radius:18px;box-shadow:0 8px 28px rgba(0,0,0,.07);padding:20px;margin-bottom:20px';
   sec.innerHTML='<h2 style="margin-top:0">Loyalty Rewards</h2><div id="afLoyaltyBox"></div>';
   main.insertBefore(sec,main.firstChild)}
  fetch('/api/stores/'+id).then(r=>r.json()).then(st=>{taxBps=st.tax_rate_bps||0;renderLoy();applyTotals()}).catch(()=>renderLoy());
  const totals=document.getElementById('totals');
  if(totals&&window.MutationObserver)new MutationObserver(()=>{
   if(!totals.textContent.includes('Loyalty discount'))applyTotals()}).observe(totals,{childList:true})}
 init(0);
}catch(e){console.warn('Loyalty/hamburger overlay disabled:',e)}})();
</script>
</body></html>"""
if "</body></html>" not in store: warn.append("storefront-close")
else: store = store.replace("</body></html>", OVERLAY, 1)

if warn: print("ABORTED - nothing written:", ", ".join(warn)); sys.exit(2)
new = pre + STUDIO + studio + STORE + store
if sim_block(new) != SIM: print("ABORTED: simulate() would change."); sys.exit(2)

# Syntax-check every JS block before writing
node = shutil.which("node")
if node:
    for i, js in enumerate(re.findall(r"<script>(.*?)</script>", new, re.S)):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(js); tmp = f.name
        r = subprocess.run([node, "--check", tmp], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"ABORTED: JS block {i} fails syntax check:\n{r.stderr[:800]}"); sys.exit(2)
    print("JavaScript syntax check: PASS (node --check)")
else:
    print("Node not found - syntax check skipped; overlay isolation still applies.")

dbf = Path("appfactory_mvp.json")
if dbf.exists():
    try:
        db = json.loads(dbf.read_text())
        for st in db.values():
            st["ticker_items"] = [t for t in st.get("ticker_items", []) if t.get("text") != "Special — tap an item to shop"]
        dbf.write_text(json.dumps(db, indent=2))
    except Exception as e: print("Saved-store cleanup skipped:", e)

p.write_text(new, encoding="utf-8")
print("Patched from known-good backup. simulate() verified unchanged.")