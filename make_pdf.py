#!/usr/bin/env python3
"""Generate AppFactory_Documentation.pdf — full product documentation."""
from pathlib import Path
try:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Table, TableStyle, PageBreak, HRFlowable)
except ImportError:
    raise SystemExit("Run first:  python3 -m pip install reportlab")

OUT = Path("AppFactory_Documentation.pdf")
styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1x", parent=styles["Heading1"], fontSize=20, spaceBefore=22,
                    spaceAfter=10, textColor=colors.HexColor("#4c1d95"))
H2 = ParagraphStyle("H2x", parent=styles["Heading2"], fontSize=14, spaceBefore=16,
                    spaceAfter=6, textColor=colors.HexColor("#111827"))
H3 = ParagraphStyle("H3x", parent=styles["Heading3"], fontSize=11.5, spaceBefore=12, spaceAfter=4)
BODY = ParagraphStyle("Bodyx", parent=styles["BodyText"], fontSize=10.5, leading=15, spaceAfter=7)
BUL = ParagraphStyle("Bulx", parent=BODY, leftIndent=16, bulletIndent=6, spaceAfter=3)
CODE = ParagraphStyle("Codex", parent=styles["Code"], fontSize=9, leading=12,
                      backColor=colors.HexColor("#f3f4f6"), borderPadding=6, spaceAfter=8)

def footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.grey)
    canvas.drawString(0.75*inch, 0.5*inch, "AppFactory MVP - Product Documentation v1.0")
    canvas.drawRightString(LETTER[0]-0.75*inch, 0.5*inch, f"Page {doc.page}")
    canvas.restoreState()

story = []
def h(t, lvl=1): story.append(Paragraph(t, {1: H1, 2: H2, 3: H3}[lvl]))
def p(t): story.append(Paragraph(t, BODY))
def b(t): story.append(Paragraph(t, BUL, bulletText="•"))
def code(t): story.append(Paragraph(t.replace(" ", "&nbsp;").replace("\n", "<br/>"), CODE))
def table(data):
    t = Table(data, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#ede9fe")),
                           ("GRID", (0,0), (-1,-1), .5, colors.HexColor("#cbd5e1")),
                           ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
                           ("FONTSIZE", (0,0), (-1,-1), 9), ("VALIGN", (0,0), (-1,-1), "TOP"),
                           ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
    story.append(t); story.append(Spacer(1, 8))

# ---------- Title ----------
story += [Spacer(1, 1.6*inch),
          Paragraph("AppFactory", ParagraphStyle("T", parent=styles["Title"], fontSize=40,
                      textColor=colors.HexColor("#4c1d95"))),
          Paragraph("Full Product Documentation", ParagraphStyle("ST", parent=styles["Title"], fontSize=20)),
          Spacer(1, .3*inch), HRFlowable(width="60%", thickness=2, color=colors.HexColor("#f59e0b")),
          Spacer(1, .3*inch),
          Paragraph("Visual No-Code Storefront Builder &mdash; MVP (Whiteboard Visual Editor)", BODY),
          Paragraph("Version 1.0 &nbsp;|&nbsp; Simulated payments only &nbsp;|&nbsp; AI disabled everywhere", BODY),
          PageBreak()]

h("1. Product Overview")
p("AppFactory lets a merchant with no coding skills turn business content into a working "
  "commerce storefront: pick a business template, upload a hero image or video, add editable "
  "hero text, create scrolling Specials, build a catalog with prices and customizations, publish, "
  "and simulate the full customer journey &mdash; catalog, item configuration, cart, loyalty, "
  "promo codes, and simulated checkout &mdash; without any real payment ever occurring.")
p("The store JSON is the single source of truth. The Studio editor, Simulation Mode, and the "
  "published storefront all read and write that same data; the editor keeps no parallel copy.")

h("2. Target Users")
for x in ["Restaurants, cafes, bakeries and food trucks", "Retail, clothing and general goods stores",
          "Artists, print shops, and custom-commission businesses",
          "Contractors, cleaning, grooming, salon, spa, fitness, tutoring, photography, florist, "
          "auto-detailing and event-rental services",
          "Agencies, demonstrators and entrepreneurs validating a business idea before production investment"]:
    b(x)

h("3. Feature Summary")
table([["Area", "Capability", "Status"],
       ["Templates", "20 business-type presets with sample items & options", "Implemented"],
       ["Hero media", "Image/video upload, magic-byte validation, FFmpeg normalization, poster", "Implemented"],
       ["Hero text", "Drag, 4-corner resize, double-click inline edit, delete / empty-auto-remove", "Implemented"],
       ["Specials", "Scrolling ticker; promo code + % discount, server-validated", "Implemented"],
       ["Catalog", "GUI items, images, descriptions, prices, stock, drag-to-sort", "Implemented"],
       ["Customizations", "Single / multi / quantity / text option groups with price deltas", "Implemented"],
       ["Storefront", "Catalog, customize dialog, cart, hamburger menu", "Implemented"],
       ["Checkout", "Browser card validation; SimulatedProvider; decline keeps cart", "Implemented"],
       ["Loyalty", "Simulated join (+100 pts), earn 1 pt/$, rewards $5/$15/$25", "Implemented"],
       ["Simulation", "Sandboxed runtime; no real orders, charges or messages", "Implemented"],
       ["Export", "Capacitor package for Android Studio / Xcode signing", "Build package"],
       ["Payments (real)", "StripeProvider interface stub (Elements/PaymentIntents later)", "Planned"],
       ["Crawl / AI", "Website import hidden; zero AI in editor, publish or runtime", "Disabled (MVP)"]])

h("4. Business Templates")
p("Twenty templates ship with the MVP: Food Service; Coffee &amp; Tea; Bakery &amp; Custom Cakes; Retail; "
  "Clothing &amp; Apparel; Arts &amp; Prints; Custom Art &amp; Commissions; Print &amp; Sign Shop; "
  "Jewelry &amp; Handmade Crafts; Contractor Services; Cleaning Services; Dog Grooming; Hair Salon &amp; "
  "Barber; Spa &amp; Massage; Fitness &amp; Classes; Tutoring &amp; Lessons; Photography &amp; Events; "
  "Florist; Auto Detailing &amp; Repair; Event &amp; Party Rentals.")
p("Each template supplies sample items (marked \u201cSample\u201d until edited), preset option groups, "
  "fulfillment modes, a price label, brand colors and starter hero copy.")

h("5. Merchant Studio")
p("The Studio mirrors the approved whiteboard layout: <b>Template / Name / Tax Rate</b> across the top "
  "(system-form allowlist only), one large canvas containing the hero, Specials ticker and item cards, "
  "and a <b>Simulate</b> button at bottom-right.")
for x in ["Autosave after a short debounce, with a visible Saved state; a field with focus is never "
          "re-rendered or overwritten mid-edit (caret and selection stay put, including over video)",
          "Undo/redo: Ctrl/Cmd+Z and Shift+Ctrl/Cmd+Z, at least 100 steps",
          "Device preview widths: phone 375 px, tablet 768 px, desktop 1280 px",
          "Publish saves the store and opens the live storefront"]:
    b(x)

h("6. Hero Media")
h("6.1 Supported formats", 2)
b("Images: JPEG, PNG, WebP."); b("Video: MP4, MOV, M4V (ISO-BMFF detected by the <i>ftyp</i> signature, not extension)")
h("6.2 Upload &amp; processing", 2)
p("Click <b>+ Hero Image</b> or drag a file onto the hero. A progress bar with Cancel is shown and "
  "<b>disappears as soon as the media is ready</b>. With FFmpeg installed, every video is normalized to "
  "H.264 + AAC in MP4 (max width 1920, yuv420p, +faststart) and a poster frame is generated:")
code("ffmpeg -i INPUT -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p "
     "-vf \"scale='min(1920,iw)':-2\" -c:a aac -b:a 128k -movflags +faststart OUTPUT.mp4")
p("This makes iPhone HEVC .mov files playable in Chrome and Firefox. Without FFmpeg, H.264 files are "
  "served as-is and HEVC files show a specific \u201cexport as H.264 / Most Compatible\u201d warning &mdash; "
  "never a silent failure. Media is served with correct Content-Type, Content-Length, caching and "
  "<b>HTTP 206 Range</b> responses (required by Safari/iOS).")
h("6.3 Edit vs. published behavior", 2)
b("Edit mode: poster shown, video paused, media layer never receives pointer/focus events meant for text")
b("Published / Simulation: autoplay, muted, loop, playsinline, poster, preload=metadata")
h("6.4 Hero text boxes", 2)
b("Add with <b>+ Textbox</b> (hero top-right); drag to move; resize from all four corners; double-click to edit inline")
b("Delete: red \u00d7 on the selected box, the Delete key, or clear all text &mdash; an emptied box removes itself")

h("7. Specials &amp; Promo Codes")
p("A Special is one ticker object (the loop duplicates the <i>display sequence</i> only). By default a new "
  "store has <b>no</b> Specials. Configure scrolling text, a tap target, a <b>promo code</b> and a "
  "<b>discount %</b>. The ticker scrolls continuously right-to-left across the full width with no blank gap.")
p("Tapping a Special (or typing its code in the cart) injects the code; the <b>server</b> looks up the "
  "matching Special and computes the discount. The browser never sends a discount amount.")

h("8. Catalog &amp; Items")
for x in ["<b>+ Item</b> creates a card: <b>+ Img</b> upload (fixed 170 px area, object-fit cover &mdash; "
          "images can never overflow and hide fields), name, description, price, category, stock toggle, alt text",
          "Description placeholder (\u201cDescribe this item &hellip;\u201d) is a hint only: never saved, "
          "never published; empty descriptions render as nothing",
          "Prices are entered as currency but stored as integer cents (e.g. $12.99 \u2192 1299)",
          "Drag any item card itself (not on an input/button/image) onto another card to reorder; "
          "the saved order is the published order",
          "Out-of-stock items are visible in the editor but cannot be purchased"]:
    b(x)

h("9. Customizations &amp; Pricing")
p("The <b>Customize</b> button opens a fully visual option-group editor (no text syntax): name, type "
  "(single, multi, quantity, text), required/optional, min/max, choices with per-choice price deltas, "
  "defaults and stock. Template preset groups can be added with one click, and the card shows the group count.")
p("<b>Pricing (single shared function, integer cents, no floats):</b>")
code("unit  = base price + sum(selected deltas)   (quantity options: delta x count)\n"
     "line  = unit x quantity\n"
     "tax   = round_half_up(subtotal x tax_rate_bps / 10000)   # rounded once\n"
     "total = subtotal + shipping + tax - loyalty discount - promo discount   # never below 0")
p("Required groups and min/max rules must be satisfied before Add to Cart enables; the configured "
  "price updates live as options change, and the server recomputes every order from the approved Spec.")

h("10. Published Storefront")
for x in ["Hero (media + saved text positions), hamburger menu (Catalog / Loyalty Rewards / Cart / Checkout)",
          "Specials ticker, Loyalty Rewards section, catalog in saved order",
          "Item cards: image or accessible placeholder, Sample badge, price label, description (if any), "
          "Customize &amp; add", "Fully responsive; usable at 375 px, by keyboard, with visible focus"]:
    b(x)

h("11. Cart &amp; Simulated Checkout")
for x in ["Add, change quantity, edit options, remove; identical configurations merge, different ones stay separate",
          "<b>Card checks are browser-only</b>: Luhn, brand detection, future expiry, CVC length "
          "(4 for Amex, 3 otherwise). The full card number and CVC are never sent to, stored by, or logged on the server; "
          "only a token such as <i>sim_visa4242</i> reaches it",
          "Approve: 4242 4242 4242 4242 (future expiry, valid CVC). Decline: a Luhn-valid card ending "
          "<b>0002</b> shows a clear decline and <b>keeps the cart intact</b>",
          "SimulatedProvider implements the PaymentProvider interface; StripeProvider is a same-interface stub"]:
    b(x)

h("12. Loyalty Rewards (Simulated)")
p("Customers join with name + email and receive <b>100 welcome points</b>. They earn <b>1 point per $1</b> "
  "spent (on completed simulated orders) and can redeem: $5 off (100 pts), $15 off (250 pts), "
  "Freebie credit $25 (500 pts). Applying a reward reduces the cart total; on purchase, earned points are "
  "added and redeemed points subtracted. All loyalty data is browser-local simulation data.")

h("13. Simulation Mode")
for x in ["Prominent yellow <b>Simulation &mdash; no real orders or charges</b> banner; full flows: browse, "
          "customize, cart, loyalty join/earn, promo, checkout, decline, confirmation",
          "Sandboxed storage namespaces (sim-cart / sim-loyalty / sim-promo): excluded from real data, "
          "discarded on exit", "<b>Exit simulation</b> (button or Esc outside a form) restores the editor "
          "exactly as left; simulation never writes published data"]:
    b(x)

h("14. Native App Export")
p("The <b>Export</b> button opens the Mobile Export Center: pick Android APK and/or iOS IPA, set app name, "
  "bundle/package ID and version, review a live toolchain check, then <b>Compile &amp; Export</b> downloads a "
  "buildable Capacitor project (capacitor.config.json, package.json, www/, your store JSON, BUILD.md). "
  "Final signing happens in Android Studio (APK) or Xcode on macOS with an Apple Developer account (IPA). "
  "Missing SDKs or signing identities are reported as blockers &mdash; no fake binary is ever produced. "
  "See <i>setup_mobile_exports.sh</i> for one-command macOS prerequisite installation.")

h("15. Data Model (summary)")
table([["Entity", "Key fields"],
       ["Store", "id, name, template, currency, brand{primary_color, accent_color, font}, tax_rate_bps, "
                 "fulfillment[], hero_media/type/poster, header_texts[], ticker_items[], items[]"],
       ["Item", "id, category_id, name, description, image_url, alt_text, price_cents, price_label, "
                "in_stock, sort, sample, option_groups[]"],
       ["OptionGroup", "id, name, type (single|multi|quantity|text), required, min, max, options[]"],
       ["Option", "id, name, price_delta_cents, default, in_stock"],
       ["HeaderText", "id, text, x, y, w, font_size, color, align, bold"],
       ["Ticker (Special)", "id, text, target_type, target, promo_code, discount_percent"]])
p("Persistence (MVP): store JSON in <i>appfactory_mvp.json</i>; uploads in <i>media/</i>; survives reload "
  "on the same machine. Not a production multi-tenant database.")

h("16. Architecture &amp; Stack")
p("FastAPI + Uvicorn + Pydantic server; Studio and storefront are server-rendered pages sharing one "
  "storefront renderer (the editor adds overlays only). Media pipeline: signature validation, background "
  "FFmpeg transcode job (queued / processing / ready / failed) with poster generation, Range-capable delivery. "
  "Principles: visual-first configuration; one JSON source of truth; deterministic integer-cent pricing; "
  "safe simulation; honest capability reporting.")

h("17. Installation &amp; Running")
code("cd ~/Documents/AppFactory\n"
     "conda activate apex-v02        # always use the same environment\n"
     "python3 -m pip install fastapi uvicorn pydantic python-multipart\n"
     "python3 -m uvicorn app:app --reload --port 8000\n"
     "# Open http://localhost:8000   -   Health: /health   -   Capabilities: /api/capabilities")
p("Prerequisites: Python 3.11, pip, FFmpeg/FFprobe (video conversion). For exports: Node, Java 17, "
  "Android Studio/SDK, full Xcode, Capacitor CLI &mdash; or run <i>./setup_mobile_exports.sh</i> "
  "(add <i>--with-keystore</i> to generate an Android release keystore; back it up). Apple ID / Developer "
  "Program enrollment cannot be automated.")

h("18. API Reference (summary)")
table([["Endpoint", "Purpose"],
       ["GET /health, /api/capabilities", "Status; ffmpeg paths, upload cap, Range support"],
       ["GET /api/templates", "The 20 business templates"],
       ["POST /api/stores; GET/PUT /api/stores/{id}", "Create / load / save the store JSON"],
       ["POST /api/quote", "Shared pricing for a configured line"],
       ["POST /api/orders/{id}", "Server-recalculated simulated order via the payment provider"],
       ["POST /api/media/upload; GET /api/media/job/{id}; GET /media/{name}", "Upload, transcode status, Range delivery"],
       ["GET /, /store/{id}, /store/{id}?sim=1", "Studio, published storefront, Simulation Mode"]])

h("19. Security, Privacy &amp; Accessibility")
for x in ["Card numbers/CVC never reach the server, storage, or logs; uploads validated by magic bytes; "
          "API keys only as server-side environment variables, never in client code or exports",
          "MVP has no production auth/tenancy: do not expose publicly without authentication, tenant "
          "isolation, rate limits, HTTPS, backups and secret management",
          "Merchants must own or have permission to use uploaded content",
          " Alt text defaults to item name; missing images show accessible placeholders; visible focus; "
          "keyboard editing incl. arrow-key text movement; autoplay video is muted/inline with a poster"]:
    b(x)

h("20. Testing")
p("Report only observed results: PASS / FAIL / NOT_RUN. Key scenarios: all 20 templates load; "
  "template-to-published-store under 2 minutes; image + 2 option groups survive reload; pricing unit cases "
  "(single/multi/quantity deltas, rounding once); Add to Cart blocked until required groups pass; cart "
  "quantity/edit/remove with correct subtotal, shipping, tax, promo, loyalty and total; "
  "4242&hellip;4242 approves, one digit changed fails Luhn, past expiry fails, brand-correct CVC lengths; "
  "no PAN/CVC in network, logs or storage (only a sim_ token); 375 px layout without horizontal scroll; "
  "full purchase by keyboard alone; alt text/placeholders; card ending 0002 declines and keeps the cart; "
  "simulator shows current editor content and leaves no real data behind.")

h("21. Troubleshooting")
table([["Symptom", "Fix"],
       ["No module named uvicorn / multipart", "Activate apex-v02, then: python3 -m pip install uvicorn fastapi pydantic python-multipart"],
       [".mov uploads but won't play", "Install FFmpeg (brew install ffmpeg) so it converts to H.264 MP4; or export H.264 / Most Compatible"],
       ["/sw.js 404 in logs", "Harmless for the local MVP; Studio, storefront, cart and simulator still work"],
       ["POST /api/quote 422", "A required option group is incomplete or out of its min/max; complete it in the item dialog"],
       ["Simulator blank", "Server running? Hard-refresh (Cmd+Shift+R); check /api/stores/{id} and the browser console"],
       ["Edits missing after restart", "Confirm the restarted server is the same environment/host; check appfactory_mvp.json was saved"]])

h("22. Known Limitations &amp; Roadmap")
p("MVP limits: simulated payments (no real money, tax filing, fulfillment, or messages); local JSON/file "
  "persistence; no merchant accounts, multi-select/grouping, version history or saved section templates; "
  "website import disabled; signed binaries produced in Android Studio/Xcode, not in-app. "
  "Roadmap: Stripe PaymentIntents, production orders/fulfillment, merchant auth + tenant isolation, "
  "production database/object storage, CSV import, CI-signed native builds, version history and saved templates.")

h("23. Five-Minute Demo Script")
for i, x in enumerate([
    "Pick Arts &amp; Prints (or Food Service); set Name and Tax Rate 0.075.",
    "Upload an iPhone .mov hero; double-click the headline and type (caret never jumps); drag and corner-resize it; add a textbox.",
    "Add a Special with promo code (e.g. PIZZA20, 20%).",
    "Add an item: image, description (placeholder is never saved), price; Customize with Size/Frame GUI groups and price deltas.",
    "Publish, then Simulate on the phone frame: tap the Special, configure the item, join Loyalty, apply a reward, checkout with 4242 4242 4242 4242.",
    "Repeat with a card ending 0002: decline shows, cart survives. Exit simulation and keep editing.",
    "Open Export: show the toolchain check and download the buildable Android/iOS package."], 1):
    p(f"<b>{i}.</b> {x}")

story.append(Spacer(1, .4*inch)); story.append(HRFlowable(width="100%", thickness=1))
p("<b>Correct external description:</b> AppFactory is a visual no-code storefront builder with customizable "
  "products, option-based pricing, loyalty rewards, promotional codes, simulated checkout, and a sandboxed "
  "customer simulator. It is suitable for demonstrations and merchant validation; it is not yet a "
  "production commerce platform.")

SimpleDocTemplate(str(OUT), pagesize=LETTER, topMargin=.75*inch, bottomMargin=.75*inch,
                  leftMargin=.8*inch, rightMargin=.8*inch,
                  title="AppFactory - Product Documentation", author="AppFactory").build(story, onFirstPage=footer, onLaterPages=footer)
print("OK:", OUT.resolve(), f"({OUT.stat().st_size/1024:.0f} KB)")