// HydroTM — index de străzi din OpenStreetMap pentru zona hărții (Timișoara + localitățile din jur).
// Cu rețea (Overpass): node tools/strazi.mjs  → strazi.json + strazi-geo.json
// Fără Overpass, din extrasul Geofabrik (romania-latest.osm.pbf):
//   pip install osmium shapely; python3 tools/osm2overpass.py romania.osm.pbf raspuns.json
//   OVERPASS_FILE=raspuns.json node tools/strazi.mjs
import fs from 'node:fs';

const BBOX = [45.58, 20.95, 45.90, 21.52]; // sud, vest, nord, est (aceleași limite ca harta)
const EXCL = '^(footway|cycleway|path|steps|platform|bus_stop|proposed|construction|corridor|elevator|bridleway|raceway|abandoned|disused|razed)$';
const Q = `[out:json][timeout:600];
rel["boundary"="administrative"]["admin_level"="8"](${BBOX.join(',')});
map_to_area->.a;
foreach.a->.c(
  .c out tags;
  way(area.c)["highway"]["name"]["highway"!~"${EXCL}"];
  out tags geom;
  node(area.c)["place"~"^(city|town|village)$"];
  out tags;
);`;
const SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter'];

async function overpass() {
  if (process.env.OVERPASS_FILE) return JSON.parse(fs.readFileSync(process.env.OVERPASS_FILE, 'utf8'));
  let last;
  for (const u of SERVERS) for (let t = 0; t < 2; t++) {
    try {
      const r = await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'HydroTM street index (github.com/hydrotm)' }, body: 'data=' + encodeURIComponent(Q) });
      if (!r.ok) throw new Error(u + ' HTTP ' + r.status);
      const j = await r.json(); if (!j.elements || !j.elements.length) throw new Error(u + ': răspuns gol');
      console.log('Overpass:', u, j.elements.length, 'elemente'); return j;
    } catch (e) { last = e; console.warn('încercare eșuată:', e.message); await new Promise(r => setTimeout(r, 15000)); }
  }
  throw last;
}

const r5 = x => Math.round(x * 1e5) / 1e5;
const d2 = (a, b) => { const k = Math.cos(a[1] * Math.PI / 180); return ((a[0] - b[0]) * k) ** 2 + (a[1] - b[1]) ** 2; };

const j = await overpass();
// elementele vin pe grupuri: area (comuna/municipiul), apoi străzile și localitățile din ea
const groups = []; let g = null;
for (const e of j.elements) {
  if (e.type === 'area') { g = { name: (e.tags && (e.tags['name:ro'] || e.tags.name)) || '?', ways: [], places: [] }; groups.push(g); }
  else if (!g) continue;
  else if (e.type === 'way' && e.geometry) g.ways.push(e);
  else if (e.type === 'node') g.places.push({ name: e.tags['name:ro'] || e.tags.name, p: [e.lon, e.lat], city: /^(city|town)$/.test(e.tags.place) });
}
const inB = p => p[1] >= BBOX[0] && p[1] <= BBOX[2] && p[0] >= BBOX[1] && p[0] <= BBOX[3];
const map = new Map(); // nume|localitate -> {n,l,lines}
for (const G of groups) {
  // municipiul/orașul: toate străzile primesc numele lui; comuna: satul cel mai apropiat
  const city = G.places.find(p => p.city && p.name === G.name);
  for (const w of G.ways) {
    const line = w.geometry.map(p => [r5(p.lon), r5(p.lat)]);
    if (!line.some(inB)) continue;
    const mid = line[Math.floor(line.length / 2)];
    let loc = G.name;
    if (!city && G.places.length) { let best = null, bd = Infinity; for (const p of G.places) { const d = d2(mid, p.p); if (d < bd) { bd = d; best = p; } } loc = best.name; }
    const n = (w.tags['name:ro'] || w.tags.name).trim();
    const k = n + '|' + loc;
    if (!map.has(k)) map.set(k, { n, l: loc, lines: [] });
    map.get(k).lines.push(line);
  }
}
const L = [...map.values()];
for (const s of L) {
  // punctul reprezentativ: punctul de pe stradă cel mai apropiat de centrul ei
  const pts = s.lines.flat(), c = [pts.reduce((a, p) => a + p[0], 0) / pts.length, pts.reduce((a, p) => a + p[1], 0) / pts.length];
  let best = pts[0], bd = Infinity; for (const p of pts) { const d = d2(p, c); if (d < bd) { bd = d; best = p; } }
  s.pt = best;
}
const locs = [...new Set(L.map(s => s.l))].sort((a, b) => a === 'Timișoara' ? -1 : b === 'Timișoara' ? 1 : a.localeCompare(b, 'ro'));
L.sort((a, b) => locs.indexOf(a.l) - locs.indexOf(b.l) || a.n.localeCompare(b.n, 'ro'));
const today = new Date().toISOString().slice(0, 10);
const out = { generat: today, sursa: '© OpenStreetMap contributors (ODbL)', localitati: locs, s: L.map(s => [s.n, s.l, s.pt[1], s.pt[0]]) };
const geo = { generat: today, g: L.map(s => s.lines.map(l => l.flat())) };
fs.writeFileSync('strazi.json', JSON.stringify(out));
fs.writeFileSync('strazi-geo.json', JSON.stringify(geo));
const cnt = {}; for (const s of L) cnt[s.l] = (cnt[s.l] || 0) + 1;
console.log('străzi:', L.length, 'localități:', locs.length); console.log(cnt);
console.log('strazi.json', fs.statSync('strazi.json').size, 'B; strazi-geo.json', fs.statSync('strazi-geo.json').size, 'B');
if (L.length < 500 || !cnt['Timișoara']) { console.error('Prea puține străzi — verificați răspunsul Overpass.'); process.exit(1); }
