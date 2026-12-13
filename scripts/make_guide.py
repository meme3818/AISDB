# -*- coding: utf-8 -*-
"""Build 运行与截图指导.docx"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx_common import (add_page_number, add_picture_centered, bullet, caption, code_block, cover, h1, h2,
                         h3, new_document, p, table)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', '运行与截图指导.docx')
SHOTS = os.path.join(ROOT, 'screenshots')


def main():
    doc = new_document()
    add_page_number(doc.sections[0], '运行与截图指导  ·  第 ')
    cover(doc, '运行与截图指导',
          '基于 AIS 数据的船舶轨迹动态监管与港口查询系统',
          ['适用：中期演示、验收与汇报截图', '姓名：顾艺    学号：2453343', '版本：V1.0', '日期：2026 年 11 月'])

    h1(doc, '1 你将得到什么')
    p(doc, '本指导帮助你在一台已经配置好的 Windows 电脑上启动系统、逐项验证功能，并按要求完成截图，'
           '用于期中汇报 PPT 与测试记录。按第 2 章启动、第 3 章操作、第 4 章取证，全部流程约 30 分钟。')
    table(doc, ['内容', '位置', '说明'], [
        ['项目根目录', r'C:\Users\guyi2\Desktop\作业\数据库原理\个人大作业\中期', '所有源码、脚本、文档都在这里'],
        ['后端', r'中期\backend', 'Spring Boot 3.3.5 + MyBatis，端口 8080'],
        ['前端', r'中期\frontend', 'Vue 3 + Vite，端口 5173'],
        ['数据库脚本', r'中期\db', '建表、种子数据、视图、约束测试'],
        ['数据处理脚本', r'中期\scripts', '抽取、清洗、导入、性能测试、启动脚本'],
        ['界面截图', r'中期\screenshots', '已生成的 7 张参考截图，可直接使用或重拍'],
        ['文档', r'中期\docs', '设计说明书、数据质量报告、测试记录、本指导、E-R 图'],
        ['MySQL 引擎', r'C:\AISDB\mysql', r'MySQL 8.0.43，数据目录 C:\AISDB\data'],
        ['JDK 17', r'中期\_env\jdk-17.0.21+9', '后端运行环境（已内置，无需另装）'],
    ], widths=[3.6, 8.6, 4.4], font_size=8.5)

    h1(doc, '2 启动系统')
    h2(doc, '2.1 方式 A：一键启动（推荐）')
    p(doc, '在项目根目录空白处按住 Shift + 右键 → “在此处打开 PowerShell 窗口”，然后执行：')
    code_block(doc, r'powershell -ExecutionPolicy Bypass -File scripts\start_all.ps1')
    p(doc, '脚本会依次完成：启动 MySQL（3307）→ 新窗口启动后端（8080）→ 新窗口启动前端（5173）→ '
           '等待后端就绪 → 自动打开浏览器。你会看到两个新窗口，分别输出后端日志和前端日志，'
           '演示结束前不要关闭。')
    p(doc, '浏览器地址：http://127.0.0.1:5173/#/dashboard')
    h2(doc, '2.2 方式 B：三个终端分别启动（需要讲解时更直观）')
    p(doc, '打开 3 个 PowerShell 窗口，都先进入项目根目录，然后分别执行：')
    table(doc, ['顺序', '窗口', '命令', '成功标志'], [
        ['1', '数据库', r'powershell -ExecutionPolicy Bypass -File scripts\start_mysql.ps1',
         '输出 [OK] MySQL 已启动：127.0.0.1:3307'],
        ['2', '后端', r'powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1',
         '日志出现 Started AisMonitorApplication in ... seconds'],
        ['3', '前端', r'powershell -ExecutionPolicy Bypass -File scripts\start_frontend.ps1',
         '输出 Local: http://127.0.0.1:5173/'],
    ], widths=[1.2, 1.8, 8.4, 5.0], font_size=8.5)
    p(doc, '三个组件都就绪后再打开浏览器。后端首次启动约 8–15 秒，期间页面会提示“网络错误”，刷新即可。')
    h2(doc, '2.3 启动是否成功：30 秒自检')
    p(doc, '在浏览器依次打开下面两个地址，能看到 JSON 即说明“数据库—接口—页面”已经贯通：')
    code_block(doc, 'http://127.0.0.1:8080/api/stats/overview\n'
                    'http://127.0.0.1:8080/api/system/info')
    p(doc, 'overview 返回的 vesselCount 应为 4493、trackPointCount 应为 231403；'
           'system/info 返回的 dbVersion 应为 8.0.43。若数字为 0，说明数据库没有导入，见第 7 章。')

    h1(doc, '3 页面操作与截图指导')
    p(doc, '截图工具：Win + Shift + S 选取窗口区域，或 Alt + PrintScreen 截当前窗口。'
           '建议统一使用 1600×900 以上的浏览器窗口宽度，保存为 PNG，文件名按本节给出的名称，'
           '统一放在 screenshots 目录下。下面每张图都标注了可直接对应的 PPT 页码。')
    h2(doc, '3.1 数据概览（PPT 第 3 页：数据核查与处理）')
    p(doc, '操作：打开 http://127.0.0.1:5173/#/dashboard，等待 2 秒让图表加载完成。')
    for t in ['画面应包含：顶部 6 个统计卡片（船舶 4,493、轨迹点 231,403、有轨迹船舶 603、港口/泊位 8/24、当前在港、原始暂存 358,337）；',
              '船舶类型分布环形图、轨迹点时段分布柱状图、档案数据来源环形图；',
              '右下角“数据口径与运行环境”：数据库版本 8.0.43、轨迹来源 NOAA 2023-06-01、数据性质“真实数据”。']:
        bullet(doc, t)
    p(doc, '建议文件名：screenshots/01_数据概览.png。要点：一定要把“真实 AIS 轨迹”标签和数据库版本拍进去。')
    add_picture_centered(doc, os.path.join(SHOTS, 'dashboard.png'), 16)
    caption(doc, '参考截图：数据概览（可直接使用，也可按上述步骤重拍）')

    h2(doc, '3.2 船舶档案（PPT 第 6 页）')
    p(doc, '操作：左侧菜单进入“船舶档案”。默认按“真实 AIS 船舶优先”排序，第一页即可看到 CMA CGM LYRA、'
           'MAERSK EVORA 等真实船舶。')
    for t in ['在 MMSI 输入框输入 366629000，点击查询，应只剩 1 条：HORIZON SPIRIT，Cargo，272×30 m，574 个轨迹点；',
              '清空条件后切换“船型”下拉为 Cargo，验证筛选；翻到第 2 页验证分页；',
              '点击该行“详情”，右侧弹出抽屉：MMSI、船名、IMO、呼号、尺寸、数据来源、关联轨迹点数，'
              '以及“存在关联记录，删除将被外键拒绝”的黄色提示。']:
        bullet(doc, t)
    p(doc, '建议文件名：screenshots/02_船舶列表.png、screenshots/03_船舶详情.png。'
           'PPT 第 6 页建议放“列表 + 详情抽屉”两张，或列表一张。')
    add_picture_centered(doc, os.path.join(SHOTS, 'vessel_detail.png'), 16)
    caption(doc, '参考截图：船舶详情抽屉（演示时可现场点击“详情”重拍）')

    h2(doc, '3.3 轨迹查询（PPT 第 7 页，最重要）')
    p(doc, '操作：左侧菜单进入“轨迹查询”，选择船舶 366629000（HORIZON SPIRIT），'
           '开始时间 2023-06-01 00:00:00，结束时间 2023-06-01 23:59:59，点击“查询轨迹”。')
    p(doc, '也可以直接使用带参数的链接，省去选择步骤：')
    code_block(doc, 'http://127.0.0.1:5173/#/track?mmsi=366629000')
    for t in ['画面应包含：6 个统计卡片（轨迹点 574、分段 4、里程 61.43 km、平均航速 3.09 kn、最大 20.5 kn、持续 23h56m）；',
              '橙色提示条“检测到 3 处时间间隔过大或位置跳变，折线已分段绘制”；',
              '地图上的真实海岸线与港口、按航速着色的轨迹点、起终点标记、右下角图例与 “© OpenStreetMap contributors”；',
              '右侧点位列表（时间、航速、航向、经纬度）与底部“数据来源：NOAA MarineCadastre …”。']:
        bullet(doc, t)
    p(doc, '再演示时间范围变化：点击“上午”，点数与路径随之变化，说明查询条件真实生效。')
    p(doc, '建议文件名：screenshots/04_轨迹查询.png。要点：地图、统计、数据来源三要素必须同框。')
    add_picture_centered(doc, os.path.join(SHOTS, 'track_cargo.png'), 16)
    caption(doc, '参考截图：真实 AIS 轨迹（洛杉矶/长滩港，2023-06-01 UTC）')

    h2(doc, '3.4 港口泊位（PPT 第 8 页）')
    p(doc, '操作：左侧菜单进入“港口泊位”，默认选中洛杉矶港。')
    for t in ['先拍一张“占用状态”：2 号泊位显示“占用”、当前船舶、进港时间，操作列出现“离港登记”；',
              '点击右上“靠泊登记”，弹出窗口：选择船舶（输入 366629000 搜索）、选择空闲泊位、进港时间，'
              '点击“确认靠泊”，泊位变为占用；',
              '点击该泊位的“离港登记”并确认，泊位恢复“空闲”，停靠记录状态变为“已离港”；',
              '把“停靠记录”切换为“全部记录”，可以看到历史记录。']:
        bullet(doc, t)
    p(doc, '建议文件名：screenshots/05_港口泊位.png、screenshots/06_靠泊登记.png。'
           'PPT 第 8 页建议放“泊位占用 + 靠泊弹窗”，并口述触发器约束。')
    add_picture_centered(doc, os.path.join(SHOTS, 'ports.png'), 16)
    caption(doc, '参考截图：港口泊位与占用状态')

    h2(doc, '3.5 数据质量（PPT 第 3 页或备用页）')
    p(doc, '操作：左侧菜单进入“数据质量”。')
    for t in ['导入批次表：3 个批次的输入/成功/拒绝行数、SHA-256、状态 SUCCESS；',
              '质量问题类型：重复字段组合 1,425、静态属性冲突 94、非法 MMSI 5、多源并存 1；',
              '质量问题清单与“被拒绝的原始行”（含来源行号与原因）。']:
        bullet(doc, t)
    p(doc, '建议文件名：screenshots/07_数据质量.png。')
    add_picture_centered(doc, os.path.join(SHOTS, 'data.png'), 16)
    caption(doc, '参考截图：数据质量与导入批次')

    h1(doc, '4 数据库取证（PPT 第 4、8、10 页）')
    p(doc, '以下命令都在项目根目录执行。数据库账号：ais_app，口令见 config\\local.env，端口 3307。'
           '建议用 PowerShell 窗口执行后截图，作为“真实运行”的证据。')
    h2(doc, '4.1 连接数据库')
    code_block(doc, r'$env:MYSQL_PWD="<本地数据库口令>"' + '\n' +
                    r'C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app ais_monitor')
    h2(doc, '4.2 表结构与行数（PPT 第 4 页）')
    code_block(doc, 'SHOW TABLES;\n'
                    'SHOW CREATE TABLE track_point\\G\n'
                    'SELECT * FROM v_data_overview\\G')
    p(doc, '截图要点：能看到 6 张业务表 + 暂存/批次/质量表，以及 v_data_overview 的 12 个统计值。')
    h2(doc, '4.3 完整性约束测试（PPT 第 8 页，强烈建议现场演示）')
    p(doc, '运行约束测试脚本，12 类违规操作应全部报错：')
    code_block(doc, r'$env:MYSQL_PWD="<本地数据库口令>"' + '\n' +
                    r'Get-Content -Raw -Encoding UTF8 db\90_constraint_tests.sql | ' +
                    '\n  C:\\AISDB\\mysql\\bin\\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --force ais_monitor')
    p(doc, '预期输出（节选）：ERROR 1644 BERTH_CONFLICT、VESSEL_CONFLICT、INVALID_TIME、BERTH_TOO_SMALL；'
           'ERROR 1452/1451 外键；ERROR 3819 CHECK；ERROR 1062 主键/唯一键。完整输出见 '
           'data\\reports\\constraint_tests.log。')
    p(doc, '截图建议：截取命令行中连续几条 ERROR 的输出，能同时看到 SQL 与报错信息。')
    h2(doc, '4.4 索引执行计划（PPT 第 8 页 / 测试记录）')
    p(doc, '重新运行索引对比测试（会创建只读副本表，约 10 秒）：')
    code_block(doc, r'python scripts\perf_test.py')
    p(doc, '预期输出：')
    code_block(doc, '4h  1.098 ms vs 89.331 ms  x 81.4\n'
                    'day 4.819 ms vs 88.876 ms  x 18.4\n'
                    'saved reports')
    p(doc, '生成的 data\\reports\\perf_report.md 中保存了执行计划：有索引为 Index range scan，'
           '无索引为 Table scan（231,403 行）。若 python 命令不可用，可直接用系统 python。')
    h2(doc, '4.5 数据核对（PPT 第 3 页）')
    code_block(doc, 'SELECT COUNT(*) FROM vessel;        -- 4493\n'
                    'SELECT COUNT(*) FROM track_point;   -- 231403\n'
                    'SELECT COUNT(*) FROM ais_raw;       -- 358337\n'
                    'SELECT COUNT(*) FROM rejected_row;  -- 14\n'
                    'SELECT IssueType, COUNT(*) FROM data_quality_issue GROUP BY IssueType;')

    h1(doc, '5 五分钟演示脚本（按 PPT 顺序）')
    table(doc, ['时间', '操作', '讲述要点'], [
        ['0:00', '打开数据概览', '真实 AIS 数据规模：4,493 艘、23.1 万轨迹点；数据库 8.0.43'],
        ['0:40', '船舶档案输入 366629000 查询 → 详情', '档案来自 NOAA 真实 AIS；存在轨迹时禁止删除（外键）'],
        ['1:30', '轨迹查询（HORIZON SPIRIT）', '按时间排序、按航速着色、跳变分段；数据来源与 UTC 口径'],
        ['2:40', '切换时间范围（上午/下午）', '查询条件真实生效，点数与路径变化'],
        ['3:10', '港口泊位：靠泊登记 → 占用 → 离港', '同一泊位不可重复占用（触发器）；状态同步'],
        ['4:10', '命令行运行约束测试脚本', '12 类违规全部被数据库拒绝'],
        ['4:40', '命令行执行 EXPLAIN', '复合索引 (MMSI, Ts) 命中 range scan，加速 81 倍'],
    ], widths=[2.0, 7.6, 7.0], font_size=8.5)

    h1(doc, '6 常见问题')
    qa = [
        ('页面提示“网络错误”或一直转圈', '后端未启动或尚未就绪。查看后端窗口是否有 Started AisMonitorApplication；'
                                        '或浏览器直接打开 http://127.0.0.1:8080/api/stats/overview 测试。'),
        ('MySQL 启动失败 / 端口 3307 被占用', '先运行 scripts\\stop_all.ps1 结束残留进程，再 start_mysql.ps1；'
                                              '若仍失败查看 C:\\AISDB\\data\\error.log。'),
        ('后端启动报 Access denied for user', 'config\\local.env 中的口令与数据库不一致。'
                                              '可运行 scripts\\start_mysql.ps1 后用 mysql 客户端确认账号。'),
        ('地图是空白/灰色', '地图瓦片在 frontend\\public\\tiles 下（离线可用）。若缺失，运行 '
                            'node scripts\\download_tiles.mjs 重新下载（需联网）。'),
        ('图表不显示或页面样式错乱', '浏览器缩放到 100%，或按 Ctrl+F5 强制刷新。'),
        ('npm install 很慢或失败', '项目已内置 node_modules，正常无需重装；如需重装，先设置淘宝镜像：'
                                   'npm config set registry https://registry.npmmirror.com。'),
        ('中文显示为乱码（命令行）', 'PowerShell 执行 chcp 65001；数据库与页面本身均为 utf8mb4，不受影响。'),
        ('想重新导入数据', '见 7.2，注意会清空现有数据。'),
    ]
    for q, a in qa:
        bullet(doc, f'{q}：{a}')

    h1(doc, '7 重置与重新导入')
    h2(doc, '7.1 只重置数据库结构（保留数据文件）')
    code_block(doc, r'$env:MYSQL_PWD="<本地数据库口令>"' + '\n' +
                    r'Get-Content -Raw -Encoding UTF8 db\01_schema.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --default-character-set=utf8mb4' + '\n' +
                    r'Get-Content -Raw -Encoding UTF8 db\02_seed_ports.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --default-character-set=utf8mb4' + '\n' +
                    r'Get-Content -Raw -Encoding UTF8 db\03_views.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --default-character-set=utf8mb4')
    p(doc, '注意：01_schema.sql 会删除并重建全部表，数据会丢失。仅用于演示前恢复初始状态。')
    h2(doc, '7.2 从原始数据重新走全流程')
    code_block(doc, r'python scripts\build_staging.py   # 清洗、字段映射、生成暂存文件\n'
                    r'python scripts\import_data.py     # 导入 vessel / ais_raw / track_point，自动登记批次')
    p(doc, '两条命令都需要在虚拟环境或带 pandas 的 Python 下运行；本机已安装（见 README）。'
           '重复执行会被批次哈希识别并跳过，不会重复追加。')
    h2(doc, '7.3 重新构建后端')
    code_block(doc, r'$env:JAVA_HOME="<项目根>\_env\jdk-17.0.21+9"' + '\n' +
                    r'.\_env\apache-maven-3.9.16\bin\mvn.cmd -s _env\maven-settings.xml -f backend\pom.xml -DskipTests package')

    h1(doc, '8 提交材料清单')
    table(doc, ['材料', '文件/目录', '状态'], [
        ['源代码', 'backend/、frontend/、scripts/、tests/', '已完成'],
        ['建表与初始化脚本', 'db/01_schema.sql、02_seed_ports.sql、03_views.sql', '已完成'],
        ['数据清洗导入脚本', 'scripts/build_staging.py、import_data.py、extract_noaa.py', '已完成'],
        ['字段映射与数据质量记录', 'docs/数据质量与字段映射报告.docx、data/processed/、data/reports/', '已完成'],
        ['E-R 图与数据字典', 'docs/er_diagram.png、docs/数据库设计说明书.docx 第 8 章', '已完成'],
        ['运行说明', 'docs/运行与截图指导.docx（本文件）、README.md', '已完成'],
        ['测试记录', 'docs/测试记录.xlsx、data/reports/constraint_tests.log', '已完成'],
        ['功能截图', 'screenshots/', '已生成，可按第 3 章重拍'],
        ['汇报 PPT（约 10 页）', '—', '另行制作'],
    ], widths=[5.4, 9.2, 2.6])

    doc.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()


