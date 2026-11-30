# -*- coding: utf-8 -*-
"""Generate flat-style illustration assets for the Twin-2K experiment summary deck."""
from PIL import Image, ImageDraw, ImageFont
import math, os

OUT = os.path.join(os.path.dirname(__file__), "assets")
os.makedirs(OUT, exist_ok=True)

FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
def F(size, bold=False):
    return ImageFont.truetype(FONT, size, index=2 if bold else 0)

INK    = (31, 41, 55)
MUTED  = (107, 114, 128)
FAINT  = (156, 163, 175)
BLUE   = (37, 99, 235)
BLUE_L = (219, 234, 254)
BLUE_LL= (239, 246, 255)
AMBER  = (217, 119, 6)
AMBER_B= (245, 158, 11)
AMBER_L= (254, 243, 199)
GREEN  = (5, 150, 105)
GREEN_L= (209, 250, 229)
RED    = (220, 38, 38)
RED_L  = (254, 226, 226)
VIOLET = (124, 58, 237)
VIOLET_L=(237, 233, 254)
WHITE  = (255, 255, 255)
BORDER = (226, 232, 240)
PAPER  = (250, 249, 247)

def new(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)

def save(im, name):
    im.save(os.path.join(OUT, name))
    print("saved", name, im.size)

def tw(d, s, f):
    return d.textlength(s, font=f)

def text(d, xy, s, size, fill=INK, bold=False, anchor="la"):
    d.text(xy, s, font=F(size, bold), fill=fill, anchor=anchor)

def rrect(d, box, r, fill=None, outline=None, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def arrow(d, x1, y1, x2, y2, color=MUTED, w=6, head=16):
    d.line([(x1, y1), (x2, y2)], fill=color, width=w)
    ang = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - head * math.cos(ang - 0.45), y2 - head * math.sin(ang - 0.45))
    p2 = (x2 - head * math.cos(ang + 0.45), y2 - head * math.sin(ang + 0.45))
    d.polygon([(x2, y2), p1, p2], fill=color)

def person(d, cx, cy, s, color):
    """s = total height"""
    hr = s * 0.20
    d.ellipse([cx - hr, cy - s * 0.5, cx + hr, cy - s * 0.5 + 2 * hr], fill=color)
    d.rounded_rectangle([cx - s * 0.30, cy - s * 0.05, cx + s * 0.30, cy + s * 0.5],
                        radius=s * 0.16, fill=color)

def robot(d, cx, cy, s, color):
    w = s * 0.72; h = s * 0.62
    x0, y0 = cx - w / 2, cy - s * 0.32
    d.line([(cx, y0 - s * 0.16), (cx, y0)], fill=color, width=max(3, int(s * 0.05)))
    d.ellipse([cx - s * 0.06, y0 - s * 0.24, cx + s * 0.06, y0 - s * 0.12], fill=color)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=s * 0.12, fill=color)
    er = s * 0.085
    ey = y0 + h * 0.38
    d.ellipse([cx - w * 0.26 - er, ey - er, cx - w * 0.26 + er, ey + er], fill=WHITE)
    d.ellipse([cx + w * 0.26 - er, ey - er, cx + w * 0.26 + er, ey + er], fill=WHITE)
    d.rounded_rectangle([cx - w * 0.22, y0 + h * 0.66, cx + w * 0.22, y0 + h * 0.78],
                        radius=s * 0.03, fill=WHITE)

def card(d, x, y, w, h, title=None, tcolor=INK, fill=WHITE, border=BORDER, r=18):
    rrect(d, [x, y, x + w, y + h], r, fill=fill, outline=border, width=3)
    if title:
        text(d, (x + 24, y + 18), title, 30, tcolor, bold=True)

def chip(d, cx, cy, s, size, fill, tcolor=WHITE, bold=True, pad=18):
    f = F(size, bold)
    w = tw(d, s, f) + pad * 2
    h = size + pad * 1.4
    rrect(d, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], h / 2, fill=fill)
    text(d, (cx, cy), s, size, tcolor, bold, anchor="mm")
    return w

def bubble(d, x, y, w, h, s, size, fill, tcolor=INK, bold=True):
    rrect(d, [x, y, x + w, y + h], 16, fill=fill)
    d.polygon([(x + w * 0.3, y + h - 2), (x + w * 0.42, y + h - 2), (x + w * 0.30, y + h + 16)], fill=fill)
    text(d, (x + w / 2, y + h / 2), s, size, tcolor, bold, anchor="mm")

def vbar(d, x, ybase, w, h, color, label=None, vsize=30, lsize=26, lcolor=MUTED):
    rrect(d, [x, ybase - h, x + w, ybase], 10, fill=color)
    if label:
        text(d, (x + w / 2, ybase + 14), label, lsize, lcolor, anchor="ma")

def check(d, cx, cy, s, color=GREEN, w=8):
    d.line([(cx - s, cy), (cx - s * 0.25, cy + s * 0.7), (cx + s, cy - s * 0.6)], fill=color, width=w, joint="curve")

def cross(d, cx, cy, s, color=RED, w=8):
    d.line([(cx - s, cy - s), (cx + s, cy + s)], fill=color, width=w)
    d.line([(cx - s, cy + s), (cx + s, cy - s)], fill=color, width=w)

def lock(d, cx, cy, s, color=BLUE):
    bw = s * 0.9; bh = s * 0.66
    d.rounded_rectangle([cx - bw / 2, cy - bh * 0.1, cx + bw / 2, cy + bh * 0.9], radius=s * 0.12, fill=color)
    d.arc([cx - bw * 0.32, cy - bh * 0.75, cx + bw * 0.32, cy + bh * 0.12], 180, 360, fill=color, width=int(s * 0.14))
    d.ellipse([cx - s * 0.08, cy + bh * 0.28, cx + s * 0.08, cy + bh * 0.44], fill=WHITE)

# ---------------------------------------------------------------- 1. cover
def img_cover():
    im, d = new(2200, 980)
    # soft backdrop circles
    d.ellipse([60, 120, 620, 680], fill=AMBER_L)
    d.ellipse([1560, 140, 2140, 720], fill=BLUE_L)
    # person
    person(d, 340, 420, 300, AMBER_B)
    text(d, (340, 640), "真人", 40, INK, True, anchor="ma")
    # persona card
    card(d, 640, 250, 360, 380)
    text(d, (670, 280), "人物卡", 34, INK, True)
    for i, ln in enumerate(["年龄 · 性别 · 地区", "收入 · 职业 · 教育", "……共 14 项"]):
        text(d, (670, 350 + i * 62), ln, 27, MUTED)
    rrect(d, [670, 545, 970, 585], 8, fill=BLUE_L)
    arrow(d, 545, 420, 625, 420, FAINT, 8, 20)
    arrow(d, 1015, 420, 1105, 420, FAINT, 8, 20)
    # robot
    robot(d, 1330, 420, 330, BLUE)
    text(d, (1330, 640), "大模型", 40, INK, True, anchor="ma")
    arrow(d, 1530, 420, 1620, 420, FAINT, 8, 20)
    # answers
    bubble(d, 1650, 200, 420, 130, "买！", 52, GREEN_L, GREEN)
    bubble(d, 1650, 420, 420, 130, "不买", 52, RED_L, RED)
    text(d, (1860, 640), "模拟回答", 36, MUTED, anchor="ma")
    # big question
    text(d, (1100, 80), "?", 150, VIOLET, True, anchor="mm")
    text(d, (1100, 880), "同一个人，两种答案 —— 能对上吗？", 44, INK, True, anchor="mm")
    save(im, "cover.png")

# ---------------------------------------------------------------- 2. twin2k
def img_twin2k():
    im, d = new(2200, 950)
    # crowd grid
    x0, y0 = 70, 150
    cols, rows, gap, r = 54, 39, 17, 5
    n = 0
    highlight = set(range(0, 2058, 22))  # ~93 scattered
    for i in range(rows):
        for j in range(cols):
            if n >= 2058: break
            cx, cy = x0 + j * gap, y0 + i * gap
            c = BLUE if n in highlight else (203, 213, 225)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
            n += 1
    text(d, (x0 + cols * gap / 2, y0 + rows * gap + 26), "2,058 位真人（蓝点＝后来锁定的 93 人）", 30, MUTED, anchor="ma")
    text(d, (x0 + cols * gap / 2, 90), "Twin-2K 数据集", 44, INK, True, anchor="ma")
    # waves
    wx = 1120
    text(d, (wx, 90), "4 波问卷", 40, INK, True)
    labels = ["Wave 1", "Wave 2", "Wave 3", "Wave 4"]
    for i, lb in enumerate(labels):
        y = 160 + i * 105
        last = i == 3
        rrect(d, [wx, y, wx + 380, y + 82], 14,
              fill=GREEN_L if last else WHITE, outline=GREEN if last else BORDER, width=3)
        text(d, (wx + 24, y + 22), lb, 32, GREEN if last else INK, last)
        if last:
            text(d, (wx + 190, y + 24), "定价金标 ★", 30, GREEN, True)
    text(d, (wx, 600), "约 500 道题 / 人", 30, MUTED)
    text(d, (wx, 650), "人口学 + 生活 + 定价", 30, MUTED)
    # question card
    qx, qy = 1620, 150
    card(d, qx, qy, 510, 560, None)
    rrect(d, [qx, qy, qx + 510, qy + 90], 18, fill=BLUE)
    d.rectangle([qx, qy + 60, qx + 510, qy + 90], fill=BLUE)
    text(d, (qx + 30, qy + 26), "定价题示例（共 40 道）", 30, WHITE, True)
    text(d, (qx + 30, qy + 130), "纯牛奶 1 升", 40, INK, True)
    text(d, (qx + 30, qy + 200), "价格：$2.50", 40, BLUE, True)
    text(d, (qx + 30, qy + 285), "你会买吗？", 34, MUTED)
    rrect(d, [qx + 30, qy + 370, qx + 230, qy + 450], 14, fill=GREEN_L, outline=GREEN, width=3)
    text(d, (qx + 130, qy + 410), "买", 36, GREEN, True, anchor="mm")
    rrect(d, [qx + 270, qy + 370, qx + 470, qy + 450], 14, fill=RED_L, outline=RED, width=3)
    text(d, (qx + 370, qy + 410), "不买", 36, RED, True, anchor="mm")
    text(d, (qx + 255, qy + 505), "真人答案 = 标准答案", 30, INK, True, anchor="mm")
    save(im, "twin2k.png")

# ---------------------------------------------------------------- 3. pipeline
def img_pipeline():
    im, d = new(2200, 900)
    # top row: persona -> LLM -> simulated
    person(d, 200, 250, 230, AMBER_B)
    text(d, (200, 400), "真人", 32, MUTED, anchor="ma")
    arrow(d, 330, 250, 420, 250, FAINT, 7, 18)
    card(d, 440, 130, 330, 250)
    text(d, (470, 155), "人物卡", 32, INK, True)
    text(d, (470, 215), "14 项人口学", 27, MUTED)
    text(d, (470, 262), "不含任何答案", 27, MUTED)
    arrow(d, 790, 250, 880, 250, FAINT, 7, 18)
    robot(d, 1060, 250, 260, BLUE)
    text(d, (1060, 400), "大模型", 32, MUTED, anchor="ma")
    arrow(d, 1230, 250, 1320, 250, FAINT, 7, 18)
    bubble(d, 1350, 175, 330, 120, "模拟答案", 40, BLUE_L, BLUE)
    # bottom row: real answer
    arrow(d, 200, 430, 200, 590, FAINT, 7, 18)
    bubble(d, 440, 560, 330, 120, "真实答案", 40, GREEN_L, GREEN)
    text(d, (605, 715), "Wave 4 留出题", 27, MUTED, anchor="ma")
    # merge to score: benchmark three metrics
    arrow(d, 1515, 310, 1750, 450, FAINT, 7, 18)
    arrow(d, 780, 620, 1750, 560, FAINT, 7, 18)
    rrect(d, [1760, 330, 2160, 720], 20, fill=WHITE, outline=BORDER, width=3)
    text(d, (1960, 355), "benchmark 三指标", 34, INK, True, anchor="ma")
    rows = [("位置", "均值差 dmu", BLUE), ("相关", "跨人 r", GREEN), ("离散", "SD 比 sdr", VIOLET)]
    for i, (name, sym, c) in enumerate(rows):
        y = 430 + i * 92
        d.ellipse([1790, y, 1814, y + 24], fill=c)
        text(d, (1830, y - 4), name, 30, INK, True)
        text(d, (1920, y - 2), sym, 26, MUTED)
    text(d, (1960, 680), "归一为 S_pos / S_r / S_sd", 24, MUTED, anchor="ma")
    save(im, "pipeline.png")

# ---------------------------------------------------------------- 4. timeline
def img_timeline():
    im, d = new(2300, 980)
    # early lane
    text(d, (70, 60), "早期探索（时间更早）", 40, AMBER, True)
    text(d, (560, 72), "合成 / 改写人物卡 · 编号 15–20", 30, MUTED)
    d.line([(70, 250), (1180, 250)], fill=AMBER_B, width=8)
    early = [("15", "叙事原卡"), ("16", "改收入"), ("17", "改职业"),
             ("18", "模板卡·bug"), ("19", "修复映射"), ("20", "skill 对照")]
    for i, (num, lb) in enumerate(early):
        x = 120 + i * 200
        d.ellipse([x - 34, 216, x + 34, 284], fill=AMBER_B)
        text(d, (x, 250), num, 32, WHITE, True, anchor="mm")
        text(d, (x, 310), lb, 27, INK, anchor="ma")
    # causal arrow
    arrow(d, 1230, 250, 1420, 250, VIOLET, 10, 24)
    text(d, (1325, 180), "三条教训", 30, VIOLET, True, anchor="mm")
    # mainline lane
    text(d, (1450, 60), "主线（后来）", 40, BLUE, True)
    text(d, (1750, 72), "真人卡 · 锁定 93 人 · 编号 01–14", 30, MUTED)
    d.line([(1450, 250), (2240, 250)], fill=BLUE, width=8)
    main = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14"]
    for i, num in enumerate(main):
        x = 1480 + i * 57
        d.ellipse([x - 22, 228, x + 22, 272], fill=BLUE)
        text(d, (x, 250), num, 22, WHITE, True, anchor="mm")
    # mainline groups below
    groups = [("基线+重评", "01–03", 1480, 1650), ("调参数", "04–05", 1651, 1765),
              ("改题干/选项", "06–09", 1766, 1993), ("技能进化", "10–12", 1994, 2164),
              ("裁判", "13", 2165, 2221), ("全题", "14", 2222, 2278)]
    for lb, rng, x1, x2 in groups:
        d.line([(x1, 320), (x2, 320)], fill=BLUE_L, width=10)
        text(d, ((x1 + x2) / 2, 340), lb, 22, MUTED, anchor="ma")
    # bottom: story strip
    y = 480
    steps = [
        ("① 编故事做卡", "15–17 写生活史", AMBER_L, AMBER),
        ("② 踩坑与修坑", "18–19 bug→修复", AMBER_L, AMBER),
        ("③ 技巧失灵", "20 加 skill 更差", AMBER_L, AMBER),
        ("④ 严格对照", "01–12 单变量", BLUE_L, BLUE),
        ("⑤ 统一裁判", "13 G1 门控", BLUE_L, BLUE),
        ("⑥ 扩展未竟", "14 全题·暂停", BLUE_L, BLUE),
    ]
    bw = 350
    for i, (t, s, fl, tc) in enumerate(steps):
        x = 70 + i * (bw + 22)
        rrect(d, [x, y, x + bw, y + 200], 18, fill=fl)
        text(d, (x + 24, y + 24), t, 32, tc, True)
        text(d, (x + 24, y + 90), s, 25, INK)
        if i < 5:
            arrow(d, x + bw + 2, y + 100, x + bw + 20, y + 100, FAINT, 5, 12)
    text(d, (1150, 760), "编号是归档顺序，不是时间顺序；本图按真实时间展开", 30, MUTED, anchor="ma")
    text(d, (1150, 830), "因果主线：卡片怎么做 → 坑在哪里 → 怎样严格验证", 34, INK, True, anchor="ma")
    save(im, "timeline.png")

# ---------------------------------------------------------------- 5. cards 15-17
def img_cards1517():
    im, d = new(2200, 980)
    titles = [("15 叙事原卡", "收入全部 ≤ $50k", None),
              ("16 改收入", "31 张改为 > $50k", "income"),
              ("17 改职业", "再改 31 张 Work path", "work")]
    tvds = [0.4263, 0.3985, 0.4093]
    notes = ["50 人 · 完成", "50 人 · 完成", "仅 22/50 · 被叫停"]
    for i, (t, sub, hl) in enumerate(titles):
        x = 90 + i * 720
        card(d, x, 80, 560, 430)
        rrect(d, [x, 80, x + 560, 160], 18, fill=AMBER_B)
        d.rectangle([x, 130, x + 560, 160], fill=AMBER_B)
        text(d, (x + 26, 102), t, 34, WHITE, True)
        lines = [("Personal income", "$50,000 or less" if i == 0 else "over $50,000 ×31"),
                 ("Work path", "零售 / 服务…" if i < 2 else "金融 / IT ×31"),
                 ("Typical day", "通勤 · 工作 · 家务")]
        for j, (k, v) in enumerate(lines):
            y = 200 + j * 95
            hit = (hl == "income" and j == 0) or (hl == "work" and j == 1)
            if hit:
                rrect(d, [x + 16, y - 12, x + 544, y + 66], 10, fill=AMBER_L)
            text(d, (x + 30, y), k, 27, MUTED)
            text(d, (x + 30, y + 34), v, 29, AMBER if hit else INK, hit)
        text(d, (x + 280, 540), sub, 29, INK, True, anchor="ma")
        if i < 2:
            arrow(d, x + 575, 300, x + 700, 300, AMBER_B, 8, 20)
    # TVD bars
    ybase = 900
    text(d, (90, 585), "与真人人群分布的差距（TVD，越小越像）", 32, INK, True)
    vlabels = ["0.426", "0.398", "0.409*"]
    for i, v in enumerate(tvds):
        x = 200 + i * 720
        h = v / 0.5 * 210
        vbar(d, x, ybase, 150, h, AMBER_B if i < 2 else FAINT)
        text(d, (x + 75, ybase - h - 42), vlabels[i], 34, INK, True, anchor="mm")
        text(d, (x + 250, ybase - 60), notes[i], 27, MUTED)
    text(d, (1250, 945), "* 部分样本，不能与完整 50 人直接比；此处对照的是人群比例，不是同一个人", 26, MUTED, anchor="ma")
    save(im, "cards1517.png")

# ---------------------------------------------------------------- 6. bug fix 18-19
def img_bugfix():
    im, d = new(2200, 900)
    # left: 18
    rrect(d, [80, 100, 820, 700], 24, fill=RED_L)
    text(d, (120, 130), "18 · 修复前", 40, RED, True)
    text(d, (120, 200), "模板合成卡，TVD 看起来极好", 30, INK)
    vbar(d, 200, 640, 180, 0.086 / 0.5 * 330, RED)
    text(d, (290, 640 - 0.086 / 0.5 * 330 - 46), "0.086", 44, RED, True, anchor="mm")
    text(d, (430, 480), "好得可疑", 40, RED, True)
    d.polygon([(620, 512), (668, 512), (644, 470)], outline=RED, width=5)
    text(d, (644, 498), "!", 26, RED, True, anchor="mm")
    text(d, (430, 545), "人口学映射错了", 30, INK)
    text(d, (430, 592), "（坏卡上的分数）", 28, MUTED)
    # bug icon
    bx, by = 690, 250
    d.ellipse([bx - 45, by - 35, bx + 45, by + 45], fill=RED)
    d.ellipse([bx - 22, by - 62, bx + 22, by - 22], fill=RED)
    for a in (-40, 0, 40):
        d.line([(bx - 45, by + a), (bx - 75, by + a - 14)], fill=RED, width=7)
        d.line([(bx + 45, by + a), (bx + 75, by + a - 14)], fill=RED, width=7)
    # arrow
    arrow(d, 850, 400, 1330, 400, VIOLET, 12, 28)
    text(d, (1090, 330), "修复 QID 映射", 36, VIOLET, True, anchor="mm")
    text(d, (1090, 460), "同一方法重跑", 28, MUTED, anchor="ma")
    # right: 19
    rrect(d, [1360, 100, 2120, 700], 24, fill=GREEN_L)
    text(d, (1400, 130), "19 · 修复后", 40, GREEN, True)
    text(d, (1400, 200), "同一批 50 人、2000 题", 30, INK)
    vbar(d, 1480, 640, 180, 0.103 / 0.5 * 330, GREEN)
    text(d, (1570, 640 - 0.103 / 0.5 * 330 - 46), "0.103", 44, GREEN, True, anchor="mm")
    text(d, (1720, 480), "这才是真实水平", 38, GREEN, True)
    text(d, (1720, 545), "个体准确率 69.4%", 30, INK)
    text(d, (1720, 592), "修复后反而“变差”了", 28, MUTED)
    text(d, (1100, 790), "教训：分数好得反常时，先查数据管道，再庆祝", 40, INK, True, anchor="ma")
    save(im, "bugfix.png")

# ---------------------------------------------------------------- 7. skill 20
def img_skill20():
    im, d = new(2200, 880)
    text(d, (1100, 70), "同一张模板卡 ± “答题技巧（skill）”", 40, INK, True, anchor="ma")
    # two bars
    ybase = 680
    vbar(d, 450, ybase, 260, 0.528 * 620, BLUE)
    text(d, (580, ybase - 0.528 * 620 - 50), "52.8%", 52, BLUE, True, anchor="mm")
    text(d, (580, ybase + 20), "不加 skill", 34, INK, True, anchor="ma")
    vbar(d, 1250, ybase, 260, 0.447 * 620, FAINT)
    text(d, (1380, ybase - 0.447 * 620 - 50), "44.7%", 52, MUTED, True, anchor="mm")
    text(d, (1380, ybase + 20), "加 skill", 34, INK, True, anchor="ma")
    # down arrow between
    arrow(d, 800, 300, 1180, 380, RED, 14, 30)
    text(d, (990, 250), "-8.1 个百分点", 46, RED, True, anchor="mm")
    text(d, (1850, 300), "技巧让模型", 32, MUTED, anchor="ma")
    text(d, (1850, 350), "更不像真人", 36, RED, True, anchor="ma")
    text(d, (1100, 800), "教训：prompt 技巧不是万能药，必须用对照实验检验", 38, INK, True, anchor="ma")
    save(im, "skill20.png")

# ---------------------------------------------------------------- 8. lock 93
def img_lock93():
    im, d = new(2200, 920)
    # funnel
    fx = 430
    d.polygon([(120, 120), (760, 120), (520, 480), (360, 480)], fill=BLUE_L)
    d.polygon([(360, 480), (520, 480), (480, 600), (400, 600)], fill=BLUE)
    text(d, (440, 170), "2,058 人", 48, BLUE, True, anchor="ma")
    text(d, (440, 260), "随机抽样 seed 42", 30, INK, anchor="ma")
    text(d, (440, 320), "（统计学校正后 n=93）", 27, MUTED, anchor="ma")
    lock(d, 440, 660, 130, BLUE)
    text(d, (440, 790), "锁定 93 人 · 所有实验共用", 34, INK, True, anchor="ma")
    # three principles
    px = 950
    text(d, (px, 90), "主线三原则", 42, INK, True)
    items = [
        ("真人卡", "只抄 14 项人口学，不编生活史", BLUE),
        ("金标留出", "Wave 4 的 40 道定价题作标准答案", GREEN),
        ("单变量", "每个实验只改一个地方，其余全同", VIOLET),
    ]
    for i, (t, s, c) in enumerate(items):
        y = 180 + i * 230
        rrect(d, [px, y, 2140, y + 190], 20, fill=WHITE, outline=BORDER, width=3)
        d.rectangle([px, y + 20, px + 14, y + 170], fill=c)
        text(d, (px + 50, y + 30), t, 40, c, True)
        text(d, (px + 50, y + 105), s, 32, INK)
    save(im, "lock93.png")

# ---------------------------------------------------------------- 9. demand / free tier
def img_demand():
    im, d = new(2200, 920)
    # left: demand curve
    ox, oy, w, h = 150, 680, 850, 480
    d.line([(ox, oy - h), (ox, oy)], fill=INK, width=4)
    d.line([(ox, oy), (ox + w, oy)], fill=INK, width=4)
    text(d, (ox - 20, oy - h - 30), "购买率", 28, MUTED, anchor="ra")
    text(d, (ox + w, oy + 20), "价格 →", 28, MUTED, anchor="ra")
    pts_m = [(0, 0.88), (0.18, 0.80), (0.38, 0.62), (0.6, 0.42), (0.8, 0.26), (1.0, 0.15)]
    pts_h = [(0, 0.80), (0.18, 0.74), (0.38, 0.58), (0.6, 0.40), (0.8, 0.25), (1.0, 0.13)]
    for pts, c, lb in [(pts_m, BLUE, "模型（示意）"), (pts_h, GREEN, "真人（示意）")]:
        pp = [(ox + t * w, oy - v * h) for t, v in pts]
        d.line(pp, fill=c, width=7, joint="curve")
        for p in pp:
            d.ellipse([p[0] - 8, p[1] - 8, p[0] + 8, p[1] + 8], fill=c)
    text(d, (ox + 560, oy - 430), "价格越高，买得越少", 32, INK, True)
    text(d, (ox + 560, oy - 380), "01：8 模型 × 93 人 × 40 题", 28, MUTED)
    text(d, (ox + 560, oy - 336), "= 每模型 3,720 条回答", 28, MUTED)
    # right: free tier panel
    rrect(d, [1150, 120, 2140, 780], 24, fill=WHITE, outline=BORDER, width=3)
    text(d, (1190, 150), "03 · 免费档检验", 38, INK, True)
    text(d, (1190, 215), "$0 → 第一档价格，购买率怎么变？", 30, MUTED)
    # lite up
    arrow(d, 1300, 620, 1300, 420, GREEN, 12, 26)
    text(d, (1300, 380), "+0.184", 40, GREEN, True, anchor="mm")
    text(d, (1300, 660), "lite 模型", 30, INK, True, anchor="ma")
    text(d, (1300, 705), "唯一确认上升", 26, MUTED, anchor="ma")
    # human down
    arrow(d, 1750, 420, 1750, 620, RED, 12, 26)
    text(d, (1750, 380), "负跃升", 40, RED, True, anchor="mm")
    text(d, (1750, 660), "真人", 30, INK, True, anchor="ma")
    text(d, (1750, 705), "方向相反", 26, MUTED, anchor="ma")
    text(d, (1645, 755), "模型与真人在免费档对不上", 30, RED, True, anchor="mm")
    save(im, "demand.png")

# ---------------------------------------------------------------- 10. knobs 04-05
def img_knobs():
    im, d = new(2200, 880)
    # left: reasoning toggle
    rrect(d, [80, 100, 1040, 720], 24, fill=WHITE, outline=BORDER, width=3)
    text(d, (120, 130), "04 · 思考开关", 38, INK, True)
    text(d, (120, 195), "reasoning_effort：开 / 关 / 默认", 30, MUTED)
    for i, (lb, on) in enumerate([("开（medium）", True), ("关（none）", False)]):
        y = 300 + i * 150
        rrect(d, [160, y, 420, y + 90], 45, fill=BLUE if on else (209, 213, 219))
        kx = 420 - 45 if on else 160 + 45
        d.ellipse([kx - 36, y + 9, kx + 36, y + 81], fill=WHITE)
        text(d, (470, y + 25), lb, 34, INK, True)
    text(d, (160, 620), "4 个模型可开关；3 个模型不支持“关”", 28, MUTED)
    # right: batch vs single
    rrect(d, [1120, 100, 2140, 720], 24, fill=WHITE, outline=BORDER, width=3)
    text(d, (1160, 130), "05 · 一次问 40 题 vs 一题一问", 38, INK, True)
    ybase = 600
    vbar(d, 1280, ybase, 200, 0.709 * 420, BLUE)
    text(d, (1380, ybase - 0.709 * 420 - 44), "70.9%", 40, BLUE, True, anchor="mm")
    text(d, (1380, ybase + 16), "批量 40 题", 30, INK, True, anchor="ma")
    vbar(d, 1650, ybase, 200, 0.686 * 420, FAINT)
    text(d, (1750, ybase - 0.686 * 420 - 44), "68.6%", 40, MUTED, True, anchor="mm")
    text(d, (1750, ybase + 16), "逐题问", 30, INK, True, anchor="ma")
    text(d, (1980, 300), "批量更好", 34, GREEN, True, anchor="ma")
    text(d, (1980, 352), "（仅 1 个", 26, MUTED, anchor="ma")
    text(d, (1980, 392), "模型验证）", 26, MUTED, anchor="ma")
    text(d, (1100, 800), "个体准确率口径；模型之间的差异远小于“像不像真人”的差距", 30, MUTED, anchor="ma")
    save(im, "knobs.png")

# ---------------------------------------------------------------- 11. interventions 06-09
def img_interventions():
    im, d = new(2300, 950)
    text(d, (1150, 60), "题干 / 选项每次只改一处，人物卡完全不动", 40, INK, True, anchor="ma")
    cards = [
        ("06 三选一", BLUE, ["选项：买 / 不买", "↓", "买 / 不需要 / 太贵"], "把“拒绝”拆开"),
        ("07 需求注入", GREEN, ["题干加一句：", "“我最近很需要它”", "（high/low/填充）"], "需求写进题干"),
        ("08 需求剂量", VIOLET, ["需求句分 4 档强度", "N1 → N4", "另加“预算有限”臂"], "剂量-反应关系"),
        ("09 参考价", AMBER, ["题干加一句：", "“这里原价 $X”", "（R0/R1/R2）"], "锚定效应"),
    ]
    bw = 520
    for i, (t, c, lines, cap) in enumerate(cards):
        x = 60 + i * (bw + 40)
        card(d, x, 150, bw, 560)
        rrect(d, [x, 150, x + bw, 240], 18, fill=c)
        d.rectangle([x, 210, x + bw, 240], fill=c)
        text(d, (x + 26, 172), t, 36, WHITE, True)
        text(d, (x + 26, 280), "牛奶 $2.50，你会买吗？", 28, MUTED)
        for j, ln in enumerate(lines):
            y = 360 + j * 78
            if ln == "↓":
                text(d, (x + bw / 2, y), "↓", 40, c, True, anchor="ma")
            else:
                hl = j == len(lines) - 1
                if hl:
                    rrect(d, [x + 16, y - 10, x + bw - 16, y + 56], 10, fill=(239, 246, 255) if c == BLUE else (240, 253, 244) if c == GREEN else (245, 243, 255) if c == VIOLET else AMBER_L)
                text(d, (x + 30, y), ln, 30, c if hl else INK, hl)
        text(d, (x + bw / 2, 740), cap, 30, c, True, anchor="ma")
    text(d, (1150, 850), "07→08 递进：先证明“需求句有用”，再问“多少剂量、预算约束下如何”", 30, MUTED, anchor="ma")
    save(im, "interventions.png")

# ---------------------------------------------------------------- 12. dual path evolution
def img_dualpath():
    im, d = new(2300, 950)
    text(d, (1150, 60), "技能进化：从“自由想”到“查表”，再到“掷骰子”", 40, INK, True, anchor="ma")
    stages = [
        ("10 · M0 自由合并", "需求、价格各打 0–4 分", "模型自己合并出答案", BLUE),
        ("11 · T0 查表", "25 格确定性表格", "照表回答，可测依从度", VIOLET),
        ("12 · P0 概率表", "格子里是真人购买概率 π", "掷可复现的骰子决定买不买", GREEN),
    ]
    bw = 640
    for i, (t, l1, l2, c) in enumerate(stages):
        x = 70 + i * (bw + 90)
        rrect(d, [x, 160, x + bw, 640], 24, fill=WHITE, outline=BORDER, width=3)
        rrect(d, [x, 160, x + bw, 250], 24, fill=c)
        d.rectangle([x, 220, x + bw, 250], fill=c)
        text(d, (x + 30, 182), t, 36, WHITE, True)
        text(d, (x + 30, 290), l1, 31, INK, True)
        text(d, (x + 30, 345), l2, 29, MUTED)
        if i == 0:
            # two gauges
            for k, lb in enumerate(["需求", "价格"]):
                gx = x + 80 + k * 260
                d.arc([gx, 420, gx + 180, 600], 180, 360, fill=c, width=16)
                text(d, (gx + 90, 560), lb, 28, INK, True, anchor="mm")
        elif i == 1:
            # 5x5 table
            gx, gy = x + 170, 410
            for r in range(5):
                for q in range(5):
                    fill = c if (r + q) % 3 == 0 else (237, 233, 254)
                    d.rectangle([gx + q * 56, gy + r * 42, gx + q * 56 + 50, gy + r * 42 + 36], fill=fill)
        else:
            # table with % + dice
            gx, gy = x + 90, 420
            for r in range(3):
                for q in range(3):
                    d.rectangle([gx + q * 92, gy + r * 56, gx + q * 92 + 84, gy + r * 56 + 48],
                                fill=(209, 250, 229) if (r + q) % 2 else WHITE, outline=GREEN, width=2)
                    text(d, (gx + q * 92 + 42, gy + r * 56 + 24), f"{[73,38,12,55,20,8,31,10,4][r*3+q]}%", 22, GREEN, True, anchor="mm")
            dx, dy = x + 430, 450
            rrect(d, [dx, dy, dx + 130, dy + 130], 22, fill=WHITE, outline=GREEN, width=5)
            for px_, py_ in [(0.28, 0.28), (0.72, 0.28), (0.5, 0.5), (0.28, 0.72), (0.72, 0.72)]:
                d.ellipse([dx + 130 * px_ - 11, dy + 130 * py_ - 11, dx + 130 * px_ + 11, dy + 130 * py_ + 11], fill=GREEN)
        if i < 2:
            arrow(d, x + bw + 12, 400, x + bw + 78, 400, FAINT, 9, 22)
    # oos strip
    rrect(d, [70, 700, 2230, 850], 20, fill=BLUE_LL)
    text(d, (100, 730), "12 首次走出锁定样本：", 32, BLUE, True)
    for i, lb in enumerate(["样本外 100 人", "样本外 1,865 人", "样本外 1,965 人"]):
        chip(d, 700 + i * 430, 775, lb, 30, BLUE)
    text(d, (2050, 775), "π 表只用 93 人估计", 26, MUTED, anchor="mm")
    save(im, "dualpath.png")

# ---------------------------------------------------------------- 13. gate 13
def img_gate():
    im, d = new(2200, 920)
    # gate
    gx = 1450
    d.rectangle([gx, 140, gx + 40, 760], fill=INK)
    d.rectangle([gx + 460, 140, gx + 500, 760], fill=INK)
    d.rectangle([gx - 30, 100, gx + 530, 150], fill=INK)
    text(d, (gx + 250, 125), "G1 门控", 34, WHITE, True, anchor="mm")
    # door bars
    for i in range(5):
        d.rectangle([gx + 60 + i * 88, 150, gx + 84 + i * 88, 760], fill=(203, 213, 225))
    text(d, (gx + 250, 800), "个体级“像真人”门槛", 30, MUTED, anchor="ma")
    # suites left
    text(d, (90, 90), "13 · 六套件统一评分（样本内 93 人）", 40, INK, True)
    suites = ["01 默认基线", "06 三选一", "07 需求注入", "04 思考开关", "08 预算臂", "10 M0 技能"]
    for i, s in enumerate(suites):
        y = 190 + i * 92
        rrect(d, [90, y, 620, y + 72], 14, fill=WHITE, outline=BORDER, width=3)
        text(d, (115, y + 18), s, 30, INK)
        arrow(d, 640, y + 36, 900, y + 36, FAINT, 5, 14)
        cross(d, 960, y + 36, 20, RED, 7)
    text(d, (1060, 190), "模型：全部未通过", 36, RED, True)
    text(d, (1060, 250), "（部分套件缺数据记“未提供”）", 26, MUTED)
    # human baseline pass
    rrect(d, [1040, 420, 1400, 560], 18, fill=GREEN_L)
    text(d, (1070, 445), "人类重测基线", 32, GREEN, True)
    text(d, (1070, 500), "唯一通过", 32, GREEN, True)
    check(d, 1250, 516, 16, GREEN, 7)
    arrow(d, 1400, 490, gx - 10, 490, GREEN, 8, 20)
    text(d, (1100, 850), "结论：当前模型还称不上个体级“数字孪生”；没有总分排名", 38, INK, True, anchor="ma")
    save(im, "gate.png")

# ---------------------------------------------------------------- 14. progress 14
def img_progress14():
    im, d = new(2200, 920)
    text(d, (90, 70), "14 · 从 40 题扩展到全部 ~651 题 / 人", 40, INK, True)
    text(d, (90, 135), "每模型 1,488 批；2026-11-25 因预算 403 暂停", 30, MUTED)
    models = [
        ("gemini-3.5-flash-lite", 1.00, "1488/1488（167 批解析错误）", GREEN),
        ("gemini-3.5-flash", 1.00, "1488/1488（95 批解析错误）", GREEN),
        ("gemini-3.8-flash", 0.848, "1262/1488", BLUE),
        ("deepseek-flash", 0.116, "172 批 · 按要求跳过", FAINT),
        ("其余 4 个模型", 0.0, "0 批 · 预算错误后退出", FAINT),
    ]
    for i, (m, p, note, c) in enumerate(models):
        y = 230 + i * 110
        text(d, (90, y + 8), m, 30, INK, True)
        rrect(d, [560, y, 1660, y + 52], 12, fill=(233, 236, 239))
        if p > 0:
            rrect(d, [560, y, 560 + 1100 * p, y + 52], 12, fill=c)
        text(d, (1690, y + 8), note, 27, MUTED)
    # paused stamp
    d.rounded_rectangle([1750, 60, 2140, 210], 18, outline=RED, width=6)
    text(d, (1945, 105), "PAUSED", 44, RED, True, anchor="mm")
    text(d, (1945, 165), "403 预算超限", 28, RED, True, anchor="mm")
    text(d, (1100, 830), "批次已落盘、可续跑；这是当前唯一未完成的扩展实验", 32, INK, True, anchor="ma")
    save(im, "progress14.png")

if __name__ == "__main__":
    img_cover(); img_twin2k(); img_pipeline(); img_timeline(); img_cards1517()
    img_bugfix(); img_skill20(); img_lock93(); img_demand(); img_knobs()
    img_interventions(); img_dualpath(); img_gate(); img_progress14()
    print("ALL DONE")