# Test: import în formatul real (foile D1 și D2, Racord A/B/C), fișa, formularul și exportul cu racorduri.
# Opțional: HYDROTM_XLSX=/cale/HydroTM-hidranti-2026.xlsx verifică și Excelul real (nu se urcă în depozit).
import subprocess, sys, time, os
from playwright.sync_api import sync_playwright
D=os.path.dirname(os.path.abspath(__file__)); DIST=D+'/../dist'; OUT=D+'/shots'; os.makedirs(OUT,exist_ok=True)
srv=subprocess.Popen([sys.executable,'-m','http.server','8767','-d',DIST],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
errs=[]
def ok(c,m):
    print(('OK  ' if c else 'FAIL')+' '+m); c or errs.append(m)
def imp(pg,path):
    pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
    with pg.expect_file_chooser() as fc: pg.click('.abar [data-a=imp]')
    fc.value.set_files(path); pg.wait_for_timeout(2500)
def stats(pg): return [int(x) for x in pg.locator('.stats b').all_inner_texts()]
try:
  with sync_playwright() as p:
    b=p.chromium.launch(); cons=[]
    ctx=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,accept_downloads=True); pg=ctx.new_page()
    pg.on('pageerror',lambda e:cons.append('PAGEERR '+str(e)))
    pg.goto('http://localhost:8767/index.html'); pg.wait_for_timeout(1500); pg.click('#infoOk')
    pg.evaluate('sessionStorage.setItem("hydrotm-admin","1")'); pg.reload(); pg.wait_for_timeout(2500)
    imp(pg,D+'/test-format-real.xlsx')
    t=pg.inner_text('.sheet'); pg.screenshot(path=OUT+'/40-import-real.png',full_page=True)
    ok('„D1” (6)' in t and '„D2” (3)' in t,'importă foile D1 și D2 (6 + 3 rânduri valide)')
    ok('Foi neimportate: Legendă, Hidranți apropiați, De verificat' in t,'foile de lucru sunt ignorate și listate')
    ok('Racord A, Racord B, Racord C' in t,'coloanele Racord A/B/C recunoscute')
    ok('Rând în Word' in t and 'Notă verificare' in t,'coloanele de verificare ignorate')
    ok(pg.is_checked('#impClr'),'„Șterge întâi” bifat (date demo)')
    ok(stats(pg)==[9,0,0,2],f'statistici noi/act/nesch/erori = {stats(pg)}')
    ok('D2, rândul 4: ID TM-0002 apare de două ori (prima dată la D1, rândul 3)' in t,'dublură de ID între foi, cu foaia și rândul')
    ok('D1, rândul 6 (TM-0005): lipsesc coordonatele' in t,'rând fără coordonate, cu foaia')
    ok('Racord A = „?”' in pg.text_content('.sheet'),'racord nerecunoscut semnalat')
    pg.click('.sheet [data-ok]'); pg.wait_for_timeout(800)
    ok('1 ID-uri generate' in pg.inner_text('.sheet') or 'ID-uri generate' in pg.inner_text('.sheet'),'ID generat pentru rândul fără ID')
    R=pg.evaluate('Object.fromEntries(HydroTM.getData().surse.map(s=>[s.id,s.racord]))'); print('   racorduri:',R)
    ok(R.get('TM-0001')=='2×B + 1×A' and R.get('TM-0002')=='1×A' and R.get('TM-0003')=='2×C' and R.get('TM-0004')=='' and R.get('TM-0006')=='fără racord' and R.get('TM-0007')=='1×B','racorduri: 2×B + 1×A, 1×A, 2×C, necunoscut, fără racord')
    ok(pg.evaluate('HydroTM.getData().surse.length')==9 and pg.evaluate('HydroTM.byId("GIR-0001").localitate')=='Giroc','9 surse, Giroc păstrat')
    with pg.expect_download() as dl: pg.click('.sheet [data-fill]')
    dl.value.save_as(OUT+'/real-cu-ID.xlsx')
    import openpyxl; wbx=openpyxl.load_workbook(OUT+'/real-cu-ID.xlsx')
    ok(wbx['D2'].cell(5,1).value and wbx['D2'].cell(5,1).value.startswith('TM-') and wbx['D1'].cell(2,1).value=='TM-0001','Excel completat: ID scris în foaia D2, restul neatins')
    # fișa
    for i,exp in [('TM-0001','2×B + 1×A'),('TM-0004','Necunoscut'),('TM-0006','Fără racord')]:
        pg.evaluate(f'HydroTM.openSheet(HydroTM.byId("{i}"))'); pg.wait_for_timeout(250)
        ok('Racord\n'+exp in pg.inner_text('.sheet') or ('Racord' in pg.inner_text('.sheet') and exp in pg.inner_text('.sheet')),f'fișa {i}: racord „{exp}”')
    pg.evaluate('HydroTM.openSheet(HydroTM.byId("TM-0001"))'); pg.wait_for_timeout(250); pg.screenshot(path=OUT+'/41-fisa-racord.png')
    # formular
    pg.click('.sheet [data-e]'); pg.wait_for_timeout(500)
    ok([pg.input_value(f'#af [name=rac{k}]') for k in 'ABC']==['1','2','0'],'formularul arată racordurile 1/2/0')
    pg.screenshot(path=OUT+'/42-form-racord.png')
    pg.select_option('#af [name=racC]','2'); pg.click('#af button[type=submit]'); pg.wait_for_timeout(600)
    ok(pg.evaluate('HydroTM.byId("TM-0001").racord')=='2×B + 2×C + 1×A','editare racord → 2×B + 2×C + 1×A')
    pg.click('.sheet [data-e]'); pg.wait_for_timeout(400)
    for k in 'ABC': pg.select_option(f'#af [name=rac{k}]','')
    pg.click('#af button[type=submit]'); pg.wait_for_timeout(600)
    ok(pg.evaluate('HydroTM.byId("TM-0001").racord')=='','toate „—” → necunoscut')
    h=pg.evaluate('HydroTM.getHist ? 0 : 0')
    # export + reimport fără schimbări
    pg.click('.abar [data-a=pub]'); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click('.sheet [data-x2]')
    xp=OUT+'/export-racord.xlsx'; dl.value.save_as(xp)
    ws=openpyxl.load_workbook(xp).active; hdr=[c.value for c in ws[1]]
    ok(hdr[6:9]==['Racord A','Racord B','Racord C'],'exportul are Racord A/B/C')
    rows={r[0]:r for r in ws.iter_rows(min_row=2,values_only=True)}
    ok(tuple(rows['TM-0003'][6:9])==(0,0,2) and rows['TM-0004'][6:9]==(None,None,None) and tuple(rows['TM-0006'][6:9])==(0,0,0),'export: 2×C → 0/0/2, necunoscut → gol, fără racord → 0/0/0')
    imp(pg,xp); pg.uncheck('#impClr'); pg.wait_for_timeout(800)
    ok(stats(pg)==[0,0,9,0],f'reimport export: fără schimbări {stats(pg)}')
    pg.click('.rep [data-x]')
    # Excelul real (dacă e dat)
    real=os.environ.get('HYDROTM_XLSX')
    if real and os.path.exists(real):
        imp(pg,real); pg.check('#impClr'); pg.wait_for_timeout(1500)
        t=pg.inner_text('.sheet'); st=stats(pg); print('   real:',st); pg.screenshot(path=OUT+'/43-import-excel-real.png',full_page=True)
        ok(st[0]==495 and st[3]==2,f'Excel real: 495 surse noi, 2 rânduri fără coordonate ({st})')
        ok('„D1” (159)' in t and '„D2” (336)' in t and 'Foi neimportate: Legendă, Hidranți apropiați, De verificat, Negăsite (excluse), D2 străzi fără hidranți' in t,'Excel real: D1 + D2 importate, foile de lucru ignorate')
        pg.click('.sheet [data-ok]'); pg.wait_for_timeout(1500)
        S=pg.evaluate('HydroTM.getData().surse'); import collections
        print('   racord:',collections.Counter(s['racord'] for s in S).most_common()); print('   stare:',collections.Counter(s['stare'] for s in S)); print('   aprox:',sum(1 for s in S if s['aprox']))
        ok(len(S)==495 and sum(1 for s in S if s['localitate']=='Giroc')==21,'Excel real: 495 surse, 21 în Giroc')
        ok(collections.Counter(s['racord'] for s in S)['2×B + 1×A']==147 and sum(1 for s in S if s['racord']=='')==12,'Excel real: racorduri corecte (147 × „2×B + 1×A”, 12 necunoscute)')
        pg.screenshot(path=OUT+'/44-harta-real.png')
    print('console:',cons[:5]); ok(not cons,'fără erori de script')
    b.close()
finally:
  srv.terminate()
print('\nREZULTAT:', 'TOATE OK' if not errs else f'{len(errs)} eșecuri: {errs}')
