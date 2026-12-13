# -*- coding: utf-8 -*-
"""Build 测试记录.xlsx"""
import json
import os
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', '测试记录.xlsx')

with open(os.path.join(ROOT, 'data', 'reports', 'perf_report.json'), encoding='utf-8') as f:
    PERF = json.load(f)
with open(os.path.join(ROOT, 'data', 'reports', 'api_test_result.json'), encoding='utf-8-sig') as f:
    API = json.load(f)

HEADER_FILL = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT = Font(name='微软雅黑', size=10, bold=True, color='FFFFFF')
BODY_FONT = Font(name='微软雅黑', size=9)
TITLE_FONT = Font(name='微软雅黑', size=14, bold=True, color='1F4E79')
PASS_FONT = Font(name='微软雅黑', size=9, bold=True, color='1E7B34')
FAIL_FONT = Font(name='微软雅黑', size=9, bold=True, color='C00000')
THIN = Side(style='thin', color='BFBFBF')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical='top')
CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)


def sheet(wb, title, headers, rows, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(headers)
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = CENTER
        c.border = BORDER
    ws.row_dimensions[1].height = 30
    for row in rows:
        ws.append(row)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = BODY_FONT
            c.border = BORDER
            c.alignment = WRAP
    # 依据内容长度估算行高，避免在 Excel/LibreOffice 中文字被裁剪
    import math
    for r in range(2, ws.max_row + 1):
        lines = 1
        for i, w in enumerate(widths, start=1):
            val = ws.cell(row=r, column=i).value
            if val is None:
                continue
            text = str(val)
            cjk = sum(1 for ch in text if ord(ch) > 127)
            weight = len(text) + cjk  # 中文按 2 个字符宽度估算
            lines = max(lines, math.ceil(weight / max(w - 1, 6)))
        ws.row_dimensions[r].height = min(15 * lines + 4, 120)
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    return ws


def main():
    wb = Workbook()

    # ---------------- 说明 ----------------
    ws = wb.active
    ws.title = '测试说明'
    ws.column_dimensions['A'].width = 22
    ws.column_dimensions['B'].width = 96
    ws['A1'] = '中期测试记录'
    ws['A1'].font = TITLE_FONT
    info = [
        ('项目', '基于 AIS 数据的船舶轨迹动态监管与港口查询系统'),
        ('测试人', '顾艺（2453343）'),
        ('测试时间', '2026-11-13'),
        ('数据库', 'MySQL 8.0.43，库 ais_monitor，端口 3307，InnoDB / utf8mb4'),
        ('应用', 'Spring Boot 3.3.5 + MyBatis 3.0.3，Java 17，端口 8080'),
        ('前端', 'Vue 3.5 + Vite 7 + Element Plus + ECharts + Leaflet，端口 5173'),
        ('数据规模', 'vessel 4,493；track_point 231,403；ais_raw 358,337；port 8；berth 24；vessel_dock 3'),
        ('测试方法', '1) 数据库层：db/90_constraint_tests.sql 逐条制造违规并记录报错；'
                     '2) 接口层：tests/api_test.ps1 共 18 项，校验 HTTP 状态码与返回信息；'
                     '3) 界面层：按“中期演示验收流程”人工操作并截图；'
                     '4) 性能：同一 SQL 在有/无索引副本上各执行 5 次取中位数。'),
        ('证据位置', 'screenshots/ 目录（界面截图）；data/reports/（约束测试日志、接口测试 JSON、性能报告）；docs/测试记录.xlsx（本文件）'),
        ('复现方式', '按《运行与截图指导》启动系统后：powershell -File tests\\api_test.ps1；'
                     'mysql --force ... < db/90_constraint_tests.sql；python scripts/perf_test.py'),
    ]
    r = 3
    for k, v in info:
        ws.cell(row=r, column=1, value=k).font = Font(name='微软雅黑', size=9, bold=True)
        ws.cell(row=r, column=2, value=v).font = BODY_FONT
        ws.cell(row=r, column=2).alignment = WRAP
        ws.cell(row=r, column=1).alignment = WRAP
        ws.row_dimensions[r].height = 34 if len(v) < 60 else 58
        r += 1

    # ---------------- 功能测试 ----------------
    func_rows = [
        ['FT-01', '船舶档案', '按真实 MMSI 查询',
         '在“船舶档案”输入 366629000，点击查询',
         '返回 1 条档案，显示船名 HORIZON SPIRIT、船型 Cargo、长度 272 m、轨迹点 574',
         '与预期一致，数据来自 vessel 表', '通过', 'screenshots/vessels.png；接口 TC01'],
        ['FT-02', '船舶档案', '查询不存在的船舶',
         '输入 MMSI 000000000（或 999999999）',
         '列表为空并提示无数据，不报错',
         '返回 total=0，页面显示“暂无数据”', '通过', '接口 TC02'],
        ['FT-03', '船舶档案', '分页与船型筛选',
         '每页 10 条翻页；船型选择 Cargo',
         '页码、总数变化正确，筛选后仅显示 Cargo',
         '共 4,493 条，翻页与筛选结果正确', '通过', 'screenshots/vessels.png'],
        ['FT-04', '船舶档案', '修改后刷新仍保留',
         '编辑某船备注/船名 → 保存 → 刷新页面',
         '修改写入数据库，刷新后仍为新值',
         'UPDATE 生效，刷新后保持', '通过', '接口 PUT /api/vessels/{mmsi}'],
        ['FT-05', '船舶档案', '删除有关联轨迹的船舶',
         '对 366629000 点击删除并确认',
         '拒绝删除并说明原因（外键限制）',
         'HTTP 409：该船舶存在 574 个轨迹点，禁止删除（外键限制）', '通过', '接口 TC06；约束测试 T13'],
        ['FT-06', '船舶档案', '非法输入被拒绝',
         '新增 MMSI=12345 的船舶',
         '拒绝并提示 MMSI 必须 9 位数字',
         'HTTP 400：mmsi: MMSI 必须为 9 位数字', '通过', '接口 TC05'],
        ['FT-07', '轨迹', '按船舶与时间查询',
         '轨迹页选择 366629000，时间 2023-06-01 全天，点击查询',
         '返回按时间升序的点位，地图绘制折线，显示点数与统计',
         '574 点、4 段、61.43 km、平均 3.09 kn，折线按段绘制', '通过', 'screenshots/track_cargo.png；接口 TC07'],
        ['FT-08', '轨迹', '切换时间范围',
         '改为 08:00–12:00 再次查询',
         '点数与路径随结果变化',
         '点数减少，地图与统计同步更新', '通过', 'screenshots/track_cargo.png'],
        ['FT-09', '轨迹', '非法时间范围',
         '开始时间 12:00、结束时间 08:00',
         '拒绝并提示原因',
         'HTTP 400：开始时间必须早于结束时间', '通过', '接口 TC08'],
        ['FT-10', '轨迹', '空结果',
         '查询 2023-06-02（无数据）',
         '页面提示该时间范围无轨迹点，不报错',
         'pointCount=0，返回 warning 提示', '通过', '接口 TC10'],
        ['FT-11', '港口泊位', '靠泊登记',
         '港口页选择洛杉矶港，点击靠泊登记，选择船舶与空闲泊位并提交',
         '新增停靠记录，泊位状态变为占用',
         '登记成功，泊位显示“占用”并展示船舶与进港时间', '通过', 'screenshots/dock_dialog.png'],
        ['FT-12', '港口泊位', '重复占用被拒绝',
         '对已占用泊位再次登记靠泊',
         '拒绝操作，原记录不受影响',
         'HTTP 409：该泊位当前已有船舶停靠；触发器同时拒绝', '通过', '接口 TC14；约束测试 T2'],
        ['FT-13', '港口泊位', '离港登记与释放',
         '对占用泊位点击离港登记并确认',
         '写入出港时间，泊位恢复空闲',
         '离港成功，泊位状态 FREE，停靠记录状态“已离港”', '通过', '约束测试 T15 一致性 0 行'],
        ['FT-14', '统计', '统计数字与 SQL 一致',
         '打开数据概览，对照 v_data_overview 查询',
         '页面数字与 SQL 结果一致；无数据时显示 0',
         '船舶 4,493、轨迹点 231,403、港口 8、泊位 24、在港 1', '通过', 'screenshots/dashboard.png'],
        ['FT-15', '数据质量', '重复批次导入',
         '再次执行 python scripts/import_data.py',
         '识别为重复批次并跳过，不重复追加',
         '3 个批次全部 SKIP，行数不变', '通过', 'data/reports/duplicate_import_run.log'],
    ]
    sheet(wb, '功能测试', ['编号', '模块', '测试项', '输入/操作步骤', '预期结果', '实际结果', '结论', '证据位置'],
          func_rows, [8, 10, 20, 40, 34, 40, 7, 30])

    # ---------------- 约束测试 ----------------
    cons = [
        ['T1', '正常靠泊（基准）', '插入一条合法停靠记录', '成功', '成功', '通过', '90_constraint_tests.sql'],
        ['T2', '同一泊位时段重叠', '对同一泊位再插入重叠时段', '触发器拒绝', 'ERROR 1644 BERTH_CONFLICT', '通过', '同上'],
        ['T3', '同船同时停靠两泊位', '同船在另一泊位插入重叠时段', '触发器拒绝', 'ERROR 1644 VESSEL_CONFLICT', '通过', '同上'],
        ['T4', '出港早于进港', 'UPDATE 出港时间为进港之前', '拒绝', 'ERROR 1644 INVALID_TIME', '通过', '同上'],
        ['T5', '船长超过泊位能力', '用 300 m 以上船舶插入 150 m 泊位', '拒绝', 'ERROR 1644 BERTH_TOO_SMALL', '通过', '同上'],
        ['T6', '清理测试数据', 'DELETE 测试记录', '成功', '成功', '通过', '同上'],
        ['T7', '轨迹引用不存在船舶', '插入 MMSI=999999999 的轨迹点', '外键拒绝', 'ERROR 1452 fk_track_vessel', '通过', '同上'],
        ['T8', '纬度越界', '插入纬度 95', 'CHECK 拒绝', 'ERROR 3819 chk_track_lat', '通过', '同上'],
        ['T9', '经度越界', '插入经度 200', 'CHECK 拒绝', 'ERROR 3819 chk_track_lon', '通过', '同上'],
        ['T10', '航速越界', '插入 SOG=999', 'CHECK 拒绝', 'ERROR 3819 chk_track_sog', '通过', '同上'],
        ['T11', '重复主键', '插入已存在的 MMSI 档案', '主键拒绝', 'ERROR 1062 vessel.PRIMARY', '通过', '同上'],
        ['T12', '非法 MMSI', '插入 MMSI=12345', 'CHECK 拒绝', 'ERROR 3819 chk_vessel_mmsi', '通过', '同上'],
        ['T13', '删除有轨迹的船舶', 'DELETE 有 574 个轨迹点的船舶', '外键拒绝', 'ERROR 1451 fk_track_vessel', '通过', '同上'],
        ['T14', '同船同时刻重复轨迹', '插入与已有记录相同 (MMSI, Ts)', '唯一键拒绝', 'ERROR 1062 idx_track_mmsi_ts', '通过', '同上'],
        ['T15', '泊位状态一致性', '比对 berth.Status 与未结束停靠记录', '0 行不一致', '查询返回空集', '通过', '同上'],
    ]
    sheet(wb, '完整性约束测试', ['编号', '违规操作', '测试输入', '预期结果', '实际数据库返回', '结论', '证据文件'],
          cons, [8, 24, 40, 16, 42, 7, 26])

    # ---------------- 性能测试 ----------------
    c1, c2 = PERF['cases'][0], PERF['cases'][1]
    perf_rows = [
        ['PF-01', '索引结构', 'track_point 主键 + 唯一复合索引 (MMSI, Ts)',
         'idx_track_mmsi_ts；无索引副本 track_point_noindex 仅保留主键', '—', '—'],
        ['PF-02', '4 小时窗口（有索引）', f"MMSI={PERF['vessel']}，{c1['start']} ~ {c1['end']}",
         'Index range scan on idx_track_mmsi_ts', f"{c1['indexed_median_ms']} ms（5 次中位数）", '返回 224 行'],
        ['PF-03', '4 小时窗口（无索引）', '同一 SQL，表 track_point_noindex',
         'Table scan（231,403 行）', f"{c1['noindex_median_ms']} ms", '返回 224 行'],
        ['PF-04', '全天（有索引）', f"MMSI={PERF['vessel']}，{c2['start']} ~ {c2['end']}",
         'Index range scan', f"{c2['indexed_median_ms']} ms", '返回 1,350 行'],
        ['PF-05', '全天（无索引）', '同一 SQL，表 track_point_noindex',
         'Table scan', f"{c2['noindex_median_ms']} ms", '返回 1,350 行'],
        ['PF-06', '结论', '复合索引显著降低扫描行数',
         f"4 小时窗口加速 {c1['speedup']}×，全天加速 {c2['speedup']}×；数据量越大、选择性越高收益越明显", '—', '—'],
    ]
    ws = sheet(wb, '性能测试', ['编号', '场景', '查询条件', '执行计划', '耗时', '返回行数'],
               perf_rows, [8, 22, 46, 52, 24, 16])
    r = ws.max_row + 2
    ws.cell(row=r, column=1, value='EXPLAIN ANALYZE（有索引）').font = Font(name='微软雅黑', size=9, bold=True)
    ws.cell(row=r + 1, column=1, value=c1['plan_indexed']).font = Font(name='Consolas', size=8)
    ws.merge_cells(start_row=r + 1, start_column=1, end_row=r + 3, end_column=6)
    ws.cell(row=r + 1, column=1).alignment = WRAP
    r += 5
    ws.cell(row=r, column=1, value='EXPLAIN ANALYZE（无索引副本）').font = Font(name='微软雅黑', size=9, bold=True)
    ws.cell(row=r + 1, column=1, value=c1['plan_noindex']).font = Font(name='Consolas', size=8)
    ws.merge_cells(start_row=r + 1, start_column=1, end_row=r + 3, end_column=6)
    ws.cell(row=r + 1, column=1).alignment = WRAP

    # ---------------- 接口测试 ----------------
    api_rows = [[a['Id'], a['Name'], a['Method'], a['Path'], str(a['Expect']), str(a['Actual']),
                 '通过' if a['Pass'] else '未通过', a['Message']] for a in API]
    sheet(wb, '接口测试', ['编号', '用例', '方法', '路径', '期望状态', '实际状态', '结论', '返回信息'],
          api_rows, [8, 24, 8, 52, 10, 10, 8, 40])

    # ---------------- 数据质量核对 ----------------
    quality_rows = [
        ['DQ-01', '原始 CSV 行数', '358,351', 'ais_raw 358,337 + rejected_row 14', '一致'],
        ['DQ-02', '轨迹点来源', 'NOAA 抽取 232,282', '入库 231,403 = 232,282 - 867（无效 MMSI）- 12（同船同时刻）', '一致'],
        ['DQ-03', '船舶档案', 'Kaggle 3,890 + NOAA 603（1 个重叠）', 'vessel 4,493', '一致'],
        ['DQ-04', '静态冲突', '79 个 MMSI', 'data_quality_issue 中 STATIC_CONFLICT 94 条（按字段计）', '一致'],
        ['DQ-05', '重复字段组合', '6,259 条', 'ais_raw 全部保留，DUPLICATE_ROW 问题 1,425 条（按 MMSI 计）', '一致'],
        ['DQ-06', '缺失值', 'CSV 中 draught 25,543、heading 20,614 等', '入库为 NULL，未填 0（可 SQL 抽查）', '一致'],
        ['DQ-07', '导入批次', '3 个批次', 'import_batch 3 条，全部 SUCCESS；重复导入被 SKIP', '一致'],
    ]
    sheet(wb, '数据质量核对', ['编号', '核对项', '来源统计', '入库结果', '结论'],
          quality_rows, [8, 22, 40, 58, 10])

    # ---------------- 截图清单 ----------------
    shots = [
        ['01', 'screenshots/dashboard.png', '数据概览', '统计卡片、船型分布、时段分布、数据来源与口径'],
        ['02', 'screenshots/vessels.png', '船舶档案列表', '真实 NOAA 船舶、分页、来源与质量标签、轨迹点数'],
        ['03', 'screenshots/vessel_detail.png', '船舶详情抽屉', '档案字段、关联轨迹点数、删除限制提示'],
        ['04', 'screenshots/track_cargo.png', '轨迹查询', '真实 AIS 折线、分段提示、统计指标、点位列表、数据来源'],
        ['05', 'screenshots/ports.png', '港口泊位', '泊位占用状态、当前船舶、进港时间、离港操作'],
        ['06', 'screenshots/dock_dialog.png', '靠泊登记弹窗', '船舶搜索、泊位选择、约束说明'],
        ['07', 'screenshots/data.png', '数据质量', '导入批次与 SHA-256、问题清单、拒绝行、表规模'],
        ['08', 'docs/er_diagram.png', 'E-R 图', '6 实体 3 联系，用于设计文档与汇报'],
    ]
    sheet(wb, '截图与证据清单', ['序号', '文件', '页面/内容', '应展示的要点'],
          shots, [8, 34, 24, 70])

    wb.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()
