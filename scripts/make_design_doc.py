# -*- coding: utf-8 -*-
"""Build 数据库设计说明书.docx"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx_common import (add_page_number, add_picture_centered, bullet, caption, code_block, cover,
                         h1, h2, h3, new_document, p, query, table)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', '数据库设计说明书.docx')

with open(os.path.join(ROOT, 'data', 'reports', 'csv_quality_report.json'), encoding='utf-8') as f:
    Q = json.load(f)
with open(os.path.join(ROOT, 'data', 'reports', 'perf_report.json'), encoding='utf-8') as f:
    PERF = json.load(f)

TABLES = ['vessel', 'track_point', 'port', 'berth', 'vessel_dock', 'ais_raw',
          'import_batch', 'data_quality_issue', 'rejected_row']
TABLE_CN = {
    'vessel': '船舶档案表', 'track_point': '轨迹点表', 'port': '港口表', 'berth': '泊位表',
    'vessel_dock': '停靠事件表', 'ais_raw': 'AIS 原始暂存表', 'import_batch': '导入批次表',
    'data_quality_issue': '数据质量问题表', 'rejected_row': '拒绝记录表',
}


def col_rows(table):
    fks = {r[0]: f'{r[1]}.{r[2]}' for r in query(
        "SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME "
        "FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA='ais_monitor' "
        f"AND TABLE_NAME='{table}' AND REFERENCED_TABLE_NAME IS NOT NULL")}
    cols = query(
        "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, IFNULL(COLUMN_DEFAULT,''), COLUMN_KEY, EXTRA, COLUMN_COMMENT "
        "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='ais_monitor' "
        f"AND TABLE_NAME='{table}' ORDER BY ORDINAL_POSITION")
    rows = []
    for name, typ, nullable, default, key, extra, comment in cols:
        key_txt = []
        if key == 'PRI':
            key_txt.append('PK')
        elif key == 'UNI':
            key_txt.append('UNIQUE')
        elif key == 'MUL':
            key_txt.append('INDEX')
        if name in fks:
            key_txt.append('FK→' + fks[name])
        if 'auto_increment' in extra:
            key_txt.append('自增')
        rows.append([name, typ, '是' if nullable == 'YES' else '否',
                     '' if default == '' else default, ' / '.join(key_txt), comment])
    return rows


def main():
    doc = new_document()
    add_page_number(doc.sections[0], '数据库设计说明书  ·  第 ')
    cover(doc, '数据库设计说明书',
          '基于 AIS 数据的船舶轨迹动态监管与港口查询系统',
          ['课程：数据库系统原理', '专业：计算机科学与技术（国豪）', '姓名：顾艺    学号：2453343',
           '版本：V1.0（中期）', '日期：2026 年 11 月'])

    # ------------------------------------------------------------------
    h1(doc, '1 概述')
    h2(doc, '1.1 项目背景与目标')
    p(doc, '本系统面向海事监管与港口调度两类业务角色，基于船舶自动识别系统（AIS）播发的静态与动态数据，'
           '提供船舶档案管理、历史轨迹查询与可视化、港口泊位占用管理等能力。中期阶段的目标是完成数据库落地、'
           '真实 AIS 数据导入与核心业务闭环，形成“数据库—接口—页面”三层贯通、可运行、可复核的系统。')
    p(doc, '系统采用 B/S 架构：前端 Vue 3 + Vite + Element Plus + ECharts/Leaflet，'
           '后端 Spring Boot 3 + MyBatis，数据库 MySQL 8.0（InnoDB）。')
    h2(doc, '1.2 设计依据')
    for t in ['课程设计指南《要求2.pdf》（同济大学 ADMIS 实验室，2026）',
              '开题报告《基于 AIS 数据的船舶轨迹动态监管与港口查询系统》',
              '《数据库课程实践中期工作需求文档》V1.0（2026-11-13）',
              'MySQL 8.0 Reference Manual：InnoDB、CHECK 约束、触发器与索引']:
        bullet(doc, t)
    h2(doc, '1.3 数据来源与口径')
    p(doc, '（1）静态档案：Kaggle 公开数据集 AIS Dataset (Simplified)，文件 ais_data.csv，共 358,351 行、'
           '3,894 个不同 MMSI，字段包含 MMSI、航行状态、航速、航向、船首向、船型、船宽、船长、吃水，'
           '但缺少经纬度与时间戳。该文件整体导入 ais_raw 暂存表，并按“非空值众数 + 确定性平票规则”生成暂定档案。')
    p(doc, '（2）真实轨迹：NOAA MarineCadastre AIS（2023-06-01，UTC），'
           '原始日文件 AIS_2023_06_01.csv 共 8,808,904 行、943 MB。'
           '本项目按洛杉矶/长滩港区域（纬度 33.30–34.10，经度 -118.70–-117.90）抽取 232,282 个点位、605 艘船舶，'
           '经坐标与时间校验、无效 MMSI 隔离、同船同时刻去重后入库 231,403 个轨迹点。')
    p(doc, '（3）港口与泊位：港口名称、UN/LOCODE 与参考坐标为公开资料；泊位名称、最大靠泊尺度、'
           '示例停靠事件为明确标注的演示数据（Data source = DEMO_SEED / DEMO）。'
           'AIS 航速为零不能证明船舶停靠某个泊位，因此停靠事件不做自动推断。')

    # ------------------------------------------------------------------
    h1(doc, '2 需求分析')
    h2(doc, '2.1 用户角色')
    table(doc, ['角色', '核心业务', '系统诉求'], [
        ['海事监管员', '水域安全、航道秩序、异常事件排查', '按 MMSI/船名快速检索档案；回放指定时段历史轨迹'],
        ['港口调度员', '进出港审批、泊位分配与作业调度', '掌握泊位占用与在港船舶；登记靠泊/离港'],
    ], widths=[3.2, 6.0, 6.6])
    h2(doc, '2.2 功能需求与中期范围')
    table(doc, ['编号', '功能', '关键要求', '中期状态'], [
        ['FUN01', '船舶档案管理', '分页、MMSI 查询、船型筛选、详情、增改；有关联记录时禁止删除', '已完成'],
        ['FUN02', '轨迹查询与展示', 'MMSI + 时间范围；按时间排序；折线分段；点位时间与航速', '已完成'],
        ['FUN03', '港口与泊位', '港口列表、泊位占用、靠泊登记、离港登记、在港查询', '已完成'],
        ['FUN04', '基础统计', '船舶数、轨迹点数、船型分布，口径与 SQL 一致', '已完成'],
        ['ENV01', '启动与连接', '三组件启动说明、配置示例、真实数据库记录接口', '已完成'],
        ['DATA01', '清洗与档案生成', '原始暂存、缺失保留 NULL、冲突清单、可追溯', '已完成'],
        ['DATA02', '轨迹与辅助数据导入', '时间/坐标校验、批次幂等、来源行号', '已完成'],
        ['—', '角色权限、实时接入、空间索引、压测、备份', '后续完善', '未开始'],
    ], widths=[1.8, 4.0, 7.6, 2.0])
    h2(doc, '2.3 数据特性与非功能需求')
    p(doc, '数据量：轨迹点为百万级增长的事实表，写入频繁、查询以“单船 + 时间范围”为主；'
           '静态档案更新频率极低。二者更新频率差异大，必须解耦存储，避免更新异常。')
    p(doc, '时空耦合：轨迹点同时具备时间与空间维度，查询条件天然是 (MMSI, 时间区间)。'
           '因此核心索引设计为 (MMSI, Ts) 复合索引，直接匹配最左前缀与范围扫描。')
    p(doc, '响应时间：单船单日轨迹查询应在秒级完成。实测 231,403 行数据下，4 小时窗口查询中位数 1.1 ms，'
           '全天查询 4.8 ms（详见第 5.4 节）。')
    p(doc, '一致性：泊位占用不得重复分配，同一船舶不得同时停靠两个泊位，出港时间不得早于进港时间。'
           '上述规则在数据库层用 CHECK 与触发器强制，应用层再做友好提示。')

    # ------------------------------------------------------------------
    h1(doc, '3 概念设计')
    h2(doc, '3.1 实体与属性')
    table(doc, ['实体', '属性（下划线为主键）', '说明'], [
        ['Vessel 船舶', 'MMSI、ShipName、IMO、CallSign、ShipType、Length、Width、Draft、DataSource、Quality',
         '静态档案，MMSI 为自然主键'],
        ['TrackPoint 轨迹点', 'TrackID、MMSI、Ts、Latitude、Longitude、SOG、COG、Heading、NavStatus、SourceBatch、SourceRow',
         '动态位置报告，事实表'],
        ['Port 港口', 'PortID、PortCode、PortName、Country、Latitude、Longitude', '空间锚地'],
        ['Berth 泊位', 'BerthID、PortID、BerthName、MaxLength、MaxWidth、Status', '港口内部靠泊位置'],
        ['VesselDock 停靠事件', 'DockID、MMSI、BerthID、ArrivalTime、DepartureTime', 'M:N 联系的转换结果'],
        ['AISRaw 原始暂存', 'RawID、MMSI、NavStatus、SOG、COG、Heading、ShipType、Width、Length、Draught、'
                            'SourceFile、SourceLine、ImportBatch', '保留原始值，用于追溯'],
    ], widths=[3.4, 9.6, 3.4])
    h2(doc, '3.2 联系与基数')
    table(doc, ['联系', '参与实体', '基数', '联系属性'], [
        ['产生 Generate', 'Vessel — TrackPoint', '1 : N', '无（轨迹点自身含时间与位置）'],
        ['包含 Contain', 'Port — Berth', '1 : N', '无'],
        ['停靠 Dock', 'Vessel — Berth', 'M : N', 'ArrivalTime、DepartureTime'],
    ], widths=[3.6, 5.0, 2.4, 5.4])
    p(doc, '“停靠”联系具有时间演变特性，同一船舶可在不同时段停靠不同泊位，同一泊位也可分时接待多艘船舶，'
           '因此转换为独立的关系模式 VesselDock，并以自增 DockID 作为代理主键，'
           '避免 (MMSI, BerthID, ArrivalTime) 联合主键带来的部分依赖隐患。')
    h2(doc, '3.3 E-R 图')
    add_picture_centered(doc, os.path.join(ROOT, 'docs', 'er_diagram.png'), 16.4)
    caption(doc, '图 3-1  系统 E-R 图（Chen 氏表示法，含 6 个实体与 3 组联系）')

    # ------------------------------------------------------------------
    h1(doc, '4 逻辑设计')
    h2(doc, '4.1 E-R 模型向关系模式的转换')
    for t in ['每个独立实体转换为一个关系模式，实体的主键即关系模式的主键；',
              '1:N 联系（船舶—轨迹点、港口—泊位）不单独建表，将“1”端主键作为外键加入“N”端；',
              'M:N 联系（船舶—泊位）转换为独立关系模式 VesselDock，包含两端主键作为外键，并加入联系属性进出港时间。']:
        bullet(doc, t)
    h2(doc, '4.2 关系模式清单')
    code_block(doc,
               'Vessel(MMSI, ShipName, IMO, CallSign, ShipType, Length, Width, Draft, DataSource, Quality, Remark)\n'
               'TrackPoint(TrackID, MMSI, Ts, Latitude, Longitude, SOG, COG, Heading, NavStatus, SourceBatch, SourceRow)\n'
               'Port(PortID, PortCode, PortName, Country, Latitude, Longitude, DataSource)\n'
               'Berth(BerthID, PortID, BerthName, MaxLength, MaxWidth, Status, DataSource)\n'
               'VesselDock(DockID, MMSI, BerthID, ArrivalTime, DepartureTime, DataSource, Note)\n'
               'AISRaw(RawID, MMSI, NavStatus, SOG, COG, Heading, ShipType, Width, Length, Draught, SourceFile, SourceLine, ImportBatch)')
    p(doc, '其中下划线主键对应：Vessel.MMSI、TrackPoint.TrackID、Port.PortID、Berth.BerthID、'
           'VesselDock.DockID、AISRaw.RawID；外键为 TrackPoint.MMSI、Berth.PortID、VesselDock.MMSI、VesselDock.BerthID。')

    h2(doc, '4.3 第三范式（3NF）验证')
    p(doc, '判定标准：关系模式满足 1NF（属性原子）、2NF（非主属性完全依赖候选键）、3NF（不存在非主属性对候选键的传递依赖）。')
    h3(doc, '4.3.1 Vessel')
    p(doc, '函数依赖：MMSI → ShipName, IMO, CallSign, ShipType, Length, Width, Draft, DataSource, Quality。'
           '主键为单属性 MMSI，非主属性均完全依赖于 MMSI，不存在部分依赖；船名、船型、尺寸之间不存在互相决定的'
           '函数依赖（知道船名不能推出船长），故不存在传递依赖，满足 3NF。')
    h3(doc, '4.3.2 TrackPoint')
    p(doc, '函数依赖：TrackID → (MMSI, Ts, Latitude, Longitude, SOG, COG, Heading, NavStatus)；(MMSI, Ts) → TrackID 为候选键。'
           '表中不存放船名、船长等船舶固有属性；若加入 ShipName 则产生 MMSI → ShipName 的传递依赖并造成大量冗余，'
           '当前设计已规避，满足 3NF。')
    h3(doc, '4.3.3 Port 与 Berth')
    p(doc, 'Port：PortID → PortCode, PortName, Country, Latitude, Longitude；PortName 与 Country 之间无函数依赖，'
           '不存在传递依赖。Berth：BerthID → PortID, BerthName, MaxLength, MaxWidth, Status；'
           '表中不含 PortName、Country 等港口属性，避免了 BerthID → PortID → PortName 的传递依赖，满足 3NF。')
    h3(doc, '4.3.4 VesselDock')
    p(doc, '函数依赖：DockID → (MMSI, BerthID, ArrivalTime, DepartureTime)；'
           'DockID 为代理主键，非主属性直接由停靠事件决定，彼此独立，不存在传递依赖，满足 3NF。')
    h3(doc, '4.3.5 AISRaw')
    p(doc, 'AISRaw 为原始数据暂存表，刻意保留未规范化的原始字段与来源行号，用于数据追溯与复核，'
           '不属于业务范式设计范围；业务表与暂存表通过 MMSI 与批次号关联。')

    # ------------------------------------------------------------------
    h1(doc, '5 物理设计')
    h2(doc, '5.1 DBMS 与存储引擎')
    p(doc, '选用 MySQL 8.0.43（InnoDB，utf8mb4_0900_ai_ci）。InnoDB 采用聚簇索引组织表，'
           '主键索引叶子节点直接存放整行数据；自增整型主键（TrackID、DockID）保证顺序追加写入，'
           '减少 B+ 树页分裂，适合高频写入的轨迹表。')
    p(doc, '字符集统一 utf8mb4 以支持中文港口名称与备注；轨迹时间以 DATETIME 存储 UTC 时间；'
           '经纬度使用 DECIMAL(9,6)，保留 6 位小数（约 0.1 米精度），避免浮点误差。')
    h2(doc, '5.2 索引设计')
    table(doc, ['表', '索引', '类型', '字段', '用途'], [
        ['track_point', 'PRIMARY', '聚簇', 'TrackID', '顺序写入、按主键回表'],
        ['track_point', 'idx_track_mmsi_ts', '唯一复合', 'MMSI, Ts', '单船时间范围查询，匹配最左前缀 + 范围扫描'],
        ['track_point', 'idx_track_ts', '二级', 'Ts', '全局时间范围统计'],
        ['vessel', 'PRIMARY', '聚簇', 'MMSI', '档案精确查询'],
        ['vessel', 'idx_vessel_name / idx_vessel_type', '二级', 'ShipName / ShipType', '船名检索与船型筛选'],
        ['berth', 'uk_berth_name', '唯一', 'PortID, BerthName', '同港口泊位名唯一'],
        ['vessel_dock', 'idx_dock_berth_arrival', '复合', 'BerthID, ArrivalTime', '泊位占用与历史排班'],
        ['vessel_dock', 'idx_dock_mmsi_arrival', '复合', 'MMSI, ArrivalTime', '单船停靠历史'],
        ['ais_raw', 'idx_raw_mmsi / idx_raw_source', '二级', 'MMSI / (SourceFile, SourceLine)', '原始数据追溯'],
    ], widths=[2.6, 4.8, 2.2, 4.2, 5.2])
    p(doc, '设计原则：控制二级索引数量（轨迹表写入频繁，仅保留必要索引）；优先复合索引匹配查询模式；'
           '避免对长字符串建立索引。')
    h2(doc, '5.3 复合索引与最左前缀')
    p(doc, '轨迹查询 SQL 形如：')
    code_block(doc, "SELECT TrackID, Ts, Latitude, Longitude, SOG, COG, Heading, NavStatus\n"
                    "FROM track_point WHERE MMSI = ? AND Ts BETWEEN ? AND ? ORDER BY Ts;")
    p(doc, 'idx_track_mmsi_ts(MMSI, Ts) 的 B+ 树先按 MMSI 排序、同 MMSI 内按 Ts 排序，'
           '因此可先定位到该船的起始时间节点，再沿叶子节点顺序扫描时间区间，避免全表扫描与额外排序。'
           '唯一性约束同时保证“同船同一观测时刻只有一条位置报告”，使重复导入不会产生重复点位。')
    h2(doc, '5.4 索引效果实测')
    c4 = PERF['cases'][0]
    cd = PERF['cases'][1]
    p(doc, f'在测试副本 track_point_noindex（同数据、仅保留主键）上与正式表执行相同查询，'
           f'每组重复 5 次取中位数，结果如下：')
    table(doc, ['场景', '时间范围（UTC）', '有索引（ms）', '无索引（ms）', '加速比'], [
        ['4 小时窗口', f"{c4['start']} ~ {c4['end']}", c4['indexed_median_ms'], c4['noindex_median_ms'], f"{c4['speedup']}×"],
        ['全天', f"{cd['start']} ~ {cd['end']}", cd['indexed_median_ms'], cd['noindex_median_ms'], f"{cd['speedup']}×"],
    ], widths=[3.0, 6.4, 3.0, 3.0, 2.6])
    p(doc, '执行计划显示有索引时走 Index range scan，无索引时为 Table scan（扫描 231,403 行）。'
           '完整 EXPLAIN ANALYZE 输出见《测试记录》性能测试页与 data/reports/perf_report.md。')
    h2(doc, '5.5 表空间与数据规模')
    table(doc, ['表', '行数', '说明'], [
        [t, str(int(query(f'SELECT COUNT(*) FROM {t}')[0][0])), TABLE_CN[t]] for t in TABLES
    ], widths=[4.2, 3.0, 8.0])

    # ------------------------------------------------------------------
    h1(doc, '6 完整性设计')
    h2(doc, '6.1 实体完整性与参照完整性')
    table(doc, ['约束类型', '实现方式', '示例'], [
        ['实体完整性', 'PRIMARY KEY', 'vessel.MMSI、track_point.TrackID、vessel_dock.DockID'],
        ['参照完整性', 'FOREIGN KEY ... ON DELETE RESTRICT', 'track_point.MMSI → vessel.MMSI；删除有轨迹的船舶被拒绝'],
        ['用户定义完整性', 'UNIQUE / CHECK / NOT NULL / 触发器', 'UK(MMSI, Ts)、CHECK 经纬度范围、泊位时段冲突触发器'],
    ], widths=[3.2, 6.0, 6.6])
    p(doc, '外键均设置 ON UPDATE CASCADE、ON DELETE RESTRICT：MMSI 是稳定标识，实际很少更新；'
           '删除操作必须由业务确认无关联记录后才能进行，数据库层再兜底拒绝。')
    h2(doc, '6.2 CHECK 约束')
    table(doc, ['表', '约束名', '约束内容'], [
        ['vessel', 'chk_vessel_mmsi', "MMSI REGEXP '^[0-9]{9}$'"],
        ['vessel', 'chk_vessel_len / width / draft', '长度 (0,500]，宽度 (0,100]，吃水 [0,40]'],
        ['track_point', 'chk_track_lat / lon', '纬度 [-90,90]，经度 [-180,180]'],
        ['track_point', 'chk_track_sog / cog / hdg', 'SOG [0,102.2]，COG [0,360)，Heading [0,360)'],
        ['vessel_dock', 'chk_dock_time', 'DepartureTime IS NULL OR DepartureTime ≥ ArrivalTime'],
        ['berth', 'chk_berth_status / len', "Status ∈ {FREE, OCCUPIED}，MaxLength ≤ 500"],
        ['import_batch', 'chk_batch_status', "Status ∈ {RUNNING, SUCCESS, FAILED, DUPLICATE}"],
    ], widths=[3.0, 5.0, 7.8])
    h2(doc, '6.3 触发器与存储过程')
    p(doc, 'MySQL 不支持排他约束，泊位的“同一时段不得重复分配”无法用 UNIQUE 表达，因此在 vessel_dock 上定义触发器：')
    for t in ['trg_dock_before_insert：区间相交判定，拒绝同泊位时段重叠、同船同时停靠两个泊位、船长超过泊位能力；',
              'trg_dock_before_update：更新（如补登离港时间）时重新检查区间与时间先后；',
              'trg_dock_after_insert/update/delete：调用存储过程 sp_refresh_berth_status，'
              '依据“未结束的停靠记录”同步 berth.Status。']:
        bullet(doc, t)
    p(doc, '区间相交判定条件为：NewArrival < OldDeparture AND OldArrival < NewDeparture'
           '（NULL 表示仍在港，视为无穷远）。冲突时通过 SIGNAL SQLSTATE \'45000\' 返回可读原因，'
           '应用层捕获后转为 HTTP 409 提示。')
    h2(doc, '6.4 事务设计')
    p(doc, '靠泊登记、离港登记在应用层使用 @Transactional：先做业务校验（船舶存在、泊位存在、船长适配、当前空闲），'
           '再写入停靠事件，触发器在同一事务内更新泊位状态；任一步失败整体回滚，泊位状态不会出现中间态。')
    h2(doc, '6.5 约束验证结果')
    p(doc, '使用 db/90_constraint_tests.sql 对 12 类违规操作逐一验证，全部被数据库拒绝；'
           '另检查泊位状态与未结束停靠记录的一致性，结果 0 行不一致。摘录如下：')
    table(doc, ['编号', '违规操作', '数据库返回', '结果'], [
        ['T2', '同泊位时段重叠', 'ERROR 1644 BERTH_CONFLICT', '拒绝'],
        ['T3', '同船同时停靠两泊位', 'ERROR 1644 VESSEL_CONFLICT', '拒绝'],
        ['T4', '出港早于进港', 'ERROR 1644 INVALID_TIME', '拒绝'],
        ['T5', '船长超过泊位能力', 'ERROR 1644 BERTH_TOO_SMALL', '拒绝'],
        ['T7', '轨迹引用不存在船舶', 'ERROR 1452 fk_track_vessel', '拒绝'],
        ['T8/T9', '经纬度越界', 'ERROR 3819 chk_track_lat/lon', '拒绝'],
        ['T10', '航速越界', 'ERROR 3819 chk_track_sog', '拒绝'],
        ['T11', '重复 MMSI 主键', 'ERROR 1062 vessel.PRIMARY', '拒绝'],
        ['T12', '非法 MMSI', 'ERROR 3819 chk_vessel_mmsi', '拒绝'],
        ['T13', '删除有轨迹的船舶', 'ERROR 1451 fk_track_vessel', '拒绝'],
        ['T14', '同船同时刻重复轨迹', 'ERROR 1062 idx_track_mmsi_ts', '拒绝'],
        ['T15', '泊位状态一致性检查', '0 行不一致', '通过'],
    ], widths=[1.8, 5.0, 7.6, 2.2])

    # ------------------------------------------------------------------
    h1(doc, '7 安全性设计')
    h2(doc, '7.1 账号与权限')
    p(doc, '数据库按最小权限原则创建应用账号 ais_app，仅授予 ais_monitor 库的 DML/DDL 权限，'
           '不授予全局管理权限；root 仅用于初始化。生产部署时建议进一步拆分只读账号与写入账号。')
    h2(doc, '7.2 SQL 注入防护')
    p(doc, '所有查询通过 MyBatis 的 #{} 参数占位符生成 PreparedStatement，禁止字符串拼接用户输入；'
           '动态条件使用 <if> 标签拼接结构而非数值。前端输入同时做长度与格式校验。')
    h2(doc, '7.3 凭证管理')
    p(doc, '数据库口令不写入源码与文档：后端 application.yml 仅引用环境变量 AIS_DB_PASSWORD，'
           '启动脚本从本地 config/local.env 读取并注入，该文件不纳入版本管理。')
    h2(doc, '7.4 后续工作')
    p(doc, '中期尚未实现登录、角色权限（监管员/调度员）与操作审计；计划在期末阶段增加用户表、'
           '角色-权限表与登录拦截器，并对关键写操作记录审计日志。')

    # ------------------------------------------------------------------
    h1(doc, '8 数据字典')
    p(doc, '以下字段信息由 information_schema 直接读取，与实际数据库结构一致。')
    for t in TABLES:
        h2(doc, f'8.{TABLES.index(t) + 1} {TABLE_CN[t]}（{t}）')
        rows = col_rows(t)
        table(doc, ['字段', '类型', '可空', '默认值', '键/约束', '说明'], rows,
              widths=[3.2, 3.4, 1.2, 1.8, 3.0, 5.4], font_size=8)
        doc.add_paragraph()

    # ------------------------------------------------------------------
    h1(doc, '9 实际表结构与一致性')
    h2(doc, '9.1 表清单')
    rows = query("SELECT TABLE_NAME, TABLE_TYPE, ENGINE, TABLE_COLLATION FROM information_schema.TABLES "
                 "WHERE TABLE_SCHEMA='ais_monitor' ORDER BY TABLE_TYPE, TABLE_NAME")
    table(doc, ['对象', '类型', '引擎', '排序规则'],
          [[r[0], 'VIEW' if r[1] == 'VIEW' else 'BASE TABLE', r[2] or '-', r[3] or '-'] for r in rows],
          widths=[5.0, 3.0, 3.0, 5.0])
    p(doc, '视图：v_berth_occupancy（泊位占用）、v_dock_detail（停靠明细）、v_vessel_track_summary（船舶轨迹概要）、'
           'v_data_overview（数据总览），用于保证页面统计与 SQL 口径一致。')
    h2(doc, '9.2 与设计文档的一致性')
    p(doc, '通过 SHOW CREATE TABLE 与 information_schema 对照，实际表结构、字段类型、约束名与第 4、5、6 章设计一致；'
           '建表脚本 db/01_schema.sql 可重复执行，执行后结构完全重建。')

    # ------------------------------------------------------------------
    h1(doc, '10 与开题设计的差异')
    table(doc, ['项目', '开题设计', '中期实现', '原因'], [
        ['索引', 'idx_mmsi_timestamp 普通复合索引', '唯一复合索引 idx_track_mmsi_ts', '同时保证同船同时刻唯一，避免重复导入'],
        ['停靠表', 'DockID 代理主键', '保持一致，另加触发器', 'MySQL 无法用约束表达时段不重叠'],
        ['AISRaw', '未设计', '新增原始暂存表与批次表', '满足原始数据可追溯、重复导入可识别的要求'],
        ['数据来源', 'Kaggle 数据集', 'Kaggle（静态）+ NOAA（真实轨迹）', '原数据缺少时间与经纬度'],
        ['船名/IMO', '开题假设可获取', '按来源保留空值，不臆造', '原数据无此字段，避免造假'],
    ], widths=[2.6, 4.4, 4.6, 5.0])

    h1(doc, '11 参考资料')
    for t in ['[1] 同济大学 ADMIS 实验室. 数据库系统原理课程设计指南, 2026.',
              '[2] Oracle. MySQL 8.0 Reference Manual: InnoDB Storage Engine.',
              '[3] Oracle. MySQL 8.0 Reference Manual: CREATE TRIGGER / CHECK Constraints.',
              '[4] NOAA Office for Coastal Management. MarineCadastre AIS Data, 2023.',
              '[5] H. Yang, et al. Spatial-Temporal Data Mining for Ocean Science. ACM TKDD, 2025.']:
        p(doc, t, indent=False, size=9)

    doc.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()

