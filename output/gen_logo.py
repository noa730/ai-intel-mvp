"""AI Intel MVP — GitHub Banner Logo (Wide, Bold)"""
import math
import random
from PIL import Image, ImageDraw, ImageFont

W, H = 3200, 1000
BG = (255, 255, 255)
CYAN = (0, 160, 165)
CYAN_MID = (0, 120, 130)
CYAN_LIGHT = (170, 220, 222)
DARK = (20, 28, 45)
AMBER = (235, 155, 35)
GRAY = (120, 130, 145)
LIGHT_GRAY = (215, 220, 228)

FONTS_DIR = "C:/Users/Xu-Ga/.claude/skills/canvas-design/canvas-fonts"

# 图形在左，文字在右
GCX, GCY = 500, H // 2  # 图形中心

img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)

# === 1. 背景辐射线（浅） ===
for angle_deg in range(0, 360, 30):
    angle = math.radians(angle_deg)
    x2 = GCX + int(420 * math.cos(angle))
    y2 = GCY + int(420 * math.sin(angle))
    draw.line([(GCX, GCY), (x2, y2)], fill=(235, 238, 242), width=2)

for r in range(140, 440, 140):
    draw.ellipse([GCX - r, GCY - r, GCX + r, GCY + r], outline=(238, 241, 245), width=1)

# === 2. 粒子散点 ===
random.seed(42)
for _ in range(120):
    angle = random.uniform(0, 2 * math.pi)
    r = random.uniform(320, 450)
    x = GCX + r * math.cos(angle)
    y = GCY + r * math.sin(angle)
    size = random.choice([2, 3, 3, 4])
    br = random.randint(140, 200)
    draw.ellipse([x - size, y - size, x + size, y + size], fill=(0, br, int(br * 0.95)))

# === 3. 三层六边形 — 粗线条 ===
hex_configs = [
    (280, CYAN_LIGHT, 10, 4),
    (200, CYAN_MID, 12, 5),
    (120, CYAN, 14, 6),
]

for radius, color, node_r, line_w in hex_configs:
    points = []
    for i in range(6):
        angle = math.radians(60 * i - 90)
        x = GCX + radius * math.cos(angle)
        y = GCY + radius * math.sin(angle)
        points.append((x, y))

    for i in range(6):
        draw.line([points[i], points[(i + 1) % 6]], fill=color, width=line_w)

    for x, y in points:
        draw.ellipse([x - node_r, y - node_r, x + node_r, y + node_r], fill=color)

# 层间连线
for i in range(6):
    angle = math.radians(60 * i - 90)
    pts = [(GCX + r * math.cos(angle), GCY + r * math.sin(angle)) for r in [120, 200, 280]]
    draw.line([pts[0], pts[1]], fill=CYAN_MID, width=3)
    draw.line([pts[1], pts[2]], fill=CYAN_LIGHT, width=3)

# === 4. 核心 ===
draw.ellipse([GCX - 48, GCY - 48, GCX + 48, GCY + 48], fill=(235, 248, 248), outline=CYAN, width=6)
for r in [34, 22]:
    draw.ellipse([GCX - r, GCY - r, GCX + r, GCY + r], outline=CYAN_MID, width=3)

d = 16
diamond = [(GCX, GCY - d), (GCX + d, GCY), (GCX, GCY + d), (GCX - d, GCY)]
draw.polygon(diamond, fill=CYAN, outline=DARK, width=2)
draw.ellipse([GCX - 5, GCY - 5, GCX + 5, GCY + 5], fill=AMBER)

# === 5. 雷达扫描线 ===
sweep_angle = math.radians(-35)
sweep_len = 310
sx = GCX + sweep_len * math.cos(sweep_angle)
sy = GCY + sweep_len * math.sin(sweep_angle)
draw.line([(GCX, GCY), (sx, sy)], fill=CYAN, width=4)

for dist in range(60, int(sweep_len), 50):
    tx = GCX + dist * math.cos(sweep_angle)
    ty = GCY + dist * math.sin(sweep_angle)
    perp = sweep_angle + math.pi / 2
    draw.line([
        (tx + 7 * math.cos(perp), ty + 7 * math.sin(perp)),
        (tx - 7 * math.cos(perp), ty - 7 * math.sin(perp)),
    ], fill=CYAN_MID, width=2)

# === 6. 右侧文字 ===
try:
    font_title = ImageFont.truetype(f"{FONTS_DIR}/Jura-Medium.ttf", 160)
    font_sub = ImageFont.truetype(f"{FONTS_DIR}/GeistMono-Regular.ttf", 40)
    font_desc = ImageFont.truetype(f"{FONTS_DIR}/GeistMono-Regular.ttf", 28)
    font_tag = ImageFont.truetype(f"{FONTS_DIR}/DMMono-Regular.ttf", 24)
except Exception as e:
    print(f"Font fallback: {e}")
    font_title = ImageFont.load_default()
    font_sub = font_title
    font_desc = font_title
    font_tag = font_title

TEXT_X = 950

# 主标题
draw.text((TEXT_X, 240), "AI  INTEL", fill=DARK, font=font_title)

# 分隔线
draw.line([(TEXT_X, 435), (TEXT_X + 820, 435)], fill=CYAN, width=4)

# 副标题
draw.text((TEXT_X, 460), "Signal  Intelligence  System", fill=GRAY, font=font_sub)

# 描述标签
tags = [
    "FETCH  →  FILTER  →  SCORE  →  BRIEF  →  EXPORT",
]
for i, tag in enumerate(tags):
    draw.text((TEXT_X, 540 + i * 45), tag, fill=CYAN_MID, font=font_desc)

# 小标签
pills = ["arXiv", "GitHub", "HuggingFace", "DeepSeek", "Obsidian"]
px = TEXT_X
for pill in pills:
    pb = draw.textbbox((0, 0), pill, font=font_tag)
    pw = pb[2] - pb[0]
    # 圆角矩形背景
    draw.rounded_rectangle(
        [px, 620, px + pw + 30, 658],
        radius=8,
        fill=(240, 248, 248),
        outline=CYAN_LIGHT,
        width=2,
    )
    draw.text((px + 15, 625), pill, fill=CYAN_MID, font=font_tag)
    px += pw + 50

# === Save ===
out = "D:/BaiduSyncdisk/SyncFiles/4-项目调研/AI Agent/AutoMedia/ai-intel-mvp/output/ai_intel_logo.png"
img.save(out, "PNG")
print(f"[OK] Banner saved -> {out} ({W}x{H})")
