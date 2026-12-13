# data（数据与测试证据）

## 目录用途

| 路径 | 内容 | 是否可重建 | 是否入库 |
| --- | --- | --- | --- |
| `data_raw/` | NOAA 原始日文件 `NOAA_AIS_2023_06_01.zip`（943 MB） | 可重新下载 | 否（`.gitignore`） |
| `archive/` | Kaggle 原始 `ais_data.csv`（358,351 行） | 可重新下载 | 否（溯源路径，勿改名） |
| `data/processed/` | 清洗与导入的中间 CSV | **是**，由 `scripts/` 重新生成 | 否（`.gitignore`） |
| `data/reports/` | 质量、性能、约束、接口、重复导入的测试证据 | 否，属于交付证据 | 是 |

## processed 文件说明

| 文件 | 行数 / 大小 | 生成脚本 | 用途 |
| --- | --- | --- | --- |
| `ais_raw_rows.csv` | 358,337 行 / 约 34 MB | `build_staging.py` | 进入 `ais_raw` 的原始字段子集 |
| `vessels.csv` | 4,493 行 / 约 0.4 MB | `build_staging.py` | 暂定档案（众数规则 + 确定性平票） |
| `island_conflicts.csv` | 79 行 | `build_staging.py` | 静态属性冲突清单（按 MMSI） |
| `quality_issues.csv` | 1,525 行 | `build_staging.py` | 进入 `data_quality_issue` 的问题清单 |
| `rejected.csv` | 14 行 | `build_staging.py` | 非法 MMSI 隔离记录 |
| `noaa_points_la.csv` | 232,282 行 / 约 21 MB | `extract_noaa.py` | 洛杉矶/长滩区域轨迹点 |
| `noaa_vessel_static.csv` | 603 艘 | `extract_noaa.py` | NOAA 当日静态船档 |
| `track_points.csv` | 231,403 行 / 约 19 MB | `extract_noaa.py` + 清洗 | 进入 `track_point` 的轨迹点 |

## reports 文件说明

| 文件 | 内容 |
| --- | --- |
| `csv_quality_report.json` | 总账：输入量、缺失、重复、冲突、入库/丢弃计数 |
| `constraint_tests.log` | `db/90_constraint_tests.sql` 的 15 项执行输出，12 类违规全部报错 |
| `perf_report.md` / `perf_report.json` | 有/无 `(MMSI, Ts)` 索引的耗时与 EXPLAIN ANALYZE |
| `api_test_result.json` | 18 项接口测试结果 |
| `duplicate_import_run.log` | 同批次重复导入全部 SKIP 的日志 |
| `noaa_extract_stats.json` | NOAA 区域抽取统计 |

## 重建命令

```powershell
python scripts\extract_noaa.py     # 需要 data_raw\NOAA_AIS_2023_06_01.zip
python scripts\build_staging.py    # 需要 archive\ais_data.csv
python scripts\import_data.py      # 批次化导入（幂等）
python scripts\perf_test.py        # 索引对比
```

> `data/processed/` 里的 CSV 是中间产物，可以删除后重建；`data/reports/` 里的日志与报告是测试证据，不要覆盖。
