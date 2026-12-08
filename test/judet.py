# Test: tot județul — indexul real (strazi.json din rădăcină), limitele hărții, localități în căutare,
# lista de localități, prefixele ID stabilite manual, localitatea completată automat în sate fără străzi.
# Rulare din rădăcina depozitului, după `node build.js`: python3 test/judet.py
import subprocess, sys, time, os, shutil
from playwright.sync_api import sync_playwright
D = os.path.dirname(os.path.abspath(__file__)); R = D + '/..'; DIST = R + '/dist'; OUT = D + '/shots'; os.makedirs(OUT, exist_ok=True)
for f in ['strazi.json', 'strazi-geo.json']: shutil.copy(R + '/' + f, DIST + '/' + f)
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8772', '-d', DIST], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
errs = []
def ok(c, m):
    print(('OK  ' if c else 'FAIL') + ' ' + m); c or errs.append(m)
FREE = '''([tx,ty])=>{const els=[...document.querySelectorAll('.hp,.cl')].map(e=>e.getBoundingClientRect());
 for(let r=0;r<200;r+=6)for(let a=0;a<360;a+=30){const x=tx+r*Math.cos(a*Math.PI/180),y=ty+r*Math.sin(a*Math.PI/180);
  if(y>330&&y<820&&x>20&&x<390&&els.every(b=>Math.hypot(b.x+b.width/2-x,b.y+b.height/2-y)>40))return [x,y];}}'''
try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 412, 'height': 860}, is_mobile=True, has_touch=True)
    pe = []; pg.on('pageerror', lambda e: pe.append(str(e)))
    pg.goto('http://localhost:8772/index.html'); pg.wait_for_timeout(1500); pg.click('#infoOk'); pg.wait_for_timeout(1200)
    pg.evaluate('HydroTM.streetsReady')
    n, nl = pg.evaluate('[HydroTM.streets().length, HydroTM.locs().length]')
    ok(n > 3500 and nl > 300, f'index județ încărcat: {n} străzi, {nl} localități')
    # limitele hărții: tot județul
    mb = pg.evaluate('HydroTM.map.getMaxBounds().toArray()')
    inside = lambda x, y: mb[0][0] <= x <= mb[1][0] and mb[0][1] <= y <= mb[1][1]
    ok(all(inside(*c) for c in [(21.906, 45.686), (20.624, 46.071), (22.40, 45.75), (20.30, 45.80)]), 'harta acoperă Lugoj, Sânnicolau Mare și marginile județului')
    pg.evaluate('HydroTM.map.jumpTo({center:[21.906,45.686],zoom:13})'); pg.wait_for_timeout(300)
    c = pg.evaluate('HydroTM.map.getCenter()')
    ok(abs(c['lng'] - 21.906) < 0.01 and abs(c['lat'] - 45.686) < 0.01, 'harta se poate muta la Lugoj')
    pg.evaluate('HydroTM.map.jumpTo({center:[21.2257,45.7537],zoom:12})')
    # căutare localitate
    def srch(t):
        pg.fill('#q', ''); pg.type('#q', t); pg.wait_for_timeout(300)
        return [x.strip().replace('\n', ' | ') for x in pg.locator('#res button').all_inner_texts()]
    r = srch('lugoj'); print('   lugoj:', r[:4])
    ok(r and r[0].startswith('Lugoj |') and 'municipiu' in r[0] and any(x.startswith('Lugojel') and 'comuna Găvojdia' in x for x in r), 'căutare „lugoj” → Lugoj (municipiu), Lugojel (comuna Găvojdia)')
    pg.locator('#res button').first.click(); pg.wait_for_timeout(1200)
    c = pg.evaluate('[HydroTM.map.getCenter(),HydroTM.map.getZoom()]')
    ok(abs(c[0]['lng'] - 21.906) < 0.02 and abs(c[0]['lat'] - 45.686) < 0.02 and 11.5 < c[1] < 12.5, f'alegerea „Lugoj” mută harta acolo (zoom {c[1]:.1f})')
    r = srch('hodos'); print('   hodos:', r[:4])
    ok(any(x.startswith('Hodoș (Darova) | sat') for x in r) and any(x.startswith('Hodoș (Brestovăț) | sat') for x in r), 'localitățile cu același nume se deosebesc prin comună')
    r = srch('bacova'); ok(r and 'Bacova' in r[0] and 'comuna Buziaș' in r[0], 'sat fără străzi în OSM (Bacova) se găsește')
    r = srch('sarbova'); ok(r and r[0].startswith('Sârbova') and 'comuna Racovița' in r[0], 'Sârbova (lipsește din OSM, adăugată manual) se găsește: ' + (r[0] if r else '—'))
    r = srch('carei'); ok(any('Strada Carei' in x for x in r), 'căutarea de străzi merge în continuare')
    # lista de localități la căutarea goală
    pg.fill('#q', ''); pg.click('#clr') if pg.is_visible('#clr') else None; pg.focus('#q'); pg.wait_for_timeout(300)
    hdr = pg.locator('#res .rh').all_text_contents(); lst = [x.split('\n')[0] for x in pg.locator('#res button').all_inner_texts()]
    hl = pg.evaluate('[...new Set(HydroTM.getData().surse.map(s=>s.localitate))].length')
    print('   listă:', lst[:6], '…', len(lst), 'localități cu surse:', hl)
    ok(hdr == ['Localități cu hidranți'] and lst and lst[0] == 'Timișoara' and len(lst) == hl, 'căutarea goală arată localitățile cu hidranți (Timișoara prima)')
    pg.screenshot(path=OUT + '/30-localitati.png')
    tgt = next((x for x in lst[1:] if x), None)
    pg.locator('#res button', has_text=tgt).first.click(); pg.wait_for_timeout(1200)
    vis = pg.evaluate('''t=>{const b=HydroTM.map.getBounds();return HydroTM.getData().surse.filter(s=>s.localitate===t).every(s=>b.contains([s.lng,s.lat]))}''', tgt)
    ok(vis, f'alegerea „{tgt}” din listă încadrează toate sursele ei pe hartă')
    ok(not pe, 'fără erori JS: ' + str(pe[:2]))
    # admin: prefixe și localitatea automată
    pg.evaluate('sessionStorage.setItem("hydrotm-admin","1")'); pg.reload(); pg.wait_for_timeout(2500)
    pg.evaluate('HydroTM.streetsReady')
    pf = pg.evaluate('HydroTM.locs().map(l=>[l.n,HydroTM.pfx(l.n)])')
    codes = [c for _, c in pf]; dup = sorted({c for c in codes if codes.count(c) > 1})
    ok(not dup, f'prefixe ID distincte pentru toate cele {len(pf)} localități' + (f' (repetate: {dup})' if dup else ''))
    P = dict(pf)
    ok(P['Timișoara'] == 'TM' and P['Giroc'] == 'GIR' and P['Lugoj'] == 'LUG' and P['Lugojel'] == 'LGJ' and P['Moșnița Nouă'] == 'MOS' and P['Moșnița Veche'] == 'MOV' and P['Dumbrăvița'] == 'DUM',
       'prefixe: TM, GIR, DUM neschimbate; Lugoj LUG / Lugojel LGJ; Moșnița Nouă MOS / Veche MOV')
    ok(P.get('Sârbova') == 'SRB' and P.get('Saravale') == 'SAR', 'Sârbova (adăugată manual, lipsește din OSM) există, cu prefixul SRB (Saravale păstrează SAR)')
    pg.evaluate('HydroTM.map.jumpTo({center:[21.5530,45.6668],zoom:16})'); pg.wait_for_timeout(700)
    c = pg.evaluate('(()=>{const p=HydroTM.map.project([21.5530,45.6668]);return [p.x,p.y]})()')
    pt = pg.evaluate(FREE, c); pg.click('.abar [data-a=add]'); pg.mouse.click(pt[0], pt[1]); pg.wait_for_timeout(1200)
    loc = pg.input_value('#af [name=localitate]'); print('   localitate:', loc, '| stradă:', pg.input_value('#af [name=strada]'))
    ok(loc == 'Bacova', 'punct nou în Bacova (fără străzi în OSM) → localitatea Bacova aleasă automat')
    ok(pg.is_hidden('#af .near') if pg.locator('#af .near').count() else True, 'fără sugestie de stradă aflată la kilometri distanță')
    opts = pg.evaluate("[...document.querySelectorAll('#af [name=localitate] option')].map(o=>o.value)")
    ok(opts[0] == 'Timișoara' and len(opts) >= 323 and 'Sârbova' in opts, f'lista de localități din formular: {len(opts)}, Timișoara prima')
    pg.screenshot(path=OUT + '/31-bacova.png')
    ok(not pe, 'fără erori JS (admin): ' + str(pe[:2]))
    b.close()
finally:
  srv.terminate()
print('REZULTAT:', 'TOATE OK' if not errs else errs)
