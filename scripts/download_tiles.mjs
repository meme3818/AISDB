// Pre-download map tiles for the Los Angeles / Long Beach area so that the
// demo works without internet access. Tiles come from the public Amap raster
// service and are stored under frontend/public/tiles/{z}/{x}/{y}.png.
import fs from 'node:fs';
import path from 'node:path';

const BBOX = { minLat: 33.15, maxLat: 34.25, minLon: -118.95, maxLon: -117.65 };
const ZOOMS = [8, 9, 10, 11, 12];
const OUT = path.resolve('frontend/public/tiles');

const lon2x = (lon, z) => Math.floor(((lon + 180) / 360) * 2 ** z);
const lat2y = (lat, z) => {
  const r = (lat * Math.PI) / 180;
  return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z);
};

const jobs = [];
for (const z of ZOOMS) {
  const x0 = lon2x(BBOX.minLon, z) - 1;
  const x1 = lon2x(BBOX.maxLon, z) + 1;
  const y0 = lat2y(BBOX.maxLat, z) - 1;
  const y1 = lat2y(BBOX.minLat, z) + 1;
  for (let x = x0; x <= x1; x++) {
    for (let y = y0; y <= y1; y++) {
      jobs.push({ z, x, y });
    }
  }
}
console.log('tiles to fetch:', jobs.length);

let ok = 0, skip = 0, fail = 0;
let idx = 0;

async function worker() {
  while (idx < jobs.length) {
    const job = jobs[idx++];
    const dir = path.join(OUT, String(job.z), String(job.x));
    const file = path.join(dir, `${job.y}.png`);
    if (fs.existsSync(file) && fs.statSync(file).size > 0) {
      skip++;
      continue;
    }
    fs.mkdirSync(dir, { recursive: true });
    const url = `https://tile.openstreetmap.de/${job.z}/${job.x}/${job.y}.png`;
    try {
      const res = await fetch(url, { headers: { 'User-Agent': 'Mozilla/5.0' }, signal: AbortSignal.timeout(20000) });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const buf = Buffer.from(await res.arrayBuffer());
      if (buf.length < 100) throw new Error('tiny tile');
      fs.writeFileSync(file, buf);
      ok++;
    } catch (e) {
      fail++;
      console.log('fail', job.z, job.x, job.y, e.message);
    }
  }
}

await Promise.all(Array.from({ length: 6 }, worker));
console.log({ ok, skip, fail });

