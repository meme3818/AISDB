# 基于 AIS 数据的船舶轨迹动态监管与港口查询系统

数据库系统原理课程设计（2026 秋）· 个人大作业 · 中期版本

> 姓名：顾艺　学号：2453343　专业：计算机科学与技术（国豪）

> **仓库说明**：本仓库收录系统源码、数据库脚本、文档与截图。为控制体积与版权，以下内容**未入库**，克隆后可按需重建：
>
> - `_env/`（JDK/Maven 运行时）、`node_modules/`、`backend/target/`、`frontend/dist/`：本地依赖与构建产物；
> - `data_raw/`（NOAA 原始压缩包 943 MB）、`archive/ais_data.csv`（Kaggle 原始 26 MB）、`data/processed/*.csv`：原始数据与清洗中间产物，重建方法见 [`data/README.md`](data/README.md)；数据格式示例见 [`data/samples/`](data/samples)；
> - `frontend/public/tiles/`：离线地图瓦片，运行 `node scripts/download_tiles.mjs` 重新下载；
> - `docs/课程材料/` 中的 PDF 与 DOCX：课程与开题材料，仅本地保留；
> - `config/local.env`：本地数据库口令（从 `config/local.env.example` 复制）。

---

## 1. 项目简介

系统面向海事监管员与港口调度员，提供三类能力：

- **船舶档案**：4,493 条档案的分页查询、MMSI/船型/船名检索、详情与维护，有关联轨迹时禁止删除；
- **轨迹查询**：按船舶与时间范围查询真实 AIS 轨迹，后端按时间排序并做时间/距离分段，前端地图按航速着色；
- **港口泊位**：8 个港口、24 个泊位的占用状态，靠泊登记、离港登记与在港船舶查询，时段冲突由数据库触发器强制。

数据分两类并在页面明确标注：

| 数据 | 来源 | 规模 |
| --- | --- | --- |
| 真实轨迹 | NOAA MarineCadastre AIS，2023-06-01（UTC） | 231,403 个轨迹点，603 艘船 |
| 静态档案 | Kaggle AIS Dataset (Simplified) | 358,337 行原始暂存，3,890 条暂定档案 |
| 港口/泊位 | 公开资料 + 演示数据（DEMO_SEED） | 8 港口 / 24 泊位 |

## 2. 中期交付物

| 交付物 | 路径 | 说明 |
| --- | --- | --- |
| 中期汇报 PPT | [`docs/中期汇报/中期汇报_顾艺_2453343.pptx`](docs/中期汇报/中期汇报_顾艺_2453343.pptx) | 10 页、16:9，每页含演讲备注 |
| 中期汇报讲稿 | [`docs/中期汇报/中期汇报讲稿_顾艺_2453343.docx`](docs/中期汇报/中期汇报讲稿_顾艺_2453343.docx) | 逐页讲稿、10 条预设问答、演示检查清单 |
| 数据库设计说明书 | [`docs/数据库设计说明书.docx`](docs/数据库设计说明书.docx) | 需求、E-R、3NF、物理设计、完整性、9 表数据字典 |
| 数据质量与字段映射报告 | [`docs/数据质量与字段映射报告.docx`](docs/数据质量与字段映射报告.docx) | 字段映射、清洗规则、质量统计、冲突清单、批次溯源 |
| 测试记录 | [`docs/测试记录.xlsx`](docs/测试记录.xlsx) | 功能 15、约束 15、性能 6、接口 18、截图清单 |
| 运行与截图指导 | [`docs/运行与截图指导.docx`](docs/运行与截图指导.docx) | 3 种启动方式、逐页截图、取证命令、演示脚本、排障 |
| 中期进展说明 | [`docs/中期进展说明.docx`](docs/中期进展说明.docx) | 完成情况对照、指标、风险计划、PPT 素材 |
| E-R 图 | [`docs/er_diagram.png`](docs/er_diagram.png) | 高清，可直接用于 PPT |

## 3. 技术栈

- 前端：Vue 3.5 + Vite 7 + Element Plus + ECharts 5 + Leaflet 1.9（瓦片离线部署）
- 后端：Spring Boot 3.3.5 + MyBatis 3.0.3 + Java 17
- 数据库：MySQL 8.0.43（InnoDB / utf8mb4），9 张表 + 4 个视图 + 5 个触发器 + 1 个存储过程

## 4. 目录结构

```text
中期/
├─ backend/                 Spring Boot 工程（pom.xml、src、target/ais-monitor.jar）
├─ frontend/                Vue 工程（src、public/tiles 离线地图瓦片）
├─ db/                      SQL 脚本
│  ├─ 00_drop_database.sql  整库删除（危险操作，与初始化分离）
│  ├─ 01_schema.sql         建表、CHECK、触发器、存储过程（可重复执行）
│  ├─ 02_seed_ports.sql     港口/泊位演示数据
│  ├─ 03_views.sql          统计与联查视图
│  └─ 90_constraint_tests.sql 15 项完整性约束验证
├─ scripts/                 数据处理、启动与文档生成脚本
│  ├─ extract_noaa.py       从 NOAA 日文件抽取区域轨迹
│  ├─ build_staging.py      清洗、字段映射、质量清单
│  ├─ import_data.py        批次化导入（幂等）
│  ├─ perf_test.py          索引对比测试
│  ├─ make_midterm_ppt.py   生成中期汇报 PPT
│  ├─ make_midterm_speech.py 生成中期汇报讲稿
│  ├─ make_*.py             设计说明书/质量报告/测试记录等文档生成
│  └─ start_*.ps1 / stop_all.ps1
├─ tests/api_test.ps1       18 项接口测试
├─ data/
│  ├─ processed/            清洗后的中间 CSV（可重建，见 data/README.md）
│  └─ reports/              质量、性能、约束、接口测试证据
├─ data_raw/                NOAA 原始压缩包（943 MB，不入库）
├─ archive/                 Kaggle 原始 CSV（溯源路径，勿改名，见 archive/README.md）
├─ docs/
│  ├─ 课程材料/             要求2.pdf、开题报告、中期工作需求文档
│  ├─ 中期汇报/             PPT、讲稿与本目录说明
│  ├─ 数据库设计说明书.docx
│  ├─ 数据质量与字段映射报告.docx
│  ├─ 测试记录.xlsx
│  ├─ 运行与截图指导.docx
│  ├─ 中期进展说明.docx
│  └─ er_diagram.png / er_diagram.html
├─ screenshots/             界面截图（7 张）
├─ config/                  local.env（本地数据库口令，不提交）、local.env.example
├─ _env/                    本地 JDK / Maven / MySQL 运行时（1.7 GB，不入库）
├─ .gitignore
└─ README.md
```

### 目录约定

- 根目录只放工程目录与 README；新增文档放 `docs/`，新增截图放 `screenshots/`，新增脚本放 `scripts/`。
- `archive/` 与 `data_raw/` 是原始数据，`archive/ais_data.csv` 的路径已被数据库批次与报告引用，**不要改名**。
- `data/processed/`、`backend/target/`、`frontend/node_modules/`、`_env/` 均为本地产物，已在 `.gitignore` 中排除，可按需清理并重建。
- `_tmp/` 只放生成过程中的临时文件，可随时删除。

## 5. 快速开始

### 5.1 从仓库克隆后的首次运行

```powershell
git clone https://github.com/meme3818/AISDB.git
cd AISDB
cd frontend; npm install; cd ..                 # 1) 安装前端依赖
copy config\local.env.example config\local.env  # 2) 填写数据库口令
node scripts\download_tiles.mjs                 # 3) 下载离线地图瓦片（可选，需联网）
```

数据准备（可选）：按 [`data/README.md`](data/README.md) 下载 NOAA 与 Kaggle 原始数据，依次运行
`scripts\extract_noaa.py`、`build_staging.py`、`import_data.py`；只查看界面时可跳过，但数据库需要有数据。

### 5.2 启动

前置：MySQL 已安装在 `C:\AISDB\mysql`（数据目录 `C:\AISDB\data`），JDK 17 位于 `_env/jdk-17.0.21+9`。

```powershell
# 一键启动（MySQL → 后端 → 前端 → 浏览器）
powershell -ExecutionPolicy Bypass -File scripts\start_all.ps1

# 或分别启动
powershell -ExecutionPolicy Bypass -File scripts\start_mysql.ps1
powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
powershell -ExecutionPolicy Bypass -File scripts\start_frontend.ps1
```

打开 <http://127.0.0.1:5173/#/dashboard>。

停止：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\stop_all.ps1
```

详细步骤、截图清单与演示脚本见 [`docs/运行与截图指导.docx`](docs/运行与截图指导.docx)。

## 6. 数据库

- 连接：`127.0.0.1:3307`，库 `ais_monitor`，账号 `ais_app`（口令见 `config/local.env`）
- 主要表：`vessel`、`track_point`、`port`、`berth`、`vessel_dock`、`ais_raw`、`import_batch`、`data_quality_issue`、`rejected_row`
- 核心索引：`track_point` 唯一复合索引 `idx_track_mmsi_ts (MMSI, Ts)`
- 关键约束：
  - 外键 RESTRICT：删除有轨迹/停靠记录的船舶会被拒绝；
  - CHECK：经纬度、航速/航向范围、出港不早于进港、MMSI 必须 9 位数字；
  - 触发器：同一泊位时段不重叠、同一船舶不同时占两个泊位、泊位状态同步。

重置结构（会清空数据）：

```powershell
$env:MYSQL_PWD="<你的数据库口令>"
Get-Content -Raw -Encoding UTF8 db\01_schema.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --default-character-set=utf8mb4
Get-Content -Raw -Encoding UTF8 db\02_seed_ports.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --default-character-set=utf8mb4
Get-Content -Raw -Encoding UTF8 db\03_views.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --default-character-set=utf8mb4
```

## 7. 数据流水线

```powershell
python scripts\extract_noaa.py    # 从 NOAA 日文件抽取区域数据（需 data_raw/NOAA_AIS_2023_06_01.zip）
python scripts\build_staging.py   # 清洗 + 字段映射 + 质量清单（需 archive/ais_data.csv）
python scripts\import_data.py     # 批次化导入（同一文件重复执行会跳过）
python scripts\perf_test.py       # 索引对比（创建 track_point_noindex 副本）
```

各文件的行数、大小与重建关系见 [`data/README.md`](data/README.md)。

## 8. 接口一览

| 分组 | 接口 |
| --- | --- |
| 船舶（6） | `GET /api/vessels`、`GET /api/vessels/{mmsi}`、`GET /api/vessels/types`、`POST /api/vessels`、`PUT /api/vessels/{mmsi}`、`DELETE /api/vessels/{mmsi}` |
| 轨迹（3） | `GET /api/tracks`、`GET /api/tracks/top-vessels`、`GET /api/tracks/range` |
| 港口泊位（5） | `GET /api/ports`、`GET /api/ports/{id}`、`GET /api/ports/{id}/berths`、`GET /api/berths`、`GET /api/berths/{id}` |
| 停靠（4） | `GET /api/docks`、`GET /api/docks/{id}`、`POST /api/docks`、`POST /api/docks/{id}/departure` |
| 统计（5） | `GET /api/stats/overview`、`/stats/ship-types`、`/stats/sources`、`/stats/points-by-hour`、`/system/info` |
| 数据管理（4） | `GET /api/admin/batches`、`/admin/issues`、`/admin/issue-types`、`/admin/rejects` |

合计 27 个；统一响应 `{"code":0,"message":"OK","data":...}`，错误时 `code` 与 HTTP 状态码对应（400/404/409/500）。

## 9. 测试

```powershell
powershell -ExecutionPolicy Bypass -File tests\api_test.ps1     # 18 项接口测试
# 约束测试（12 类违规应全部报错，另 3 项为正常/清理/一致性检查）
$env:MYSQL_PWD="<你的数据库口令>"
Get-Content -Raw -Encoding UTF8 db\90_constraint_tests.sql | C:\AISDB\mysql\bin\mysql.exe -h 127.0.0.1 -P 3307 -u ais_app --force ais_monitor
```

结果见 [`docs/测试记录.xlsx`](docs/测试记录.xlsx) 与 `data/reports/`。

## 10. 文档索引

| 文件 | 内容 |
| --- | --- |
| `docs/课程材料/要求2.pdf` | 课程设计指南 2026（时间安排、评分比例、提交要求）〔仅本地保留，未公开〕 |
| `docs/课程材料/数据库大作业报告.docx` | 开题报告〔仅本地保留，未公开〕 |
| `docs/课程材料/中期工作需求文档.docx` | 中期范围与验收口径〔仅本地保留，未公开〕 |
| `docs/数据库设计说明书.docx` | 需求、E-R、3NF、物理设计、完整性、数据字典（约 15 页） |
| `docs/数据质量与字段映射报告.docx` | 字段映射、清洗规则、质量统计、冲突清单、批次追溯 |
| `docs/测试记录.xlsx` | 功能 15 项、约束 15 项、性能 6 项、接口 18 项、截图清单 |
| `docs/运行与截图指导.docx` | 启动步骤、逐页截图指导、取证命令、演示脚本、FAQ |
| `docs/中期进展说明.docx` | 完成情况对照、指标、风险、计划、前沿调研素材、PPT 十页大纲 |
| `docs/中期汇报/` | 中期汇报 PPT 与讲稿 |
| `docs/er_diagram.png` | E-R 图（高清，可直接用于 PPT） |

## 11. 说明

- 数据均为公开数据或明确标注的演示数据；页面、文档均区分“真实 AIS”与“演示”。
- 数据库口令不写入源码与公开文档：`application.yml` 读取环境变量，启动脚本从 `config/local.env` 注入，该文件不纳入版本管理。
- 本项目为课程作业，禁止抄袭；引用文献已在设计说明书中标注。
