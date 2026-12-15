# ============================================================
# APP FACTORY MVP — WHITEBOARD VISUAL EDITOR
# pip install fastapi uvicorn pydantic python-multipart
# uvicorn app:app --reload --port 8000
# ============================================================
from fastapi import FastAPI, HTTPException, UploadFile, File, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
from typing import List, Dict, Any
from pathlib import Path
import json, re, uuid, shutil, subprocess, threading, os, io, zipfile

app = FastAPI(title="AppFactory MVP")
DB = Path("appfactory_mvp.json")
MEDIA = Path("media"); MEDIA.mkdir(exist_ok=True)
MAX_MB = int(os.getenv("APPFACTORY_MAX_UPLOAD_MB", "200"))
JOBS = {}

# ---------- Models ----------
class Option(BaseModel):
    id: str = ""; name: str; price_delta_cents: int = 0; default: bool = False; in_stock: bool = True
class OptionGroup(BaseModel):
    id: str = ""; name: str; type: str = "single"; required: bool = False; min: int = 0; max: int = 1
    options: List[Option] = []
class Item(BaseModel):
    id: str = ""; category_id: str = "main"; name: str; description: str = ""; image_url: str = ""
    alt_text: str = ""; price_cents: int = 0; price_label: str = "each"; in_stock: bool = True
    sort: int = 0; sample: bool = False; option_groups: List[OptionGroup] = []
class Brand(BaseModel):
    logo: str = ""; primary_color: str = "#7c3aed"; accent_color: str = "#f59e0b"; font: str = "Inter"
class HeaderText(BaseModel):
    id: str = ""; text: str; x: float = 7; y: float = 16; w: float = 86
    font_size: int = 32; color: str = "#ffffff"; align: str = "left"; bold: bool = True
class Ticker(BaseModel):
    id: str = ""; text: str; target_type: str = "item"; target: str = ""
    promo_code: str = ""; discount_percent: int = 0
class Store(BaseModel):
    id: str = ""; name: str; template: str = "arts"; currency: str = "USD"
    brand: Brand = Brand(); tax_rate_bps: int = 0; fulfillment: List[str] = ["pickup"]
    hero_media: str = ""; hero_media_type: str = "image"; hero_poster: str = ""; hero_status: str = ""
    header_texts: List[HeaderText] = []; ticker_items: List[Ticker] = []; items: List[Item] = []
class CreateStore(BaseModel):
    template: str; name: str
class QuoteIn(BaseModel):
    store_id: str; item_id: str; qty: int = 1; selections: Dict[str, Any] = {}
class LineIn(BaseModel):
    item_id: str; qty: int = 1; selections: Dict[str, Any] = {}
class OrderIn(BaseModel):
    lines: List[LineIn]; token: str; currency: str = "USD"; fulfillment: str = ""; shipping_cents: int = 0; loyalty_discount_cents: int = 0; promo_code: str = ""

# ---------- Payments ----------
class SimulatedProvider:
    def charge(self, amount, currency, token, order_id):
        if token.endswith("0002"): return {"ok": False, "error": "Card declined. Please use a different payment method."}
        if not token.startswith("sim_"): return {"ok": False, "error": "Invalid simulated payment token."}
        return {"ok": True, "transactionId": "sim_txn_" + uuid.uuid4().hex[:10]}
class StripeProvider:  # TODO: Stripe Elements / PaymentIntents, same interface
    def charge(self, amount, currency, token, order_id): raise NotImplementedError("Stripe not enabled")
PAY = SimulatedProvider()

# ---------- Helpers / persistence ----------
def slug(s): return re.sub(r"[^a-z0-9-]", "", (s or "item").lower().replace(" ", "-")).strip("-") or "item"
def normalize(st: Store):
    if not st.id: st.id = slug(st.name) + "-" + uuid.uuid4().hex[:5]
    seen = set()
    for i, it in enumerate(st.items):
        it.sort = i
        if not it.id: it.id = slug(it.name)
        b, n = it.id, 2
        while it.id in seen: it.id = f"{b}-{n}"; n += 1
        seen.add(it.id)
        if not it.alt_text: it.alt_text = it.name
        for g in it.option_groups:
            if not g.id: g.id = slug(g.name)
            for o in g.options:
                if not o.id: o.id = g.id + "-" + slug(o.name)
    for t in st.header_texts:
        if not t.id: t.id = "txt-" + uuid.uuid4().hex[:6]
    for t in st.ticker_items:
        if not t.id: t.id = "sp-" + uuid.uuid4().hex[:6]
    return st
def load_db():
    if DB.exists():
        try: return {k: Store(**v) for k, v in json.loads(DB.read_text()).items()}
        except Exception: return {}
    return {}
def save_db(): DB.write_text(json.dumps({k: v.model_dump() for k, v in STORES.items()}, indent=2))
STORES = load_db()

# ---------- Templates (20) ----------
def G(name, typ="single", req=False, opts=None):
    return {"name": name, "type": typ, "required": req, "min": 1 if req else 0,
            "max": 99 if typ in ("multi", "quantity") else 1,
            "options": [{"name": o, "price_delta_cents": 0} for o in (opts or [])]}
def T(tid, name, label, ful, c1, c2, hero, groups, samples):
    return {"id": tid, "name": name, "price_label": label, "fulfillment": ful,
            "brand": {"primary_color": c1, "accent_color": c2, "font": "Inter"},
            "hero": hero, "option_groups": groups, "samples": samples}
GENERIC = [G("Size", "single", True, ["Standard", "Large"]), G("Extras", "multi", False, ["Premium", "Gift wrap"])]
TEMPLATES = [
 T("food","Food Service","each",["pickup","delivery"],"#991b1b","#f59e0b","Fresh, fast, made to order.",
   [G("Size","single",True,["Regular","Large"]),G("Toppings/Add-ons","multi",False,["Extra protein","Cheese","Avocado"]),G("Remove ingredients","multi",False,["No onion","No cheese"]),G("Spice level","single",False,["Mild","Medium","Hot"]),G("Side","single",True,["Fries","Salad","Soup"]),G("Special instructions","text")],
   [("House Burger",1299),("Chicken Plate",1499),("Garden Bowl",1199)]),
 T("coffee","Coffee & Tea","each",["pickup"],"#451a03","#f59e0b","Small-batch drinks, ready when you are.",
   [G("Size","single",True,["12 oz","16 oz","20 oz"]),G("Hot or Iced","single",True,["Hot","Iced"]),G("Milk","single",False,["Whole","Oat","Almond"]),G("Extra shots","quantity",False,["Extra shot"]),G("Syrups","multi",False,["Vanilla","Caramel"]),G("Sweetness","single",False,["Unsweetened","Regular"])],
   [("Espresso",350),("Cappuccino",525),("Iced Latte",575)]),
 T("bakery","Bakery & Custom Cakes","starting at",["pickup","delivery"],"#7c2d12","#fbbf24","Baked fresh for your occasion.",
   [G("Size/Servings","single",True,["Serves 8","Serves 16","Serves 24"]),G("Flavor","single",True,["Vanilla","Chocolate","Lemon"]),G("Filling","single",False,["Buttercream","Jam"]),G("Dietary","multi",False,["Gluten-free","Vegan"]),G("Cake message","text"),G("Pickup date","text",True)],
   [("Celebration Cake",4900),("Sourdough Loaf",850),("Croissant Box",1800)]),
 T("retail","Retail","each",["shipping","pickup"],"#1e3a8a","#38bdf8","Quality goods, ready to ship.",GENERIC,[("Everyday Product",2499),("Premium Product",4999),("Gift Set",3499)]),
 T("clothing","Clothing & Apparel","each",["shipping","pickup"],"#111827","#f472b6","Designed for everyday life.",
   [G("Size","single",True,["XS","S","M","L","XL","2XL","3XL"]),G("Color","single",True,["Black","White","Blue","Red"]),G("Fit","single",False,["Regular","Slim"]),G("Personalization","text")],
   [("Classic Tee",2800),("Hoodie",5800),("Everyday Pants",6400)]),
 T("arts","Arts & Prints","each",["shipping","pickup"],"#111827","#f59e0b","Museum-quality prints, made to order.",
   [G("Size","single",True,["11x14","16x20","24x36"]),G("Paper/Material","single",True,["Matte","Lustre","Canvas","Metal"]),G("Frame","single",False,["None","Black","White","Wood"]),G("Mat","single",False,["No mat","White mat"]),G("Edition","single",False,["Open","Limited"]),G("Shipping","single",False,["Flat mailer","Rolled tube","Framed"])],
   [("Ohio River Canvas",4900),("Golden Hour Print",3900),("Custom Pet Portrait",8900)]),
 T("commissions","Custom Art & Commissions","starting at",["shipping","digital"],"#581c87","#e879f9","Original art around your story.",
   [G("Medium","single",True,["Digital","Watercolor","Acrylic"]),G("Size","single",True,["Small","Medium","Large"]),G("Subjects","quantity",False,["Additional subject"]),G("Rush","single",False,["Standard","Rush"]),G("Reference notes","text",True)],
   [("Custom Portrait",15000),("Pet Commission",12500),("Family Illustration",18000)]),
 T("printshop","Print & Sign Shop","per order",["pickup","shipping"],"#0f766e","#facc15","Professional printing, fast turnaround.",
   [G("Quantity tier","single",True,["50","100","250","500"]),G("Size","single",True,["4x6","5x7","8x10"]),G("Finish","single",False,["Gloss","Matte"]),G("Turnaround","single",False,["Standard","Rush"])],
   [("Business Cards",2900),("Event Flyers",4900),("Vinyl Banner",8900)]),
 T("jewelry","Jewelry & Handmade Crafts","each",["shipping"],"#713f12","#fde68a","Handcrafted pieces to treasure.",
   [G("Material/Metal","single",True,["Sterling silver","Gold filled","Solid gold"]),G("Stone/Color","single",False,["None","Amethyst","Opal"]),G("Engraving","text"),G("Gift box","single",False,["Standard","Premium"])],
   [("Handmade Necklace",6800),("Silver Ring",5400),("Beaded Bracelet",3200)]),
 T("contractor","Contractor Services","starting at",["on_site"],"#374151","#f59e0b","Clear estimates, reliable work.",
   [G("Job size","single",True,["Small","Medium","Large"]),G("Materials","single",False,["Customer supplied","Contractor supplied"]),G("Add-ons","multi",False,["Haul-away","Permit handling"]),G("Urgency","single",False,["Standard","Next-day","Emergency"]),G("Job address and notes","text",True)],
   [("Deck Repair Estimate",9900),("Home Repair Visit",14900),("Consultation",19900)]),
 T("cleaning","Cleaning Services","starting at",["on_site"],"#075985","#67e8f9","A cleaner home, without the work.",
   [G("Clean type","single",True,["Standard","Deep","Move-out"]),G("Bedrooms","quantity",False,["Bedroom"]),G("Bathrooms","quantity",False,["Bathroom"]),G("Add-ons","multi",False,["Oven","Fridge","Windows"]),G("Frequency","single",False,["One-time","Weekly","Biweekly"])],
   [("Home Cleaning",12900),("Deep Cleaning",18900),("Move-Out Cleaning",21900)]),
 T("grooming","Dog Grooming","starting at",["appointment"],"#7c2d12","#fdba74","Gentle grooming your dog will love.",
   [G("Dog size","single",True,["Small","Medium","Large","XL"]),G("Coat","single",True,["Short","Double","Doodle"]),G("Add-ons","multi",False,["Nail grind","Teeth brushing","De-shed","Flea bath","De-matting"]),G("Behavior notes","text"),G("Preferred date","text")],
   [("Bath & Brush",5500),("Full Groom",7500),("Puppy Intro Groom",4500)]),
 T("salon","Hair Salon & Barber","starting at",["appointment"],"#111827","#f9a8d4","Look sharp. Feel confident.",
   [G("Stylist level","single",True,["Stylist","Senior","Master"]),G("Hair length","single",True,["Short","Medium","Long"]),G("Add-ons","multi",False,["Deep conditioning","Toner","Blowout"]),G("Preferred date","text")],
   [("Haircut",4500),("Color Service",9500),("Blowout",5500)]),
 T("spa","Spa & Massage","each",["appointment"],"#14532d","#86efac","Restore, relax, recharge.",
   [G("Duration","single",True,["30 min","60 min","90 min"]),G("Technique","single",False,["Swedish","Deep tissue"]),G("Enhancements","multi",False,["Hot stones","Aromatherapy"]),G("Guests","quantity",False,["Additional guest"])],
   [("Relaxation Massage",6500),("Deep Tissue Massage",7500),("Couples Massage",14000)]),
 T("fitness","Fitness & Classes","per session",["appointment","virtual"],"#7f1d1d","#fca5a5","Stronger every session.",
   [G("Session length","single",True,["30 min","60 min","90 min"]),G("Package","single",True,["Single","5-pack","10-pack"]),G("Format","single",False,["In-person","Virtual"]),G("Level","single",False,["Beginner","Advanced"])],
   [("Personal Training",5000),("Group Class",2500),("Yoga Session",3000)]),
 T("tutoring","Tutoring & Lessons","per hour",["appointment","virtual"],"#1e40af","#93c5fd","Learn at your pace.",
   [G("Subject/Instrument","single",True,["Math","Reading","Piano","Guitar"]),G("Session length","single",True,["30 min","60 min","90 min"]),G("Format","single",False,["In-person","Online"]),G("Level","single",False,["Beginner","Advanced"])],
   [("Tutoring Session",6000),("Piano Lesson",6500),("Test Prep Session",7500)]),
 T("photography","Photography & Events","starting at",["on_site"],"#111827","#fde68a","Moments captured beautifully.",
   [G("Hours of coverage","quantity",True,["Hour of coverage"]),G("Package","single",False,["Essential","Signature","Premium"]),G("Add-ons","multi",False,["Second shooter","Album","Rush editing"]),G("Event date and location","text",True)],
   [("Event Photography",29900),("Portrait Session",19900),("Wedding Collection",89900)]),
 T("florist","Florist","each",["delivery","pickup"],"#831843","#fbcfe8","Fresh flowers for every occasion.",
   [G("Arrangement size","single",True,["Small","Medium","Large"]),G("Vase","single",False,["Wrapped","Glass vase","Ceramic vase"]),G("Add-ons","multi",False,["Card","Chocolates","Balloon"]),G("Card message","text"),G("Delivery date","text",True)],
   [("Seasonal Bouquet",4900),("Celebration Arrangement",6900),("Luxury Centerpiece",9900)]),
 T("auto","Auto Detailing & Repair","starting at",["on_site"],"#111827","#93c5fd","Your vehicle at its best.",
   [G("Vehicle size","single",True,["Sedan","SUV","Truck"]),G("Package level","single",True,["Basic","Premium","Showroom"]),G("Add-ons","multi",False,["Engine bay","Headlight restoration","Ceramic coat"])],
   [("Interior Detail",12900),("Full Detail",19900),("Paint Enhancement",34900)]),
 T("rentals","Event & Party Rentals","per day",["delivery","pickup"],"#4c1d95","#c4b5fd","Everything for a great event.",
   [G("Rental days","quantity",True,["Rental day"]),G("Quantity","quantity",False,["Additional item"]),G("Delivery and setup","single",False,["Pickup","Delivery","Delivery + setup"]),G("Damage waiver","single",False,["Decline","Add waiver"])],
   [("Folding Chair",800),("Party Table",1800),("Canopy Tent",8900)]),
]
TMAP = {t["id"]: t for t in TEMPLATES}

def from_template(tid, name):
    t = TMAP[tid]
    items = [Item(name=n, price_cents=p, price_label=t["price_label"], sample=True,
                  description="Sample — edit or replace this item.",
                  image_url="https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=900" if i == 0 else "",
                  option_groups=[OptionGroup(**g) for g in t["option_groups"]])
             for i, (n, p) in enumerate(t["samples"])]
    return normalize(Store(name=name, template=tid, brand=Brand(**t["brand"]), fulfillment=t["fulfillment"],
        items=items, hero_media="https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=1600",
        header_texts=[HeaderText(text=name, y=16), HeaderText(text=t["hero"], y=50, font_size=17, bold=False)],
        ticker_items=[]))
def seed():
    if STORES: return
    for tid, nm in [("food","Demo Food Service"),("arts","Demo Arts & Prints"),("grooming","Demo Dog Grooming")]:
        s = from_template(tid, nm); STORES[s.id] = s
    save_db()
seed()
def get_store(sid):
    s = STORES.get(sid)
    if not s: raise HTTPException(404, "Store not found")
    return s

# ---------- Shared pricing ----------
def calc_line(store, item_id, selections, qty):
    item = next((i for i in store.items if i.id == item_id), None)
    if not item or qty < 1: raise HTTPException(422, "Invalid line")
    unit = item.price_cents
    for g in item.option_groups:
        sel = selections.get(g.id, {})
        if isinstance(sel, list): sel = {"choices": sel}
        choices, quants, text = sel.get("choices", []), sel.get("quantities", {}), (sel.get("text") or "").strip()
        if g.type != "text" and not choices and not quants:
            choices = [o.id for o in g.options if o.default][:1]
        count = 0
        if g.type == "text":
            if g.required and not text: raise HTTPException(422, f"{g.name} is required")
            continue
        valid = {o.id: o for o in g.options if o.in_stock}
        if g.type == "quantity":
            for oid, q in quants.items():
                if oid not in valid or q < 0: raise HTTPException(422, f"Invalid option for {g.name}")
                count += q; unit += valid[oid].price_delta_cents * q
        else:
            for oid in choices:
                if oid not in valid: raise HTTPException(422, f"Invalid option for {g.name}")
                count += 1; unit += valid[oid].price_delta_cents
        if count < g.min or (g.max and count > g.max):
            raise HTTPException(422, f"{g.name}: choose between {g.min} and {g.max}")
    return {"item_id": item.id, "name": item.name, "qty": qty, "unit_cents": unit, "line_cents": unit * qty}
def calc_order(store, lines, shipping=0, loyalty_discount=0, promo_code=""):
    calc = [calc_line(store, l.item_id, l.selections, l.qty) for l in lines]
    sub = sum(x["line_cents"] for x in calc)
    tax = (sub * store.tax_rate_bps + 5000) // 10000
    promo = next((t for t in store.ticker_items if t.promo_code and t.promo_code.upper() == (promo_code or "").strip().upper()), None)
    promo_discount = ((sub * promo.discount_percent + 50) // 100) if promo else 0
    discount = min(max(loyalty_discount, 0), sub + shipping + tax)
    return {"lines": calc, "subtotal_cents": sub, "shipping_cents": shipping, "tax_cents": tax, "loyalty_discount_cents": discount, "promo_discount_cents": promo_discount, "total_cents": sub + shipping + tax - discount - promo_discount}

# ---------- Media ----------
def detect(header: bytes):
    if header.startswith(b"\xff\xd8\xff"): return ("image", "image/jpeg", ".jpg")
    if header.startswith(b"\x89PNG\r\n\x1a\n"): return ("image", "image/png", ".png")
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP": return ("image", "image/webp", ".webp")
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return ("video", "video/quicktime" if header[8:12] == b"qt  " else "video/mp4", ".mov" if header[8:12] == b"qt  " else ".mp4")
    return None
def transcode(job, src: Path, stem):
    ff = shutil.which("ffmpeg")
    if not ff:
        JOBS[job] = {"status": "ready", "url": f"/media/{src.name}", "poster": "",
                     "message": "FFmpeg unavailable — original served. If this is HEVC, export as H.264 / Most Compatible."}
        return
    JOBS[job] = {"status": "processing", "url": "", "poster": "", "message": "Converting video…"}
    out, poster = MEDIA / f"{stem}_web.mp4", MEDIA / f"{stem}_poster.jpg"
    try:
        subprocess.run([ff,"-y","-i",str(src),"-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",
                        "-vf","scale='min(1920,iw)':-2","-c:a","aac","-b:a","128k","-movflags","+faststart",str(out)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800)
        subprocess.run([ff,"-y","-ss","1","-i",str(src),"-frames:v","1",str(poster)],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        JOBS[job] = {"status": "ready", "url": f"/media/{out.name}",
                     "poster": f"/media/{poster.name}" if poster.exists() else "", "message": "Video ready."}
    except Exception as e:
        JOBS[job] = {"status": "ready", "url": f"/media/{src.name}", "poster": "", "message": f"Conversion failed; original kept. {e}"}
@app.post("/api/media/upload")
async def media_upload(file: UploadFile = File(...)):
    stem, tmp = uuid.uuid4().hex, MEDIA / f".{uuid.uuid4().hex}.tmp"
    size = 0
    with tmp.open("wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk: break
            size += len(chunk)
            if size > MAX_MB * 1024 * 1024: tmp.unlink(missing_ok=True); raise HTTPException(413, f"File exceeds {MAX_MB} MB")
            f.write(chunk)
    with tmp.open("rb") as f: found = detect(f.read(64))
    if not found: tmp.unlink(missing_ok=True); raise HTTPException(422, "File signature is not a supported image or video.")
    kind, mime, ext = found
    final = MEDIA / f"{stem}{ext}"; tmp.replace(final)
    job = uuid.uuid4().hex
    if kind == "video": threading.Thread(target=transcode, args=(job, final, stem), daemon=True).start()
    else: JOBS[job] = {"status": "ready", "url": f"/media/{final.name}", "poster": "", "message": "Image ready."}
    return {"ok": True, "job_id": job, "kind": kind, "detected_mime": mime, "url": f"/media/{final.name}"}
@app.get("/api/media/job/{job}")
def media_job(job: str): return JOBS.get(job, {"status": "unknown", "url": "", "poster": "", "message": "Unknown job"})
@app.get("/media/{name}")
def serve_media(name: str, request: Request):
    path = (MEDIA / Path(name).name).resolve()
    if MEDIA.resolve() not in path.parents or not path.exists(): raise HTTPException(404, "Media not found")
    with path.open("rb") as f: found = detect(f.read(64))
    mime = found[1] if found else "application/octet-stream"
    if found and found[0] == "video" and path.suffix.lower() == ".mp4": mime = "video/mp4"
    size = path.stat().st_size
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400", "Content-Type": mime}
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", (request.headers.get("range") or "").strip())
    if m:
        start = int(m.group(1) or 0); end = min(int(m.group(2) or size - 1), size - 1)
        if start > end: raise HTTPException(416, "Invalid range")
        with path.open("rb") as f: f.seek(start); data = f.read(end - start + 1)
        headers.update({"Content-Range": f"bytes {start}-{end}/{size}", "Content-Length": str(len(data))})
        return Response(content=data, status_code=206, headers=headers, media_type=mime)
    headers["Content-Length"] = str(size)
    return Response(content=path.read_bytes(), headers=headers, media_type=mime)
@app.get("/api/capabilities")
def capabilities():
    return {"ffmpeg": shutil.which("ffmpeg") or "", "ffprobe": shutil.which("ffprobe") or "",
            "max_upload_mb": MAX_MB, "range_requests": True, "ai_enabled": False, "import_enabled": False}

# ---------- API ----------
@app.get("/health")
def health(): return {"ok": True, "ai_enabled": False, "stores": list(STORES)}
@app.get("/api/templates")
def api_templates(): return TEMPLATES
@app.post("/api/stores")
def create_store(r: CreateStore):
    if r.template not in TMAP: raise HTTPException(422, "Unknown template")
    s = from_template(r.template, r.name.strip() or TMAP[r.template]["name"]); STORES[s.id] = s; save_db(); return s
@app.get("/api/stores/{sid}")
def api_get(sid: str): return get_store(sid)
@app.put("/api/stores/{sid}")
def api_put(sid: str, st: Store):
    st.id = sid; normalize(st); STORES[sid] = st; save_db(); return st
@app.post("/api/quote")
def api_quote(r: QuoteIn):
    line = calc_line(get_store(r.store_id), r.item_id, r.selections, r.qty)
    return {"unit_cents": line["unit_cents"], "line_cents": line["line_cents"]}
@app.post("/api/orders/{sid}")
def api_order(sid: str, r: OrderIn):
    st = get_store(sid); totals = calc_order(st, r.lines, r.shipping_cents, r.loyalty_discount_cents, r.promo_code)
    oid = "ORD-" + uuid.uuid4().hex[:8].upper(); res = PAY.charge(totals["total_cents"], r.currency, r.token, oid)
    if not res.get("ok"): return JSONResponse(status_code=402, content={"ok": False, "error": res.get("error"), "totals": totals})
    return {"ok": True, "order_id": oid, "transaction_id": res.get("transactionId"), "totals": totals}
@app.get("/manifest.json")
def manifest(): return {"name": "AppFactory Store", "short_name": "AppFactory", "start_url": "/", "display": "standalone", "background_color": "#ffffff", "theme_color": "#7c3aed", "icons": []}

# ============================================================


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
    bundle = re.sub(r"[^A-Za-z0-9.]", "", req.bundle_id or "").strip(".") \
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
            "# Build the executable apps\n\n"
            "This package loads your hosted AppFactory storefront inside a native shell.\n\n"
            "## Android APK\n"
            "1. `npm install`\n2. `npx cap add android`\n3. `npx cap sync`\n"
            "4. Open `android/` in Android Studio.\n"
            "5. Build > Build APK(s) for a debug/test APK. For distribution, generate a "
            "signed bundle/APK with your keystore.\n\n"
            "## iOS IPA\n"
            "1. On macOS: `npm install`\n2. `npx cap add ios`\n3. `npx cap sync`\n"
            "4. `npx cap open ios`\n5. In Xcode, select your Apple Developer team, then "
            "Product > Archive to produce/sign the IPA.\n\n"
            "Current toolchain blockers: " + json.dumps(blockers)),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
    return Response(content=buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition":
                             f'attachment; filename="{slug(app_name)}-app-export.zip"'})
# STUDIO — mirrors the whiteboard sketch
# ============================================================
STUDIO = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AppFactory Studio</title><style>
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,sans-serif;background:#f3f4f6;color:#111827}
:focus-visible{outline:3px solid #f59e0b;outline-offset:2px}
.topbar{max-width:1180px;margin:0 auto;padding:18px 18px 8px;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center}
.brand{font-size:22px;font-weight:900}.brand span{color:#7c3aed}
button{cursor:pointer;border:0;border-radius:999px;padding:10px 16px;font-weight:800;background:#111827;color:#fff}
button.light{background:#fff;color:#111;border:1.5px solid #111827}
button.accent{background:#7c3aed}button.danger{background:#b91c1c}
.system{max-width:1180px;margin:0 auto;padding:6px 18px 14px;display:grid;grid-template-columns:1fr 1.4fr .7fr;gap:16px}
@media(max-width:720px){.system{grid-template-columns:1fr}}
label{display:block;font-size:13px;font-weight:700;margin-bottom:6px}
input,select,textarea{width:100%;padding:12px;border:1.5px solid #9ca3af;border-radius:10px;font-size:16px;background:#fff;color:#111}
.canvasShell{max-width:1180px;margin:0 auto 40px;padding:0 18px}
.canvas{position:relative;background:#fff;border:2px solid #d1d5db;border-radius:34px;overflow:hidden;min-height:980px;box-shadow:0 24px 60px rgba(0,0,0,.08)}
.canvas.tablet{max-width:768px;margin:auto}.canvas.phone{max-width:375px;margin:auto}
.hero{position:relative;height:330px;background:#334155;overflow:hidden}
.hero img.bg,.hero video.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;pointer-events:none}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.18),rgba(0,0,0,.42));pointer-events:none}
.heroBtns{position:absolute;top:16px;left:16px;right:16px;display:flex;justify-content:space-between;z-index:6}
.htxt{position:absolute;z-index:5;line-height:1.12;padding:4px 6px;border-radius:8px;cursor:grab;word-break:break-word;user-select:none;touch-action:none}
.htxt.sel{outline:2px dashed #f59e0b;background:rgba(0,0,0,.14)}
.htxt[contenteditable="true"]{cursor:text;background:rgba(0,0,0,.35);user-select:text}
.rh{position:absolute;width:16px;height:16px;border-radius:50%;background:#f59e0b;border:2px solid #fff;display:none;z-index:6}
.htxt.sel .rh{display:block}
.removeText{position:absolute;left:-10px;top:-32px;width:24px;height:24px;border-radius:50%;background:#dc2626;color:#fff;display:none;place-items:center;font-weight:900;cursor:pointer;z-index:8}
.htxt.sel .removeText{display:grid}.rh.tl{left:-8px;top:-8px;cursor:nwse-resize}.rh.tr{right:-8px;top:-8px;cursor:nesw-resize}
.rh.bl{left:-8px;bottom:-8px;cursor:nesw-resize}.rh.br{right:-8px;bottom:-8px;cursor:nwse-resize}
.tickerBar{border-top:1.5px solid #e5e7eb;border-bottom:1.5px solid #e5e7eb;padding:12px 16px;display:flex;gap:12px;align-items:center;background:#fff7ed}
.tickerView{overflow:hidden;white-space:nowrap;flex:1}.tickerTrack{display:inline-block;animation:tick 12s linear infinite}
.tickerTrack button{background:none;color:#9a3412;border-radius:0;padding:2px 18px}
@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.tickSeq{display:inline-flex;flex-shrink:0}
.toolbar{display:flex;gap:9px;flex-wrap:wrap;padding:14px 16px 4px}
.itemsGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;padding:16px;align-items:start}
.itemCard{border:1.5px solid #d1d5db;border-radius:20px;overflow:hidden;background:#fff}
.itemCard.sel{border-color:#f59e0b;box-shadow:0 0 0 3px rgba(245,158,11,.25)}
.imgArea{height:170px;flex:0 0 170px;background:#e5e7eb;display:grid;place-items:center;cursor:pointer;position:relative;overflow:hidden}
.imgArea img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}.imgHint{font-size:22px;font-weight:900;color:#6b7280}
.cardBody{padding:12px;min-width:0;position:relative;background:#fff}.cardBody input[type=text],.cardBody textarea{border:1.5px dashed #d1d5db;padding:8px}
.priceRow{display:flex;gap:8px;align-items:center}.priceRow input{font-weight:900}
.simBtn{position:absolute;right:22px;bottom:22px;z-index:8;background:#facc15;color:#000;border:2px solid #111827;padding:14px 28px;font-size:18px;box-shadow:0 12px 30px rgba(0,0,0,.15)}
.drawer{position:fixed;top:0;right:-460px;width:440px;max-width:94vw;height:100%;background:#fff;z-index:40;padding:22px;overflow:auto;transition:.25s;box-shadow:-20px 0 50px rgba(0,0,0,.25)}
.drawer.open{right:0}.groupbox{border:1px solid #d1d5db;border-radius:14px;padding:12px;margin:12px 0}
.optrow{display:grid;grid-template-columns:2fr 1fr auto;gap:7px;margin-top:7px}
.simOverlay{position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;place-items:center;z-index:60}
.simOverlay.open{display:grid}.simOverlay iframe{background:#fff;border:0;border-radius:24px;width:400px;height:820px;max-width:96vw;max-height:94vh}
.progressWrap{display:none;background:#111827;color:#fff;padding:10px 16px}
progress{width:100%}
</style></head>
<body>
<div class="topbar"><div class="brand">App<span>Factory</span> Studio</div>
<div><button class="light" onclick="undo()">Undo</button> <button class="light" onclick="redo()">Redo</button>
<button class="light" onclick="setDevice('desktop')">Desktop</button>
<button class="light" onclick="setDevice('tablet')">Tablet</button>
<button class="light" onclick="setDevice('phone')">Phone</button>
<button class="accent" onclick="publish()">Publish</button> <button class="light" onclick="openExport()">Export</button> <span id="saveState">Saved</span></div></div>

<!-- SYSTEM FORM (allowlist only): template, name, tax -->
<div class="system">
 <div><label for="templateSel">Template</label><select id="templateSel"></select></div>
 <div><label for="nameInput">Name</label><input id="nameInput" value="My New Store"></div>
 <div><label for="taxInput">Tax Rate</label><input id="taxInput" type="number" step="0.001" min="0" max="1" value="0.075"></div>
</div>

<div class="canvasShell"><div class="canvas desktop" id="canvasBox">
 <section class="hero" id="heroBox">
  <div class="heroBtns"><button class="light" onclick="document.getElementById('heroFile').click()">+ Hero Image</button>
  <button class="light" onclick="addTextbox()">+ Textbox</button></div>
  <input id="heroFile" type="file" accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime,video/x-m4v,.mp4,.mov,.m4v" hidden>
 </section>
 <div class="progressWrap" id="progressWrap"><span id="progressLabel">Uploading…</span>
  <progress id="progressBar" value="0" max="100"></progress>
  <button class="danger" onclick="cancelUpload()">Cancel</button> <span id="progressMsg"></span></div>

 <div class="tickerBar"><button class="light" onclick="addSpecial()">+ Special</button>
  <div class="tickerView"><div class="tickerTrack" id="tickerTrack"></div></div></div>

 <div class="toolbar"><button onclick="addItem()">+ Item</button>
  <button class="light" onclick="addSpecial()">+ Special</button></div>
 <div class="itemsGrid" id="itemsGrid"></div>
 <button class="simBtn" onclick="simulate()">Simulate</button>
</div></div>

<aside class="drawer" id="drawer" aria-label="Visual properties"></aside>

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
<div class="simOverlay" id="simOverlay"><div>
 <div style="background:#f59e0b;padding:10px;border-radius:12px;margin-bottom:8px;font-weight:900">
 Simulation — no real orders or charges
 <button onclick="exitSim()">Exit simulation</button> <button class="light" onclick="resetSim()">Reset</button></div>
 <iframe id="simFrame" title="Simulation"></iframe></div></div>
<div aria-live="polite" id="live" style="position:absolute;left:-9999px"></div>

<script>
const $=id=>document.getElementById(id);
const esc=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const slug=s=>(s||'item').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')||'item';
const money=c=>'$'+(c/100).toFixed(2);
let templates=[],state=null,selText=null,selItem=null,previewOn=false,history=[],future=[],saveTimer=null,uploadXHR=null,heroSrcShown='';

async function load(){
 templates=await(await fetch('/api/templates')).json();
 $('templateSel').innerHTML=templates.map(t=>`<option value="${t.id}">${esc(t.name)}</option>`).join('');
 const h=await(await fetch('/health')).json();
 const last=localStorage.getItem('af-store')||h.stores[0];
 if(last){await loadStore(last);}else{await newFromTemplate('arts');}
}
async function loadStore(id){state=await(await fetch('/api/stores/'+id)).json();localStorage.setItem('af-store',id);renderAll();}
async function newFromTemplate(tid){
 const r=await fetch('/api/stores',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({template:tid,name:$('nameInput').value||'My New Store'})});
 state=await r.json();localStorage.setItem('af-store',state.id);renderAll();
}
$('templateSel').addEventListener('change',e=>newFromTemplate(e.target.value));
$('nameInput').addEventListener('input',e=>{if(!state)return;state.name=e.target.value;
 const h=state.header_texts[0];if(h)h.text=e.target.value;const el=document.querySelector('.htxt');if(el)el.firstChild.textContent=e.target.value;changed();});
$('taxInput').addEventListener('input',e=>{if(state){state.tax_rate_bps=Math.round(parseFloat(e.target.value||0)*10000);changed();}});

function announce(t){$('live').textContent=t;}
function renderAll(){
 if(!state)return;
 $('templateSel').value=state.template;$('nameInput').value=state.name;
 $('taxInput').value=(state.tax_rate_bps/10000).toFixed(3).replace(/0+$/,'').replace(/\.$/,'.0');
 renderHero();renderTicker();renderItems();
}
function setDevice(d){$('canvasBox').className='canvas '+d;}
function togglePreview(){previewOn=!previewOn;$('previewBtn').textContent=previewOn?'Pause preview':'Play preview';renderHeroMedia();}
function changed(){
 clearTimeout(saveTimer);saveTimer=setTimeout(async()=>{
  history.push(JSON.stringify(state));if(history.length>100)history.shift();future=[];
  $('saveState').textContent='Saving…';
  if(state.id){const r=await fetch('/api/stores/'+state.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(state)});
   if(r.ok){state=await r.json();$('saveState').textContent='Saved';}}
 },700);
}
function undo(){if(!history.length)return;future.push(JSON.stringify(state));state=JSON.parse(history.pop());renderAll();changed();}
function redo(){if(!future.length)return;history.push(JSON.stringify(state));state=JSON.parse(future.pop());renderAll();changed();}
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();e.shiftKey?redo():undo();}
 if(e.key==='Escape'&&$('simOverlay').classList.contains('open')&&!e.target.matches('input,textarea'))exitSim();
 if(e.key==='Delete'&&selItem!==null&&!e.target.matches('input,textarea,[contenteditable="true"]')){state.items.splice(selItem,1);selItem=null;renderItems();changed();}
});

/* ----- Hero media (edit mode: poster + paused; media never receives events) ----- */
function renderHero(){
 const hero=$('heroBox');
 hero.querySelectorAll('img.bg,video.bg,.shade,.htxt').forEach(x=>x.remove());
 renderHeroMedia();
 const shade=document.createElement('div');shade.className='shade';hero.appendChild(shade);
 state.header_texts.forEach(t=>hero.appendChild(textEl(t)));
}
function renderHeroMedia(){
 const hero=$('heroBox');hero.querySelectorAll('img.bg,video.bg').forEach(x=>x.remove());
 heroSrcShown=state.hero_media||'';
 let el;
 if(state.hero_media_type==='video'&&previewOn){
  el=document.createElement('video');el.src=state.hero_media;el.autoplay=true;el.muted=true;el.loop=true;
  el.setAttribute('playsinline','');el.preload='metadata';if(state.hero_poster)el.poster=state.hero_poster;
 }else if(state.hero_media_type==='video'&&state.hero_poster){
  el=document.createElement('img');el.src=state.hero_poster;el.alt='';
 }else{
  el=document.createElement('img');el.src=state.hero_media||'';el.alt='';
 }
 el.className='bg';hero.insertBefore(el,hero.firstChild);
}
function textEl(t){
 const el=document.createElement('div');el.className='htxt'+(t.id===selText?' sel':'');el.tabIndex=0;
 el.style.cssText=`left:${t.x}%;top:${t.y}%;width:${t.w}%;font-size:${t.font_size}px;color:${t.color};text-align:${t.align};font-weight:${t.bold?800:400}`;
 el.innerHTML=esc(t.text)+['tl','tr','bl','br'].map(c=>`<span class="rh ${c}" data-corner="${c}"></span>`).join('')+'<span class="removeText" title="Remove textbox">&times;</span>';
 el.addEventListener('pointerdown',e=>{
  if(el.contentEditable==='true')return;
  if(e.target.classList.contains('removeText')){state.header_texts=state.header_texts.filter(x=>x.id!==t.id);selText=null;renderHero();changed();announce('Textbox removed');return;}
  selText=t.id;document.querySelectorAll('.htxt').forEach(x=>x.classList.remove('sel'));el.classList.add('sel');
  const corner=e.target.dataset?.corner,wrap=$('heroBox').getBoundingClientRect();
  let sx=e.clientX,sy=e.clientY;const ox=t.x,oy=t.y,ow=t.w,of=t.font_size;e.preventDefault();
  const mv=ev=>{const dx=(ev.clientX-sx)/wrap.width*100,dy=(ev.clientY-sy)/wrap.height*100;
   if(!corner){t.x=Math.min(95,Math.max(0,ox+dx));t.y=Math.min(88,Math.max(0,oy+dy));}
   else if(corner==='br'){t.w=Math.min(96,Math.max(16,ow+dx));t.font_size=Math.round(Math.min(60,Math.max(11,of+dx*.4)));}
   else if(corner==='tr'){t.w=Math.min(96,Math.max(16,ow+dx));t.y=Math.min(88,Math.max(0,oy+dy));t.font_size=Math.round(Math.min(60,Math.max(11,of+dx*.4)));}
   else if(corner==='bl'){const nw=Math.min(96,Math.max(16,ow-dx));t.x=Math.max(0,ox+(ow-nw));t.w=nw;t.font_size=Math.round(Math.min(60,Math.max(11,of-dx*.4)));}
   else if(corner==='tl'){const nw=Math.min(96,Math.max(16,ow-dx));t.x=Math.max(0,ox+(ow-nw));t.y=Math.min(88,Math.max(0,oy+dy));t.w=nw;t.font_size=Math.round(Math.min(60,Math.max(11,of-dx*.4)));}
   el.style.left=t.x+'%';el.style.top=t.y+'%';el.style.width=t.w+'%';el.style.fontSize=t.font_size+'px';};
  const up=()=>{document.removeEventListener('pointermove',mv);document.removeEventListener('pointerup',up);changed();};
  document.addEventListener('pointermove',mv);document.addEventListener('pointerup',up);
 });
 el.addEventListener('dblclick',()=>{
  selText=t.id;el.contentEditable='true';el.focus();
  el.addEventListener('input',()=>{t.text=el.innerText.trim();});   // NO re-render while typing: caret/selection stay put
  el.addEventListener('blur',()=>{t.text=el.innerText.trim();el.contentEditable='false';
   if(!t.text){state.header_texts=state.header_texts.filter(x=>x.id!==t.id);announce('Empty textbox removed');}
   changed();renderHero();},{once:true});
 });
 el.addEventListener('keydown',e=>{
  if(e.key==='ArrowLeft'){t.x=Math.max(0,t.x-1);el.style.left=t.x+'%';changed();}
  if(e.key==='ArrowRight'){t.x=Math.min(95,t.x+1);el.style.left=t.x+'%';changed();}
  if(e.key==='ArrowUp'){t.y=Math.max(0,t.y-1);el.style.top=t.y+'%';changed();}
  if(e.key==='ArrowDown'){t.y=Math.min(88,t.y+1);el.style.top=t.y+'%';changed();}
 });
 el.addEventListener('focus',()=>{document.querySelectorAll('#heroBox video').forEach(v=>v.pause());});
 return el;
}
function addTextbox(){
 const t={id:'txt-'+Date.now(),text:'New textbox — double-click to edit',x:12,y:55,w:70,font_size:20,color:'#ffffff',align:'left',bold:false};
 state.header_texts.push(t);selText=t.id;renderHero();changed();announce('Textbox added');
}
$('heroFile').addEventListener('change',e=>{const f=e.target.files[0];if(f)uploadHero(f);});
$('heroBox').addEventListener('dragover',e=>e.preventDefault());
$('heroBox').addEventListener('drop',e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)uploadHero(f);});
function cancelUpload(){if(uploadXHR)uploadXHR.abort();$('progressWrap').style.display='none';}
function uploadHero(file){
 $('progressWrap').style.display='block';$('progressMsg').textContent='';
 const fd=new FormData();fd.append('file',file);
 uploadXHR=new XMLHttpRequest();uploadXHR.open('POST','/api/media/upload');
 uploadXHR.upload.onprogress=e=>{if(e.lengthComputable)$('progressBar').value=Math.round(e.loaded/e.total*100);};
 uploadXHR.onload=async()=>{
  try{const d=JSON.parse(uploadXHR.responseText);
   if(uploadXHR.status>=400)throw new Error(d.detail||'Upload failed');
   state.hero_media_type=d.kind;
   if(d.kind!=='video'){state.hero_media=d.url;state.hero_poster='';$('progressWrap').style.display='none';renderHero();}
   else{state.hero_media=d.url;pollJob(d.job_id);}
   changed();
  }catch(err){$('progressMsg').textContent=' '+err.message;}
 };
 uploadXHR.onerror=()=>{$('progressMsg').textContent=' Upload failed';};
 uploadXHR.send(fd);
}
async function pollJob(job){
 for(let i=0;i<120;i++){
  const d=await(await fetch('/api/media/job/'+job)).json();
  $('progressMsg').textContent=' '+d.message;
  if(d.status==='ready'){state.hero_media=d.url||state.hero_media;state.hero_poster=d.poster||'';
   state.hero_status=d.message;$('progressWrap').style.display='none';renderHero();changed();return;}
  await new Promise(r=>setTimeout(r,2000));
 }
}

/* ----- Specials ticker ----- */
function renderTicker(){
 const track=$('tickerTrack');
 const html=state.ticker_items.map((s,i)=>`<button onclick="openSpecial(${i})">${esc(s.text)}</button>`).join('');
 track.innerHTML='<span class="tickSeq">'+html+'</span><span class="tickSeq" aria-hidden="true">'+html+'</span>';track.closest('.tickerBar').style.display=state.ticker_items.length?'flex':'none';
}
function addSpecial(){
 state.ticker_items.push({id:'sp-'+Date.now(),text:'New special — click to edit',target_type:'item',target:state.items[0]?.name||'',promo_code:'',discount_percent:10});
 renderTicker();changed();openSpecial(state.ticker_items.length-1);
}
function openSpecial(i){
 const s=state.ticker_items[i];if(!s)return;
 openDrawer(`<h2>Special / Announcement</h2>
 <label>Scrolling text</label><input id="spText" value="${esc(s.text)}">
 <label>Tap target</label><select id="spTarget">${state.items.map(it=>`<option ${s.target===it.name?'selected':''}>${esc(it.name)}</option>`).join('')}</select>
 <label>Promo code (injected into the cart when tapped)</label><input id="spPromo" value="${esc(s.promo_code||'')}" placeholder="e.g. PIZZA20">
 <label>Discount % when code is applied</label><input id="spDiscount" type="number" min="0" max="100" value="${s.discount_percent??10}">
 <button class="accent" style="width:100%;margin-top:14px" onclick="saveSpecial(${i})">Save special</button>
 <button class="danger" style="width:100%;margin-top:8px" onclick="state.ticker_items.splice(${i},1);closeDrawer();renderTicker();changed()">Delete</button>`);
}
function saveSpecial(i){const sp=state.ticker_items[i];sp.text=$('spText').value;sp.target=$('spTarget').value;
 sp.promo_code=$('spPromo').value.trim().toUpperCase();sp.discount_percent=Math.min(100,Math.max(0,parseInt($('spDiscount').value||0)));
 closeDrawer();renderTicker();changed();}

/* ----- Item cards (GUI inputs on the card; no re-render while typing) ----- */
let dragIdx=null;
function renderItems(){
 const grid=$('itemsGrid');
 grid.innerHTML=state.items.map((it,i)=>`<article class="itemCard ${i===selItem?'sel':''}" data-i="${i}">
  <div class="imgArea" onclick="pickItemImage(${i})" title="Click to upload image">
   ${it.image_url?`<img src="${esc(it.image_url)}" alt="${esc(it.alt_text||it.name)}">`:'<span class="imgHint">+ Img</span>'}</div>
  <input type="file" accept="image/*" hidden id="imgFile${i}" onchange="itemImageChosen(${i},this)">
  <div class="cardBody">
   <span style="cursor:grab;font-weight:900" title="Drag to reorder">⠿</span>
   ${it.sample?'<small>Sample</small>':''}
   <label>Item name</label><input type="text" value="${esc(it.name)}" oninput="updItem(${i},'name',this.value)">
   <label>Description</label><textarea rows="3" placeholder="Describe this item - ingredients, materials, what makes it special" oninput="updItem(${i},'description',this.value)">${esc(it.description||'')}</textarea>
   <label>Price</label><div class="priceRow"><span>$</span><input type="number" step="0.01" min="0" value="${(it.price_cents/100).toFixed(2)}" oninput="updPrice(${i},this.value)"></div>
   <div style="display:flex;gap:7px;margin-top:10px;flex-wrap:wrap">
    <button class="light" onclick="openOptions(${i})">Customize (${it.option_groups.length})</button>
    <button class="light" onclick="toggleStock(${i})">${it.in_stock?'In stock':'Out of stock'}</button>
   </div>
  </div></article>`).join('')||'<p style="padding:16px">No items yet — click + Item.</p>';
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
}
function dropItem(to){if(dragIdx===null||dragIdx===to)return;const[m]=state.items.splice(dragIdx,1);state.items.splice(to,0,m);dragIdx=null;renderItems();changed();}
function updItem(i,k,v){state.items[i][k]=v;changed();}
function updPrice(i,v){state.items[i].price_cents=Math.round(parseFloat(v||0)*100);changed();}
function toggleStock(i){state.items[i].in_stock=!state.items[i].in_stock;renderItems();changed();}
function pickItemImage(i){selItem=i;$('imgFile'+i).click();}
function itemImageChosen(i,inp){const f=inp.files[0];if(!f)return;const r=new FileReader();
 r.onload=e=>{state.items[i].image_url=e.target.result;state.items[i].alt_text=state.items[i].name;renderItems();changed();};r.readAsDataURL(f);}
function addItem(){
 state.items.push({id:'',name:'New Item',description:'',image_url:'',alt_text:'New Item',price_cents:1000,
  price_label:templates.find(t=>t.id===state.template)?.price_label||'each',category_id:'main',
  in_stock:true,sample:false,sort:state.items.length,option_groups:[]});
 renderItems();changed();openOptions(state.items.length-1);
}

/* ----- Visual options drawer (full GUI, no syntax) ----- */
function openDrawer(html){$('drawer').innerHTML=html+'<button class="light" style="width:100%;margin-top:14px" onclick="closeDrawer()">Close</button>';$('drawer').classList.add('open');}
function closeDrawer(){$('drawer').classList.remove('open');}
let optItem=null;
function openOptions(i){
 optItem=i;const it=state.items[i];if(!it)return;
 openDrawer(`<h2>${esc(it.name)} — Customizations</h2>
 <label>Item name</label><input id="oiName" value="${esc(it.name)}">
 <label>Description</label><textarea id="oiDesc" rows="3" placeholder="Describe this item">${esc(it.description||'')}</textarea>
 <label>Price ($)</label><input id="oiPrice" type="number" step="0.01" value="${(it.price_cents/100).toFixed(2)}">
 <label>Alt text</label><input id="oiAlt" value="${esc(it.alt_text||it.name)}">
 <div id="oiGroups"></div>
 <button class="light" style="width:100%" onclick="addGroupUI()">+ Add option group</button>
 <button class="light" style="width:100%;margin-top:8px" onclick="addTemplateGroups()">+ Template preset groups</button>
 <button class="accent" style="width:100%;margin-top:14px" onclick="saveOptions()">Save item</button>
 <button class="danger" style="width:100%;margin-top:8px" onclick="deleteItem()">Delete item</button>`);
 const box=$('oiGroups');(it.option_groups||[]).forEach(g=>box.appendChild(groupUI(g)));
}
function groupUI(g={}){
 const d=document.createElement('div');d.className='groupbox';
 d.innerHTML=`<label>Group name</label><input class="g-name" value="${esc(g.name||'Options')}">
 <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px">
 <div><label>Type</label><select class="g-type">${['single','multi','quantity','text'].map(t=>`<option ${g.type===t?'selected':''}>${t}</option>`).join('')}</select></div>
 <div><label>Required</label><select class="g-required"><option value="no" ${g.required?'':'selected'}>Optional</option><option value="yes" ${g.required?'selected':''}>Required</option></select></div></div>
 <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px">
 <div><label>Min</label><input class="g-min" type="number" value="${g.min??0}"></div>
 <div><label>Max (99 = any)</label><input class="g-max" type="number" value="${g.max??1}"></div></div>
 <div class="g-opts"></div><button class="light" onclick="addChoiceUI(this)">+ Add choice</button>
 <button class="danger" onclick="this.closest('.groupbox').remove()">Delete group</button>`;
 const box=d.querySelector('.g-opts');(g.options||[]).forEach(o=>box.appendChild(choiceUI(o)));
 if(!(g.options||[]).length&&g.type!=='text')box.appendChild(choiceUI({name:'Choice 1',price_delta_cents:0}));
 return d;
}
function choiceUI(o={}){
 const d=document.createElement('div');d.className='optrow';
 d.innerHTML=`<input class="o-name" value="${esc(o.name||'')}"><input class="o-delta" type="number" step="0.01" value="${((o.price_delta_cents||0)/100)}">
 <button class="danger" onclick="this.closest('.optrow').remove()">×</button>`;return d;
}
function addChoiceUI(btn){btn.closest('.groupbox').querySelector('.g-opts').appendChild(choiceUI({}));}
function addGroupUI(){$('oiGroups').appendChild(groupUI({name:'New group'}));}
function addTemplateGroups(){const t=templates.find(x=>x.id===state.template);if(!t)return;
 t.option_groups.forEach(g=>$('oiGroups').appendChild(groupUI(JSON.parse(JSON.stringify(g)))));}
function collectGroupsUI(){
 return [...document.querySelectorAll('#oiGroups .groupbox')].map(b=>({
  name:b.querySelector('.g-name').value||'Options',type:b.querySelector('.g-type').value,
  required:b.querySelector('.g-required').value==='yes',
  min:parseInt(b.querySelector('.g-min').value||0),max:parseInt(b.querySelector('.g-max').value||1),
  options:b.querySelector('.g-type').value==='text'?[]:[...b.querySelectorAll('.optrow')].map(r=>({
   name:r.querySelector('.o-name').value,price_delta_cents:Math.round(parseFloat(r.querySelector('.o-delta').value||0)*100),
   default:false,in_stock:true})).filter(o=>o.name)})).filter(g=>g.name);
}
function saveOptions(){const it=state.items[optItem];if(!it)return;
 it.name=$('oiName').value;it.description=$('oiDesc').value.trim();it.price_cents=Math.round(parseFloat($('oiPrice').value||0)*100);
 it.alt_text=$('oiAlt').value;it.option_groups=collectGroupsUI();it.sample=false;
 closeDrawer();renderItems();changed();announce('Item saved');}
function deleteItem(){state.items.splice(optItem,1);closeDrawer();renderItems();changed();}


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

/* ----- Publish + Simulation (sandboxed, exit restores editor) ----- */
async function publish(){await saveNow();announce('Published');
 window.open('/store/'+state.id,'_blank');}
async function saveNow(){if(!state.id)return;const r=await fetch('/api/stores/'+state.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(state)});if(r.ok)state=await r.json();}
async function simulate(){
 await saveNow();
 localStorage.removeItem('sim-cart-'+state.id);localStorage.removeItem('sim-loyalty-'+state.id);
 $('simFrame').src='/store/'+state.id+'?sim=1';$('simOverlay').classList.add('open');
}
function exitSim(){$('simOverlay').classList.remove('open');$('simFrame').src='';
 if(state){localStorage.removeItem('sim-cart-'+state.id);localStorage.removeItem('sim-loyalty-'+state.id);}renderAll();}
function resetSim(){const f=$('simFrame');f.src=f.src;}
load();
</script>
</body></html>"""

# ============================================================
# STOREFRONT — same data, customer runtime
# ============================================================
STOREFRONT = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="manifest" href="/manifest.json"><title>Store</title><style>
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,sans-serif;background:#f8fafc;color:#0f172a}
:focus-visible{outline:3px solid #f59e0b;outline-offset:2px}
.hero{position:relative;min-height:340px;color:#fff;overflow:hidden;background:#111}
.hero>img,.hero>video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.2),rgba(0,0,0,.46))}
.htxt{position:absolute;line-height:1.12;word-break:break-word}
.sim{display:none;background:#f59e0b;font-weight:900;text-align:center;padding:10px}
.ticker{background:#111827;color:#fde68a;overflow:hidden;white-space:nowrap;padding:11px 0}
.tickerTrack{display:inline-block;animation:tick 12s linear infinite}.ticker a{color:#fde68a;text-decoration:none;margin:0 28px;font-weight:700}
@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.tickSeq{display:inline-flex;flex-shrink:0}
.wrap{max-width:1120px;margin:auto;padding:20px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(225px,1fr));gap:16px}
@media(max-width:430px){.grid{grid-template-columns:1fr 1fr}.wrap{padding:14px}}
.card{background:#fff;border-radius:18px;overflow:hidden;box-shadow:0 8px 28px rgba(0,0,0,.07)}.card img{width:100%;height:170px;object-fit:cover}.card div{padding:15px}
button{cursor:pointer;border:0;border-radius:12px;padding:11px 15px;font-weight:800;background:#111827;color:#fff}
.cartbtn{position:fixed;right:16px;bottom:16px;border-radius:999px;padding:15px 20px;z-index:6}
.drawer{position:fixed;top:0;right:-430px;width:400px;max-width:94vw;height:100%;background:#fff;z-index:20;padding:22px;overflow:auto;transition:.25s;box-shadow:-20px 0 50px rgba(0,0,0,.2)}
.drawer.open{right:0}.modal{position:fixed;inset:0;background:rgba(0,0,0,.55);display:none;place-items:center;z-index:30}
.modal.open{display:grid}.box{background:#fff;border-radius:20px;padding:26px;width:470px;max-width:94vw;max-height:92vh;overflow:auto}
input,textarea,select{width:100%;padding:11px;border:1px solid #cbd5e1;border-radius:11px;margin:6px 0 11px}
fieldset{border:1px solid #e5e7eb;border-radius:14px;margin:12px 0}legend{font-weight:900}
.choice{display:flex;justify-content:space-between;padding:7px 0}.choice input{width:auto;margin-right:8px}
.err{color:#b91c1c;min-height:20px}.ok{background:#ecfdf5;border:1px solid #10b981;padding:15px;border-radius:14px}
.placeholder{height:170px;display:grid;place-items:center;background:#e5e7eb;font-weight:900;color:#475569}
</style></head><body>
<div class="sim" id="simBanner">Simulation — no real orders or charges</div>
<header class="hero" id="hero"></header>
<div class="ticker"><div class="tickerTrack" id="tick"></div></div>
<main class="wrap"><h2 id="storeTitle">Catalog</h2><div class="grid" id="grid"></div></main>
<button class="cartbtn" id="cartBtn" onclick="toggleCart(true)">Cart · $0.00</button>

<aside class="drawer" id="drawer"><h2>Your cart</h2><div id="lines"></div><div id="totals"></div>
<button style="width:100%" onclick="openCheckout()">Checkout</button>
<button style="width:100%;background:#e5e7eb;color:#111;margin-top:8px" onclick="toggleCart(false)">Continue shopping</button></aside>

<div class="modal" id="itemModal"><div class="box"><h2 id="imName"></h2><p id="imDesc"></p><div id="imGroups"></div>
<label>Quantity<input id="imQty" type="number" min="1" value="1"></label><div class="err" id="imErr"></div>
<button id="imAdd" style="width:100%" onclick="confirmItem()">Add to cart</button>
<button style="width:100%;background:#e5e7eb;color:#111;margin-top:8px" onclick="closeM('itemModal')">Cancel</button></div></div>

<div class="modal" id="checkout"><div class="box"><h2>Checkout <small>(simulated)</small></h2>
<label>Full name<input id="cname" value="Demo Buyer"></label><label>Email<input id="cemail" value="demo@example.com"></label>
<label>Fulfillment<select id="fulfillment"></select></label><label>Loyalty code<input id="loyal" value="DEMO100"></label>
<label>Card number<input id="card" inputmode="numeric" placeholder="4242 4242 4242 4242"></label>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px"><label>Expiry<input id="exp" placeholder="12/30"></label>
<label>Security code<input id="cvc" inputmode="numeric" placeholder="123"></label></div>
<div class="err" id="cerr"></div><button id="payBtn" style="width:100%" onclick="pay()">Pay</button>
<p style="font-size:12px;color:#64748b">Demo only. Card is validated in this browser; only a simulated token reaches the server. Card ending 0002 declines and keeps your cart.</p>
<button style="width:100%;background:#e5e7eb;color:#111" onclick="closeM('checkout')">Cancel</button><div id="result"></div></div></div>

<script>
const sid=location.pathname.split('/').pop(),SIM=new URLSearchParams(location.search).get('sim')==='1';
const CK=(SIM?'sim-cart-':'cart-')+sid,LK=(SIM?'sim-loyalty-':'loyalty-')+sid;
let store=null,current=null,cart=JSON.parse(localStorage.getItem(CK)||'[]');
const $=id=>document.getElementById(id);
const esc=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));const money=c=>'$'+(c/100).toFixed(2);
async function load(){store=await(await fetch('/api/stores/'+sid)).json();document.title=store.name;
 if(SIM)$('simBanner').style.display='block';$('storeTitle').textContent=store.name;
 const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const media=store.hero_media_type==='video'&&!reduce
  ?`<video src="${esc(store.hero_media)}" ${store.hero_poster?`poster="${esc(store.hero_poster)}"`:''} autoplay muted loop playsinline preload="metadata"></video>`
  :`<img src="${esc(store.hero_poster||store.hero_media)}" alt="">`;
 $('hero').innerHTML=media+'<div class="shade"></div>'+store.header_texts.map(t=>
  `<div class="htxt" style="left:${t.x}%;top:${t.y}%;width:${t.w}%;font-size:${t.font_size}px;color:${t.color};text-align:${t.align};font-weight:${t.bold?800:400}">${esc(t.text)}</div>`).join('');
 const links=store.ticker_items.map(s=>`<a href="#grid">${esc(s.text)}</a>`).join('');$('tick').innerHTML='<span class="tickSeq">'+links+'</span><span class="tickSeq" aria-hidden="true">'+links+'</span>';$('tick').parentElement.style.display=store.ticker_items.length?'block':'none';
 $('fulfillment').innerHTML=store.fulfillment.map(f=>`<option>${esc(f)}</option>`).join('');render();draw();}
function render(){$('grid').innerHTML=[...store.items].sort((a,b)=>a.sort-b.sort).map(i=>`<article class="card">
 ${i.image_url?`<img src="${esc(i.image_url)}" alt="${esc(i.alt_text||i.name)}">`:`<div class="placeholder">${esc(i.name)}</div>`}
 <div><small>${i.sample?'Sample · ':''}${esc(i.price_label)}</small><h3>${esc(i.name)}</h3>
 ${i.description?`<p>${esc(i.description)}</p>`:''}<b>${money(i.price_cents)}</b><br>
 <button ${i.in_stock?'':'disabled'} style="margin-top:10px" onclick="openItem('${i.id}')">${i.in_stock?(i.option_groups.length?'Customize & add':'Add to cart'):'Out of stock'}</button></div></article>`).join('');}
function openItem(id){current=store.items.find(x=>x.id===id);if(!current)return;
 if(!current.option_groups.length){add(current,{},1);toggleCart(true);return;}
 $('imName').textContent=current.name;$('imDesc').textContent=current.description;$('imQty').value=1;$('imErr').textContent='';
 $('imGroups').innerHTML=current.option_groups.map((g,gi)=>{
  if(g.type==='text')return `<fieldset><legend>${esc(g.name)}${g.required?' *':''}</legend><textarea data-group="${g.id}" placeholder="Enter details"></textarea></fieldset>`;
  return `<fieldset><legend>${esc(g.name)}${g.required?' *':''}</legend>${g.options.map(o=>{
   if(g.type==='quantity')return `<label class="choice"><span>${esc(o.name)} ${o.price_delta_cents?'+'+money(o.price_delta_cents):''}</span><input type="number" min="0" value="0" data-group="${g.id}" data-choice="${o.id}" style="width:80px"></label>`;
   return `<label class="choice"><span><input type="${g.type==='single'?'radio':'checkbox'}" name="g${gi}" value="${o.id}" data-group="${g.id}">${esc(o.name)}</span><span>${o.price_delta_cents?'+'+money(o.price_delta_cents):''}</span></label>`;}).join('')}</fieldset>`;}).join('');
 validate();$('itemModal').classList.add('open');}
function selections(){const out={};current.option_groups.forEach(g=>{
 if(g.type==='text'){const el=document.querySelector(`textarea[data-group="${g.id}"]`);out[g.id]={text:el?el.value.trim():''};}
 else if(g.type==='quantity'){const q={};document.querySelectorAll(`input[data-group="${g.id}"]`).forEach(el=>{if(+el.value>0)q[el.dataset.choice]=+el.value});out[g.id]={quantities:q};}
 else out[g.id]={choices:[...document.querySelectorAll(`input[data-group="${g.id}"]:checked`)].map(x=>x.value)};});return out;}
async function validate(){if(!current)return;try{const r=await fetch('/api/quote',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({store_id:sid,item_id:current.id,qty:+$('imQty').value||1,selections:selections()})});const d=await r.json();
 $('imAdd').disabled=!r.ok;$('imErr').textContent=r.ok?'':(d.detail||'Complete required options');if(r.ok)$('imAdd').textContent='Add to cart · '+money(d.line_cents);}catch(e){$('imAdd').disabled=true;}}
document.addEventListener('change',()=>{if(current&&$('itemModal').classList.contains('open'))validate()});
document.addEventListener('input',()=>{if(current&&$('itemModal').classList.contains('open'))validate()});
async function confirmItem(){await validate();if($('imAdd').disabled)return;add(current,selections(),+$('imQty').value||1);closeM('itemModal');toggleCart(true);}
function add(it,sel,qty){const key=it.id+JSON.stringify(sel);const f=cart.find(x=>x.key===key);
 if(f)f.qty+=qty;else cart.push({key,item_id:it.id,name:it.name,selections:sel,qty,unit:it.price_cents});save();refresh();}
async function refresh(){for(const l of cart){const r=await fetch('/api/quote',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({store_id:sid,item_id:l.item_id,qty:l.qty,selections:l.selections})});if(r.ok)l.unit=(await r.json()).unit_cents;}save();draw();}
function save(){localStorage.setItem(CK,JSON.stringify(cart));}
function draw(){const sub=cart.reduce((a,l)=>a+l.unit*l.qty,0),tax=Math.floor((sub*store.tax_rate_bps+5000)/10000);
 $('lines').innerHTML=cart.map((l,i)=>`<p><b>${esc(l.name)}</b><br><small>${money(l.unit)} × ${l.qty}</small><br>
 <button onclick="qty(${i},-1)">−</button> <button onclick="qty(${i},1)">+</button> <button onclick="cart.splice(${i},1);save();draw()">Remove</button></p>`).join('')||'<p>Cart is empty.</p>';
 $('totals').innerHTML=`<p>Subtotal ${money(sub)}<br>Tax ${money(tax)}<br><b>Total ${money(sub+tax)}</b></p>`;$('cartBtn').textContent='Cart · '+money(sub+tax);}
function qty(i,d){cart[i].qty+=d;if(cart[i].qty<1)cart.splice(i,1);save();refresh();}
function toggleCart(o){$('drawer').classList.toggle('open',o)}function closeM(id){$(id).classList.remove('open')}
function openCheckout(){if(!cart.length){alert('Cart is empty');return;}toggleCart(false);$('checkout').classList.add('open');}
function luhn(n){let s=0,d=false;for(let i=n.length-1;i>=0;i--){let x=+n[i];if(d){x*=2;if(x>9)x-=9}s+=x;d=!d}return n.length>=13&&s%10===0}
function brand(n){return /^4/.test(n)?'visa':/^5[1-5]/.test(n)?'mastercard':/^3[47]/.test(n)?'amex':'card'}
function checkCard(){const num=$('card').value.replace(/\D/g,''),exp=$('exp').value,cvc=$('cvc').value.replace(/\D/g,''),b=brand(num);
 if(!luhn(num))return{error:'Card number is invalid.'};const m=exp.match(/^(\d{2})\/(\d{2})$/);
 if(!m||+m[1]<1||+m[1]>12||new Date(2000+ +m[2],+m[1],0)<new Date())return{error:'Expiry must be a future MM/YY date.'};
 if(cvc.length!==(b==='amex'?4:3))return{error:'Security code length is wrong for this card.'};
 return{token:'sim_'+b+num.slice(-4)};}
async function pay(){const v=checkCard();if(v.error){$('cerr').textContent=v.error;return;}
 $('cerr').textContent='';$('payBtn').textContent='Processing…';
 const r=await fetch('/api/orders/'+sid,{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({lines:cart.map(l=>({item_id:l.item_id,qty:l.qty,selections:l.selections})),token:v.token,currency:store.currency,fulfillment:$('fulfillment').value,shipping_cents:0})});
 const d=await r.json();$('payBtn').textContent='Pay';
 if(!r.ok||!d.ok){$('cerr').textContent=d.error||'Payment failed.';return;}  // cart intentionally kept on decline
 const pts=Math.floor(d.totals.total_cents/100);
 if(SIM)localStorage.setItem(LK,JSON.stringify({code:$('loyal').value||'DEMO100',points:pts}));
 cart=[];save();draw();
 $('result').innerHTML=`<div class="ok"><h3>Order confirmed</h3><p>Order <b>${d.order_id}</b><br>Total ${money(d.totals.total_cents)}${SIM?`<br>Loyalty earned: ${pts} points (simulation only)`:''}</p></div>`;}
load();
</script>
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
 let rewardId=localStorage.getItem(rewKey)||''; let taxBps=0,specials=[],appliedPromo=null;
 const promoKey=(sim?'sim-promo-':'promo-')+id;
 try{appliedPromo=JSON.parse(localStorage.getItem(promoKey)||'null')}catch(e){}
 function promoDisc(sub){return appliedPromo?Math.round(sub*(appliedPromo.discount_percent||0)/100):0}
 function toastPromo(msg){let t=document.getElementById('afPromoToast');
  if(!t){t=document.createElement('div');t.id='afPromoToast';document.body.appendChild(t)}
  t.textContent=msg;t.style.cssText='position:fixed;top:14px;left:50%;transform:translateX(-50%);z-index:99;background:#111827;color:#fff;padding:11px 18px;border-radius:999px;font-weight:800';
  clearTimeout(t._h);t._h=setTimeout(()=>t.remove(),2600)}
 function applyPromoObj(sp){if(!sp||!sp.promo_code)return;appliedPromo=sp;localStorage.setItem(promoKey,JSON.stringify(sp));const st=document.getElementById('afPromoStatus');if(st)st.textContent='Applied: '+sp.promo_code+' ('+sp.discount_percent+'% off)';applyTotals();toastPromo('Promo '+sp.promo_code+' applied - '+sp.discount_percent+'% off')}
 document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('.tickerTrack a');if(!a||!specials.length)return;const links=[...document.querySelectorAll('.tickerTrack a')];const sp=specials[links.indexOf(a)%specials.length];if(sp)applyPromoObj(sp)});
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
 function applyTotals(){const t=document.getElementById('totals');if(!t)return;const d=disc();
  const sub=subtotal(),tax=Math.floor((sub*taxBps+5000)/10000),pd=promoDisc(sub);if(!d&&!pd)return;
  const dd=Math.min(d+pd,sub+tax);const rows=['<p>Subtotal '+money(sub),'Tax '+money(tax)];
  if(d)rows.push('Loyalty discount -'+money(d));
  if(pd)rows.push('Promo discount -'+money(pd));
  rows.push('<b>Total '+money(sub+tax-dd)+'</b></p>');t.innerHTML=rows.join('<br>');
  const cb=document.getElementById('cartBtn');if(cb)cb.textContent='Cart \u00b7 '+money(sub+tax-dd)}
 const of=window.fetch.bind(window);
 window.fetch=async(...a)=>{let[url,opts]=a;const u=typeof url==='string'?url:'';let orderData=null;
  if(u.includes('/api/orders/')&&opts&&opts.body){try{const b=JSON.parse(opts.body);const d=disc();
   if(d)b.loyalty_discount_cents=d;if(appliedPromo)b.promo_code=appliedPromo.promo_code;
   if(d||appliedPromo)a=[url,Object.assign({},opts,{body:JSON.stringify(b)})]}catch(e){}}
  const res=await of(...a);
  if(u.includes('/api/orders/')&&res.ok){try{orderData=await res.clone().json()}catch(e){}}
  if(orderData&&member){setTimeout(()=>{const earned=Math.floor((orderData.totals.total_cents||0)/100);
   const r=REWARDS.find(x=>x.id===rewardId);member.points=Math.max(0,member.points+earned-(r?r.cost:0));
   rewardId='';save();renderLoy()},800)}
  return res};
 function insertPromoUI(){const totals=document.getElementById('totals');
  if(!totals||document.getElementById('afPromo'))return;
  const d=document.createElement('div');d.id='afPromo';d.style.margin='10px 0';
  d.innerHTML='<label style="font-weight:700">Promo code</label><div style="display:flex;gap:7px">'
  +'<input id="afPromoInput" placeholder="Enter code" style="flex:1">'
  +'<button id="afPromoApply">Apply</button></div><div id="afPromoStatus" style="font-size:13px;color:#047857">'
  +(appliedPromo?('Applied: '+appliedPromo.promo_code+' ('+appliedPromo.discount_percent+'% off)'):'')+'</div>';
  totals.parentNode.insertBefore(d,totals);
  document.getElementById('afPromoApply').onclick=()=>{const code=document.getElementById('afPromoInput').value.trim().toUpperCase();
   const sp=specials.find(x=>x.promo_code.toUpperCase()===code);
   if(sp)applyPromoObj(sp);else document.getElementById('afPromoStatus').textContent='Code not recognized.'}}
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
  fetch('/api/stores/'+id).then(r=>r.json()).then(st=>{taxBps=st.tax_rate_bps||0;specials=(st.ticker_items||[]).filter(x=>x.promo_code&&x.discount_percent>0);if(appliedPromo&&!specials.some(x=>x.promo_code===appliedPromo.promo_code))appliedPromo=null;renderLoy();insertPromoUI();applyTotals()}).catch(()=>renderLoy());
  const totals=document.getElementById('totals');
  if(totals&&window.MutationObserver)new MutationObserver(()=>{
   if(!totals.textContent.includes('Loyalty discount'))applyTotals()}).observe(totals,{childList:true})}
 init(0);
}catch(e){console.warn('Loyalty/hamburger overlay disabled:',e)}})();
</script>
</body></html>"""

@app.get("/", response_class=HTMLResponse)
def home(): return STUDIO
@app.get("/editor/{sid}", response_class=HTMLResponse)
def editor(sid: str): get_store(sid); return STUDIO
@app.get("/store/{sid}", response_class=HTMLResponse)
def storefront(sid: str): get_store(sid); return STOREFRONT