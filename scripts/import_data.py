"""Import staging files into MySQL through the mysql CLI.

Design notes
  * Every load is registered in import_batch with the SHA-256 of its source file.
    Re-running the same file is detected and skipped with an explicit message
    (requirement DATA02: no silent duplicate append).
  * NULL values are carried as the MySQL marker \\N from the staging files.
  * All SQL is streamed through stdin so that no non-ASCII path ever appears
    in the mysql client command line.
"""
import hashlib
import os
import subprocess
import sys

from db_config import mysql_env, mysql_exe

MYSQL = mysql_exe()
HOST, PORT, USER, DB = '127.0.0.1', '3307', 'ais_app', 'ais_monitor'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = mysql_env()

VESSELS = 'data/processed/vessels.csv'
RAW_ROWS = 'data/processed/ais_raw_rows.csv'
TRACK_POINTS = 'data/processed/track_points.csv'
QUALITY = 'data/processed/quality_issues.csv'
REJECTED = 'data/processed/rejected.csv'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def run_sql(sql, quiet=True):
    p = subprocess.run(
        [MYSQL, f'-h{HOST}', f'-P{PORT}', f'-u{USER}', '--local-infile=1',
         '--default-character-set=utf8mb4', '-N', '-B', DB],
        input=sql.encode('utf-8'), cwd=ROOT, env=ENV,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode('utf-8', 'replace'))
        raise SystemExit(f'mysql failed: {p.returncode}')
    out = p.stdout.decode('utf-8', 'replace').strip()
    if out and not quiet:
        print(out)
    return out


def count_lines(path):
    with open(path, 'rb') as f:
        return sum(1 for _ in f) - 1


def start_batch(name, source_file, sha, total, note):
    """Return (batch_id, created). If an identical successful batch exists, skip."""
    existing = run_sql(
        "SELECT BatchID FROM import_batch WHERE SourceFile='%s' AND FileSha256='%s' "
        "AND Status='SUCCESS' LIMIT 1;" % (source_file, sha))
    if existing:
        print(f'[SKIP] 批次已导入，未重复追加: {name} (BatchID={existing})')
        return int(existing), False
    run_sql(
        "INSERT INTO import_batch (BatchName, SourceFile, FileSha256, TotalRows, Status, Note) "
        "VALUES ('%s','%s','%s',%d,'RUNNING','%s');" % (name, source_file, sha, total, note))
    bid = int(run_sql(
        "SELECT BatchID FROM import_batch WHERE SourceFile='%s' AND FileSha256='%s' "
        "ORDER BY BatchID DESC LIMIT 1;" % (source_file, sha)))
    print(f'[BATCH] {name} -> BatchID={bid}, rows={total}')
    return bid, True


def finish_batch(bid, success, rejected, note=None):
    run_sql("UPDATE import_batch SET SuccessRows=%d, RejectedRows=%d, Status='SUCCESS'%s "
            "WHERE BatchID=%d;" % (success, rejected,
                                   (", Note=CONCAT(Note,' | %s')" % note) if note else '', bid))


def load_data(table, path, columns, batch_id, batch_column='ImportBatch'):
    extra = f'SET {batch_column} = {batch_id}' if batch_column else ''
    sql = (f"LOAD DATA LOCAL INFILE '{path}' INTO TABLE {table}\n"
           "CHARACTER SET utf8mb4\n"
           "FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '\"' LINES TERMINATED BY '\\r\\n'\n"
           "IGNORE 1 LINES\n"
           f"({columns})\n"
           f"{extra};\n")
    run_sql(sql)
    print(f'[LOAD] {table} <- {path}')


def main():
    run_sql('SET FOREIGN_KEY_CHECKS=1;')
    before = run_sql('SELECT COUNT(*) FROM vessel;')

    # ---------------- vessels ----------------
    sha = sha256(os.path.join(ROOT, VESSELS))
    total = count_lines(os.path.join(ROOT, VESSELS))
    bid, created = start_batch('VESSEL_PROFILE', VESSELS, sha, total,
                               'Kaggle 静态档案(众数规则)+NOAA 真实静态信息; 空值保留 NULL')
    if created:
        load_data('vessel', VESSELS,
                  'MMSI, ShipName, IMO, CallSign, ShipType, Length, Width, Draft, '
                  'DataSource, Quality, Remark', bid, batch_column=None)
        finish_batch(bid, total, 0)
    vessels_total = int(run_sql('SELECT COUNT(*) FROM vessel;'))

    # ---------------- raw staging (original Kaggle CSV) ----------------
    src = 'archive/ais_data.csv'
    sha_raw = sha256(os.path.join(ROOT, src))
    raw_total = count_lines(os.path.join(ROOT, RAW_ROWS))
    rejected_total = count_lines(os.path.join(ROOT, REJECTED))
    bid_raw, created_raw = start_batch(
        'KAGGLE_CSV_RAW', src, sha_raw, raw_total + rejected_total,
        '原始暂存导入: 行号溯源, 非法 MMSI 行隔离, 重复字段组合保留不删除')
    if created_raw:
        load_data('ais_raw', RAW_ROWS,
                  'MMSI, NavStatus, SOG, COG, Heading, ShipType, Width, Length, Draught, '
                  'SourceFile, SourceLine', bid_raw)
        run_sql(
            "LOAD DATA LOCAL INFILE '%s' INTO TABLE rejected_row\n"
            "CHARACTER SET utf8mb4\n"
            "FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '\"' LINES TERMINATED BY '\\r\\n'\n"
            "IGNORE 1 LINES (SourceLine, RawContent, Reason)\n"
            "SET BatchID = %d;" % (REJECTED, bid_raw))
        run_sql(
            "LOAD DATA LOCAL INFILE '%s' INTO TABLE data_quality_issue\n"
            "CHARACTER SET utf8mb4\n"
            "FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '\"' LINES TERMINATED BY '\\r\\n'\n"
            "IGNORE 1 LINES (MMSI, IssueType, FieldName, Detail, SourceFile);" % QUALITY)
        finish_batch(bid_raw, raw_total, rejected_total)

    # ---------------- track points ----------------
    sha_trk = sha256(os.path.join(ROOT, TRACK_POINTS))
    trk_total = count_lines(os.path.join(ROOT, TRACK_POINTS))
    bid_trk, created_trk = start_batch(
        'NOAA_TRACK_LA_20230601', TRACK_POINTS, sha_trk, trk_total,
        'NOAA MarineCadastre 2023-06-01 UTC, 洛杉矶/长滩 bbox; 已校验经纬度与时间')
    if created_trk:
        load_data('track_point', TRACK_POINTS,
                  'MMSI, Ts, Latitude, Longitude, SOG, COG, Heading, NavStatus, SourceRow',
                  bid_trk, batch_column='SourceBatch')
        finish_batch(bid_trk, trk_total, 0)

    # ---------------- demo dock events ----------------
    # 说明: berth 表的 AFTER INSERT 触发器会回写 berth.Status，因此这里必须使用
    #       字面量 INSERT，不能使用会读取 berth 的 INSERT ... SELECT（MySQL 限制）。
    existing_docks = int(run_sql('SELECT COUNT(*) FROM vessel_dock;'))
    if existing_docks == 0:
        berth_lax1 = int(run_sql("SELECT b.BerthID FROM berth b JOIN port p ON p.PortID=b.PortID "
                                 "WHERE p.PortCode='USLAX' AND b.BerthName='1号泊位';"))
        berth_lax2 = int(run_sql("SELECT b.BerthID FROM berth b JOIN port p ON p.PortID=b.PortID "
                                 "WHERE p.PortCode='USLAX' AND b.BerthName='2号泊位';"))
        berth_lgb1 = int(run_sql("SELECT b.BerthID FROM berth b JOIN port p ON p.PortID=b.PortID "
                                 "WHERE p.PortCode='USLGB' AND b.BerthName='A泊位';"))
        v_big = run_sql("SELECT MMSI FROM vessel WHERE DataSource='NOAA_AIS' AND ShipName IS NOT NULL "
                        "AND Length BETWEEN 150 AND 300 ORDER BY MMSI LIMIT 1;")
        v_big2 = run_sql("SELECT MMSI FROM vessel WHERE DataSource='NOAA_AIS' AND ShipName IS NOT NULL "
                         "AND Length BETWEEN 150 AND 300 ORDER BY MMSI DESC LIMIT 1;")
        v_small = run_sql("SELECT MMSI FROM vessel WHERE DataSource='NOAA_AIS' AND ShipName IS NOT NULL "
                          "AND Length BETWEEN 80 AND 140 ORDER BY MMSI LIMIT 1;")
        run_sql(f"""
INSERT INTO vessel_dock (MMSI, BerthID, ArrivalTime, DepartureTime, DataSource, Note) VALUES
 ('{v_big}', {berth_lax1}, NOW() - INTERVAL 30 HOUR, NOW() - INTERVAL 18 HOUR, 'DEMO', '演示数据：已完成的靠泊事件'),
 ('{v_big2}', {berth_lgb1}, NOW() - INTERVAL 26 HOUR, NOW() - INTERVAL 10 HOUR, 'DEMO', '演示数据：已完成的靠泊事件'),
 ('{v_small}', {berth_lax2}, NOW() - INTERVAL 7 HOUR, NULL, 'DEMO', '演示数据：当前在港（进行中）');
""")
        print('[SEED] vessel_dock demo events inserted')

    # ---------------- report ----------------
    print('\n=== import summary ===')
    print(run_sql("SELECT BatchID, BatchName, TotalRows, SuccessRows, RejectedRows, Status FROM import_batch ORDER BY BatchID;"))
    print('\n=== table row counts ===')
    print(run_sql("""
SELECT 'vessel' AS t, COUNT(*) AS n FROM vessel
UNION ALL SELECT 'track_point', COUNT(*) FROM track_point
UNION ALL SELECT 'ais_raw', COUNT(*) FROM ais_raw
UNION ALL SELECT 'port', COUNT(*) FROM port
UNION ALL SELECT 'berth', COUNT(*) FROM berth
UNION ALL SELECT 'vessel_dock', COUNT(*) FROM vessel_dock
UNION ALL SELECT 'data_quality_issue', COUNT(*) FROM data_quality_issue
UNION ALL SELECT 'rejected_row', COUNT(*) FROM rejected_row;"""))
    print('\n=== overview view ===')
    print(run_sql('SELECT * FROM v_data_overview\\G'))


if __name__ == '__main__':
    main()

