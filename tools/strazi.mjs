// HydroTM — index de străzi și localități din OpenStreetMap pentru tot județul Timiș.
// Cu rețea (Overpass): node tools/strazi.mjs  → strazi.json + strazi-geo.json
// Fără Overpass, din extrasul Geofabrik (romania-latest.osm.pbf):
//   pip install osmium shapely; python3 tools/osm2overpass.py romania.osm.pbf raspuns.json
//   OVERPASS_FILE=raspuns.json node tools/strazi.mjs
// strazi.json: {generat, sursa, judet, localitati:[nume], loc:[[nume, uat, lat, lng, tip]], s:[[stradă, localitate, lat, lng]]}
// strazi-geo.json: {generat, g:[[linii plate lng,lat,...]]} în aceeași ordine cu s.
import fs from 'node:fs';

const JUDET = 'Timiș';
const BBOX = [45.15, 20.20, 46.24, 22.61]; // sud, vest, nord, est: județul Timiș + margine (aceleași limite ca harta)
const EXCL = '^(footway|cycleway|path|steps|platform|bus_stop|proposed|construction|corridor|elevator|bridleway|raceway|abandoned|disused|razed)$';
// UAT-urile județului = ariile de nivel 8 care conțin localitățile din județ (fără UAT-urile vecine)
const Q = `[out:json][timeout:900];
area["boundary"="administrative"]["admin_level"="4"]["name"="${JUDET}"]->.j;
node(area.j)["place"~"^(city|town|village)$"]->.p;
.p is_in->.i;
area.i["boundary"="administrative"]["admin_level"="8"]->.a;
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
const TOWN_PULL = 9; // un oraș „atrage” străzile de 3× mai departe decât un sat (distanța la pătrat / 9)

const j = await overpass();
// elementele vin pe grupuri: area (UAT: comună/oraș/municipiu), apoi străzile și localitățile din ea
const groups = []; let g = null;
for (const e of j.elements) {
  if (e.type === 'area') { g = { name: (e.tags && (e.tags['name:ro'] || e.tags.name)) || '?', ways: [], places: [] }; groups.push(g); }
  else if (!g) continue;
  else if (e.type === 'way' && e.geometry) g.ways.push(e);
  else if (e.type === 'node' && e.tags && (e.tags['name:ro'] || e.tags.name)) g.places.push({ name: (e.tags['name:ro'] || e.tags.name).trim(), uat: g.name, p: [r5(e.lon), r5(e.lat)], tip: e.tags.place, town: /^(city|town)$/.test(e.tags.place) });
}
// sate care lipsesc din OSM (nu există ca place=village), adăugate manual
const EXTRA = [
  // comuna Racovița; poziția = centrul celor 8 hidranți din situația Buziaș, satul apare acolo pe Google Maps (08.12.2026)
  { name: 'Sârbova', uat: 'Racovița', lat: 45.7011, lng: 21.5586, tip: 'village' },
];
for (const x of EXTRA) {
  const G = groups.find(G => G.name === x.uat);
  if (!G) { console.warn('UAT negăsit pentru', x.name, x.uat); continue; }
  if (!G.places.some(p => p.name === x.name)) G.places.push({ name: x.name, uat: x.uat, p: [r5(x.lng), r5(x.lat)], tip: x.tip, town: false });
}
// nume de localitate repetate în județ (ex. Hodoș, Pădureni): reședința de comună păstrează numele,
// celelalte primesc UAT-ul în paranteză: „Hodoș (Darova)”
const cnt0 = {}; for (const G of groups) for (const p of G.places) cnt0[p.name] = (cnt0[p.name] || 0) + 1;
for (const G of groups) for (const p of G.places) p.d = cnt0[p.name] > 1 && p.name !== p.uat ? `${p.name} (${p.uat})` : p.name;
const inB = p => p[1] >= BBOX[0] && p[1] <= BBOX[2] && p[0] >= BBOX[1] && p[0] <= BBOX[3];
const map = new Map(); // nume|localitate -> {n,l,lines}
for (const G of groups) {
  for (const w of G.ways) {
    const line = w.geometry.map(p => [r5(p.lon), r5(p.lat)]);
    if (!line.some(inB)) continue;
    const mid = line[Math.floor(line.length / 2)];
    // strada aparține localității celei mai apropiate din UAT (orașele cântăresc mai mult, fiind mai întinse)
    let loc = G.name;
    if (G.places.length) { let best = null, bd = Infinity; for (const p of G.places) { const d = d2(mid, p.p) / (p.town ? TOWN_PULL : 1); if (d < bd) { bd = d; best = p; } } loc = best.d; }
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
const cmp = (a, b) => a === 'Timișoara' ? -1 : b === 'Timișoara' ? 1 : a.localeCompare(b, 'ro');
const P = new Map(); for (const G of groups) for (const p of G.places) if (!P.has(p.d)) P.set(p.d, p);
const locs = [...new Set([...P.keys(), ...L.map(s => s.l)])].sort(cmp);
L.sort((a, b) => cmp(a.l, b.l) || a.n.localeCompare(b.n, 'ro'));
const today = new Date().toISOString().slice(0, 10);
const out = { generat: today, sursa: '© OpenStreetMap contributors (ODbL)', judet: JUDET, localitati: locs,
  loc: [...P.values()].sort((a, b) => cmp(a.d, b.d)).map(p => [p.d, p.uat, p.p[1], p.p[0], p.tip]),
  s: L.map(s => [s.n, s.l, s.pt[1], s.pt[0]]) };
const geo = { generat: today, g: L.map(s => s.lines.map(l => l.flat())) };
fs.writeFileSync('strazi.json', JSON.stringify(out));
fs.writeFileSync('strazi-geo.json', JSON.stringify(geo));
const cnt = {}; for (const s of L) cnt[s.l] = (cnt[s.l] || 0) + 1;
console.log('străzi:', L.length, '· localități:', locs.length, '(cu străzi:', Object.keys(cnt).length + ') · UAT-uri:', groups.length);
console.log(Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, v]) => k + ' ' + v).join(', '));
console.log('strazi.json', fs.statSync('strazi.json').size, 'B; strazi-geo.json', fs.statSync('strazi-geo.json').size, 'B');
if (L.length < 500 || !cnt['Timișoara']) { console.error('Prea puține străzi — verificați răspunsul Overpass.'); process.exit(1); }
