# HydroTM — transformă un extras OSM .pbf (ex. romania-latest.osm.pbf de la Geofabrik) în același JSON
# pe care îl dă interogarea Overpass din tools/strazi.mjs (pentru fiecare UAT din județ: area, apoi
# străzile cu nume și geometrie, apoi localitățile), ca strazi.mjs să ruleze neschimbat:
#   pip install osmium shapely
#   python3 tools/osm2overpass.py romania-latest.osm.pbf raspuns.json [Județ]   (implicit: Timiș)
#   OVERPASS_FILE=raspuns.json node tools/strazi.mjs
import json, re, sys
import osmium
from shapely import wkb
from shapely.geometry import MultiPoint, Point
from shapely.prepared import prep

src, dst = sys.argv[1], sys.argv[2]
JUDET = sys.argv[3] if len(sys.argv) > 3 else 'Timiș'
# limitele județului Timiș (+ margine) — doar pentru filtrarea rapidă; filtrarea exactă se face pe conturul județului
S, W, N, E = 45.15, 20.20, 46.24, 22.61
EXCL = re.compile(r'^(footway|cycleway|path|steps|platform|bus_stop|proposed|construction|corridor|elevator|bridleway|raceway|abandoned|disused|razed)$')
PLACE = re.compile(r'^(city|town|village)$')

def near(lon, lat):
    return S <= lat <= N and W <= lon <= E

wf = osmium.geom.WKBFactory()
areas, ways, places, jud = [], [], [], []
fp = (osmium.FileProcessor(src)
      .with_areas(osmium.filter.TagFilter(('admin_level', '8'), ('admin_level', '4')))
      .with_filter(osmium.filter.KeyFilter('highway', 'place', 'admin_level')))
for o in fp:
    t = o.tags
    if o.is_area():
        if o.from_way() or t.get('boundary') != 'administrative':
            continue
        lvl = t.get('admin_level')
        if lvl not in ('4', '8'):
            continue
        try:
            g = wkb.loads(wf.create_multipolygon(o), hex=True)
        except Exception as e:
            print('contur invalid', o.orig_id(), e); continue
        if lvl == '4':
            if t.get('name') == JUDET or t.get('name:ro') == JUDET:
                jud.append(g)
        elif g.bounds[0] <= E and g.bounds[2] >= W and g.bounds[1] <= N and g.bounds[3] >= S:
            areas.append((o.orig_id(), dict(t), g))
    elif o.is_way():
        h = t.get('highway'); nm = t.get('name')
        if not h or not nm or EXCL.match(h):
            continue
        try:
            pts = [(n.lon, n.lat) for n in o.nodes]
        except osmium.InvalidLocationError:
            continue
        if any(near(*p) for p in pts):
            ways.append((o.id, dict(t), pts))
    elif o.is_node():
        if PLACE.match(t.get('place', '')) and o.location.valid() and near(o.location.lon, o.location.lat):
            places.append((o.id, dict(t), (o.location.lon, o.location.lat)))

if not jud:
    sys.exit('Conturul județului „%s” nu a fost găsit în fișier.' % JUDET)
J = prep(jud[0])
areas = [a for a in areas if J.contains(a[2].representative_point())]  # doar UAT-urile din județ
print('județ:', JUDET, [round(x, 3) for x in jud[0].bounds])
print('UAT-uri', len(areas), 'străzi (segmente)', len(ways), 'localități', len(places))
elements = []
for rid, tags, g in sorted(areas, key=lambda a: a[1].get('name', '')):
    pg = prep(g)
    elements.append({'type': 'area', 'id': 3600000000 + rid, 'tags': tags})
    for wid, wt, pts in ways:
        # ca la Overpass way(area): strada are cel puțin un punct în UAT
        if pg.intersects(MultiPoint(pts)):
            elements.append({'type': 'way', 'id': wid, 'tags': wt,
                             'geometry': [{'lat': la, 'lon': lo} for lo, la in pts]})
    for nid, nt, p in places:
        if pg.contains(Point(p)):
            elements.append({'type': 'node', 'id': nid, 'lat': p[1], 'lon': p[0], 'tags': nt})
json.dump({'elements': elements}, open(dst, 'w'))
print('elemente', len(elements), '→', dst)
