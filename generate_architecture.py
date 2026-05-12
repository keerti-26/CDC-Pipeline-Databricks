from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1000, 870
bg = (245, 247, 250)
img = Image.new("RGB", (W, H), bg)
draw = ImageDraw.Draw(img)

# --- font fallback ---
def load_font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/Arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

f_title  = load_font(26, bold=True)
f_head   = load_font(17, bold=True)
f_body   = load_font(13)
f_badge  = load_font(12, bold=True)
f_arrow  = load_font(12)

# --- helpers ---
def rect(box, fill, outline, radius=14):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)

def centered(text, cx, y, font, color=(30, 30, 30)):
    bb = draw.textbbox((0, 0), text, font=font)
    w = bb[2] - bb[0]
    draw.text((cx - w // 2, y), text, font=font, fill=color)

def arrow(x1, y1, x2, y2, label=""):
    color = (120, 130, 150)
    draw.line([(x1, y1), (x2, y2)], fill=color, width=3)
    # arrowhead
    draw.polygon([(x2, y2), (x2 - 8, y2 - 14), (x2 + 8, y2 - 14)], fill=color)
    if label:
        bb = draw.textbbox((0, 0), label, font=f_arrow)
        lw = bb[2] - bb[0]
        draw.text(((x1 + x2) // 2 - lw // 2, (y1 + y2) // 2 - 18), label, font=f_arrow, fill=(100, 100, 120))

# ── title ──────────────────────────────────────────────────────────────────
centered("CDC Pipeline — Medallion Architecture (Databricks + Delta Lake)", W // 2, 22, f_title, (25, 50, 100))

# ── palette ────────────────────────────────────────────────────────────────
BRONZE_FILL    = (255, 235, 205)
BRONZE_BORDER  = (205, 133,  63)
SILVER_FILL    = (220, 230, 240)
SILVER_BORDER  = ( 90, 120, 170)
GOLD_FILL      = (255, 248, 195)
GOLD_BORDER    = (200, 160,  30)
GEN_FILL       = (220, 240, 220)
GEN_BORDER     = ( 60, 160,  60)
BADGE_BRONZE   = (180,  90,  20)
BADGE_SILVER   = ( 60,  90, 150)
BADGE_GOLD     = (160, 120,   0)
BADGE_GEN      = ( 40, 130,  40)

BOX_W, BOX_H = 340, 160
CX = W // 2

# ── box positions (centered column) ────────────────────────────────────────
boxes = [
    ("GENERATOR",  "CDC Data Generator",  ["100 K synthetic events","op: I (70%) / U (20%) / D (10%)","Written as JSON to Unity Catalog volume"],  GEN_FILL,    GEN_BORDER,    BADGE_GEN,    75),
    ("BRONZE",     "Bronze Layer",        ["cdc_demo_bronze_customers","Raw JSON → Delta table","+ ingestion_ts, updated_at cast"],                 BRONZE_FILL, BRONZE_BORDER, BADGE_BRONZE, 265),
    ("SILVER",     "Silver Layer",        ["portfolio_cdc.silver_customers","MERGE (Insert / Update / Delete)","Soft-delete via is_deleted flag"],   SILVER_FILL, SILVER_BORDER, BADGE_SILVER, 455),
    ("GOLD",       "Gold Layer",          ["portfolio_cdc.gold_customers_by_city","Active customers grouped by city","Excludes is_deleted = true"],  GOLD_FILL,   GOLD_BORDER,   BADGE_GOLD,   645),
]

ARROW_LABELS = ["JSON write / read", "Delta MERGE", "Aggregation"]

for i, (badge, title, lines, fill, border, bcol, top) in enumerate(boxes):
    x0 = CX - BOX_W // 2
    x1 = CX + BOX_W // 2
    y0, y1 = top, top + BOX_H

    rect([x0, y0, x1, y1], fill, border)

    # badge pill
    pill_w, pill_h = 100, 26
    pill_x = x0 + 14
    pill_y = y0 + 12
    draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w, pill_y + pill_h],
                            radius=8, fill=bcol)
    centered(badge, pill_x + pill_w // 2, pill_y + 5, f_badge, (255, 255, 255))

    # title
    centered(title, CX, y0 + 46, f_head, (30, 30, 30))

    # bullet lines
    for j, line in enumerate(lines):
        draw.text((x0 + 20, y0 + 72 + j * 22), f"•  {line}", font=f_body, fill=(60, 60, 80))

    # arrow to next box
    if i < len(boxes) - 1:
        ax = CX
        ay_start = y1 + 2
        ay_end   = boxes[i + 1][6] - 2
        arrow(ax, ay_start, ax, ay_end, ARROW_LABELS[i])

# ── footer ─────────────────────────────────────────────────────────────────
centered("Databricks  |  Delta Lake  |  Unity Catalog  |  PySpark", W // 2, H - 26, f_body, (140, 140, 160))

img.save("architecture.png", dpi=(150, 150))
print("Saved architecture.png")
