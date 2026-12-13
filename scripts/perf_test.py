"""Index vs. no-index performance comparison on a test copy.

Creates track_point_noindex (same data, primary key only), runs the same
trajectory queries 5 times on both tables inside one MySQL session using
SHOW PROFILES for server-side timing, and records EXPLAIN ANALYZE plans.
"""
import json
import os
import re
import statistics
import subprocess

from db_config import mysql_env, mysql_exe

MYSQL = mysql_exe()
ENV = mysql_env()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, 'data', 'reports')


def run_sql(sql, force=False):
    cmd = [MYSQL, '-h127.0.0.1', '-P3307', '-uais_app', '--default-character-set=utf8mb4', '-N', '-B', 'ais_monitor']
    if force:
        cmd.insert(-1, '--force')
    p = subprocess.run(cmd, input=sql.encode('utf-8'), cwd=ROOT, env=ENV,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')


def ensure_copy():
    code, out, err = run_sql("""
DROP TABLE IF EXISTS track_point_noindex;
CREATE TABLE track_point_noindex (
  TrackID BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  MMSI CHAR(9) NOT NULL,
  Ts DATETIME NOT NULL,
  Latitude DECIMAL(9,6) NOT NULL,
  Longitude DECIMAL(9,6) NOT NULL,
  SOG DECIMAL(5,2) NULL,
  COG DECIMAL(5,2) NULL,
  Heading SMALLINT NULL,
  NavStatus VARCHAR(48) NULL,
  SourceBatch BIGINT UNSIGNED NULL,
  SourceRow INT UNSIGNED NULL,
  PRIMARY KEY (TrackID)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO track_point_noindex (TrackID, MMSI, Ts, Latitude, Longitude, SOG, COG, Heading, NavStatus, SourceBatch, SourceRow)
SELECT TrackID, MMSI, Ts, Latitude, Longitude, SOG, COG, Heading, NavStatus, SourceBatch, SourceRow FROM track_point;
""")
    if code != 0:
        raise SystemExit(err)
    code, out, err = run_sql('SELECT COUNT(*) FROM track_point_noindex;')
    return int(out.strip())


def build_batch(vessel, start, end, table):
    """5 repetitions of one query on one table (profiling stays on for the session)."""
    parts = ['SET profiling = 1;']
    for _ in range(5):
        parts.append(
            f"SELECT COUNT(*) AS n, AVG(SOG) AS avg_sog, MIN(Ts) AS t0, MAX(Ts) AS t1 "
            f"FROM {table} WHERE MMSI = '{vessel}' AND Ts BETWEEN '{start}' AND '{end}';")
    parts.append('SHOW PROFILES;')
    return '\n'.join(parts)


def parse_profiles(out, table, start, end):
    """Match profile rows by the (comment-free) query text."""
    vals = []
    for line in out.splitlines():
        cols = line.split('\t')
        if len(cols) < 3:
            continue
        query = cols[2]
        if f'FROM {table} ' not in query:
            continue
        if "track_point_noindex" in table and "track_point_noindex" not in query:
            continue
        if table == 'track_point' and 'track_point_noindex' in query:
            continue
        if start not in query or end not in query:
            continue
        try:
            vals.append(float(cols[1]))
        except ValueError:
            pass
    return vals


def explain(sql):
    code, out, err = run_sql(sql)
    text = (out or err).strip()
    # mysql -N -B escapes embedded newlines/tabs inside a cell
    return text.replace('\\n', '\n').replace('\\t', '\t')


def main():
    code, out, err = run_sql("SELECT MMSI FROM v_vessel_track_summary ORDER BY PointCount DESC LIMIT 1;")
    vessel = out.strip()
    code, out, err = run_sql(f"SELECT MIN(Ts), MAX(Ts) FROM track_point WHERE MMSI='{vessel}';")
    min_ts, max_ts = out.strip().split('\t')
    day = min_ts[:10]

    cases = [
        ('4h', f'{day} 08:00:00', f'{day} 12:00:00'),
        ('day', f'{day} 00:00:00', f'{day} 23:59:59'),
    ]

    rows = ensure_copy()
    print('copy rows', rows)

    report = {'vessel': vessel, 'rows': rows, 'cases': []}
    for name, start, end in cases:
        idx_sql = build_batch(vessel, start, end, 'track_point')
        noidx_sql = build_batch(vessel, start, end, 'track_point_noindex')
        code1, out1, err1 = run_sql(idx_sql)
        code2, out2, err2 = run_sql(noidx_sql)
        idx_t = parse_profiles(out1, 'track_point', start, end)
        noidx_t = parse_profiles(out2, 'track_point_noindex', start, end)

        q = (f"SELECT COUNT(*) AS n, AVG(SOG) AS avg_sog, MIN(Ts) AS t0, MAX(Ts) AS t1 "
             f"FROM {{t}} WHERE MMSI = '{vessel}' AND Ts BETWEEN '{start}' AND '{end}'")
        plan_idx = explain('EXPLAIN ANALYZE ' + q.format(t='track_point') + ';')
        plan_noidx = explain('EXPLAIN ANALYZE ' + q.format(t='track_point_noindex') + ';')
        plan_idx_plain = explain('EXPLAIN ' + q.format(t='track_point') + ';')

        case = {
            'case': name,
            'start': start,
            'end': end,
            'indexed_runs_s': idx_t,
            'noindex_runs_s': noidx_t,
            'indexed_median_ms': round(statistics.median(idx_t) * 1000, 3) if idx_t else None,
            'noindex_median_ms': round(statistics.median(noidx_t) * 1000, 3) if noidx_t else None,
            'plan_indexed': plan_idx,
            'plan_noindex': plan_noidx,
            'plan_indexed_plain': plan_idx_plain,
        }
        speedup = None
        if case['indexed_median_ms'] and case['noindex_median_ms']:
            speedup = round(case['noindex_median_ms'] / case['indexed_median_ms'], 1)
        case['speedup'] = speedup
        report['cases'].append(case)
        print(name, case['indexed_median_ms'], 'ms vs', case['noindex_median_ms'], 'ms  x', speedup)

    os.makedirs(REP, exist_ok=True)
    with open(os.path.join(REP, 'perf_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    lines = ['# 索引性能对比测试（track_point 有/无 (MMSI, Ts) 索引）', '',
             f'- 测试船舶: `{vessel}`', f'- 数据量: track_point 231,403 行；副本 track_point_noindex {rows} 行（仅主键）',
             '- 计时方式: 同一 MySQL 会话内 `SET profiling=1` + `SHOW PROFILES`，每组执行 5 次取中位数',
             '', '| 场景 | 时间范围 (UTC) | 有索引中位数 (ms) | 无索引中位数 (ms) | 加速比 |',
             '| --- | --- | ---: | ---: | ---: |']
    for c in report['cases']:
        lines.append(f"| {c['case']} | {c['start']} ~ {c['end']} | {c['indexed_median_ms']} | "
                     f"{c['noindex_median_ms']} | {c['speedup']}x |")
    lines += ['', '## 执行计划（有索引）', '',
              '```', 'id\tselect_type\ttable\tpartitions\ttype\tpossible_keys\tkey\tkey_len\tref\trows\tfiltered\tExtra',
              report['cases'][0]['plan_indexed_plain'], '```', '',
              '## EXPLAIN ANALYZE（有索引）', '', '```', report['cases'][0]['plan_indexed'], '```', '',
              '## EXPLAIN ANALYZE（无索引副本）', '', '```', report['cases'][0]['plan_noindex'], '```']
    with open(os.path.join(REP, 'perf_report.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('saved reports')


if __name__ == '__main__':
    main()
