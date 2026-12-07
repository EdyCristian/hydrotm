# Converts an OSM .pbf extract into the same JSON structure the Overpass query in
# tools/strazi.mjs returns (area, then its named highways with geometry, then its places),
# so strazi.mjs can run unchanged with OVERPASS_FILE=<output>.
import json, re, sys
import osmium
from shapely import wkb
from shapely.geometry import box, Point
from shapely.strtree import STRtree
from shapely.prepared import prep

src, dst = sys.argv[1], sys.argv[2]
S, W, N, E = 45.58, 20.95, 45.90, 21.52
BB = box(W, S, E, N)
PAD = 0.15
EXCL = re.compile(r'^(footway|cycleway|path|steps|platform|bus_stop|proposed|construction|corridor|elevator|bridleway|raceway|abandoned|disused|razed)$')
PLACE = re.compile(r'^(city|town|village)$')

def near(lon, lat):
    return S - PAD <= lat <= N + PAD and W - PAD <= lon <= E + PAD

wf = osmium.geom.WKBFactory()
areas, ways, places = [], [], []
fp = (osmium.FileProcessor(src)
      .with_areas(osmium.filter.TagFilter(('admin_level', '8')))
      .with_filter(osmium.filter.KeyFilter('highway', 'place', 'admin_level')))
for o in fp:
    t = o.tags
    if o.is_area():
        if not o.from_way() and t.get('boundary') == 'administrative' and t.get('admin_level') == '8':
            try:
                g = wkb.loads(wf.create_multipolygon(o), hex=True)
            except Exception as e:
                print('area fail', o.orig_id(), e); continue
            if g.intersects(BB):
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

print('areas', len(areas), 'ways', len(ways), 'places', len(places))
elements = []
from shapely.geometry import MultiPoint
for rid, tags, g in sorted(areas, key=lambda a: a[1].get('name', '')):
    pg = prep(g)
    elements.append({'type': 'area', 'id': 3600000000 + rid, 'tags': tags})
    for wid, wt, pts in ways:
        # Overpass way(area): way has a node inside the area (approximated by node test)
        if pg.intersects(MultiPoint(pts)):
            elements.append({'type': 'way', 'id': wid, 'tags': wt,
                             'geometry': [{'lat': la, 'lon': lo} for lo, la in pts]})
    for nid, nt, p in places:
        if pg.contains(Point(p)):
            elements.append({'type': 'node', 'id': nid, 'lat': p[1], 'lon': p[0], 'tags': nt})
    print(tags.get('name'))
json.dump({'elements': elements}, open(dst, 'w'))
print('elements', len(elements))
