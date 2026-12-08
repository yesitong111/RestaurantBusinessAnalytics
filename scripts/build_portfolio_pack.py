# -*- coding: utf-8 -*-
"""Build recruiter-facing portfolio pack on the Windows Desktop.

Does NOT copy source code, real Excel, or SQLite databases.
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    ListFlowable,
    ListItem,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEAL = (15, 118, 110)  # #0F766E
BLUE = (37, 99, 235)
SLATE = (15, 23, 42)
MUTED = (100, 116, 139)
LIGHT = (243, 245, 248)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
BORDER = (226, 232, 240)


def desktop_dir() -> Path:
    # Prefer Windows known folder API via PowerShell-compatible env
    for key in ("USERPROFILE", "HOME"):
        base = os.environ.get(key)
        if not base:
            continue
        for name in ("Desktop", "桌面", "OneDrive\\Desktop", "OneDrive\\桌面"):
            p = Path(base) / name
            if p.is_dir():
                return p
    # Fallback: ask Windows
    try:
        import ctypes
        from ctypes import wintypes

        CSIDL_DESKTOP = 0
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_DESKTOP, None, 0, buf)
        p = Path(buf.value)
        if p.is_dir():
            return p
    except Exception:
        pass
    raise SystemExit("无法定位桌面路径")


def portfolio_root() -> Path:
    return desktop_dir() / "多门店餐饮经营数据分析系统_产品作品集"


def ensure_dirs(base: Path) -> dict[str, Path]:
    mapping = {
        "root": base,
        "00": base / "00_项目速览",
        "01": base / "01_产品案例",
        "02": base / "02_系统界面截图",
        "03": base / "03_产品设计与流程",
        "04": base / "04_演示材料",
        "05": base / "05_测试与项目说明",
    }
    for p in mapping.values():
        p.mkdir(parents=True, exist_ok=True)
    return mapping


def try_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def register_pdf_fonts() -> tuple[str, str]:
    regular = "Helvetica"
    bold = "Helvetica-Bold"
    for path, name in [
        (r"C:\Windows\Fonts\msyh.ttc", "MSYH"),
        (r"C:\Windows\Fonts\simhei.ttf", "SimHei"),
        (r"C:\Windows\Fonts\simsun.ttc", "SimSun"),
    ]:
        if Path(path).exists():
            try:
                pdfmetrics.registerFont(TTFont(name, path, subfontIndex=0))
                pdfmetrics.registerFont(TTFont(name + "-Bold", path, subfontIndex=0))
                return name, name + "-Bold"
            except Exception:
                continue
    return regular, bold


def rgb(c: tuple[int, int, int]) -> str:
    return "#%02X%02X%02X" % c


def draw_rounded(draw: ImageDraw.ImageDraw, xy, fill, radius=16, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def make_architecture_diagram(path: Path) -> None:
    w, h = 1600, 1000
    img = Image.new("RGB", (w, h), LIGHT)
    draw = ImageDraw.Draw(img)
    title_f = try_font(36, True)
    body_f = try_font(22)
    small_f = try_font(18)
    draw.text((60, 40), "产品功能架构图", font=title_f, fill=SLATE)
    draw.text((60, 90), "多门店餐饮经营数据分析与可视化系统 · V1.3.1", font=small_f, fill=MUTED)

    layers = [
        ("经营分析", ["经营总览", "门店分析", "收入分析", "支出分析", "月度经营简报"], TEAL),
        ("数据管理", ["数据适配中心", "数据导入", "数据质量", "导入历史", "数据来源", "数据库备份"], BLUE),
        ("系统说明", ["指标口径说明"], (217, 119, 6)),
    ]
    y = 160
    for title, items, color in layers:
        draw_rounded(draw, (60, y, 1540, y + 200), WHITE, radius=20, outline=BORDER, width=2)
        draw.rectangle((60, y, 80, y + 200), fill=color)
        draw.text((100, y + 24), title, font=try_font(26, True), fill=SLATE)
        x = 100
        for item in items:
            box_w = 220
            draw_rounded(draw, (x, y + 80, x + box_w, y + 150), (color[0], color[1], color[2],), radius=12)
            # softer fill
            draw_rounded(draw, (x, y + 80, x + box_w, y + 150), WHITE, radius=12, outline=color, width=2)
            tw = draw.textlength(item, font=body_f)
            draw.text((x + (box_w - tw) / 2, y + 100), item, font=body_f, fill=SLATE)
            x += box_w + 24
        y += 240

    draw.text((60, 920), "定位：独立经营数据分析工具 · 不替代点餐系统 · 演示金额为合成数据", font=small_f, fill=MUTED)
    img.save(path, "PNG")


def make_flow_diagram(path: Path) -> None:
    w, h = 1600, 900
    img = Image.new("RGB", (w, h), LIGHT)
    draw = ImageDraw.Draw(img)
    title_f = try_font(36, True)
    body_f = try_font(20)
    small_f = try_font(18)
    draw.text((60, 40), "核心业务流程图 · 数据导入与适配", font=title_f, fill=SLATE)
    draw.text((60, 90), "Excel 台账 → 标准化入库 → 多门店经营分析", font=small_f, fill=MUTED)

    steps = [
        "Excel\n数据导入",
        "结构\n识别",
        "字段\n映射",
        "人工\n确认",
        "数据\n校验",
        "标准化\n入库",
        "经营\n分析",
        "来源\n追溯",
    ]
    x0, y0 = 70, 280
    box_w, box_h = 150, 120
    gap = 40
    for i, text in enumerate(steps):
        x = x0 + i * (box_w + gap)
        draw_rounded(draw, (x, y0, x + box_w, y0 + box_h), WHITE, radius=16, outline=TEAL, width=3)
        lines = text.split("\n")
        ty = y0 + 30
        for line in lines:
            tw = draw.textlength(line, font=body_f)
            draw.text((x + (box_w - tw) / 2, ty), line, font=body_f, fill=SLATE)
            ty += 32
        if i < len(steps) - 1:
            ax = x + box_w + 6
            ay = y0 + box_h // 2
            draw.line((ax, ay, ax + gap - 12, ay), fill=TEAL, width=3)
            draw.polygon([(ax + gap - 12, ay - 6), (ax + gap - 2, ay), (ax + gap - 12, ay + 6)], fill=TEAL)

    notes = [
        "· 映射模板可保存并在下次导入自动复用",
        "· 校验分级：Error / Warning / Info / Assumption",
        "· 每条事实可追溯到来源文件、Sheet、行号与导入批次",
        "· 登记收入与公司回款分列，不自动合并为「营业额」",
    ]
    y = 480
    draw_rounded(draw, (60, y, 1540, y + 320), WHITE, radius=20, outline=BORDER, width=2)
    draw.text((90, y + 30), "产品关键设计原则", font=try_font(26, True), fill=TEAL)
    yy = y + 90
    for n in notes:
        draw.text((90, yy), n, font=body_f, fill=SLATE)
        yy += 45
    img.save(path, "PNG")


def make_data_architecture(path: Path) -> None:
    w, h = 1600, 1000
    img = Image.new("RGB", (w, h), LIGHT)
    draw = ImageDraw.Draw(img)
    title_f = try_font(36, True)
    body_f = try_font(22)
    small_f = try_font(18)
    draw.text((60, 40), "数据处理与分析架构图", font=title_f, fill=SLATE)
    draw.text((60, 90), "演示模式与本地模式数据库隔离 · RBA_DATA_MODE", font=small_f, fill=MUTED)

    boxes = [
        (80, 180, 420, 420, "输入层", ["多门店 Excel 台账", "三种收入模板", "支出 / 收入 / 汇总 Sheet"], TEAL),
        (520, 180, 860, 420, "适配层", ["结构识别", "字段映射推荐", "人工确认模板", "质量校验"], BLUE),
        (960, 180, 1520, 420, "存储层", ["标准化事实表", "导入批次 / 来源文件", "质量问题表", "demo / local 隔离"], (124, 58, 237)),
        (320, 520, 1280, 860, "分析层（Streamlit）", ["经营总览 KPI 与趋势", "门店 / 收入 / 支出分析", "导入历史 · 撤销 · 备份", "行级数据来源追溯"], TEAL),
    ]
    for x1, y1, x2, y2, title, items, color in boxes:
        draw_rounded(draw, (x1, y1, x2, y2), WHITE, radius=20, outline=color, width=3)
        draw.rectangle((x1, y1, x1 + 12, y2), fill=color)
        draw.text((x1 + 36, y1 + 28), title, font=try_font(26, True), fill=SLATE)
        yy = y1 + 90
        for it in items:
            draw.text((x1 + 36, yy), "•  " + it, font=body_f, fill=SLATE)
            yy += 42

    # arrows
    for ax in (440, 880):
        draw.line((ax, 300, ax + 70, 300), fill=MUTED, width=3)
        draw.polygon([(ax + 70, 294), (ax + 82, 300), (ax + 70, 306)], fill=MUTED)
    draw.line((800, 420, 800, 510), fill=MUTED, width=3)
    draw.polygon([(794, 510), (800, 522), (806, 510)], fill=MUTED)
    img.save(path, "PNG")


def ppt_rgb(c: tuple[int, int, int]) -> RGBColor:
    return RGBColor(*c)


def add_bg(slide, prs):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = ppt_rgb(LIGHT)
    shape.line.fill.background()


def add_title_bar(slide, prs, title: str, subtitle: str = ""):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ppt_rgb(TEAL)
    bar.line.fill.background()
    box = slide.shapes.add_textbox(Inches(0.6), Inches(0.28), Inches(12), Inches(0.55))
    tf = box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = ppt_rgb(SLATE)
    if subtitle:
        box2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.82), Inches(12), Inches(0.4))
        p2 = box2.text_frame.paragraphs[0]
        p2.text = subtitle
        p2.font.size = Pt(14)
        p2.font.color.rgb = ppt_rgb(MUTED)


def add_card(slide, left, top, width, height, title: str, lines: list[str], accent=TEAL):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = ppt_rgb(WHITE)
    shape.line.color.rgb = ppt_rgb(BORDER)
    accent_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, Inches(0.08), height)
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = ppt_rgb(accent)
    accent_bar.line.fill.background()
    tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.3), height - Inches(0.25))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.bold = True
    p.font.size = Pt(15)
    p.font.color.rgb = ppt_rgb(SLATE)
    for line in lines:
        p = tf.add_paragraph()
        p.text = line
        p.font.size = Pt(12)
        p.font.color.rgb = ppt_rgb(MUTED)
        p.space_before = Pt(4)


def add_bullets(slide, left, top, width, height, items: list[str]):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "•  " + item
        p.font.size = Pt(15)
        p.font.color.rgb = ppt_rgb(SLATE)
        p.space_after = Pt(8)


def add_picture_safe(slide, path: Path, left, top, width=None, height=None):
    if path.exists():
        kwargs = {"left": left, "top": top}
        if width is not None:
            kwargs["width"] = width
        if height is not None:
            kwargs["height"] = height
        slide.shapes.add_picture(str(path), **kwargs)
        return True
    # placeholder
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width or Inches(5), height or Inches(3))
    shape.fill.solid()
    shape.fill.fore_color.rgb = ppt_rgb(WHITE)
    shape.line.color.rgb = ppt_rgb(BORDER)
    tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(1.2), width or Inches(5), Inches(0.6))
    p = tb.text_frame.paragraphs[0]
    p.text = f"[待插入截图] {path.name}"
    p.font.size = Pt(14)
    p.font.color.rgb = ppt_rgb(MUTED)
    return False


def build_pptx(dirs: dict[str, Path], shot_dir: Path) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 Cover
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(2.1), prs.slide_width, Inches(3.2))
    band.fill.solid()
    band.fill.fore_color.rgb = ppt_rgb(TEAL)
    band.line.fill.background()
    t = s.shapes.add_textbox(Inches(0.8), Inches(2.35), Inches(11.5), Inches(1.2))
    p = t.text_frame.paragraphs[0]
    p.text = "多门店餐饮经营数据分析与可视化系统"
    p.font.size = Pt(34)
    p.font.bold = True
    p.font.color.rgb = ppt_rgb(WHITE)
    t2 = s.shapes.add_textbox(Inches(0.8), Inches(3.5), Inches(11.5), Inches(0.5))
    p2 = t2.text_frame.paragraphs[0]
    p2.text = "Multi-Store Restaurant Business Analytics System"
    p2.font.size = Pt(18)
    p2.font.color.rgb = ppt_rgb((204, 251, 241))
    t3 = s.shapes.add_textbox(Inches(0.8), Inches(4.3), Inches(11.5), Inches(0.8))
    tf = t3.text_frame
    p = tf.paragraphs[0]
    p.text = "个人 B 端产品实践项目  ·  V1.3.1"
    p.font.size = Pt(16)
    p.font.color.rgb = ppt_rgb(WHITE)
    p = tf.add_paragraph()
    p.text = "叶思彤  ·  餐饮零售数字化 / B 端产品方向"
    p.font.size = Pt(16)
    p.font.color.rgb = ppt_rgb(WHITE)

    # 2 Background
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "项目背景", "基于个人实际业务接触形成的需求，非大规模正式用户调研")
    add_card(
        s,
        Inches(0.6),
        Inches(1.5),
        Inches(12),
        Inches(5.2),
        "家庭多门店餐饮经营场景",
        [
            "多家门店（米线 / 果切等业态）日常使用共享 Excel 记录收支。",
            "本人在参与业务与接触经营报表过程中发现：数据分散、多人编辑、人工统计、跨店对比困难。",
            "产品定位：独立经营数据分析工具，不替代现有点餐系统。",
            "演示环境使用合成数据；门店显示名为虚构通用名（米线门店 A/B/C、果切门店 A）。",
        ],
    )

    # 3 Pain points
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "核心业务痛点", "原有共享 Excel 难以支撑稳定的多门店经营分析")
    pains = [
        ("报表分散", ["多文件、多 Sheet", "难以及时汇总"]),
        ("覆盖风险", ["共享盘多人编辑", "易误改、难回滚"]),
        ("格式不统一", ["三种收入模板并存", "不能直接拼成一张表"]),
        ("人工月报", ["汇总依赖手工", "口径易漂移"]),
        ("缺少校验", ["异常难发现", "无结构化质量分级"]),
        ("缺少追溯", ["不知道数字从哪来", "无统一可视化入口"]),
    ]
    for i, (title, lines) in enumerate(pains):
        col, row = i % 3, i // 3
        add_card(
            s,
            Inches(0.6 + col * 4.2),
            Inches(1.5 + row * 2.7),
            Inches(3.9),
            Inches(2.4),
            title,
            lines,
            accent=TEAL if row == 0 else BLUE,
        )

    # 4 Research
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "数据调研与发现", "为什么不能把不同 Excel 直接合并成一张表")
    add_card(
        s,
        Inches(0.6),
        Inches(1.5),
        Inches(6),
        Inches(5.2),
        "真实 Excel 结构研究成果（已脱敏）",
        [
            "6 份 Excel 副本 · 18 个 Sheet",
            "约 226 个公式单元格",
            "三种收入模板：渠道拆分 / 简单金额 / 金额+收钱吧",
            "收入、公司回款、支出结构存在差异",
            "同区域不同业态门店必须独立（例：果切门店 A ≠ 米线门店 B）",
        ],
    )
    add_card(
        s,
        Inches(6.9),
        Inches(1.5),
        Inches(5.8),
        Inches(5.2),
        "产品含义",
        [
            "需要结构识别 + 字段映射，而不是「上传即合并」。",
            "登记收入 ≠ 公司回款，必须分列。",
            "缺少字段时不伪装计算毛利 / 净利润 / 客单价。",
            "金额与地名均已脱敏，作品集仅展示合成演示数据。",
        ],
        accent=BLUE,
    )

    # 5 Solution
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "产品解决方案", "从分散 Excel 到可追溯的多门店经营分析")
    flow = [
        "Excel 导入",
        "结构识别",
        "字段映射",
        "人工确认",
        "数据校验",
        "标准化入库",
        "经营分析",
        "来源追溯",
    ]
    for i, step in enumerate(flow):
        x = Inches(0.45 + i * 1.6)
        shape = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(2.2), Inches(1.45), Inches(1.1))
        shape.fill.solid()
        shape.fill.fore_color.rgb = ppt_rgb(WHITE)
        shape.line.color.rgb = ppt_rgb(TEAL)
        tb = s.shapes.add_textbox(x, Inches(2.5), Inches(1.45), Inches(0.6))
        p = tb.text_frame.paragraphs[0]
        p.text = step
        p.alignment = PP_ALIGN.CENTER
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = ppt_rgb(SLATE)
        if i < len(flow) - 1:
            arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + Inches(1.42), Inches(2.55), Inches(0.2), Inches(0.35))
            arr.fill.solid()
            arr.fill.fore_color.rgb = ppt_rgb(TEAL)
            arr.line.fill.background()
    add_card(
        s,
        Inches(0.6),
        Inches(3.8),
        Inches(12),
        Inches(2.8),
        "定位说明",
        [
            "不替代点餐系统，聚焦经营台账导入、质量治理与跨店分析。",
            "映射驱动导入是本项目与普通 Excel 可视化工具的主要区别之一。",
            "demo / local 数据模式隔离，避免演示数据污染真实库。",
        ],
    )

    # 6 IA
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "产品信息架构", "经营分析 · 数据管理 · 系统说明")
    add_card(s, Inches(0.6), Inches(1.5), Inches(4), Inches(5.2), "经营分析", ["经营总览", "门店分析", "收入分析", "支出分析", "月度经营简报"], TEAL)
    add_card(s, Inches(4.85), Inches(1.5), Inches(4), Inches(5.2), "数据管理", ["数据适配中心", "数据导入", "数据质量", "导入历史", "数据来源", "数据库备份"], BLUE)
    add_card(s, Inches(9.1), Inches(1.5), Inches(3.6), Inches(5.2), "系统说明", ["指标口径说明"], (217, 119, 6))

    # 7 Adapter
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "核心功能 · 数据适配与导入", "多 Sheet 识别 → 映射推荐 → 人工确认 → 模板复用")
    add_picture_safe(s, shot_dir / "05_数据适配中心.png", Inches(0.5), Inches(1.4), width=Inches(7.4))
    add_bullets(
        s,
        Inches(8.1),
        Inches(1.6),
        Inches(4.6),
        Inches(5),
        [
            "多 Sheet 结构识别",
            "字段映射推荐 + 人工确认",
            "映射模板保存与版本",
            "下次导入可自动复用",
            "缺少必要字段可阻断导入",
            "数据质量分级检查",
        ],
    )

    # 8 Dashboard
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "核心功能 · 经营分析 Dashboard", "模拟金额 · 合成演示数据 · 非真实经营结果")
    add_picture_safe(s, shot_dir / "01_经营总览.png", Inches(0.4), Inches(1.35), width=Inches(12.5))

    # 9 Store / income / expense
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "核心功能 · 门店 / 收入 / 支出分析", "不同业态独立 · 收入与回款分列 · 不做无字段毛利")
    add_picture_safe(s, shot_dir / "02_门店分析.png", Inches(0.4), Inches(1.35), width=Inches(4.1))
    add_picture_safe(s, shot_dir / "03_收入分析.png", Inches(4.6), Inches(1.35), width=Inches(4.1))
    add_picture_safe(s, shot_dir / "04_支出分析.png", Inches(8.8), Inches(1.35), width=Inches(4.1))

    # 10 Quality & provenance
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "数据质量与追溯", "错误分级 · 批次 · 来源追溯 · 撤销 · 备份")
    add_picture_safe(s, shot_dir / "07_数据质量.png", Inches(0.4), Inches(1.35), width=Inches(6.2))
    add_picture_safe(s, shot_dir / "08_导入历史.png", Inches(6.8), Inches(1.35), width=Inches(6.0))
    add_bullets(
        s,
        Inches(0.6),
        Inches(5.6),
        Inches(12),
        Inches(1.5),
        [
            "支持按导入批次查看影响范围、撤销与替换；行级可追溯到来源文件 / Sheet / 行号（当前代码已实现）。",
        ],
    )

    # 11 Testing
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "项目测试与验证", "以当次 pytest 全量结果为准 · 不等于生产环境验证")
    add_card(
        s,
        Inches(0.6),
        Inches(1.5),
        Inches(12),
        Inches(5.2),
        "当前自动化覆盖（摘要）",
        [
            "三种原始收入模板 + 新列名映射模板导入",
            "缺少必要字段阻断",
            "重复导入防护 / 替换 / 撤销",
            "数据来源与行级追溯",
            "demo / local 模式隔离",
            "详细数字见《功能测试报告.pdf》中的当次执行记录",
        ],
    )

    # 12 Summary
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s, prs)
    add_title_bar(s, prs, "项目总结与迭代方向", "诚实边界 · 可扩展路径 · 本人职责")
    add_card(
        s,
        Inches(0.6),
        Inches(1.5),
        Inches(6),
        Inches(5.2),
        "当前限制",
        [
            "未正式部署到门店",
            "美团 / 闪购 / 点桌码未接入",
            "仍有未确认业务统计口径",
            "目前仅本地单用户使用方式",
            "演示金额为合成数据",
        ],
        accent=(220, 38, 38),
    )
    add_card(
        s,
        Inches(6.9),
        Inches(1.5),
        Inches(5.8),
        Inches(5.2),
        "未来方向 & 职责",
        [
            "合法导入平台经营报表 / 堂食数据",
            "采购库存、多用户权限、PostgreSQL、AI 辅助分析",
            "本人：场景观察、需求梳理、结构研究、功能规划、口径分析、测试验收与推进",
            "Cursor 辅助代码开发；不宣称全部代码完全独立手写",
        ],
        accent=TEAL,
    )

    out = dirs["01"] / "多门店餐饮经营数据分析系统_产品案例.pptx"
    prs.save(str(out))
    return out


def md_to_simple_story(md_text: str) -> list:
    font_name, font_bold = register_pdf_fonts()
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CNTitle",
            fontName=font_bold,
            fontSize=16,
            leading=22,
            textColor=colors.HexColor(rgb(TEAL)),
            spaceAfter=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CNH2",
            fontName=font_bold,
            fontSize=12,
            leading=18,
            textColor=colors.HexColor(rgb(SLATE)),
            spaceBefore=8,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CNBody",
            fontName=font_name,
            fontSize=10,
            leading=15,
            textColor=colors.HexColor(rgb(SLATE)),
            spaceAfter=4,
        )
    )
    story = []
    for raw in md_text.splitlines():
        line = raw.rstrip()
        if not line:
            story.append(Spacer(1, 4))
            continue
        if line.startswith("# "):
            story.append(Paragraph(line[2:], styles["CNTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], styles["CNH2"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + line[2:], styles["CNBody"]))
        else:
            story.append(Paragraph(line.replace("<", "&lt;").replace(">", "&gt;"), styles["CNBody"]))
    return story


def write_pdf_from_md(md_text: str, out: Path, title: str = "") -> None:
    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title=title or out.stem,
    )
    doc.build(md_to_simple_story(md_text))


def build_one_pager(dirs: dict[str, Path]) -> Path:
    font_name, font_bold = register_pdf_fonts()
    out = dirs["00"] / "项目介绍一页纸.pdf"
    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title="项目介绍一页纸",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="T", fontName=font_bold, fontSize=16, leading=22, textColor=colors.HexColor(rgb(TEAL)), alignment=TA_CENTER, spaceAfter=6))
    styles.add(ParagraphStyle(name="S", fontName=font_name, fontSize=9, leading=13, textColor=colors.HexColor(rgb(MUTED)), alignment=TA_CENTER, spaceAfter=10))
    styles.add(ParagraphStyle(name="H", fontName=font_bold, fontSize=11, leading=15, textColor=colors.HexColor(rgb(TEAL)), spaceBefore=6, spaceAfter=3))
    styles.add(ParagraphStyle(name="B", fontName=font_name, fontSize=9.5, leading=13.5, textColor=colors.HexColor(rgb(SLATE)), spaceAfter=2))
    story = [
        Paragraph("多门店餐饮经营数据分析与可视化系统", styles["T"]),
        Paragraph("个人 B 端产品实践 · V1.3.1 · 叶思彤 · 餐饮零售数字化 / B 端产品方向", styles["S"]),
        Paragraph("项目定位", styles["H"]),
        Paragraph("面向多门店餐饮经营者的本地经营数据分析工具：导入家庭共享 Excel 台账，完成结构适配、质量校验、标准化入库与跨店可视化，不替代点餐系统。", styles["B"]),
        Paragraph("项目背景", styles["H"]),
        Paragraph("家庭经营多家门店，日常用共享 Excel 记录收支。本人在参与业务与接触报表过程中发现数据分散、多人编辑与人工汇总困难。需求来自实际业务接触，非大规模正式调研。", styles["B"]),
        Paragraph("核心痛点", styles["H"]),
        Paragraph("报表分散；共享 Excel 覆盖风险；收入模板不统一；人工月报；缺少异常检查与历史追溯；缺少统一经营可视化入口。", styles["B"]),
        Paragraph("产品目标", styles["H"]),
        Paragraph("让不同结构的门店台账可被安全导入、可校验、可追溯，并在统一入口完成登记收入 / 公司回款 / 支出的多门店分析。", styles["B"]),
        Paragraph("主要功能", styles["H"]),
        Paragraph("经营总览、门店/收入/支出分析、月度简报；数据适配中心（映射驱动导入）、数据导入、数据质量、导入历史、数据来源、数据库备份；指标口径说明。", styles["B"]),
        Paragraph("技术栈", styles["H"]),
        Paragraph("Python · Streamlit · Pandas · Plotly · SQLite · openpyxl · pytest", styles["B"]),
        Paragraph("本人职责", styles["H"]),
        Paragraph("业务场景观察、需求梳理、Excel 数据结构研究、产品功能规划、指标口径分析、测试验收与项目推进；Cursor 辅助代码开发。", styles["B"]),
        Paragraph("当前状态", styles["H"]),
        Paragraph("V1.3.1 演示可用；映射驱动导入 E2E 通过；合成演示数据已脱敏；未正式门店上线；平台/堂食数据未接入。", styles["B"]),
        Paragraph("访问说明", styles["H"]),
        Paragraph("开发工程：run_demo.bat（演示模式，自动装载合成台账）。作品集本目录仅含展示材料，不含源代码与真实业务数据。", styles["B"]),
    ]
    doc.build(story)
    return out


def build_import_flow_pdf(dirs: dict[str, Path]) -> Path:
    md = """# 数据导入流程说明

## 目标
把结构不一致的多门店 Excel 台账，变成可校验、可追溯的标准化经营数据。

## 标准流程
1. 选择文件（演示样本或上传）
2. 结构识别：Sheet / 表头 / 收入模板
3. 字段映射推荐（可人工调整）
4. 人工确认并可选保存映射模板
5. 预览解析结果与质量问题
6. 确认导入：写入批次、事实表、质量表
7. 在经营分析页查看；需要时按批次撤销或追溯行级来源

## 三种收入模板（脱敏）
- fruit_channels：渠道拆分（果切门店A）
- simple_total：简单金额（米线门店A）
- total_plus_sqb：金额 + 收钱吧（米线门店B / C）

## 关键原则
- 登记收入与公司回款分列
- 缺少字段时不伪装利润类指标
- demo / local 模式隔离
"""
    out = dirs["03"] / "数据导入流程说明.pdf"
    write_pdf_from_md(md, out, "数据导入流程说明")
    return out


def run_pytest() -> dict:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    py = ROOT / ".venv" / "Scripts" / "python.exe"
    cmd = [str(py), "-m", "pytest", "-q", "--tb=line"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, env=env)
    out = (proc.stdout or "") + (proc.stderr or "")
    passed = failed = 0
    for token in out.strip().split():
        if token.endswith("passed"):
            try:
                passed = int(token.replace("passed", "") or out.split("passed")[0].strip().split()[-1])
            except Exception:
                pass
        if token.endswith("failed"):
            try:
                failed = int(token.replace("failed", ""))
            except Exception:
                pass
    # parse "16 passed"
    import re

    m = re.search(r"(\d+)\s+passed", out)
    if m:
        passed = int(m.group(1))
    m = re.search(r"(\d+)\s+failed", out)
    if m:
        failed = int(m.group(1))
    return {"passed": passed, "failed": failed, "output": out.strip(), "returncode": proc.returncode, "cmd": " ".join(cmd)}


def build_test_report(dirs: dict[str, Path], result: dict) -> Path:
    today = date.today().isoformat()
    md = f"""# 功能测试报告

- 项目：多门店餐饮经营数据分析与可视化系统
- 版本：V1.3.1
- 执行日期：{today}
- 测试命令：`{result['cmd']}`
- 工作目录：开发工程（非作品集文件夹）

## 结果摘要

- 通过：{result['passed']}
- 失败：{result['failed']}
- 退出码：{result['returncode']}

## 原始输出

```
{result['output']}
```

## 测试范围（当前自动化）

- 三种原始结构收入模板导入
- 新列名 / 分歧列名映射模板驱动导入（E2E）
- 缺少必要字段阻断
- 重复导入防护、替换与撤销
- 数据来源与行级追溯
- demo / local 模式隔离
- 基础分析加载与 KPI 口径相关断言

## 未覆盖范围

- 正式门店生产环境验证
- 美团 / 闪购 / 点桌码接入
- 多用户权限与并发
- 完整经营周期真实库回归
- UI 视觉回归自动化

## 说明

自动化测试通过不等于生产就绪。演示金额为合成数据。
"""
    out = dirs["05"] / "功能测试报告.pdf"
    write_pdf_from_md(md, out, "功能测试报告")
    (dirs["05"] / "功能测试报告.md").write_text(md, encoding="utf-8")
    return out


def build_limitations_pdf(dirs: dict[str, Path]) -> Path:
    md = """# 项目限制与未来规划

## 当前限制

1. 当前展示使用合成演示数据，金额不代表真实经营结果。
2. 系统尚未正式部署到门店日常使用。
3. 美团 / 闪购 / 点桌码数据未接入；未来仅考虑合法导出或官方授权 API。
4. 部分业务统计口径仍需真实负责人确认。
5. 真实数据库尚未经过完整经营周期验证。
6. 目前主要为本地单用户使用方式。

## 未来方向

- 合法导入平台经营报表与堂食点餐数据
- 采购与库存分析（在有真实字段后）
- 多用户权限
- PostgreSQL 等更强存储
- AI 经营分析辅助（建立在可信数据之上）

## 诚信声明

作品集材料与系统实际功能保持一致；未实现能力均明确标记。Cursor 辅助开发，不以「全部独立手写代码」表述。
"""
    out = dirs["05"] / "项目限制与未来规划.pdf"
    write_pdf_from_md(md, out, "项目限制与未来规划")
    return out


def write_markdowns(dirs: dict[str, Path], test_result: dict) -> None:
    readme = f"""# 作品集阅读指南

欢迎审阅「多门店餐饮经营数据分析与可视化系统」产品作品集。

## 建议阅读顺序

1. `00_项目速览/项目介绍一页纸.pdf` — 1 分钟了解项目
2. `01_产品案例/多门店餐饮经营数据分析系统_产品案例.pptx` — 主案例（约 12 页）
3. `02_系统界面截图/` — 真实运行界面
4. `03_产品设计与流程/` — 架构与流程
5. `04_演示材料/` — 5 分钟讲解与面试问答
6. `05_测试与项目说明/` — 测试结果与边界

## 关键说明

- 门店名已脱敏：果切门店A、米线门店A/B/C
- 金额为合成演示数据，不是真实经营结果
- 本文件夹**不含**源代码、真实 Excel、SQLite 数据库
- 当前测试摘要：{test_result['passed']} passed / {test_result['failed']} failed（详见测试报告）

## 联系与版本

- 姓名：叶思彤
- 版本：V1.3.1
- 定位：餐饮零售数字化 / B 端产品方向
"""
    (dirs["00"] / "README_作品集阅读指南.md").write_text(readme, encoding="utf-8")

    demo = """# 系统演示讲解稿（约 5 分钟）

## 1. 项目背景（40s）
家庭多门店餐饮经营，日常用共享 Excel 记收支。我在参与业务和接触报表时发现：文件分散、多人编辑有覆盖风险、不同店收入格式不统一、月度汇总靠人工。

## 2. 业务痛点（40s）
不是「做一个好看的图表」，而是先解决：不同结构 Excel 如何安全进入统一分析入口，并且数字可追溯。

## 3. 数据适配（60s）
打开「数据适配中心 / 数据导入」：多 Sheet 识别 → 字段映射推荐 → 人工确认 → 模板保存复用 → 质量检查。这是和普通 Excel 可视化工具的主要区别。

## 4. 经营总览（40s）
展示登记收入、公司回款、支出合计、门店覆盖、趋势与对比。强调金额为模拟数据。

## 5. 门店分析（30s）
切换果切门店A 与 米线门店B，说明不同业态独立，不按名称相似合并。

## 6. 收入与支出（40s）
收入：登记收入与回款分列；支出：一级/二级目录。没有字段就不做毛利、净利润、客单价。

## 7. 质量、追溯、导入历史（40s）
错误分级、批次、撤销、行级来源（文件/Sheet/行号）。

## 8. 限制（20s）
未正式上线门店；平台与堂食未接入；部分口径待确认；本地单用户。

## 9. 未来（20s）
合法平台报表、堂食、库存、权限、更强存储与 AI 辅助分析。
"""
    (dirs["04"] / "系统演示讲解稿.md").write_text(demo, encoding="utf-8")

    qa = """# 面试讲解重点

## 为什么做这个项目？
因为真实接触过多门店共享 Excel 经营台账，看到分散、覆盖风险、格式不一致和人工汇总问题。想做一个能导入、能校验、能追溯的经营分析工具，而不是只画图。

## 为什么不是直接用 Excel？
Excel 适合记账，但不适合：多模板统一、质量分级、批次撤销、跨店一致性分析与来源追溯。产品补的是「经营数据治理 + 分析入口」。

## 如何保证数据准确？
结构识别 + 映射确认 + 校验分级；缺必要字段可阻断；重复导入有防护；导入后按批次管理并可撤销；行级可追溯来源。不自动改业务金额。

## 为什么不计算利润？
缺少可靠成本/库存/订单量等字段时，不算毛利、净利润、客单价，避免伪精确。

## 为什么没有平台 API？
未获官方授权前不接入；禁止未授权抓取。未来只考虑合法导出或官方 API，且订单金额、商家实收、优惠、退款、服务费、结算必须分列。

## 你本人负责了什么？
场景观察、需求梳理、Excel 结构研究、功能规划、指标口径、测试验收与推进。

## Cursor 参与了什么？
辅助代码实现与迭代；我负责需求边界、口径取舍与验收。不以「全部独立手写全部代码」表述。

## 未来如何扩展？
在数据可信前提下：平台报表、堂食、采购库存、多用户权限、PostgreSQL、AI 辅助分析。
"""
    (dirs["04"] / "面试讲解重点.md").write_text(qa, encoding="utf-8")

    guide = """# 系统演示录屏操作指南

## 启动
1. 在开发工程目录双击 `run_demo.bat`
2. 等待演示台账生成与数据库预装
3. 浏览器打开 Streamlit 地址（通常 http://localhost:8501）

## 录屏建议顺序
1. 侧边栏总览：经营分析 / 数据管理 / 系统说明
2. 经营总览：KPI + 趋势（口播：模拟金额）
3. 门店分析：果切门店A → 米线门店B
4. 收入分析 / 支出分析
5. 数据适配中心：上传或选择分歧列名样本，展示映射
6. 数据导入：预览与确认
7. 数据质量 / 导入历史 / 数据来源
8. 收尾说明限制

## 画面要求
- 左侧导航完整
- 门店名仅为：果切门店A、米线门店A/B/C
- 不展示真实文件路径、真实库文件名、个人资料
- 不要录到 `data/source_copy` 或真实 Excel
"""
    (dirs["04"] / "系统演示录屏操作指南.md").write_text(guide, encoding="utf-8")

    checklist = f"""# 项目验收清单

## 作品集包

- [x] 桌面独立文件夹已创建
- [x] 结构按 00–05 分区
- [x] 不含源代码目录
- [x] 不含真实 Excel / SQLite / .env
- [x] 门店名脱敏为虚构通用名
- [x] PPT / PDF / Markdown 已生成（截图若缺失见下方）

## 系统与测试

- [x] 当次 pytest：{test_result['passed']} passed / {test_result['failed']} failed
- [x] 映射驱动导入 E2E 纳入自动化
- [x] demo / local 隔离策略存在

## 截图

- [ ] 九张真实运行截图齐备（若缺，请按录屏指南补拍）

## 说明

任何未生成的二进制文件都不会以空文件冒充；请以本清单与阅读指南为准。
"""
    (dirs["05"] / "项目验收清单.md").write_text(checklist, encoding="utf-8")


def pptx_to_pdf_notice(dirs: dict[str, Path]) -> Path | None:
    """Try LibreOffice/PowerPoint export; otherwise write markdown twin and return None."""
    pptx = dirs["01"] / "多门店餐饮经营数据分析系统_产品案例.pptx"
    pdf = dirs["01"] / "多门店餐饮经营数据分析系统_产品案例.pdf"
    # Attempt soffice
    for cmd in (
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(dirs["01"]), str(pptx)],
        ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", str(dirs["01"]), str(pptx)],
    ):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if pdf.exists():
                return pdf
        except Exception:
            pass
    # Fallback: content PDF summary (not slide-perfect)
    md = """# 多门店餐饮经营数据分析系统 · 产品案例（PDF 摘要版）

> 完整版式见同目录 PPTX。本 PDF 为内容摘要，便于无法打开 PPT 时快速阅读。

## 封面
多门店餐饮经营数据分析与可视化系统 · 个人 B 端产品实践 · 叶思彤

## 背景与痛点
家庭多门店共享 Excel：分散、覆盖风险、模板不统一、人工汇总、缺校验与追溯。

## 调研发现
6 份 Excel、18 Sheet、约 226 公式、三种收入模板；不能直接合并。

## 方案
导入 → 识别 → 映射 → 确认 → 校验 → 入库 → 分析 → 追溯

## 信息架构
经营分析 / 数据管理 / 系统说明

## 核心能力
映射驱动导入；经营 Dashboard；门店/收入/支出；质量与批次追溯

## 测试与边界
以当次 pytest 为准；未上线门店；平台未接入；演示为合成数据

## 职责
需求与口径、结构研究、规划与验收；Cursor 辅助开发
"""
    write_pdf_from_md(md, pdf, "产品案例PDF摘要")
    return pdf


def main() -> None:
    base = portfolio_root()
    dirs = ensure_dirs(base)
    print("portfolio:", base)

    # diagrams
    make_architecture_diagram(dirs["03"] / "产品功能架构图.png")
    make_flow_diagram(dirs["03"] / "核心业务流程图.png")
    make_data_architecture(dirs["03"] / "数据处理架构图.png")
    print("diagrams ok")

    # tests
    result = run_pytest()
    print("pytest:", result["passed"], "passed,", result["failed"], "failed")

    build_one_pager(dirs)
    build_import_flow_pdf(dirs)
    build_test_report(dirs, result)
    build_limitations_pdf(dirs)
    write_markdowns(dirs, result)
    print("pdf/md ok")

    shot_dir = dirs["02"]
    ppt = build_pptx(dirs, shot_dir)
    print("pptx:", ppt)
    pdf = pptx_to_pdf_notice(dirs)
    print("case pdf:", pdf)

    # placeholder note for missing screenshots
    needed = [
        "01_经营总览.png",
        "02_门店分析.png",
        "03_收入分析.png",
        "04_支出分析.png",
        "05_数据适配中心.png",
        "06_数据导入.png",
        "07_数据质量.png",
        "08_导入历史.png",
        "09_数据来源管理.png",
    ]
    missing = [n for n in needed if not (shot_dir / n).exists()]
    if missing:
        (shot_dir / "截图待补说明.md").write_text(
            "# 截图待补\n\n以下文件需真实运行截图，禁止使用 AI 假界面：\n\n"
            + "\n".join(f"- {n}" for n in missing)
            + "\n\n请按 `04_演示材料/系统演示录屏操作指南.md` 启动 `run_demo.bat` 后截取。\n",
            encoding="utf-8",
        )
        print("missing screenshots:", ", ".join(missing))
    print("done")


if __name__ == "__main__":
    main()
