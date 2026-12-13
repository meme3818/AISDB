# -*- coding: utf-8 -*-
"""Build 数据质量与字段映射报告.docx"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx_common import (add_page_number, bullet, caption, code_block, cover, h1, h2, new_document, p,
                         query, table)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', '数据质量与字段映射报告.docx')

with open(os.path.join(ROOT, 'data', 'reports', 'csv_quality_report.json'), encoding='utf-8') as f:
    Q = json.load(f)
with open(os.path.join(ROOT, 'data', 'reports', 'noaa_extract_stats.json'), encoding='utf-8') as f:
    N = json.load(f)

conflicts = []
with open(os.path.join(ROOT, 'data', 'processed', 'island_conflicts.csv'), encoding='utf-8') as f:
    for i, row in enumerate(csv.DictReader(f)):
        if i >= 6:
            break
        conflicts.append(row)


def main():
    doc = new_document()
    add_page_number(doc.sections[0], '数据质量与字段映射报告  ·  第 ')
    cover(doc, '数据质量与字段映射报告',
          '基于 AIS 数据的船舶轨迹动态监管与港口查询系统',
          ['课程：数据库系统原理', '姓名：顾艺    学号：2453343', '版本：V1.0（中期）', '日期：2026 年 11 月'])

    h1(doc, '1 数据来源与总体情况')
    p(doc, '中期使用的数据分为三类：原始静态档案（Kaggle CSV）、真实 AIS 轨迹（NOAA MarineCadastre）、'
           '港口泊位演示数据。三类数据在库中通过 DataSource 字段与导入批次明确区分，不混用口径。')
    table(doc, ['来源', '文件/接口', '规模', '时区/坐标系', '用途'], [
        ['Kaggle AIS Dataset (Simplified)', 'archive/ais_data.csv', '358,351 行；3,894 个 MMSI', '无时间与坐标', '静态档案与原始暂存'],
        ['NOAA MarineCadastre AIS', 'AIS_2023_06_01.zip → CSV', '8,808,904 行（943 MB），抽取 232,282 点', 'UTC；WGS-84', '真实轨迹点'],
        ['港口/泊位/停靠', 'db/02_seed_ports.sql 与演示登记', '8 港口 / 24 泊位 / 3 条停靠', 'WGS-84', '港口业务演示'],
    ], widths=[4.2, 5.2, 4.2, 3.0, 3.0])

    h1(doc, '2 字段映射')
    h2(doc, '2.1 Kaggle 静态档案 → ais_raw / vessel')
    table(doc, ['源字段', '目标字段', '目标类型', '转换规则'], [
        ['Unnamed: 0', '—', '—', '文件行序号，仅用于定位，不导入（不能替代观测时间）'],
        ['mmsi', 'ais_raw.MMSI', 'VARCHAR(16)', '按标识符原样保留；非 9 位数字的行隔离到 rejected_row'],
        ['mmsi', 'vessel.MMSI', 'CHAR(9)', '仅 9 位数字进入档案；主键'],
        ['navigationalstatus', 'ais_raw.NavStatus', 'VARCHAR(64)', '原样保留（英文枚举）'],
        ['sog / cog / heading', 'ais_raw.SOG/COG/Heading', 'DECIMAL/SMALLINT', '空值写 NULL，不填 0'],
        ['shiptype', 'ais_raw.ShipType', 'VARCHAR(32)', '原样保留；众数汇总到 vessel.ShipType'],
        ['width / length / draught', 'ais_raw.Width/Length/Draught', 'DECIMAL', '空值写 NULL；仅宽度与长度参与静态冲突判定'],
        ['—', 'vessel.DataSource', 'VARCHAR(32)', "固定 'KAGGLE_AIS_CSV'"],
        ['—', 'vessel.Quality', 'VARCHAR(16)', '存在静态冲突为 CONFLICT，否则 PROVISIONAL'],
    ], widths=[4.0, 5.0, 3.4, 7.2])
    h2(doc, '2.2 NOAA 轨迹 → track_point / vessel')
    table(doc, ['源字段', '目标字段', '目标类型', '转换规则'], [
        ['MMSI', 'track_point.MMSI', 'CHAR(9)', '9 位数字且必须已存在于 vessel（外键）'],
        ['BaseDateTime', 'track_point.Ts', 'DATETIME', '“2023-06-01T00:00:01” → “2023-06-01 00:00:01”，UTC 原样存储'],
        ['LAT / LON', 'Latitude / Longitude', 'DECIMAL(9,6)', '范围校验 [-90,90] / [-180,180]，越界拒绝'],
        ['SOG', 'SOG', 'DECIMAL(5,2)', '0–102.2 之外置 NULL'],
        ['COG', 'COG', 'DECIMAL(5,2)', '360.0 表示不可用，置 NULL（本批 53,148 条）'],
        ['Heading', 'Heading', 'SMALLINT', '511 表示不可用，置 NULL'],
        ['Status', 'NavStatus', 'VARCHAR(48)', 'AIS 数值状态码映射为英文描述'],
        ['VesselName / IMO / CallSign', 'vessel 同名字段', 'VARCHAR', '按 MMSI 取当日非空众数；空值保留 NULL，不臆造'],
        ['VesselType', 'vessel.ShipType', 'VARCHAR(32)', 'AIS 类型码映射：70–79 Cargo，80–89 Tanker，60–69 Passenger，52 Tug 等'],
        ['Length / Width / Draft', 'vessel 对应字段', 'DECIMAL', '0 视为未提供，转 NULL'],
        ['来源行号', 'track_point.SourceRow', 'INT', '写入时记录，可按 MMSI 追溯到原始 CSV 行'],
    ], widths=[4.4, 4.6, 3.2, 7.4])

    h1(doc, '3 清洗规则')
    rules = [
        ('R1 MMSI 格式', 'MMSI 为标识符，按字符串处理并保留原始值；仅 9 位纯数字进入船舶档案，其余隔离到 rejected_row 并记录原因。'),
        ('R2 缺失值', '数值缺失一律保留 NULL，不填 0、不插值；统计口径中 NULL 不参与均值计算。'),
        ('R3 静态属性冲突', '同一 MMSI 的 shiptype/width/length 存在多个非空取值时，取非空值众数；平票时取字典序最小者以保证确定性，并标记 Quality=CONFLICT。'),
        ('R4 吃水', '吃水随装载变化，不属于静态属性，不参与冲突判定（本批 1,844 个 MMSI 吃水不同属正常现象）。'),
        ('R5 重复字段组合', '去掉序号列后字段完全相同的记录共 6,259 条，因缺少时间信息不能判定为重复报文，全部保留在 ais_raw，仅登记问题清单。'),
        ('R6 坐标与时间', '经纬度越界、时间无法解析的记录拒绝入库；COG=360、Heading=511 视为不可用并置 NULL。'),
        ('R7 同船同时刻', 'track_point 唯一键 (MMSI, Ts) 保证同一船舶同一观测时刻仅一条记录，导入前去重（本批 12 条）。'),
        ('R8 无效轨迹 MMSI', '轨迹数据中 MMSI 非 9 位（2 个 MMSI、867 个点）无法关联档案，导入前隔离并记录。'),
        ('R9 时区', 'NOAA 时间为 UTC，数据库按 UTC 存储，页面标注 UTC；停靠登记使用本地时间，两者在字段说明中区分。'),
        ('R10 主键补零', '不对 MMSI 补零、不猜测船名/IMO/呼号，无来源即 NULL。'),
    ]
    for name, desc in rules:
        bullet(doc, f'{name}：{desc}')

    h1(doc, '4 数据质量统计')
    h2(doc, '4.1 原始 CSV')
    table(doc, ['指标', '数值', '说明'], [
        ['总行数', f"{Q['csv_rows']:,}", '含 3 个非法 MMSI 的 14 行'],
        ['不同 MMSI', f"{Q['csv_vessels'] + 3:,}", '含 3 个非法 MMSI'],
        ['非法 MMSI 行', f"{Q['csv_invalid_mmsi_rows']}", '长度 7–8 位，已隔离'],
        ['缺失 sog / cog / heading', f"{Q['csv_missing']['sog']:,} / {Q['csv_missing']['cog']:,} / {Q['csv_missing']['heading']:,}", '保留 NULL'],
        ['缺失 width / length / draught', f"{Q['csv_missing']['width']:,} / {Q['csv_missing']['length']:,} / {Q['csv_missing']['draught']:,}", '保留 NULL'],
        ['重复字段组合', f"{Q['csv_duplicate_rows']:,}", '分布在 1,425 个 MMSI，未删除'],
        ['静态属性冲突 MMSI', f"{Q['csv_conflict_mmsi']}", '船型 22、船宽 32、船长 40 个 MMSI（可重叠）'],
        ['吃水多值 MMSI', f"{Q['csv_conflict_fields']['draught']:,}", '正常现象，不计入冲突'],
    ], widths=[5.2, 5.4, 6.0])
    h2(doc, '4.2 NOAA 轨迹抽取与入库')
    table(doc, ['指标', '数值', '说明'], [
        ['原始日文件行数', f"{N['scanned_rows']:,}", 'AIS_2023_06_01.csv'],
        ['区域（bbox）点数', f"{N['kept_points']:,}", '纬度 33.30–34.10，经度 -118.70–-117.90'],
        ['区域船舶数', f"{N['vessels']}", '其中 ≥200 点的船舶 467 艘'],
        ['入库轨迹点', f"{Q['track_points_kept']:,}", '去重与隔离后'],
        ['COG 不可用', f"{Q['track_points_dropped']['cog_unavailable']:,}", 'COG=360，置 NULL 但保留点位'],
        ['无效 MMSI 点', f"{Q['track_points_dropped']['invalid_mmsi']:,}", '2 个非 9 位 MMSI'],
        ['同船同时刻重复', f"{Q['track_points_dropped']['duplicate_key']}", '去重'],
    ], widths=[5.2, 5.4, 6.0])
    h2(doc, '4.3 入库结果')
    rows = query("SELECT 'vessel', COUNT(*) FROM vessel UNION ALL SELECT 'track_point', COUNT(*) FROM track_point "
                 "UNION ALL SELECT 'ais_raw', COUNT(*) FROM ais_raw UNION ALL SELECT 'port', COUNT(*) FROM port "
                 "UNION ALL SELECT 'berth', COUNT(*) FROM berth UNION ALL SELECT 'vessel_dock', COUNT(*) FROM vessel_dock "
                 "UNION ALL SELECT 'import_batch', COUNT(*) FROM import_batch "
                 "UNION ALL SELECT 'data_quality_issue', COUNT(*) FROM data_quality_issue "
                 "UNION ALL SELECT 'rejected_row', COUNT(*) FROM rejected_row")
    table(doc, ['表', '记录数'], [[r[0], f'{int(r[1]):,}'] for r in rows], widths=[6.0, 5.0])
    p(doc, '注意：358,351 行原始 CSV 全部进入 ais_raw 暂存，但这不等于“已入库轨迹点数”；'
           '真正的轨迹点为 231,403 条，来自 NOAA 数据。')

    h1(doc, '5 静态属性冲突清单')
    p(doc, f"共 79 个 MMSI 的船型、船宽或船长存在多个取值。处理规则为“非空值众数 + 字典序平票规则”，"
           f"结果写入 vessel 并在 data_quality_issue 中保留每个字段的取值分布。示例：")
    table(doc, ['MMSI', '船型取值', '船宽取值', '船长取值', '采用值'], [
        [c['MMSI'], c['ShipTypeValues'] or '—', c['WidthValues'] or '—', c['LengthValues'] or '—',
         f"{c['ChosenShipType']} / {c['ChosenWidth']} / {c['ChosenLength']}"] for c in conflicts
    ], widths=[2.6, 4.4, 4.0, 4.0, 3.6], font_size=8)
    p(doc, '完整清单见 data/processed/island_conflicts.csv（79 行）；逐字段问题记录见 data_quality_issue 表'
           '（IssueType=STATIC_CONFLICT，共 94 条）。')

    h1(doc, '6 导入批次与可追溯性')
    p(doc, '每次导入在 import_batch 登记批次名、来源文件、文件 SHA-256、输入/成功/拒绝行数与状态。'
           '再次导入相同文件时，脚本先按 (SourceFile, FileSha256) 查询，已成功则直接跳过并输出提示，'
           '不会无提示地重复追加。')
    for r in query('SELECT BatchID, BatchName, SourceFile, TotalRows, SuccessRows, RejectedRows, Status FROM import_batch ORDER BY BatchID'):
        bullet(doc, f"批次 {r[0]}：{r[1]}，来源 {r[2]}，输入 {int(r[3]):,}，成功 {int(r[4]):,}，拒绝 {r[5]}，状态 {r[6]}")
    p(doc, '可追溯路径：track_point.SourceBatch → import_batch（来源文件与哈希）；'
           'track_point.SourceRow → NOAA 原始 CSV 行号；ais_raw.SourceLine → Kaggle CSV 行号；'
           'rejected_row 保留被拒绝行的原文与原因。')

    h1(doc, '7 已知局限')
    for t in ['NOAA 数据仅覆盖 2023-06-01 单日、美国西海岸局部区域，不能代表全球船舶活动；',
              'Kaggle 静态档案缺少船名、IMO、呼号，且与 NOAA 船舶几乎不重叠（仅 1 个 MMSI 同时出现），'
              '因此两类档案在库中并存，不能按 MMSI 大规模关联；',
              '港口与泊位为演示数据，停靠事件不做 AIS 自动推断；',
              '时区：轨迹为 UTC，停靠登记为本地时间，跨时区对比时需注意；',
              '未做多源融合去重（如同一船舶不同来源的重复轨迹），期末可结合 MMSI + 时间窗口进一步处理。']:
        bullet(doc, t)

    h1(doc, '8 结论')
    p(doc, '原始数据已完成“暂存—校验—隔离—入库”全流程，缺失值保留 NULL，冲突有清单、拒绝有记录、'
           '批次可幂等、点位可追溯到原始行；真实轨迹与演示数据在字段与页面中均有明确标注，'
           '满足中期对数据质量与可追溯性的要求。')

    doc.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()
