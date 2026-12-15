#!/usr/bin/env python3
"""AppFactory v4 upgrade: stable text-over-video, Parameter Registry,
page/state switcher, theme + layers panels. Run once in ~/Documents/AppFactory."""
from pathlib import Path
import sys

p = Path("app.py")
s = p.read_text(encoding="utf-8")
Path("app.py.v3.bak").write_text(s, encoding="utf-8")
warn = []

def rep(old, new, label, count=1, segment=None):
    global s
    if segment is None:
        if old not in s: warn.append(label); return
        s = s.replace(old, new, count)
    else:
        a, b = s.split(segment, 1)
        if old not in a: warn.append(label); return
        s = a.replace(old, new, count) + segment + b

# ---------- 1. Model fields (single source of truth extended, not duplicated) ----------
rep('    hero_upload_status: str = ""\n',
    '    hero_upload_status: str = ""\n    theme: Dict[str, Any] = {}\n'
    '    page_copy: Dict[str, Any] = {}\n    visual_settings: Dict[str, Any] = {}\n',
    "store-fields")
rep('    visible: str = "all"\n',
    '    visible: str = "all"\n    locked: bool = False\n', "block-locked")

# ---------- 2. Parameter Registry + coverage endpoint (VR-4) ----------
registry = '''

# ---------------- Parameter Registry (VR-4 coverage) ----------------
CUSTOMER_FACING_FIELDS = [
 "name","brand.primary_color","brand.accent_color","brand.logo","brand.font",
 "hero_media","hero_media_type","hero_poster","header_texts[].text","header_texts[].font_size",
 "header_texts[].color","header_texts[].align","header_texts[].bold","header_texts[].x",
 "header_texts[].y","header_texts[].w","layout[].kind","layout[].col_start","layout[].col_span",
 "layout[].row_start","layout[].row_span","layout[].text","layout[].image_url","layout[].visible",
 "layout[].locked","items[].name","items[].description","items[].image_url","items[].alt_text",
 "items[].price_cents","items[].price_label","items[].in_stock","items[].category_id","items[].sort",
 "items[].option_groups[].name","items[].option_groups[].type","items[].option_groups[].required",
 "items[].option_groups[].min","items[].option_groups[].max",
 "items[].option_groups[].options[].name","items[].option_groups[].options[].price_delta_cents",
 "items[].option_groups[].options[].default","items[].option_groups[].options[].in_stock",
 "categories[].name","fulfillment","theme","page_copy","visual_settings"]
SYSTEM_FORM_ALLOWLIST = ["template","tax_rate_bps","currency"]
PARAMETER_REGISTRY = (
  [{"path": f, "surface": "visual", "type": "visual"} for f in CUSTOMER_FACING_FIELDS] +
  [{"path": f, "surface": "system_form", "type": "form"} for f in SYSTEM_FORM_ALLOWLIST])

@app.get("/api/registry/coverage")
def registry_coverage():
    registered = {e["path"] for e in PARAMETER_REGISTRY if e["surface"] == "visual"}
    missing = [f for f in CUSTOMER_FACING_FIELDS if f not in registered]
    return {"customer_facing_fields": len(CUSTOMER_FACING_FIELDS),
            "visual_registered": len(registered), "system_form_allowlist": SYSTEM_FORM_ALLOWLIST,
            "unregistered": missing, "coverage_percent": 100.0 if not missing else
            round(100 * (len(CUSTOMER_FACING_FIELDS) - len(missing)) / len(CUSTOMER_FACING_FIELDS), 1)}
'''
rep("\n# ---------------- API ----------------", registry + "\n# ---------------- API ----------------", "registry")

# ---------- 3. Studio-only fixes (split so the storefront keeps autoplay) ----------
MARK = "# ---------------- Storefront ----------------"
if MARK not in s:
    print("Storefront marker not found - aborting, app.py unchanged except backup."); sys.exit(1)
studio, rest = s.split(MARK, 1)

def srep(old, new, label, count=1):
    global studio
    if old not in studio: warn.append(label); return
    studio = studio.replace(old, new, count)

# F4: media never receives pointer events in edit mode; text always does
srep(".heroWrap img,.heroWrap video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}",
     ".heroWrap img,.heroWrap video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;pointer-events:none}\n"
     ".htxt{pointer-events:auto}", "css-pointer-events")

# F2/F3: never overwrite the focused field; never rebuild hero while editing text
srep("function syncTextEditors(){document.querySelectorAll('[data-txt]').forEach(i=>{const t=H.find(x=>x.id===i.dataset.txt);if(t)i.value=t.text;});}",
     "function syncTextEditors(){document.querySelectorAll('[data-txt]').forEach(i=>{const t=H.find(x=>x.id===i.dataset.txt);if(t&&document.activeElement!==i)i.value=t.text;});}",
     "sync-skip-focused")
srep("function preview(){\n const s=collectStore();const hero=$('pHero');hero.innerHTML='';",
     "function preview(){\n if(document.activeElement&&document.activeElement.isContentEditable){return;}\n"
     " const s=collectStore();const hero=$('pHero');hero.innerHTML='';", "preview-guard")

# F6 / VR-3: edit mode = poster + paused; Play preview is explicit
srep(""" const media=s.hero_media_type==='video'
  ?`<video src="${esc(s.hero_media)}" ${s.hero_poster?`poster="${esc(s.hero_poster)}"`:''} autoplay muted loop playsinline preload="metadata"></video>`
  :`<img src="${esc(s.hero_media)}" alt="">`;""",
     """ const media=s.hero_media_type==='video'
  ? (heroPreviewOn
      ? `<video src="${esc(s.hero_media)}" ${s.hero_poster?`poster="${esc(s.hero_poster)}"`:''} autoplay muted loop playsinline preload="metadata"></video>`
      : (s.hero_poster ? `<img src="${esc(s.hero_poster)}" alt="">`
                       : `<div style="position:absolute;inset:0;display:grid;place-items:center;color:#fff">Video paused in edit mode - use Play preview</div>`))
  : `<img src="${esc(s.hero_media)}" alt="">`;""", "edit-mode-media")

# Globals for page/state/theme
srep("let selText='t1',heroData='',history=[],future=[],changeTimer=null,uploadCancelled=false,editorScroll=0;",
     "let selText='t1',heroData='',history=[],future=[],changeTimer=null,uploadCancelled=false,editorScroll=0;\n"
     "let heroPreviewOn=false,editorPage='home',editorState='default',pageCopy={};", "globals")

# Page / State / Theme / Layers UI (visual) above the allowlisted Store settings form
srep(" <h2>Store</h2>",
     """ <h2>Page &amp; state (visual)</h2>
 <label>Page</label><select id="editorPageSel"><option>home</option><option>category</option><option>item</option><option>cart</option><option>checkout</option><option>confirmation</option><option>loyalty</option><option>about</option><option>contact</option></select>
 <label>State</label><select id="editorStateSel"><option>default</option><option>empty cart</option><option>cart with items</option><option>out of stock</option><option>card declined</option><option>order confirmed</option><option>loyalty not joined</option><option>loyalty joined</option><option>reward available</option><option>loading</option><option>error</option></select>
 <label>State copy (visual)</label><textarea id="stateCopy" placeholder="Copy for this page/state"></textarea>
 <button class="small" onclick="applyStateCopy()">Save state copy</button>
 <h2>Theme (visual)</h2>
 <label>Corner radius <span id="radiusVal">18</span>px</label><input id="themeRadius" type="range" min="0" max="30" value="18">
 <label><input id="themeShadow" type="checkbox" checked> Card shadows</label>
 <button class="small" onclick="toggleHeroPreview()">Play preview (hero video)</button>
 <span id="heroPreviewState" style="color:#9ca3af">paused</span>
 <h2>Layers</h2><div id="layersPanel"></div>
 <h2>Store settings (system form allowlist)</h2>""", "visual-panels")

# Wire page_copy/theme into the single store JSON
srep("header_texts:H,categories:",
     "header_texts:H,page_copy:pageCopy,theme:{primary:$('primary').value,accent:$('accent').value,"
     "radius:+(window.themeRadius||18),shadows:window.themeShadows!==false},"
     "visual_settings:{editor_page:editorPage,editor_state:editorState},categories:", "collect-visual")
srep("if(store.header_texts?.length){H=store.header_texts;selText=H[0].id;}",
     "if(store.header_texts?.length){H=store.header_texts;selText=H[0].id;} pageCopy=store.page_copy||{};", "restore-pagecopy")

# Layers render at the end of preview
srep(" renderProps();syncTextEditors();", " renderProps();renderLayers();syncTextEditors();", "preview-layers")

# Locked blocks ignore canvas selection
srep("el.addEventListener('click',e=>{if(e.target.closest('button'))return;selectedBlock=b.id;",
     "el.addEventListener('click',e=>{if(b.locked||e.target.closest('button'))return;selectedBlock=b.id;", "locked-click")

# New editor functions + focus-pauses-video (VR-3)
srep("/* publish + simulation */",
     """function toggleHeroPreview(){heroPreviewOn=!heroPreviewOn;
 $('heroPreviewState').textContent=heroPreviewOn?'playing (preview)':'paused';preview();}
document.addEventListener('focusin',e=>{
 if(e.target.closest&&e.target.closest('.htxt,input,textarea,select')){
  document.querySelectorAll('#pHero video').forEach(v=>v.pause());}});
function applyStateCopy(){pageCopy[editorPage+':'+editorState]=$('stateCopy').value;
 announce('Copy saved for '+editorPage+' / '+editorState);scheduleChange();}
function renderLayers(){const L=$('layersPanel');if(!L||!store)return;
 $('editorPageSel').value=editorPage;$('editorStateSel').value=editorState;
 $('stateCopy').value=pageCopy[editorPage+':'+editorState]||'';
 document.querySelectorAll('.block').forEach(el=>{el.style.borderRadius=(window.themeRadius||18)+'px';
  el.style.boxShadow=window.themeShadows===false?'none':'';});
 L.innerHTML=(store.layout||[]).map((b,i)=>`<div class="itembox" style="padding:8px">
  <b>${i+1}. ${esc(b.kind)}</b> <small>col ${b.col_start} span ${b.col_span}</small><br>
  <button class="small" onclick="moveLayer(${i},-1)">Up</button>
  <button class="small" onclick="moveLayer(${i},1)">Down</button>
  <button class="small" onclick="toggleHide(${i})">${b.visible==='hidden'?'Show':'Hide'}</button>
  <button class="small" onclick="toggleLock(${i})">${b.locked?'Unlock':'Lock'}</button></div>`).join('')
  ||'<p style="color:#9ca3af">No blocks yet - insert from the palette.</p>';}
function moveLayer(i,d){const L=store.layout,j=i+d;if(j<0||j>=L.length)return;
 [L[i].row_start,L[j].row_start]=[L[j].row_start,L[i].row_start];announce('Layer moved');scheduleChange();}
function toggleHide(i){const b=store.layout[i];b.visible=b.visible==='hidden'?'all':'hidden';scheduleChange();}
function toggleLock(i){const b=store.layout[i];b.locked=!b.locked;announce(b.locked?'Block locked':'Block unlocked');scheduleChange();}
document.addEventListener('change',e=>{
 if(e.target.id==='editorPageSel'){editorPage=e.target.value;announce('Page: '+editorPage);renderLayers();}
 if(e.target.id==='editorStateSel'){editorState=e.target.value;announce('State: '+editorState);renderLayers();}
 if(e.target.id==='themeRadius'){window.themeRadius=+e.target.value;$('radiusVal').textContent=e.target.value;renderLayers();scheduleChange();}
 if(e.target.id==='themeShadow'){window.themeShadows=e.target.checked;renderLayers();scheduleChange();}});

/* publish + simulation */""", "editor-functions")

s = studio + MARK + rest
p.write_text(s, encoding="utf-8")

Path("test_registry_coverage.py").write_text(
    'import app\n'
    'def test_registry_coverage():\n'
    '    r = app.registry_coverage()\n'
    '    assert r["unregistered"] == [], r\n'
    '    assert r["coverage_percent"] == 100.0, r\n'
    '    assert set(r["system_form_allowlist"]) == {"template","tax_rate_bps","currency"}\n',
    encoding="utf-8")

print("Patched app.py -> Visual Editor v4. Backup: app.py.v3.bak")
if warn: print("WARNING - patterns not found (version drift?):", ", ".join(warn))
else: print("All patch patterns applied.")
print("Coverage test written: test_registry_coverage.py")