#!/usr/bin/env python3
"""Fix: simulator loads the editor draft; save failures are visible, never silent."""
from pathlib import Path
import sys

p = Path("app.py")
s = p.read_text(encoding="utf-8")
Path("app.py.before_sim_fix").write_text(s, encoding="utf-8")
warn = []

def rep(old, new, label):
    global s
    if old not in s:
        warn.append(label); return
    s = s.replace(old, new, 1)

# 1) saveNow reports failure instead of swallowing it
rep("async function saveNow(){if(!state.id)return;const r=await fetch('/api/stores/'+state.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(state)});if(r.ok)state=await r.json();}",
    """async function saveNow(){
 if(!state||!state.id){$('saveState').textContent='Create a store first';return false;}
 try{
  const r=await fetch('/api/stores/'+state.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(state)});
  if(!r.ok){const t=await r.text();$('saveState').textContent='Save failed ('+r.status+')';
   console.error('AppFactory save failed',r.status,t);return false;}
  state=await r.json();$('saveState').textContent='Saved';return true;
 }catch(e){$('saveState').textContent='Save failed: '+e.message;console.error(e);return false;}}""",
    "saveNow")

# 2) simulate(): only opens after a successful save, snapshots the normalized
#    editor draft, and cache-busts the iframe so it can never show a stale page
rep("""async function simulate(){
 await saveNow();
 localStorage.removeItem('sim-cart-'+state.id);localStorage.removeItem('sim-loyalty-'+state.id);
 $('simFrame').src='/store/'+state.id+'?sim=1';$('simOverlay').classList.add('open');
}""",
    """async function simulate(){
 if(!state||!state.id){alert('Create a store first.');return;}
 if(!(await saveNow())){alert('Could not save the current draft, so simulation was not started. See the Saved indicator for details.');return;}
 localStorage.removeItem('sim-cart-'+state.id);localStorage.removeItem('sim-loyalty-'+state.id);
 localStorage.setItem('af-sim-draft-'+state.id,JSON.stringify(state));
 $('simOverlay').classList.add('open');
 $('simFrame').src='/store/'+state.id+'?sim=1&v='+Date.now();
 announce('Simulation started');}""",
    "simulate")

# 3) exit also clears the draft snapshot
rep("if(state){localStorage.removeItem('sim-cart-'+state.id);localStorage.removeItem('sim-loyalty-'+state.id);}renderAll();}",
    "if(state){localStorage.removeItem('sim-cart-'+state.id);localStorage.removeItem('sim-loyalty-'+state.id);"
    "localStorage.removeItem('af-sim-draft-'+state.id);}renderAll();}",
    "exitSim")

# 4) storefront: corrupted sandbox data can no longer kill the page
rep("let store=null,current=null,cart=JSON.parse(localStorage.getItem(CK)||'[]');",
    "let store=null,current=null,cart=(function(){try{return JSON.parse(localStorage.getItem(CK)||'[]')}catch(e){return[]}})();",
    "cart-safe-parse")
rep("let loyalty=JSON.parse(localStorage.getItem(LK)||'null');",
    "let loyalty=(function(){try{return JSON.parse(localStorage.getItem(LK)||'null')}catch(e){return null}})();",
    "loyalty-safe-parse")

# 5) storefront load(): use the editor draft in simulation; validate the
#    response; show a visible error instead of a blank page
rep("async function load(){store=await(await fetch('/api/stores/'+sid)).json();document.title=store.name;",
    """async function load(){
 try{
  if(SIM){const draft=localStorage.getItem('af-sim-draft-'+sid);if(draft)store=JSON.parse(draft);}
  if(!store){const r=await fetch('/api/stores/'+sid);store=await r.json();}
  if(!store||!Array.isArray(store.items)||!Array.isArray(store.header_texts))
   throw new Error('store data was incomplete');
 }catch(e){
  const g=document.getElementById('grid');
  if(g)g.innerHTML='<p style="color:#b91c1c;font-weight:700">Simulation could not load this store: '+e.message+'</p>';
  console.error('Storefront load failed',e);return;}
 document.title=store.name;""",
    "load-draft")

p.write_text(s, encoding="utf-8")
print("Patched app.py. Backup: app.py.before_sim_fix")
if warn:
    print("WARNING - patterns not found (version drift):", ", ".join(warn)); sys.exit(2)
print("Simulator fix applied.")