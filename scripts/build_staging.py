"""Build staging files for the AIS course project.

Inputs
  archive/ais_data.csv                       original Kaggle "AIS Dataset (Simplified)"
  data/processed/noaa_points_la.csv          extracted NOAA track points (LA bbox, 2023-06-01 UTC)
  data/processed/noaa_vessel_static.csv      per-MMSI static profile from NOAA

Outputs (data/processed)
  vessels.csv            merged vessel profiles (CSV + NOAA)
  track_points.csv       cleaned track points for LOAD DATA
  ais_raw_rows.csv       raw staging rows for LOAD DATA
  quality_issues.csv     data-quality issue list
  rejected.csv           rejected raw rows
  island_conflicts.csv   per-MMSI static conflicts from the original CSV

Outputs (data/reports)
  csv_quality_report.json
"""
import csv
import hashlib
import json
import os
from collections import Counter, defaultdict

CSV_PATH = r'archive\ais_data.csv'
NOAA_POINTS = r'data\processed\noaa_points_la.csv'
NOAA_STATIC = r'data\processed\noaa_vessel_static.csv'
OUT_DIR = r'data\processed'
REP_DIR = r'data\reports'
SOURCE_CSV = 'archive/ais_data.csv'
SOURCE_NOAA = 'data/processed/noaa_points_la.csv'

NAV_STATUS = {
    '0': 'Under way using engine', '1': 'At anchor', '2': 'Not under command',
    '3': 'Restricted maneuverability', '4': 'Constrained by her draught', '5': 'Moored',
    '6': 'Aground', '7': 'Engaged in fishing', '8': 'Under way sailing',
    '9': 'Reserved for HSC', '10': 'Reserved for WIG', '11': 'Towing astern',
    '12': 'Pushing ahead or towing alongside', '13': 'Reserved', '14': 'AIS-SART', '15': 'Not defined',
}


def ship_type_name(code):
    try:
        c = int(float(code))
    except (TypeError, ValueError):
        return None
    if c == 30:
        return 'Fishing'
    if c == 31:
        return 'Towing'
    if c == 32:
        return 'Towing long/wide'
    if c == 33:
        return 'Dredging'
    if c == 34:
        return 'Diving'
    if c == 35:
        return 'Military'
    if c == 36:
        return 'Sailing'
    if c == 37:
        return 'Pleasure'
    if c == 40:
        return 'HSC'
    if c == 50:
        return 'Pilot'
    if c == 51:
        return 'SAR'
    if c == 52:
        return 'Tug'
    if c == 53:
        return 'Port tender'
    if c == 54:
        return 'Anti-pollution'
    if c == 55:
        return 'Law enforcement'
    if c == 58:
        return 'Medical'
    if c == 59:
        return 'Non-combatant'
    if 60 <= c <= 69:
        return 'Passenger'
    if 70 <= c <= 79:
        return 'Cargo'
    if 80 <= c <= 89:
        return 'Tanker'
    if 90 <= c <= 99:
        return 'Other'
    if c == 0:
        return None
    return 'Reserved'


def mode_with_tiebreak(counter):
    """Most frequent non-empty value; ties resolved by lexicographic order (deterministic)."""
    if not counter:
        return None, 0, 0
    items = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    best = items[0][1]
    tied = [k for k, v in items if v == best]
    return items[0][0], best, len(tied)


def nv(v):
    """Return MySQL NULL marker for LOAD DATA when value is missing."""
    if v is None:
        return '\\N'
    v = str(v).strip()
    if v == '' or v.lower() == 'nan':
        return '\\N'
    return v


def fnum(v):
    if v is None:
        return None
    v = str(v).strip()
    if v == '' or v.lower() == 'nan':
        return None
    try:
        f = float(v)
    except ValueError:
        return None
    if f != f:  # NaN
        return None
    return f


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REP_DIR, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. original CSV -> raw staging + static profile
    # ------------------------------------------------------------------
    groups = defaultdict(lambda: defaultdict(Counter))
    rows = 0
    missing = Counter()
    invalid = []
    dup_counter = Counter()
    combo_seen = {}

    raw_out = open(os.path.join(OUT_DIR, 'ais_raw_rows.csv'), 'w', encoding='utf-8', newline='')
    raw_w = csv.writer(raw_out)
    raw_w.writerow(['MMSI', 'NavStatus', 'SOG', 'COG', 'Heading', 'ShipType', 'Width', 'Length',
                    'Draught', 'SourceFile', 'SourceLine'])

    with open(CSV_PATH, encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        header = next(reader)
        idx = {name: i for i, name in enumerate(header)}
        for line_no, row in enumerate(reader, start=2):
            rows += 1
            mmsi = row[idx['mmsi']].strip()
            for c in ['sog', 'cog', 'heading', 'shiptype', 'width', 'length', 'draught', 'navigationalstatus']:
                if row[idx[c]].strip() == '':
                    missing[c] += 1
            if len(mmsi) != 9 or not mmsi.isdigit():
                invalid.append((line_no, mmsi, ','.join(row)))
                continue
            raw_w.writerow([mmsi,
                            nv(row[idx['navigationalstatus']]), nv(row[idx['sog']]),
                            nv(row[idx['cog']]), nv(row[idx['heading']]),
                            nv(row[idx['shiptype']]), nv(row[idx['width']]),
                            nv(row[idx['length']]), nv(row[idx['draught']]),
                            SOURCE_CSV, line_no])
            for c in ['shiptype', 'width', 'length', 'draught']:
                v = row[idx[c]].strip()
                if v:
                    groups[mmsi][c][v] += 1
            key = tuple(row[idx[c]].strip() for c in
                        ['mmsi', 'navigationalstatus', 'sog', 'cog', 'heading', 'shiptype', 'width', 'length', 'draught'])
            if key in combo_seen:
                dup_counter[mmsi] += 1
            else:
                combo_seen[key] = line_no
    raw_out.close()

    vessels = {}
    conflicts = []
    issues = []
    conflict_mmsi = 0
    for mmsi, fields in groups.items():
        vals = {}
        conflicted_fields = []
        ties = []
        for c in ['shiptype', 'width', 'length', 'draught']:
            val, cnt, tie_count = mode_with_tiebreak(fields[c])
            vals[c] = val
            if tie_count > 1:
                ties.append(c)
            if c != 'draught' and len(fields[c]) > 1:
                conflicted_fields.append(c)
        if conflicted_fields:
            conflict_mmsi += 1
        quality = 'CONFLICT' if conflicted_fields else 'PROVISIONAL'
        remark = None
        if conflicted_fields:
            remark = '静态属性存在多种取值: ' + ','.join(conflicted_fields)
        if ties:
            remark = (remark + '; ' if remark else '') + '众数平票,按字典序确定: ' + ','.join(ties)
        vessels[mmsi] = {
            'MMSI': mmsi,
            'ShipName': None,
            'IMO': None,
            'CallSign': None,
            'ShipType': vals['shiptype'],
            'Length': vals['length'],
            'Width': vals['width'],
            'Draft': vals['draught'],
            'DataSource': 'KAGGLE_AIS_CSV',
            'Quality': quality,
            'Remark': remark,
        }
        if conflicted_fields:
            conflicts.append({
                'MMSI': mmsi,
                'ShipTypeValues': ';'.join(f'{k}({v})' for k, v in fields['shiptype'].most_common()),
                'WidthValues': ';'.join(f'{k}({v})' for k, v in fields['width'].most_common()),
                'LengthValues': ';'.join(f'{k}({v})' for k, v in fields['length'].most_common()),
                'ChosenShipType': vals['shiptype'],
                'ChosenWidth': vals['width'],
                'ChosenLength': vals['length'],
            })
            for c, label in [('shiptype', 'ShipType'), ('width', 'Width'), ('length', 'Length')]:
                if len(fields[c]) > 1:
                    detail = '; '.join(f'{k}×{v}' for k, v in fields[c].most_common())
                    issues.append({'MMSI': mmsi, 'IssueType': 'STATIC_CONFLICT', 'FieldName': label,
                                   'Detail': f'{len(fields[c])} 种取值: {detail}', 'SourceFile': SOURCE_CSV})

    # duplicate field combinations (kept in raw staging, not deleted)
    for mmsi, n in dup_counter.items():
        issues.append({'MMSI': mmsi, 'IssueType': 'DUPLICATE_ROW', 'FieldName': None,
                       'Detail': f'去掉序号列后存在 {n + 1} 条字段完全相同的记录（保留原始行，未删除）',
                       'SourceFile': SOURCE_CSV})

    # invalid MMSI（按 MMSI 归并，记录涉及行数）
    bad_by_mmsi = defaultdict(list)
    for line_no, mmsi, raw in invalid:
        bad_by_mmsi[mmsi].append(line_no)
    for mmsi, lines in bad_by_mmsi.items():
        issues.append({'MMSI': mmsi[:16], 'IssueType': 'INVALID_MMSI', 'FieldName': 'MMSI',
                       'Detail': f'MMSI 长度为 {len(mmsi)}，共 {len(lines)} 行（行号 {lines[:5]}），未进入船舶档案',
                       'SourceFile': SOURCE_CSV})

    # ------------------------------------------------------------------
    # 2. NOAA static profile
    # ------------------------------------------------------------------
    noaa_vessels = 0
    source_conflicts = 0
    zero_dim = 0

    def pos(v):
        """NOAA uses 0 for unknown dimensions; map <=0 to NULL."""
        f = fnum(v)
        if f is None or f <= 0:
            return None
        return f

    def clean_imo(v):
        v = (v or '').strip()
        if not v or v.upper().startswith('IMO0'):
            return None
        return v

    with open(NOAA_STATIC, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            mmsi = r['MMSI'].strip()
            if len(mmsi) != 9 or not mmsi.isdigit():
                continue
            name = r['VesselName'].strip() or None
            typ = ship_type_name(r['VesselType'])
            quality = 'CONFIRMED' if name else 'PROVISIONAL'
            if mmsi in vessels:
                source_conflicts += 1
                issues.append({'MMSI': mmsi, 'IssueType': 'SOURCE_CONFLICT', 'FieldName': 'ALL',
                               'Detail': '该 MMSI 同时出现在 Kaggle 档案与 NOAA 轨迹数据中，以 NOAA 行为准',
                               'SourceFile': SOURCE_NOAA})
            length = pos(r['Length'])
            width = pos(r['Width'])
            draft = pos(r['Draft'])
            if length is None and r['Length'].strip() not in ('', '0', '0.0'):
                zero_dim += 1
            vessels[mmsi] = {
                'MMSI': mmsi,
                'ShipName': name,
                'IMO': clean_imo(r['IMO']),
                'CallSign': r['CallSign'].strip() or None,
                'ShipType': typ,
                'Length': length,
                'Width': width,
                'Draft': draft,
                'DataSource': 'NOAA_AIS',
                'Quality': quality,
                'Remark': '来源 NOAA MarineCadastre 2023-06-01，静态字段取当日非空众数；0 值视为缺失',
            }
            noaa_vessels += 1

    with open(os.path.join(OUT_DIR, 'vessels.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['MMSI', 'ShipName', 'IMO', 'CallSign', 'ShipType', 'Length',
                                          'Width', 'Draft', 'DataSource', 'Quality', 'Remark'])
        w.writeheader()
        for rec in vessels.values():
            w.writerow({k: nv(v) for k, v in rec.items()})

    with open(os.path.join(OUT_DIR, 'island_conflicts.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['MMSI', 'ShipTypeValues', 'WidthValues', 'LengthValues',
                                          'ChosenShipType', 'ChosenWidth', 'ChosenLength'])
        w.writeheader()
        w.writerows(conflicts)

    # ------------------------------------------------------------------
    # 3. NOAA track points
    # ------------------------------------------------------------------
    seen = set()
    kept = 0
    dropped = Counter()
    bad_track_mmsi = set()
    with open(NOAA_POINTS, encoding='utf-8', newline='') as fin, \
            open(os.path.join(OUT_DIR, 'track_points.csv'), 'w', encoding='utf-8', newline='') as fout:
        reader = csv.DictReader(fin)
        w = csv.writer(fout)
        w.writerow(['MMSI', 'Ts', 'Latitude', 'Longitude', 'SOG', 'COG', 'Heading', 'NavStatus', 'SourceRow'])
        for r in reader:
            mmsi = r['MMSI'].strip()
            if mmsi not in vessels:
                dropped['invalid_mmsi'] += 1
                bad_track_mmsi.add(mmsi)
                continue
            ts = r['BaseDateTime'].strip().replace('T', ' ')
            try:
                lat = float(r['LAT']); lon = float(r['LON'])
            except ValueError:
                dropped['bad_coord'] += 1
                continue
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                dropped['coord_range'] += 1
                continue
            sog = fnum(r['SOG'])
            if sog is not None and not (0 <= sog <= 102.2):
                dropped['sog_invalid'] += 1
                sog = None
            cog = fnum(r['COG'])
            if cog is not None and not (0 <= cog < 360):
                dropped['cog_unavailable'] += 1
                cog = None
            hdg = fnum(r['Heading'])
            if hdg is not None and not (0 <= hdg < 360):
                hdg = None
            nav = NAV_STATUS.get(r['Status'].strip())
            if (mmsi, ts) in seen:
                dropped['duplicate_key'] += 1
                continue
            seen.add((mmsi, ts))
            w.writerow([mmsi, ts, f'{lat:.6f}', f'{lon:.6f}',
                        nv(f'{sog:.2f}' if sog is not None else None),
                        nv(f'{cog:.2f}' if cog is not None else None),
                        nv(int(hdg) if hdg is not None else None),
                        nv(nav), r['SourceRow']])
            kept += 1

    for mmsi in sorted(bad_track_mmsi):
        issues.append({'MMSI': mmsi[:16], 'IssueType': 'INVALID_MMSI', 'FieldName': 'MMSI',
                       'Detail': f'NOAA 轨迹数据中 MMSI 长度为 {len(mmsi)}，无法关联船舶档案，轨迹点已隔离',
                       'SourceFile': SOURCE_NOAA})

    with open(os.path.join(OUT_DIR, 'quality_issues.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['MMSI', 'IssueType', 'FieldName', 'Detail', 'SourceFile'])
        w.writeheader()
        for rec in issues:
            w.writerow({k: nv(v) for k, v in rec.items()})

    with open(os.path.join(OUT_DIR, 'rejected.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['SourceLine', 'RawContent', 'Reason'])
        for line_no, mmsi, raw in invalid:
            w.writerow([line_no, raw[:500], f'MMSI 不是 9 位数字: "{mmsi}"'])

    report = {
        'source_csv': CSV_PATH,
        'source_csv_sha256': hashlib.sha256(open(CSV_PATH, 'rb').read()).hexdigest(),
        'csv_rows': rows,
        'csv_vessels': len(groups),
        'csv_invalid_mmsi_rows': len(invalid),
        'csv_missing': dict(missing),
        'csv_duplicate_rows': sum(dup_counter.values()),
        'csv_duplicate_mmsi': len(dup_counter),
        'csv_conflict_mmsi': conflict_mmsi,
        'csv_conflict_fields': {c: sum(1 for g in groups.values() if len(g[c]) > 1)
                                for c in ['shiptype', 'width', 'length', 'draught']},
        'noaa_vessels': noaa_vessels,
        'source_conflicts': source_conflicts,
        'vessels_total': len(vessels),
        'track_points_kept': kept,
        'track_points_dropped': dict(dropped),
        'quality_issues': len(issues),
    }
    with open(os.path.join(REP_DIR, 'csv_quality_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
