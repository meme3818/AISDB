"""Shared helpers for building the course-project DOCX deliverables."""
import os
import subprocess

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from db_config import mysql_env, mysql_exe

MYSQL = mysql_exe()
DB_ENV = mysql_env()

BODY_FONT_CN = '宋体'
HEAD_FONT_CN = '微软雅黑'
BODY_FONT_EN = 'Times New Roman'
ACCENT = RGBColor(0x1F, 0x4E, 0x79)


def set_run_font(run, size=10.5, bold=False, color=None, cn=BODY_FONT_CN, en=BODY_FONT_EN):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), cn)
    rfonts.set(qn('w:ascii'), en)
    rfonts.set(qn('w:hAnsi'), en)
    if color is not None:
        run.font.color.rgb = color
    return run


def new_document(title=''):
    doc = Document()
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)

    style = doc.styles['Normal']
    style.font.name = BODY_FONT_EN
    style.font.size = Pt(10.5)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), BODY_FONT_CN)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.space_after = Pt(3)

    for name, size in [('Heading 1', 16), ('Heading 2', 13), ('Heading 3', 11.5)]:
        st = doc.styles[name]
        st.font.name = HEAD_FONT_CN
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = ACCENT
        st.element.rPr.rFonts.set(qn('w:eastAsia'), HEAD_FONT_CN)
        st.paragraph_format.space_before = Pt(12 if name == 'Heading 1' else 8)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.25
    return doc


def h1(doc, text):
    p = doc.add_heading(text, level=1)
    if text[:1].isdigit():
        pass
    return p


def h2(doc, text):
    return doc.add_heading(text, level=2)


def h3(doc, text):
    return doc.add_heading(text, level=3)


def p(doc, text, indent=True, size=10.5, bold=False, color=None, align=None, space_after=3, line=1.5):
    par = doc.add_paragraph()
    par.paragraph_format.line_spacing = line
    par.paragraph_format.space_after = Pt(space_after)
    if indent:
        par.paragraph_format.first_line_indent = Pt(size * 2)
    if align == 'center':
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'right':
        par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = par.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    return par


def bullet(doc, text, size=10.5, level=0):
    par = doc.add_paragraph(style='List Bullet')
    par.paragraph_format.left_indent = Cm(0.74 + level * 0.5)
    par.paragraph_format.line_spacing = 1.4
    par.paragraph_format.space_after = Pt(2)
    run = par.add_run(text)
    set_run_font(run, size=size)
    return par


def caption(doc, text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(3)
    par.paragraph_format.space_after = Pt(8)
    run = par.add_run(text)
    set_run_font(run, size=9, color=RGBColor(0x59, 0x59, 0x59))
    return par


def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tc_pr.append(shd)


def set_cell_margins(table, top=40, bottom=40, left=80, right=80):
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for side, val in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        el = OxmlElement(f'w:{side}')
        el.set(qn('w:w'), str(val))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tbl_pr.append(mar)


def table(doc, headers, rows, widths=None, font_size=8.5, header_bg='DCE6F1', align_center=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_cell_margins(t)
    hdr = t.rows[0]
    tr_pr = hdr._tr.get_or_add_trPr()
    th = OxmlElement('w:tblHeader')
    tr_pr.append(th)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ''
        par = cell.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.line_spacing = 1.1
        run = par.add_run(str(h))
        set_run_font(run, size=font_size, bold=True, cn=HEAD_FONT_CN)
        shade(cell, header_bg)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ''
            par = cells[i].paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.15
            if align_center and len(str(val)) <= 12:
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = par.add_run('' if val is None else str(val))
            set_run_font(run, size=font_size)
    if widths:
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
            for row in t.rows:
                row.cells[i].width = Cm(w)
    for row in t.rows:
        tr_pr = row._tr.get_or_add_trPr()
        cant = OxmlElement('w:cantSplit')
        tr_pr.append(cant)
    return t


def code_block(doc, text, size=8.5):
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.4)
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(6)
    par.paragraph_format.line_spacing = 1.0
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), 'F2F4F7')
    ppr.append(shd)
    run = par.add_run(text)
    set_run_font(run, size=size, cn='等线', en='Consolas')
    return par


def add_page_number(section, prefix=''):
    footer = section.footer
    par = footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if prefix:
        r = par.add_run(prefix)
        set_run_font(r, size=9, color=RGBColor(0x80, 0x80, 0x80))
    run = par.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, size=9, color=RGBColor(0x80, 0x80, 0x80))


def add_picture_centered(doc, path, width_cm=16):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(path, width=Cm(width_cm))
    return par


def query(sql):
    p = subprocess.run([MYSQL, '-h127.0.0.1', '-P3307', '-uais_app', '--default-character-set=utf8mb4',
                        '-N', '-B', 'ais_monitor'],
                       input=sql.encode('utf-8'), env=DB_ENV,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode('utf-8', 'replace'))
    return [line.split('\t') for line in p.stdout.decode('utf-8', 'replace').splitlines()]


def cover(doc, title, subtitle, meta_lines):
    for _ in range(4):
        doc.add_paragraph()
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run(title)
    set_run_font(run, size=26, bold=True, color=ACCENT, cn=HEAD_FONT_CN)
    par2 = doc.add_paragraph()
    par2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = par2.add_run(subtitle)
    set_run_font(run2, size=14, bold=False, color=RGBColor(0x44, 0x58, 0x6D), cn=HEAD_FONT_CN)
    for _ in range(6):
        doc.add_paragraph()
    for line in meta_lines:
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = par.add_run(line)
        set_run_font(run, size=12, cn=HEAD_FONT_CN)
    doc.add_page_break()
