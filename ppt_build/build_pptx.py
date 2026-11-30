# -*- coding: utf-8 -*-
"""Build the Twin-2K experiment summary deck (16:9, Chinese, beginner-friendly)."""
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(os.path.dirname(HERE), "数字孪生实验总结-Twin2K.pptx")

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
BLUE = RGBColor(0x25, 0x63, 0xEB)
BLUE_L = RGBColor(0xDB, 0xEA, 0xFE)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_L = RGBColor(0xFE, 0xF3, 0xC7)
GREEN = RGBColor(0x05, 0x96, 0x69)
GREEN_L = RGBColor(0xD1, 0xFA, 0xE5)
VIOLET = RGBColor(0x7C, 0x3A, 0xED)
VIOLET_L = RGBColor(0xED, 0xE9, 0xFE)
RED = RGBColor(0xDC, 0x26, 0x26)
PAPER = RGBColor(0xFA, 0xF9, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Hiragino Sans GB"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def zh(run, size, color=INK, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = FONT
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", FONT)


def bg(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PAPER


def textbox(slide, x, y, w, h, s, size, color=INK, bold=False, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    zh(p.add_run(), size, color, bold)
    p.runs[0].text = s
    return tb


def chip(slide, x, y, s, fill, tcolor, size=12):
    w = 0.32 + len(s) * size / 72 * 1.02
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                Inches(w), Inches(0.34))
    sh.adjustments[0] = 0.5
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    zh(p.add_run(), size, tcolor, True); p.runs[0].text = s
    return w


def takeaway(slide, s, fill=BLUE_L, tcolor=INK):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.45), Inches(6.93),
                                Inches(12.43), Inches(0.44))
    sh.adjustments[0] = 0.5
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    sh.line.fill.background(); sh.shadow.inherit = False
    tf = sh.text_frame
    tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    zh(p.add_run(), 14.5, tcolor, True); p.runs[0].text = s


def picture(slide, name, top=1.42, max_w=12.5, max_h=5.4):
    path = os.path.join(ASSETS, name)
    iw, ih = Image.open(path).size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    x = (SW - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))


def content_slide(kicker, kfill, kcolor, title, img, take, tfill=BLUE_L):
    s = prs.slides.add_slide(BLANK)
    bg(s)
    chip(s, 0.45, 0.30, kicker, kfill, kcolor)
    textbox(s, 0.45, 0.72, 12.4, 0.62, title, 27, INK, True)
    picture(s, img)
    takeaway(s, take, tfill)
    return s


# ---------------------------------------------------------------- 1 cover
s = prs.slides.add_slide(BLANK); bg(s)
chip(s, 0.55, 0.42, "实验总结 · 2026-11", VIOLET_L, VIOLET)
textbox(s, 0.55, 0.92, 12.2, 0.9, "AI 能「变成」真人吗？", 40, INK, True)
textbox(s, 0.55, 1.78, 12.2, 0.5, "20 个数字孪生定价实验 · 从 Twin-2K 数据集讲起 · 面向零基础同事", 17, MUTED)
picture(s, "cover.png", top=2.35, max_w=11.6, max_h=4.9)

# ---------------------------------------------------------------- 2-14
content_slide("起点", AMBER_L, AMBER,
              "Twin-2K：2,058 位真人的「标准答案」",
              "twin2k.png",
              "所有实验共用这份真人数据；定价金标 = Wave 4 的 40 道「买不买」题", AMBER_L)

content_slide("研究问题", AMBER_L, AMBER,
              "给 AI 一张人物卡，它能答得像本人吗？",
              "pipeline.png",
              "统一标尺 = benchmark 三指标：位置(均值差)、相关(跨人)、离散(SD比)；TVD 仅为早期口径", AMBER_L)

content_slide("全景", VIOLET_L, VIOLET,
              "两段旅程：先踩坑，再严格验证",
              "timeline.png",
              "编号是归档顺序，不是时间顺序：15–20 在前（合成卡），01–14 在后（真人卡）", VIOLET_L)

content_slide("早期 15–17", AMBER_L, AMBER,
              "给 50 个人写「人生故事」，再逐步改写",
              "cards1517.png",
              "改收入更接近真人分布（0.426 → 0.398）；改职业被叫停，只有部分样本", AMBER_L)

content_slide("早期 18–19", AMBER_L, AMBER,
              "一个 bug 的教训：0.086 好得可疑",
              "bugfix.png",
              "人口学映射错了；修复后 0.103 才是真实水平 —— 先查数据管道，再庆祝", AMBER_L)

content_slide("早期 20", AMBER_L, AMBER,
              "给模型加「答题技巧」，反而更差",
              "skill20.png",
              "同一张卡 ± skill：准确率 52.8% → 44.7%（−8.1 个百分点）", AMBER_L)

content_slide("转折", VIOLET_L, VIOLET,
              "三条教训，换来主线的严格设计",
              "lock93.png",
              "真人卡 + 锁定 93 人（seed 42）+ 单变量对照：让每个结论都可归因", VIOLET_L)

content_slide("主线 01–03", BLUE_L, BLUE,
              "基线：8 个模型同台考 40 道定价题",
              "demand.png",
              "每模型 93 人 × 40 题 = 3,720 条回答；免费档上模型与真人方向相反")

content_slide("主线 04–05", BLUE_L, BLUE,
              "调「旋钮」：思考开关与请求方式",
              "knobs.png",
              "批量 40 题优于逐题问：70.9% vs 68.6%（仅 1 个模型验证）")

content_slide("主线 06–09", BLUE_L, BLUE,
              "干预实验：每次只改一句话",
              "interventions.png",
              "选项、需求、剂量、参考价都能改变模型行为 —— 但「改变」不等于「像真人」")

content_slide("主线 10–12", BLUE_L, BLUE,
              "技能进化：自由想 → 查表 → 掷骰子",
              "dualpath.png",
              "P0 只用锁定 93 人估概率表，再走向 100 / 1,865 / 1,965 人的样本外检验")

content_slide("主线 13", BLUE_L, BLUE,
              "统一裁判：G1 门控，谁像真人？",
              "gate.png",
              "六套件评分：没有模型通过；唯一过关的是「人类重测」基线")

content_slide("主线 14", BLUE_L, BLUE,
              "扩展到全部 ~651 题：因预算暂停",
              "progress14.png",
              "2 个模型跑完、1 个完成 85%；批次已落盘、可续跑（2026-11-25 暂停）")

# ---------------------------------------------------------------- 15 summary
s = prs.slides.add_slide(BLANK); bg(s)
chip(s, 0.45, 0.30, "总结", GREEN_L, GREEN)
textbox(s, 0.45, 0.72, 12.4, 0.62, "我们学到了什么", 27, INK, True)
cards = [
    ("卡片质量决定上限", "真人人口学卡优于编故事；\n坏卡会伪装成好成绩（18→19）", AMBER, AMBER_L),
    ("技巧不是万能药", "加 skill 准确率反降 8 个百分点；\n批量请求优于逐题（05/20）", VIOLET, VIOLET_L),
    ("干预有效 ≠ 像真人", "改题干能改变行为（06–12），\n但 G1 门控无模型通过（13）", BLUE, BLUE_L),
    ("个体级孪生尚未达标", "下一步：续跑 14、补齐 10 的汇总、\n更多样本外验证", GREEN, GREEN_L),
]
for i, (t, body, c, cl) in enumerate(cards):
    x = 0.45 + (i % 2) * 6.32
    y = 1.55 + (i // 2) * 2.35
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                            Inches(6.11), Inches(2.1))
    sh.adjustments[0] = 0.08
    sh.fill.solid(); sh.fill.fore_color.rgb = WHITE
    sh.line.color.rgb = cl; sh.line.width = Pt(2.5)
    sh.shadow.inherit = False
    bar = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x + 0.25), Inches(y + 0.3),
                             Inches(0.09), Inches(1.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = c; bar.line.fill.background()
    bar.shadow.inherit = False
    textbox(s, x + 0.55, y + 0.28, 5.3, 0.5, t, 20, c, True)
    tb = s.shapes.add_textbox(Inches(x + 0.55), Inches(y + 0.85), Inches(5.3), Inches(1.1))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for j, ln in enumerate(body.split("\n")):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        zh(p.add_run(), 15, INK); p.runs[0].text = ln
        p.space_after = Pt(4)
takeaway(s, "数据公用、实验分开：data/ 共享 · experience/01–20 各自可复现 · 结果均已核对", GREEN_L)

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides.__iter__.__self__._sldIdLst))