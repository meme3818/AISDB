# -*- coding: utf-8 -*-
"""生成中期汇报 PPT（10 页，16:9）。

素材来源：docs/中期进展说明.docx 第 8 章、docs/数据库设计说明书.docx、
data/reports/*、docs/测试记录.xlsx、screenshots/*。
输出：docs/中期汇报/中期汇报_顾艺_2453343.pptx
"""
import os
from PIL import Image

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT_DIR = os.path.join(ROOT, 'docs', '中期汇报')
ASSET_DIR = os.path.join(ROOT, '_tmp', 'ppt_assets')
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(ASSET_DIR, exist_ok=True)

# ---------------------------------------------------------------- palette
NAVY = RGBColor(0x0F, 0x24, 0x38)
NAVY2 = RGBColor(0x17, 0x36, 0x4F)
INK = RGBColor(0x16, 0x2B, 0x3D)
GRAY = RGBColor(0x64, 0x76, 0x86)
GRAY_L = RGBColor(0x93, 0xA3, 0xB0)
LINE = RGBColor(0xDF, 0xE7, 0xED)
CARD = RGBColor(0xF4, 0xF8, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CYAN = RGBColor(0x10, 0xAE, 0xC3)
CYAN_D = RGBColor(0x0B, 0x7F, 0x92)
CYAN_L = RGBColor(0xE4, 0xF6, 0xF8)
BLUE = RGBColor(0x2F, 0x6F, 0xB0)
BLUE_L = RGBColor(0xE8, 0xF0, 0xF9)
GREEN = RGBColor(0x2E, 0x9E, 0x6B)
GREEN_L = RGBColor(0xE6, 0xF5, 0xEE)
ORANGE = RGBColor(0xD9, 0x8A, 0x2B)
ORANGE_L = RGBColor(0xFB, 0xF1, 0xE2)
RED = RGBColor(0xB8, 0x4A, 0x45)

FONT = '微软雅黑'
MONO = 'Consolas'

SW, SH = 13.333, 7.5
ML = 0.62
CW = 12.09


def _set_font(run, size, bold=False, color=INK, font=FONT, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set('typeface', font)


def text(slide, x, y, w, h, content, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=FONT, line=1.15, space_after=0, margins=(0, 0, 0, 0)):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(m) for m in margins]
    tf.auto_size = None
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = content
    _set_font(r, size, bold, color, font)
    return box


def rich(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, margins=(0, 0, 0, 0), line=1.15):
    """paras: list of dict(runs=[(text, dict(size,bold,color,font))], align, space_before, space_after, line)"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(m) for m in margins]
    tf.auto_size = None
    first = True
    for spec in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = spec.get('align', PP_ALIGN.LEFT)
        p.line_spacing = spec.get('line', line)
        p.space_before = Pt(spec.get('space_before', 0))
        p.space_after = Pt(spec.get('space_after', 0))
        for txt, fmt in spec['runs']:
            r = p.add_run()
            r.text = txt
            _set_font(r, fmt.get('size', 12), fmt.get('bold', False), fmt.get('color', INK),
                      fmt.get('font', FONT), fmt.get('italic', False))
    return box


def rect(slide, x, y, w, h, fill=None, line=None, lw=1.0, radius=None, shadow=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
    if radius:
        shp.adjustments[0] = radius
    shp.shadow.inherit = False
    if shadow:
        _soft_shadow(shp)
    shp.text_frame.word_wrap = True
    shp.text_frame.margin_left = Inches(0.08)
    shp.text_frame.margin_right = Inches(0.08)
    shp.text_frame.margin_top = Inches(0.03)
    shp.text_frame.margin_bottom = Inches(0.03)
    return shp


def _soft_shadow(shape):
    spPr = shape._element.spPr
    effectLst = etree.SubElement(spPr, qn('a:effectLst'))
    outer = etree.SubElement(effectLst, qn('a:outerShdw'))
    outer.set('blurRad', '63500')
    outer.set('dist', '19050')
    outer.set('dir', '5400000')
    outer.set('algn', 'ctr')
    outer.set('rotWithShape', '0')
    clr = etree.SubElement(outer, qn('a:srgbClr'))
    clr.set('val', '7C8FA0')
    alpha = etree.SubElement(clr, qn('a:alpha'))
    alpha.set('val', '18000')


def shape_text(shp, content, size=10, bold=False, color=INK, align=PP_ALIGN.CENTER,
               anchor=MSO_ANCHOR.MIDDLE, font=FONT):
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = content
    _set_font(r, size, bold, color, font)


def picture(slide, path, x, y, w=None, h=None, border=True, shadow=True):
    iw, ih = Image.open(path).size
    ratio = iw / ih
    if w is not None and h is None:
        h = w / ratio
    elif h is not None and w is None:
        w = h * ratio
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        pic.line.color.rgb = RGBColor(0xD3, 0xDE, 0xE6)
        pic.line.width = Pt(1)
    if shadow:
        _soft_shadow(pic)
    return pic, w, h


def crop_image(src, dst, box):
    im = Image.open(src)
    im.crop(box).save(dst)
    return dst


def new_slide(prs, bg=WHITE):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    return slide


def header(slide, num, section, title, dark=False):
    ink = WHITE if dark else NAVY
    sub = RGBColor(0x8F, 0xB2, 0xC6) if dark else GRAY
    rect(slide, ML, 0.52, 0.13, 0.13, fill=CYAN)
    text(slide, ML + 0.23, 0.44, 7.4, 0.26, f'{num:02d}  {section}', 9.5, True, CYAN if not dark else CYAN)
    text(slide, ML - 0.02, 0.72, 10.9, 0.55, title, 24, True, ink)
    if not dark:
        rect(slide, ML, 1.40, CW, 0.010, fill=LINE)
        rect(slide, ML, 1.40, 1.05, 0.028, fill=CYAN)
    text(slide, 10.55, 0.46, 2.15, 0.24, '中期进度检查 · 2026.11', 8.5, False, sub, PP_ALIGN.RIGHT)


def footer(slide, num, dark=False):
    c = RGBColor(0x6E, 0x8C, 0x9E) if dark else GRAY_L
    text(slide, ML, 7.16, 6.0, 0.22, '顾艺 · 2453343 · 计算机科学与技术（国豪）', 8, False, c)
    text(slide, 10.9, 7.16, 1.8, 0.22, f'{num:02d} / 10', 8.5, True, CYAN, PP_ALIGN.RIGHT)


def chip(slide, x, y, w, h, label, fill=CYAN_L, color=CYAN_D, size=9, bold=True, radius=0.28):
    shp = rect(slide, x, y, w, h, fill=fill, line=None, radius=radius)
    shape_text(shp, label, size=size, bold=bold, color=color)
    return shp


def metric(slide, x, y, w, number, unit, label, num_color=NAVY, label_color=GRAY, num_size=25):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.45))
    tf = box.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run(); r.text = number; _set_font(r, num_size, True, num_color)
    if unit:
        r2 = p.add_run(); r2.text = ' ' + unit; _set_font(r2, 9, False, label_color)
    text(slide, x, y + 0.46, w, 0.25, label, 8.5, False, label_color)


# =====================================================================
prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)

# ---------------------------------------------------------------- 01 封面
s = new_slide(prs, NAVY)
# 装饰：右侧大圆与细线
ring = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.35), Inches(-1.55), Inches(6.4), Inches(6.4))
ring.fill.background()
ring.line.color.rgb = RGBColor(0x1C, 0x44, 0x5E)
ring.line.width = Pt(1)
ring.shadow.inherit = False

rect(s, ML, 1.02, 0.055, 2.5, fill=CYAN)
text(s, ML + 0.3, 1.02, 7.0, 0.3, '数据库系统原理 · 2026 秋 · 第 10 周', 10, True, CYAN)
rich(s, ML + 0.3, 1.42, 6.55, 2.1, [
    {'runs': [('基于 AIS 数据的', {'size': 32, 'bold': True, 'color': WHITE})], 'line': 1.08},
    {'runs': [('船舶轨迹动态监管', {'size': 32, 'bold': True, 'color': WHITE})], 'line': 1.08},
    {'runs': [('与港口查询系统', {'size': 32, 'bold': True, 'color': WHITE})], 'line': 1.08},
])
rich(s, ML + 0.3, 3.62, 6.4, 0.95, [
    {'runs': [('从 35.8 万行静态档案到 23.1 万个真实轨迹点', {'size': 12.5, 'color': RGBColor(0xA9, 0xC2, 0xD2)})], 'line': 1.25},
    {'runs': [('数据库 — 接口 — 页面，三层贯通', {'size': 12.5, 'bold': True, 'color': RGBColor(0xD8, 0xE8, 0xF1)})], 'line': 1.25},
])
text(s, ML + 0.3, 4.72, 5.0, 0.3, '顾艺 · 2453343', 15, True, WHITE)
text(s, ML + 0.3, 5.05, 5.0, 0.28, '计算机科学与技术（国豪）', 10.5, False, RGBColor(0x93, 0xAF, 0xC1))
text(s, ML + 0.3, 5.33, 5.0, 0.28, '2026 年 11 月 13 日', 10, False, RGBColor(0x6F, 0x8E, 0xA3))

pic, pw, ph = picture(s, os.path.join(ROOT, 'screenshots', 'dashboard.png'), 7.52, 1.38, w=5.22)
text(s, 7.52, 4.78, 5.22, 0.25, '数据概览 · 聚合结果直接来自数据库视图', 8.5, False, RGBColor(0x8F, 0xAF, 0xC3))
# 让截图更融入深色背景
veil = rect(s, 7.52, 1.38, 5.22, ph, fill=None, line=RGBColor(0x2B, 0x5A, 0x74), lw=1.0)

rect(s, ML, 5.86, CW, 0.008, fill=RGBColor(0x27, 0x4A, 0x62))
stats = [
    ('9', '张表', '4 视图 · 5 触发器 · 1 存储过程'),
    ('231,403', '个轨迹点', 'NOAA 2023-06-01 真实 AIS'),
    ('27', '个 REST 接口', '统一响应 · 参数化查询'),
    ('18 / 18', '接口测试', '12 类违规写入全部被拒绝'),
]
x = ML
for i, (num, unit, sub) in enumerate(stats):
    w = 3.02
    rich(s, x, 6.08, w, 0.55, [
        {'runs': [(num, {'size': 21, 'bold': True, 'color': CYAN}), ('  ' + unit, {'size': 9.5, 'color': RGBColor(0xB9, 0xCE, 0xDB)})]},
    ])
    text(s, x, 6.58, w - 0.15, 0.25, sub, 7.8, False, RGBColor(0x74, 0x93, 0xA8))
    if i < 3:
        rect(s, x + w - 0.16, 6.12, 0.006, 0.62, fill=RGBColor(0x27, 0x4A, 0x62))
    x += w
text(s, 11.35, 7.12, 1.35, 0.22, '2026.11.13', 8.5, False, RGBColor(0x5F, 0x7E, 0x93), PP_ALIGN.RIGHT)

s.notes_slide.notes_text_frame.text = (
    '各位老师好，我是计算机科学与技术（国豪）的顾艺，学号 2453343。我的题目是《基于 AIS 数据的船舶轨迹动态监管与港口查询系统》。'
    '中期我给自己定的目标不是把页面做多，而是把“数据库—接口—页面”这条链路真正打通：9 张表落地、23.1 万个真实 AIS 轨迹点入库、27 个接口可用、18 项接口测试全部通过。下面用十页汇报进展。'
)

# ---------------------------------------------------------------- 02 范围
s = new_slide(prs)
header(s, 2, '需求与实现范围', '中期范围：先跑通核心闭环，再补齐外围能力')
rows = [
    ('优先完成', '5 / 5 已完成', GREEN, GREEN_L,
     ['DB01 建表与约束 · DATA01 清洗建档 · DATA02 轨迹导入',
      'ENV01 启动连接 · FUN01 船舶查询']),
    ('核心目标', '已完成', CYAN, CYAN_L,
     ['FUN02 按船舶 + 时间范围查询轨迹',
      '后端排序与分段，前端地图绘制、航速着色']),
    ('建议完成', '4 / 4 已完成', BLUE, BLUE_L,
     ['FUN03 港口泊位 · FUN04 基础统计',
      'TEST01 功能与约束测试 · TEST02 索引性能']),
    ('后续完善', '期末 5 项', GRAY, RGBColor(0xEF, 0xF2, 0xF5),
     ['角色权限 · AIS 实时接入 · 复杂空间查询',
      '并发压测与备份恢复 · 完整演示录像']),
]
y = 1.66
for tag, status, color, bg, lines in rows:
    rect(s, ML, y, 7.35, 1.13, fill=WHITE, line=LINE, radius=0.06, shadow=True)
    rect(s, ML, y, 0.055, 1.13, fill=color)
    b = rect(s, ML + 0.18, y + 0.18, 0.92, 0.30, fill=bg, radius=0.3)
    shape_text(b, tag, 9, True, color)
    rich(s, ML + 1.22, y + 0.20, 5.55, 0.78, [
        {'runs': [(lines[0], {'size': 9.6, 'color': INK})], 'line': 1.2, 'space_after': 2},
        {'runs': [(lines[1], {'size': 9.6, 'color': INK})], 'line': 1.2},
    ])
    text(s, ML + 0.14, y + 0.56, 1.0, 0.36, status, 7.8, True, color, PP_ALIGN.CENTER)
    y += 1.28

# 右侧：验收口径
rect(s, 8.18, 1.66, 4.52, 4.94, fill=NAVY, line=None, radius=0.05, shadow=True)
text(s, 8.46, 1.86, 3.9, 0.28, '验收口径', 10.5, True, CYAN)
rect(s, 8.46, 2.16, 0.55, 0.026, fill=CYAN)
metrics = [
    ('10 / 10', '阶段任务完成', '按需求文档编号逐条核对'),
    ('8 / 8', '工作包交付', '不含 TEST 的 8 个开发包'),
    ('18 / 18', '接口测试通过', '正常 / 异常 / 约束场景'),
    ('12 / 12', '违规写入被拒绝', '触发器 · 外键 · CHECK · 唯一键'),
]
for i, (num, label, note) in enumerate(metrics):
    cx = 8.46 + (i % 2) * 2.03
    cy = 2.42 + (i // 2) * 1.62
    rich(s, cx, cy, 1.9, 0.5, [{'runs': [(num, {'size': 22, 'bold': True, 'color': WHITE})]}])
    text(s, cx, cy + 0.46, 1.9, 0.24, label, 9, True, RGBColor(0xCB, 0xDD, 0xE7))
    text(s, cx, cy + 0.70, 1.9, 0.36, note, 7.5, False, RGBColor(0x7F, 0x9D, 0xB1), line=1.1)
text(s, 8.46, 5.42, 3.95, 0.5, '裁剪原则：先保证数据可追溯、约束真实生效，再完善界面与扩展功能。', 8.2, False, RGBColor(0x8F, 0xAD, 0xBF), line=1.2)
text(s, 8.46, 6.05, 3.95, 0.42, '只填真实运行结果；未完成项单列，不用“基本完成”含混表述。', 7.8, False, RGBColor(0x8F, 0xAD, 0xBF), line=1.2)

s.notes_slide.notes_text_frame.text = (
    '先说明范围。我按需求文档的编号逐条对照：DB01、DATA01、DATA02、ENV01 和 FUN01 是优先项，FUN02 是核心目标，FUN03、FUN04 和两项测试是建议完成项，这 8 个工作包已全部完成。'
    '角色权限、实时接入、空间查询、压测备份留到期末。裁剪原则很简单：先保证数据可追溯、约束真的生效，再谈界面效果。'
)

# ---------------------------------------------------------------- 03 数据
s = new_slide(prs)
header(s, 3, '数据核查与处理', '补齐真实轨迹，建立可追溯的数据账本')


def source_card(x, y, w, label, big, sub, flow, accent):
    rect(s, x, y, w, 1.62, fill=WHITE, line=LINE, radius=0.05, shadow=True)
    rect(s, x, y, 0.05, 1.62, fill=accent)
    text(s, x + 0.2, y + 0.13, w - 0.35, 0.24, label, 8.2, True, accent)
    rich(s, x + 0.2, y + 0.37, w - 0.35, 0.4, [{'runs': [(big, {'size': 17, 'bold': True, 'color': NAVY})]}])
    text(s, x + 0.2, y + 0.78, w - 0.35, 0.24, sub, 8.3, False, GRAY)
    text(s, x + 0.2, y + 1.06, w - 0.35, 0.45, flow, 8.3, False, INK, line=1.15)


source_card(ML, 1.66, 5.95, '静态档案 · Kaggle AIS Dataset (Simplified)', '358,351 行',
            '3,894 个 MMSI · 无时间戳、无经纬度', '→ ais_raw 358,337 行 + 隔离 14 行 → 3,890 条暂定档案', GRAY)
source_card(ML, 3.46, 5.95, '真实轨迹 · NOAA MarineCadastre 2023-06-01（UTC）', '8,808,904 行 / 943 MB',
            '洛杉矶 / 长滩区域抽取 232,282 个点位', '→ 坐标与时间校验、同船同时刻去重 → 231,403 个轨迹点 / 603 艘', CYAN)

pic, pw, ph = picture(s, os.path.join(ROOT, 'screenshots', 'data.png'), 6.82, 1.66, w=5.55)
text(s, 6.82, 5.14, 5.55, 0.22, '数据质量页：批次 SHA-256、问题清单、拒绝行与表规模', 7.8, False, GRAY_L)

rules = [
    ('缺失保留 NULL', '不填 0，不用均值臆造'),
    ('MMSI 原样保留', '14 行非法标识隔离'),
    ('冲突留清单', '79 个 MMSI、94 条'),
    ('重复不擅删', '6,259 条待时间补齐'),
    ('批次 SHA-256', '重复导入 SKIP'),
]
x = ML
for title_, detail in rules:
    rect(s, x, 5.42, 2.28, 0.95, fill=CARD, line=None, radius=0.06)
    rect(s, x, 5.42, 2.28, 0.035, fill=CYAN)
    text(s, x + 0.13, 5.53, 2.02, 0.24, title_, 8.8, True, NAVY)
    text(s, x + 0.13, 5.80, 2.02, 0.34, detail, 7.6, False, GRAY, line=1.15)
    x += 2.44
text(s, ML, 6.52, CW, 0.38,
     '质量账本 1,525 条：重复字段组合 1,425 · 静态冲突 94 · 非法 MMSI 5 · 多源并存 1；每条可回溯到来源文件与行号。',
     8.6, False, GRAY)

s.notes_slide.notes_text_frame.text = (
    '数据是这次最大的前置工作量。原 Kaggle 数据有 35.8 万行，但没有时间戳和经纬度，不能直接生成轨迹。'
    '我补了 NOAA 2023 年 6 月 1 日的真实 AIS 日文件，880 万行、943 MB，按洛杉矶/长滩区域抽取 232,282 个点，校验后入库 231,403 个点。'
    '清洗上坚持三条：缺失保留 NULL 不填零；MMSI 原样保留，14 行非法值隔离；79 个静态冲突和 6,259 条重复字段组合只记录、不擅自删除，因为没有时间就不能判定重复。所有入库都带批次、SHA-256 和来源行号。'
)

# ---------------------------------------------------------------- 04 数据库
s = new_slide(prs)
header(s, 4, '数据库落地', '9 张表 · 4 视图 · 5 触发器，约束真实生效')
picture(s, os.path.join(ROOT, 'docs', 'er_diagram.png'), ML, 1.62, w=8.08)
text(s, ML, 6.55, 8.08, 0.3, 'E-R 图：6 个实体、3 组联系；VesselDock 为 M:N 联系的转换结果', 7.8, False, GRAY_L)

x = 8.98
items = [
    ('规范化', 'Vessel / TrackPoint / Port / Berth / VesselDock / AISRaw 六个模式逐一 3NF 验证；轨迹表不冗余船名，避免传递依赖。'),
    ('完整性', '主键、外键 ON DELETE RESTRICT、唯一键、CHECK、非空全部落地，并在真实数据上验证。'),
    ('触发器', '同泊位时段重叠、同船双泊位、船长超限；泊位状态在同一事务内同步。'),
    ('索引', '唯一复合索引 (MMSI, Ts)：既做时间范围扫描，又保证同船同时刻唯一。'),
]
y = 1.62
for title_, body in items:
    rect(s, x, y + 0.04, 0.035, 0.76, fill=CYAN)
    text(s, x + 0.14, y, 3.3, 0.24, title_, 9.8, True, NAVY)
    text(s, x + 0.14, y + 0.25, 3.42, 0.7, body, 8.1, False, GRAY, line=1.22)
    y += 1.19

rect(s, x, 6.02, 3.55, 0.68, fill=GREEN_L, line=None, radius=0.08)
rich(s, x + 0.16, 6.02, 3.3, 0.68, [
    {'runs': [('12 类', {'size': 15, 'bold': True, 'color': GREEN}),
              ('   违规写入全部被拒绝', {'size': 8.8, 'bold': True, 'color': GREEN})]},
], anchor=MSO_ANCHOR.MIDDLE)

s.notes_slide.notes_text_frame.text = (
    '数据库是这门课的重点。最终落地 9 张表、4 个视图、5 个触发器和 1 个存储过程。'
    '六个业务关系模式逐一做了 3NF 验证，比如轨迹表不冗余船名，避免传递依赖；原始暂存表 AISRaw 刻意保留非规范化字段，只用于追溯。'
    '约束不是写在文档里：主外键、CHECK、唯一键都在真实数据上验证过，12 类违规写入全部被拒绝。'
)

# ---------------------------------------------------------------- 05 架构
s = new_slide(prs)
header(s, 5, '架构与接口', '三层贯通：Vue 3 → Spring Boot → MySQL 8')

layers = [
    ('前端', 'Vue 3.5 + Vite 7 + Element Plus', 'Leaflet 离线瓦片 · ECharts 统计图 · 5 个业务页面', CYAN_L, CYAN_D),
    ('应用', 'Spring Boot 3.3.5 + MyBatis 3.0.3', 'Controller → Service → Mapper；统一响应、全局异常、事务', BLUE_L, BLUE),
    ('数据', 'MySQL 8.0.43（InnoDB / utf8mb4）', '9 张表 · 4 个视图 · 5 个触发器 · 1 个存储过程', RGBColor(0xEE, 0xF2, 0xF5), NAVY2),
]
y = 1.62
for tag, main, sub, bg, accent in layers:
    rect(s, ML, y, CW, 0.98, fill=bg, line=None, radius=0.04)
    rect(s, ML, y, 0.06, 0.98, fill=accent)
    b = rect(s, ML + 0.18, y + 0.31, 0.62, 0.34, fill=accent, radius=0.2)
    shape_text(b, tag, 9, True, WHITE)
    text(s, ML + 1.0, y + 0.15, 5.6, 0.3, main, 11.5, True, INK)
    text(s, ML + 1.0, y + 0.50, 10.6, 0.3, sub, 8.8, False, GRAY)
    y += 1.38

for ay, label in [(2.83, 'HTTP / JSON · 27 个 REST 接口'), (4.21, 'JDBC · HikariCP 连接池')]:
    rect(s, 6.62, ay, 0.014, 0.30, fill=CYAN)
    arrow = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(6.575), Inches(ay + 0.24), Inches(0.13), Inches(0.09))
    arrow.rotation = 180
    arrow.fill.solid(); arrow.fill.fore_color.rgb = CYAN
    arrow.line.fill.background(); arrow.shadow.inherit = False
    text(s, 6.9, ay + 0.02, 4.5, 0.24, label, 8.2, False, CYAN_D)

# 接口分布
text(s, ML, 5.55, 2.0, 0.24, '接口分布 27 个', 9, True, NAVY)
groups = [('船舶', '6'), ('轨迹', '3'), ('港口泊位', '5'), ('停靠', '4'), ('统计', '5'), ('管理', '4')]
x = ML
for name, n in groups:
    b = rect(s, x, 5.86, 1.02, 0.42, fill=WHITE, line=LINE, radius=0.18)
    tf = b.text_frame
    tf.margin_left = tf.margin_right = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = n + ' '; _set_font(r, 10, True, CYAN_D)
    r2 = p.add_run(); r2.text = name; _set_font(r2, 8, False, GRAY)
    x += 1.08

rect(s, 7.55, 5.48, 5.15, 1.32, fill=NAVY, line=None, radius=0.05)
rich(s, 7.72, 5.58, 4.85, 1.12, [
    {'runs': [('{ "code": 0, "message": "OK", "data": { … } }', {'size': 9, 'color': RGBColor(0x9F, 0xE3, 0xEC), 'font': MONO})], 'space_after': 3},
    {'runs': [('400 参数错误    404 不存在    409 业务冲突    500 服务异常', {'size': 8.2, 'color': RGBColor(0xC5, 0xD8, 0xE4)})], 'space_after': 2},
    {'runs': [('查询全部使用 #{} 参数化，无字符串拼接', {'size': 8.2, 'color': RGBColor(0x8F, 0xAD, 0xBF)})]},
])
text(s, ML, 6.55, 6.4, 0.3, '18 项接口测试覆盖正常、空结果、非法参数、重复主键与外键删除限制。', 8.2, False, GRAY)

s.notes_slide.notes_text_frame.text = (
    '架构是标准 B/S 三层：Vue 3 前端、Spring Boot 3 后端、MyBatis 访问 MySQL 8。共 27 个 REST 接口，统一 code、message、data 响应；'
    '查询全部用 #{} 参数化，没有字符串拼接；冲突统一转 409。18 项接口测试覆盖正常、不存在、非法参数、重复主键、外键删除限制等场景，全部通过。'
)

# ---------------------------------------------------------------- 06 船舶
s = new_slide(prs)
header(s, 6, '船舶档案功能', '4,493 条档案：检索、详情与受控维护')
picture(s, os.path.join(ROOT, 'screenshots', 'vessels.png'), ML, 1.62, w=7.4)
drawer = crop_image(os.path.join(ROOT, 'screenshots', 'vessel_detail.png'),
                    os.path.join(ASSET_DIR, 'drawer.png'), (1186, 0, 1600, 840))
picture(s, drawer, 8.2, 1.62, h=4.625)

text(s, 10.66, 1.62, 2.02, 0.24, '4,493', 20, True, NAVY)
text(s, 10.66, 2.06, 2.02, 0.24, '条船舶档案', 8.5, False, GRAY)
text(s, 10.66, 2.62, 2.02, 0.24, '4 维', 20, True, NAVY)
text(s, 10.66, 3.06, 2.02, 0.36, 'MMSI / 船型 / 船名 / 分页', 8.2, False, GRAY, line=1.1)
text(s, 10.66, 3.72, 2.02, 0.24, '409', 20, True, RED)
text(s, 10.66, 4.16, 2.02, 0.48, '删除有轨迹的船：外键拒绝', 8.2, False, GRAY, line=1.1)
text(s, 10.66, 4.90, 2.02, 0.9, '档案来源与质量用标签区分，NOAA 真实船舶优先展示。', 7.8, False, GRAY_L, line=1.2)

text(s, ML, 6.42, CW, 0.34,
     '详情抽屉：来源、质量标签、关联轨迹点数；有轨迹或停靠记录时删除被 FK RESTRICT 拒绝，接口返回 409 并说明原因。',
     9.2, False, GRAY)

s.notes_slide.notes_text_frame.text = (
    '船舶档案支持 MMSI 前缀、船型、船名和分页四个维度，4,493 条档案来自 Kaggle 暂定档案和 NOAA 真实船舶，页面用标签区分来源和质量。'
    '详情抽屉里能看到关联轨迹点数；删除有轨迹的船会被外键拒绝，接口返回 409 并说明原因，这是数据库约束在业务层的体现。'
)

# ---------------------------------------------------------------- 07 轨迹
s = new_slide(prs)
header(s, 7, '轨迹查询功能', '按船 + 时间范围：574 个真实点，4 段路径')
picture(s, os.path.join(ROOT, 'screenshots', 'track_cargo.png'), ML, 1.62, w=8.12)

x = 8.98
stats = [('574', '轨迹点'), ('4', '路径分段'), ('61.43 km', '累计里程'), ('3.09 kn', '平均航速')]
for i, (num, label) in enumerate(stats):
    cx = x + (i % 2) * 1.82
    cy = 1.66 + (i // 2) * 1.16
    text(s, cx, cy, 1.72, 0.42, num, 17, True, CYAN_D)
    text(s, cx, cy + 0.40, 1.72, 0.24, label, 8.3, False, GRAY)

bullets = [
    '后端按 Ts 升序返回，前端地图按航速着色；',
    '30 min / 100 km / 60 kn 分段，避免误画连续航迹；',
    '数据来源 NOAA 2023-06-01 UTC，页面标注“真实 AIS”；',
    '单船全天 1,350 点查询 4.8 ms（有索引）。',
]
y = 4.06
for b_ in bullets:
    rect(s, x, y + 0.09, 0.07, 0.07, fill=CYAN)
    text(s, x + 0.17, y, 3.55, 0.66, b_, 8.4, False, GRAY, line=1.2)
    y += 0.68

text(s, ML, 6.82, 8.12, 0.22, '轨迹来自 track_point 表的 SQL 查询，不是静态图片；点数、里程、航速均由后端按查询结果计算。', 7.8, False, GRAY_L)

s.notes_slide.notes_text_frame.text = (
    '轨迹页面按船舶和时间范围查询，后端按观测时间排序，再按 30 分钟、100 公里、60 节三个阈值分段，避免把信号中断画成连续航迹。'
    '这艘 HORIZON SPIRIT 返回 574 个点、4 段、61.43 公里。折线按航速着色，点位列表能看到每条的 UTC 时间和航速。数据来自 track_point 表的 SQL 查询，不是静态图片。'
)

# ---------------------------------------------------------------- 08 港口与测试
s = new_slide(prs)
header(s, 8, '港口泊位与测试', '靠泊—占用—离港—释放，一致性由数据库保证')
picture(s, os.path.join(ROOT, 'screenshots', 'ports.png'), ML, 1.62, w=6.55)
text(s, ML, 5.86, 6.55, 0.75,
     '停靠事件为 DEMO / 人工登记，页面已标注；AIS 航速为零不能证明船舶停靠某泊位。',
     8.2, False, GRAY, line=1.25)

x = 7.45
text(s, x, 1.62, 3.0, 0.24, '一次完整闭环', 9, True, NAVY)
steps = ['登记靠泊', '查询占用', '登记离港', '查询释放']
sx = x
for i, st in enumerate(steps):
    b = rect(s, sx, 1.90, 1.08, 0.40, fill=CYAN_L if i < 3 else GREEN_L, radius=0.2)
    shape_text(b, st, 8, True, CYAN_D if i < 3 else GREEN)
    if i < 3:
        text(s, sx + 1.09, 1.94, 0.16, 0.24, '›', 12, True, GRAY_L)
    sx += 1.24

evidence = [
    ('12 / 12', '违规写入被数据库拒绝', '触发器 · 外键 · CHECK · 唯一键'),
    ('0 行', '泊位状态与未结束停靠不一致', '触发器在同一事务内同步 berth.Status'),
    ('409', '冲突转为可读提示', 'SIGNAL SQLSTATE 45000 → 业务异常'),
]
y = 2.54
for num, label, note in evidence:
    rich(s, x, y, 5.15, 0.34, [{'runs': [(num, {'size': 13, 'bold': True, 'color': GREEN}), ('   ' + label, {'size': 8.8, 'bold': True, 'color': INK})]}])
    text(s, x, y + 0.30, 5.1, 0.22, note, 7.6, False, GRAY)
    y += 0.68

# 性能对比
text(s, x, 4.62, 5.2, 0.24, '复合索引 (MMSI, Ts) · 231,403 行 · 5 次中位数', 8.2, True, NAVY)
perf = [('4 小时窗口', 89.3, 1.1, '81.4×'), ('全天', 88.9, 4.8, '18.4×')]
y = 4.94
for label, slow, fast, speed in perf:
    text(s, x, y, 1.02, 0.22, label, 7.8, False, GRAY)
    track_x = x + 1.05
    track_w = 2.42
    # 无索引条
    rect(s, track_x, y, track_w, 0.13, fill=RGBColor(0xD8, 0xDF, 0xE5), radius=0.5)
    rect(s, track_x, y, track_w * slow / 90.0, 0.13, fill=RGBColor(0x9A, 0xAB, 0xB8), radius=0.5)
    text(s, track_x + track_w + 0.06, y - 0.02, 0.62, 0.2, f'{slow:.1f}', 7.2, False, GRAY)
    # 有索引条
    rect(s, track_x, y + 0.2, track_w, 0.13, fill=RGBColor(0xDE, 0xF3, 0xF5), radius=0.5)
    rect(s, track_x, y + 0.2, max(track_w * fast / 90.0, 0.035), 0.13, fill=CYAN, radius=0.5)
    text(s, track_x + track_w + 0.06, y + 0.16, 0.62, 0.2, f'{fast:.1f}', 7.2, True, CYAN_D)
    text(s, track_x + track_w + 0.52, y + 0.04, 0.55, 0.24, speed, 9.2, True, GREEN, PP_ALIGN.RIGHT)
    y += 0.72
text(s, x, 6.52, 5.15, 0.24, 'EXPLAIN：Index range scan，扫描 224 行；无索引为 Table scan 231,403 行。', 7.2, False, GRAY_L)

s.notes_slide.notes_text_frame.text = (
    '港口泊位完成了“登记靠泊—查询占用—登记离港—查询释放”的闭环。MySQL 没有排他约束，所以用触发器做时段相交判定：同泊位重叠、同船双泊位、出港早于进港都会被 SIGNAL 拒绝，应用层转成 409。'
    '12 类约束测试全部拒绝，泊位状态与未结束停靠记录 0 行不一致。性能上，(MMSI, Ts) 复合索引把 4 小时查询从 89.3 ms 降到 1.1 ms，约 81 倍。'
)

# ---------------------------------------------------------------- 09 前沿调研
s = new_slide(prs)
header(s, 9, '前沿调研进展', '面向海洋计算的时空数据管理与轨迹查询优化')

rect(s, ML, 1.66, 5.3, 1.62, fill=NAVY, line=None, radius=0.05)
rect(s, ML, 1.66, 0.055, 1.62, fill=CYAN)
rich(s, ML + 0.28, 1.88, 4.82, 1.2, [
    {'runs': [('轨迹查询的瓶颈不在数据量，', {'size': 12.5, 'bold': True, 'color': WHITE})], 'line': 1.35, 'space_after': 2},
    {'runs': [('而在“单船 + 时间范围”的选择性。', {'size': 12.5, 'bold': True, 'color': WHITE})], 'line': 1.35},
])

text(s, ML, 3.48, 1.0, 0.24, '选题', 8.2, True, CYAN_D)
text(s, ML, 3.74, 5.3, 0.62, '海洋时空数据的存储模型、索引结构与查询优化', 10.5, True, INK, line=1.2)
text(s, ML, 4.36, 5.3, 0.52, '个人系统的轨迹表设计、复合索引与分段查询，正是该方向的基础问题。', 8.6, False, GRAY, line=1.25)

rect(s, ML, 5.02, 5.3, 0.85, fill=CARD, line=None, radius=0.05)
text(s, ML + 0.16, 5.10, 5.0, 0.24, '本人分工', 8.2, True, NAVY)
text(s, ML + 0.16, 5.34, 5.0, 0.44, '个人系统独立完成；小组内负责“轨迹数据管理与索引优化”子方向。', 8.2, False, GRAY, line=1.2)

text(s, 6.28, 1.66, 3.0, 0.24, '已读资料 4 篇', 9, True, NAVY)
refs = [
    ('01', 'Spatial-Temporal Data Mining for Ocean Science', 'ACM TKDD 19(7), 2025', '数据来源、任务与评测框架'),
    ('02', 'A Survey on Trajectory Data Management, Analytics, and Learning', 'ACM Computing Surveys 54(2), 2022', '轨迹存储与索引分类'),
    ('03', 'Data Structures and Algorithms for Moving Objects Types', 'Moving Objects Databases, 2005', '移动对象区间语义、分段依据'),
    ('04', 'MySQL 8.0 Reference Manual', 'Oracle 官方文档', '聚簇索引、最左前缀、触发器'),
]
y = 1.98
for no, title_, venue, insight in refs:
    text(s, 6.28, y, 0.38, 0.26, no, 10, True, CYAN)
    text(s, 6.68, y - 0.02, 5.9, 0.28, title_, 8.5, True, INK)
    text(s, 6.68, y + 0.24, 5.9, 0.22, f'{venue} · {insight}', 7.4, False, GRAY)
    rect(s, 6.28, y + 0.60, 6.3, 0.006, fill=LINE)
    y += 0.72

concl = [('81.4×', '复合索引实测加速'), ('3 阈值', '时间 / 距离 / 航速分段'), ('数据质量', '比算法更早决定可用性')]
x = 6.28
for num, label in concl:
    rect(s, x, 5.02, 2.02, 0.92, fill=WHITE, line=LINE, radius=0.06)
    text(s, x + 0.12, 5.10, 1.85, 0.32, num, 13, True, CYAN_D)
    text(s, x + 0.12, 5.44, 1.85, 0.44, label, 7.6, False, GRAY, line=1.12)
    x += 2.12

text(s, 6.28, 6.14, 6.3, 0.5, '认识：时空数据管理正从“存储 + 索引”走向“存储 + 计算 + 学习”，但数据模型与索引仍是前提。', 8.2, False, GRAY, line=1.2)

s.notes_slide.notes_text_frame.text = (
    '前沿调研我选的是“面向海洋计算的时空数据管理与轨迹查询优化”，读了 4 篇资料：ACM TKDD 的海洋时空数据综述、ACM CSUR 的轨迹管理综述、Moving Objects Databases 和 MySQL 官方手册。'
    '最大的体会是三点：复合索引匹配“单船+时间”的选择性；轨迹必须分段；数据质量比算法更早决定系统可用。个人系统正好把这三点都验证了一遍。'
)

# ---------------------------------------------------------------- 10 计划
s = new_slide(prs)
header(s, 10, '问题与后续计划', '中期闭环已成，期末补权限与可靠性')

text(s, ML, 1.62, 2.6, 0.24, '尚未完成（5 项）', 9, True, NAVY)
todo = [
    ('角色权限', '第 11–12 周：user / role / audit 表 + 拦截器'),
    ('AIS 实时接入', '第 13 周：WebSocket 回放模拟推送'),
    ('复杂空间查询', '第 13 周：评估 GEOMETRY + R-Tree'),
    ('并发压测与备份', '第 14 周：JMeter + mysqldump 恢复演练'),
    ('完整演示录像', '第 16 周：按运行指导第 5 章脚本录制'),
]
y = 1.94
for name, plan in todo:
    rect(s, ML, y, 5.85, 0.50, fill=CARD, line=None, radius=0.05)
    text(s, ML + 0.14, y + 0.13, 1.35, 0.24, name, 8.6, True, INK)
    text(s, ML + 1.50, y + 0.13, 4.2, 0.24, plan, 7.8, False, GRAY)
    y += 0.58

text(s, ML, 5.02, 2.6, 0.24, '风险与应对', 9, True, NAVY)
risks = [
    ('数据源单一', '档案与轨迹分源标注，不强行关联'),
    ('演示现场断网', '地图瓦片已离线，截图与录像备份'),
    ('数据量继续增长', '复合索引已验证，期末评估归档'),
]
y = 5.32
for r_, a_ in risks:
    text(s, ML, y, 1.45, 0.22, r_, 8.2, True, ORANGE)
    text(s, ML + 1.48, y, 4.35, 0.22, a_, 8.0, False, GRAY)
    y += 0.36
text(s, ML, 6.46, 5.85, 0.4, '演示环境已就绪：MySQL 3307 + 后端 8080 + 前端 5173，地图瓦片离线；三组件均有一键启动脚本。', 7.6, False, GRAY_L, line=1.2)

# 甘特图
gx, gy = 6.85, 1.66
text(s, gx, gy, 2.6, 0.24, '下一阶段计划', 9, True, NAVY)
weeks = ['11', '12', '13', '14', '15', '16']
col_x = 8.18
col_w = 0.72
for i, wk in enumerate(weeks):
    text(s, col_x + i * col_w, gy + 0.02, col_w, 0.22, wk, 7.2, False, GRAY_L, PP_ALIGN.CENTER)
for i in range(7):
    rect(s, col_x + i * col_w, gy + 0.30, 0.005, 2.95, fill=LINE)

tasks = [
    ('权限与审计', 0, 2, CYAN),
    ('实时回放 / 区域查询', 2, 1, CYAN),
    ('并发压测 / 备份恢复', 3, 1, BLUE),
    ('系统测试与报告', 4, 1, BLUE),
    ('答辩材料与录像', 5, 1, NAVY2),
]
ty = gy + 0.44
for name, start, span, color in tasks:
    text(s, gx, ty + 0.08, 1.28, 0.40, name, 7.6, True, INK, line=1.0)
    rect(s, col_x + start * col_w + 0.05, ty + 0.10, span * col_w - 0.10, 0.30, fill=color, radius=0.4)
    ty += 0.54

rect(s, 6.85, 5.02, 5.85, 1.62, fill=NAVY, line=None, radius=0.05)
text(s, 7.06, 5.14, 3.0, 0.24, '中期结论', 8.5, True, CYAN)
text(s, 7.06, 5.42, 5.45, 1.10,
     '数据库、接口、页面已经贯通，核心流程可演示、结果可复核；期末补齐权限、实时与可靠性，完成 1.0–1.5 万字报告和答辩。',
     10.2, True, WHITE, line=1.3)
text(s, 7.06, 6.22, 5.4, 0.28, '下一步：第 11 周先落 user / role / audit 三张表与登录拦截器。', 8.2, False, RGBColor(0x9C, 0xBC, 0xCE))

s.notes_slide.notes_text_frame.text = (
    '最后是问题和计划。还有 5 项没做：角色权限、实时接入、空间查询、并发压测与备份、完整录像，原因主要是中期优先保核心链路。'
    '风险主要是数据源和演示环境，地图瓦片已经离线化。第 11 到 16 周按权限、实时、性能、测试报告、答辩准备推进。'
    '中期结论是：核心闭环已经跑通，期末补可靠性和安全性。汇报完毕，请老师批评指正。'
)

for idx, slide in enumerate(prs.slides, start=1):
    if idx != 1:
        footer(slide, idx)

out = os.path.join(OUT_DIR, '中期汇报_顾艺_2453343.pptx')
prs.core_properties.author = '顾艺'
prs.core_properties.last_modified_by = '顾艺'
prs.core_properties.title = '基于 AIS 数据的船舶轨迹动态监管与港口查询系统 · 中期汇报'
prs.core_properties.subject = '数据库系统原理课程设计 · 第 10 周中期进度检查'
prs.core_properties.keywords = 'AIS; 船舶轨迹; MySQL; Spring Boot; Vue; 数据库设计'
prs.save(out)
print('saved:', out, 'slides:', len(prs.slides))
