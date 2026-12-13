"""Extract a regional subset of NOAA MarineCadastre AIS data (2023-06-01, UTC).

Streams the daily CSV out of the zip, keeps points inside a bounding box,
and aggregates static vessel attributes per MMSI (mode of non-empty values).
"""
import csv
import io
import json
import os
import sys
import zipfile
from collections import Counter, defaultdict

ZIP = r'data_raw\NOAA_AIS_2023_06_01.zip'
OUT_DIR = r'data\processed'
REP_DIR = r'data\reports'
# Los Angeles / Long Beach harbour and approaches
LAT_MIN, LAT_MAX = 33.30, 34.10
LON_MIN, LON_MAX = -118.70, -117.90

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REP_DIR, exist_ok=True)

STATIC_COLS = ['VesselName', 'IMO', 'CallSign', 'VesselType', 'Length', 'Width', 'Draft']
STATIC_IDX = {c: i for i, c in enumerate(
    ['MMSI', 'BaseDateTime', 'LAT', 'LON', 'SOG', 'COG', 'Heading', 'VesselName', 'IMO',
     'CallSign', 'VesselType', 'Status', 'Length', 'Width', 'Draft', 'Cargo', 'TransceiverClass'])}


def main():
    z = zipfile.ZipFile(ZIP)
    member = [n for n in z.namelist() if n.endswith('.csv')][0]
    stats = Counter()
    per_mmsi = Counter()
    static = defaultdict(lambda: defaultdict(Counter))
    total = 0

    out_path = os.path.join(OUT_DIR, 'noaa_points_la.csv')
    with z.open(member) as raw, io.TextIOWrapper(raw, encoding='utf-8', errors='replace', newline='') as fin, \
            open(out_path, 'w', encoding='utf-8', newline='') as fout:
        reader = csv.reader(fin)
        writer = csv.writer(fout)
        header = next(reader)
        writer.writerow(['MMSI', 'BaseDateTime', 'LAT', 'LON', 'SOG', 'COG', 'Heading', 'Status', 'VesselType', 'Length', 'Width', 'Draft', 'VesselName', 'SourceRow'])
        for row in reader:
            total += 1
            if total % 1000000 == 0:
                print('scanned', total, 'kept', stats['kept'], flush=True)
            try:
                lat = float(row[2]); lon = float(row[3])
            except (ValueError, IndexError):
                stats['bad_coord'] += 1
                continue
            if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
                continue
            stats['kept'] += 1
            mmsi = row[0].strip()
            per_mmsi[mmsi] += 1
            for c in STATIC_COLS:
                v = row[STATIC_IDX[c]].strip()
                if v:
                    static[mmsi][c][v] += 1
            writer.writerow([mmsi, row[1], row[2], row[3], row[4], row[5], row[6], row[11], row[10], row[12], row[13], row[14], row[7], total])

    # static profile: mode of non-empty values
    vpath = os.path.join(OUT_DIR, 'noaa_vessel_static.csv')
    with open(vpath, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['MMSI'] + STATIC_COLS + ['PointCount', 'NameConflict', 'TypeConflict', 'SizeConflict'])
        for mmsi, cnt in per_mmsi.most_common():
            rec = [mmsi]
            conflicts = []
            for c in STATIC_COLS:
                if static[mmsi][c]:
                    val, _ = static[mmsi][c].most_common(1)[0]
                    rec.append(val)
                else:
                    rec.append('')
            rec.append(cnt)
            rec.append(1 if len(static[mmsi]['VesselName']) > 1 else 0)
            rec.append(1 if len(static[mmsi]['VesselType']) > 1 else 0)
            rec.append(1 if len(static[mmsi]['Length']) > 1 or len(static[mmsi]['Width']) > 1 else 0)
            w.writerow(rec)

    report = {
        'source_zip': ZIP,
        'source_member': member,
        'source_member_bytes': z.getinfo(member).file_size,
        'bbox': {'lat_min': LAT_MIN, 'lat_max': LAT_MAX, 'lon_min': LON_MIN, 'lon_max': LON_MAX},
        'scanned_rows': total,
        'kept_points': stats['kept'],
        'bad_coord_rows': stats['bad_coord'],
        'vessels': len(per_mmsi),
        'points_top': per_mmsi.most_common(10),
        'vessels_ge_200': sum(1 for v in per_mmsi.values() if v >= 200),
        'vessels_ge_500': sum(1 for v in per_mmsi.values() if v >= 500),
    }
    with open(os.path.join(REP_DIR, 'noaa_extract_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2)[:2000])


if __name__ == '__main__':
    main()
