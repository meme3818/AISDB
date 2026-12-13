# archive（原始数据归档）

本目录只保存一份 Kaggle 原始数据：`ais_data.csv`（358,351 行，约 26 MB）。

**请勿改名或移动。** 该相对路径 `archive/ais_data.csv` 已经写入：

- 数据库 `import_batch.SourceFile` 与 `ais_raw.SourceFile`；
- `data/reports/csv_quality_report.json` 的 `source_csv` 字段；
- `docs/数据质量与字段映射报告.docx` 与数据质量页面截图。

移动后会破坏“从页面 → 批次 → 来源行号 → 原始文件”的追溯链。新增原始数据请放到 `data_raw/`，不要覆盖本文件。
