# 索引性能对比测试（track_point 有/无 (MMSI, Ts) 索引）

- 测试船舶: `368159190`
- 数据量: track_point 231,403 行；副本 track_point_noindex 231403 行（仅主键）
- 计时方式: 同一 MySQL 会话内 `SET profiling=1` + `SHOW PROFILES`，每组执行 5 次取中位数

| 场景 | 时间范围 (UTC) | 有索引中位数 (ms) | 无索引中位数 (ms) | 加速比 |
| --- | --- | ---: | ---: | ---: |
| 4h | 2023-06-01 08:00:00 ~ 2023-06-01 12:00:00 | 1.098 | 89.331 | 81.4x |
| day | 2023-06-01 00:00:00 ~ 2023-06-01 23:59:59 | 4.819 | 88.876 | 18.4x |

## 执行计划（有索引）

```
id	select_type	table	partitions	type	possible_keys	key	key_len	ref	rows	filtered	Extra
1	SIMPLE	track_point	NULL	range	idx_track_mmsi_ts,idx_track_ts	idx_track_mmsi_ts	41	NULL	224	100.00	Using index condition
```

## EXPLAIN ANALYZE（有索引）

```
-> Aggregate: count(0), avg(track_point.SOG)  (cost=123 rows=1) (actual time=0.745..0.745 rows=1 loops=1)
    -> Index range scan on track_point using idx_track_mmsi_ts over (MMSI = '368159190' AND '2023-06-01 08:00:00' <= Ts <= '2023-06-01 12:00:00'), with index condition: ((track_point.MMSI = '368159190') and (track_point.Ts between '2023-06-01 08:00:00' and '2023-06-01 12:00:00'))  (cost=101 rows=224) (actual time=0.224..0.705 rows=224 loops=1)

```

## EXPLAIN ANALYZE（无索引副本）

```
-> Aggregate: count(0), avg(track_point_noindex.SOG), min(track_point_noindex.Ts), max(track_point_noindex.Ts)  (cost=23398 rows=1) (actual time=104..104 rows=1 loops=1)
    -> Filter: ((track_point_noindex.MMSI = '368159190') and (track_point_noindex.Ts between '2023-06-01 08:00:00' and '2023-06-01 12:00:00'))  (cost=23141 rows=2571) (actual time=29.8..104 rows=224 loops=1)
        -> Table scan on track_point_noindex  (cost=23141 rows=231403) (actual time=0.473..75 rows=231403 loops=1)

```