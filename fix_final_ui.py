#!/usr/bin/env python3
"""Final UI: yellow Simulate, remove Play/Pause Preview, Mobile Export Center.
simulate() verified byte-identical before writing."""
from pathlib import Path
import re, shutil, subprocess, sys, tempfile

p = Path("app.py")
orig = p.read_text(encoding="utf-8")
Path("app.py.before_finalui").write_text(orig, encoding="utf-8")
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

def rep(seg, old, new, label, count=1):
    if old not in seg: warn.append(label); return seg
    return seg.replace(old, new, count)

# ---------- Server: export capabilities + native build package ----------
pre = rep(pre, "import json, re, uuid, shutil, subprocess, threading, os",
          "import json, re, uuid, shutil, subprocess, threading, os, io, zipfile", "imports")

EXPORT_CODE = '''

# ---------------- Mobile Export Center ----------------
class ExportIn(BaseModel):
    platforms: List[str] = ["android", "ios"]
    bundle_id: str = ""
    app_name: str = ""
    version_name: str = "1.0"
    version_code: int = 1

def _export_caps():
    return {
        "node": shutil.which("node") or "",
        "npm": shutil.which("npm") or "",
        "java": shutil.which("java") or "",
        "xcodebuild": shutil.which("xcodebuild") or "",
        "gradle": shutil.which("gradle") or "",
        "android_sdk": os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT") or "",
        "os": os.uname().sysname if hasattr(os, "uname") else "",
    }

def _platform_blockers(caps):
    android, ios = [], []
    if not caps["node"]: android.append("Node.js"); ios.append("Node.js")
    if not caps["npm"]: android.append("npm"); ios.append("npm")
    if not caps["java"]: android.append("Java JDK")
    if not caps["android_sdk"] and not caps["gradle"]: android.append("Android SDK / Android Studio")
    if caps["os"] != "Darwin": ios.append("macOS")
    if not caps["xcodebuild"]: ios.append("Xcode (xcodebuild)")
    ios.append("Apple Developer signing identity (required for a device IPA)")
    return {"android": android, "ios": ios}

@app.get("/api/export/capabilities")
def export_capabilities():
    caps = _export_caps()
    return {"capabilities": caps, "blockers": _platform_blockers(caps)}

@app.post("/api/export/{sid}/package")
def export_package(sid: str, req: ExportIn, request: Request):
    st = get_store(sid)
    caps = _export_caps(); blockers = _platform_blockers(caps)
    app_name = (req.app_name or st.name or "AppFactory Store").strip()
    bundle = re.sub(r"[^A-Za-z0-9.]", "", req.bundle_id or "").strip(".") \\
        or ("com.appfactory." + slug(st.name))
    base = str(request.base_url).rstrip("/")
    platforms = [x for x in req.platforms if x in ("android", "ios")] or ["android", "ios"]
    manifest = {
        "app_name": app_name, "bundle_id": bundle, "store_id": sid,
        "version_name": req.version_name, "version_code": req.version_code,
        "storefront_url": f"{base}/store/{sid}",
        "binaries": [{"platform": x,
                      "artifact": "APK" if x == "android" else "IPA",
                      "status": "READY_TO_BUILD_IN_IDE" if not blockers[x] else "BLOCKED_BY_TOOLCHAIN_OR_SIGNING",
                      "blockers": blockers[x]} for x in platforms],
        "note": "This ZIP is a buildable Capacitor native project, not a signed APK/IPA.",
    }
    files = {
        "EXPORT_MANIFEST.json": json.dumps(manifest, indent=2),
        "appfactory.store.json": json.dumps(st.model_dump(), indent=2),
        "capacitor.config.json": json.dumps({
            "appId": bundle, "appName": app_name, "webDir": "www",
            "server": {"url": f"{base}/store/{sid}", "cleartext": False}}, indent=2),
        "package.json": json.dumps({
            "name": slug(app_name), "private": True,
            "scripts": {"sync": "npx cap sync", "android": "npx cap open android", "ios": "npx cap open ios"},
            "dependencies": {"@capacitor/core": "latest", "@capacitor/cli": "latest",
                             "@capacitor/android": "latest", "@capacitor/ios": "latest"}}, indent=2),
        "www/index.html": (
            "<!doctype html><meta charset='utf-8'><title>" + app_name + "</title>"
            "<script>location.replace('" + f"{base}/store/{sid}" + "')</script>"
            "<p>Loading store...</p>"),
        "BUILD.md": (
            "# Build the executable apps\\n\\n"
            "This package loads your hosted AppFactory storefront inside a native shell.\\n\\n"
            "## Android APK\\n"
            "1. `npm install`\\n2. `npx cap add android`\\n3. `npx cap sync`\\n"
            "4. Open `android/` in Android Studio.\\n"
            "5. Build > Build APK(s) for a debug/test APK. For distribution, generate a "
            "signed bundle/APK with your keystore.\\n\\n"
            "## iOS IPA\\n"
            "1. On macOS: `npm install`\\n2. `npx cap add ios`\\n3. `npx cap sync`\\n"
            "4. `npx cap open ios`\\n5. In Xcode, select your Apple Developer team, then "
            "Product > Archive to produce/sign the IPA.\\n\\n"
            "Current toolchain blockers: " + json.dumps(blockers)),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
    return Response(content=buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition":
                             f'attachment; filename="{slug(app_name)}-app-export.zip"'})
'''
pre += EXPORT_CODE

# ---------- Studio: yellow Simulate, remove preview toggle, Export UI ----------
studio = rep(studio,
 ".simBtn{position:absolute;right:22px;bottom:22px;z-index:8;background:#fff;color:#111;",
 ".simBtn{position:absolute;right:22px;bottom:22px;z-index:8;background:#facc15;color:#000;",
 "simulate-yellow")
studio = rep(studio,
 '<button class="light" onclick="togglePreview()" id="previewBtn">Play preview</button>\n', "",
 "remove-preview-button")
studio = rep(studio,
 '<button class="accent" onclick="publish()">Publish</button>',
 '<button class="accent" onclick="publish()">Publish</button> '
 '<button class="light" onclick="openExport()">Export</button>', "export-button")

EXPORT_HTML = """
<div class="simOverlay" id="exportOverlay"><div style="background:#fff;color:#111;border-radius:20px;padding:24px;width:560px;max-width:94vw;max-height:92vh;overflow:auto">
 <h2 style="margin-top:0">Compile &amp; Export Mobile Apps</h2>
 <p>Builds a native package for the current store. Final APK/IPA signing happens in Android Studio / Xcode; nothing fake is generated.</p>
 <label><input type="checkbox" class="exportPlatform" value="android" checked style="width:auto"> Android APK</label>
 <label><input type="checkbox" class="exportPlatform" value="ios" checked style="width:auto"> iOS IPA</label>
 <label>App name</label><input id="exportName">
 <label>Bundle ID / Android package</label><input id="exportBundle">
 <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
  <div><label>Version</label><input id="exportVersion" value="1.0"></div>
  <div><label>Version code</label><input id="exportVersionCode" type="number" value="1"></div>
 </div>
 <label>Toolchain check</label><div id="exportCaps" style="background:#f8fafc;border:1px solid #e5e7eb;border-radius:12px;padding:10px">Checking...</div>
 <div id="exportResult" style="margin-top:12px"></div>
 <button class="accent" style="width:100%;margin-top:14px" onclick="compileExport()">Compile &amp; Export Package</button>
 <button class="light" style="width:100%;margin-top:8px" onclick="closeExport()">Close</button>
</div></div>
"""
studio = rep(studio, '<div class="simOverlay" id="simOverlay">',
             EXPORT_HTML + '<div class="simOverlay" id="simOverlay">', "export-overlay")

EXPORT_JS = """
let exportCapsData=null;
function openExport(){
 if(!state){alert('Create a store first.');return}
 $('exportName').value=state.name||'My Store';
 $('exportBundle').value='com.appfactory.'+slug(state.name||'store');
 $('exportResult').innerHTML='';
 $('exportOverlay').classList.add('open');loadExportCaps();}
function closeExport(){$('exportOverlay').classList.remove('open');}
async function loadExportCaps(){
 try{exportCapsData=await(await fetch('/api/export/capabilities')).json();
  const c=exportCapsData.capabilities,b=exportCapsData.blockers;
  $('exportCaps').innerHTML=
   'Node: '+(c.node?'OK':'missing')+' &middot; Java: '+(c.java?'OK':'missing')+
   ' &middot; Android SDK: '+((c.android_sdk||c.gradle)?'OK':'missing')+
   ' &middot; Xcode: '+(c.xcodebuild?'OK':'missing')+
   '<br>Android blockers: '+(b.android.join(', ')||'none')+
   '<br>iOS blockers: '+b.ios.join(', ');}
 catch(e){$('exportCaps').textContent='Capability check failed: '+e.message;}}
async function compileExport(){
 const platforms=[...document.querySelectorAll('.exportPlatform:checked')].map(x=>x.value);
 if(!platforms.length){alert('Choose at least one platform.');return}
 if(!state||!state.id){alert('Create and publish a store first.');return}
 await saveNow();
 const box=$('exportResult');box.textContent='Compiling export package...';
 try{
  const r=await fetch('/api/export/'+state.id+'/package',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify({
    platforms:platforms,bundle_id:$('exportBundle').value,app_name:$('exportName').value,
    version_name:$('exportVersion').value||'1.0',
    version_code:parseInt($('exportVersionCode').value||1)})});
  if(!r.ok){const d=await r.json().catch(()=>({}));throw new Error(d.detail||('HTTP '+r.status))}
  const blob=await r.blob();const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=slug(state.name)+'-app-export.zip';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),4000);
  const b=exportCapsData?exportCapsData.blockers:{android:[],ios:[]};
  box.innerHTML='Export package downloaded: <b>'+esc(platforms.join(', '))+'</b><br>'+
   'Android: '+(b.android&&b.android.length?('blocked by '+esc(b.android.join(', '))):'ready to build in Android Studio')+'<br>'+
   'iOS: '+(b.ios&&b.ios.length?('blocked by '+esc(b.ios.join(', '))):'ready to build in Xcode')+
   '<br>Open the ZIP and follow BUILD.md to produce the signed APK / IPA.';
 }catch(e){box.textContent='Export failed: '+e.message;}}
"""
studio = rep(studio, "/* ----- Publish + Simulation (sandboxed, exit restores editor) ----- */",
             EXPORT_JS + "\n/* ----- Publish + Simulation (sandboxed, exit restores editor) ----- */",
             "export-js")

if warn: print("ABORTED - nothing written:", ", ".join(warn)); sys.exit(2)
new = pre + STUDIO + studio + STORE + store
if sim_block(new) != SIM: print("ABORTED: simulate() would change."); sys.exit(2)

node = shutil.which("node")
if node:
    for i, js in enumerate(re.findall(r"<script>(.*?)</script>", new, re.S)):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(js); tmp = f.name
        r = subprocess.run([node, "--check", tmp], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"ABORTED: JS block {i} fails syntax check:\n{r.stderr[:800]}"); sys.exit(2)
    print("JavaScript syntax check: PASS")

p.write_text(new, encoding="utf-8")
print("Patched app.py (backup: app.py.before_finalui). simulate() verified unchanged.")