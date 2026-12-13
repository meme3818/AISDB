import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'processed')
OUT = os.path.join(ROOT, 'data', 'samples')
os.makedirs(OUT, exist_ok=True)

jobs = [
    ('track_points.csv', 'track_points_sample.csv', 300),
    ('vessels.csv', 'vessels_sample.csv', 60),
    ('island_conflicts.csv', 'island_conflicts_full.csv', 9999),
    ('quality_issues.csv', 'quality_issues_sample.csv', 60),
]

for src_name, out_name, limit in jobs:
    src = os.path.join(SRC, src_name)
    if not os.path.exists(src):
        print('skip', src_name)
        continue
    with open(src, encoding='utf-8', newline='') as fin, open(os.path.join(OUT, out_name), 'w', encoding='utf-8', newline='') as fout:
        reader = csv.reader(fin)
        writer = csv.writer(fout, lineterminator='\n')
        header = next(reader)
        writer.writerow(header)
        for i, row in enumerate(reader):
            if i >= limit:
                break
            writer.writerow(row)
    print('wrote', out_name, os.path.getsize(os.path.join(OUT, out_name)))
