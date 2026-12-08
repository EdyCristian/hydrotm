# Test: data ultimei verificări — import din Excel (dată Excel, text ZZ.LL.AAAA, valoare greșită), fișa (gri, jos),
# formularul (câmp dată + „Azi”), istoricul, exportul (dată Excel ZZ.LL.AAAA) și reimportul fără schimbări.
import subprocess, sys, time, os, datetime
import openpyxl
from playwright.sync_api import sync_playwright
D=os.path.dirname(os.path.abspath(__file__)); DIST=D+'/../dist'; OUT=D+'/shots'; os.makedirs(OUT,exist_ok=True)
srv=subprocess.Popen([sys.executable,'-m','http.server','8768','-d',DIST],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
errs=[]
def ok(c,m):
    print(('OK  ' if c else 'FAIL')+' '+m); c or errs.append(m)
def imp(pg,path):
    pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
    with pg.expect_file_chooser() as fc: pg.click('.abar [data-a=imp]')
    fc.value.set_files(path); pg.wait_for_timeout(2000)
def stats(pg): return [int(x) for x in pg.locator('.stats b').all_inner_texts()]
# Excel de test, ca Excelul real: dată Excel, text, valoare greșită, gol
xp=OUT+'/test-verif.xlsx'
wb=openpyxl.Workbook(); ws=wb.active; ws.title='D1'
ws.append(['ID','Localitate','Adresă','Latitudine','Longitudine','Tip','Stare','Data ultimei verificări','Notă verificare'])
ws.append(['TM-0001','Timișoara','Str. Carei nr. 1',45.7537,21.2257,'Hidrant subteran','funcțional',datetime.datetime(2026,12,8),'test'])
ws.append(['TM-0002','Timișoara','Str. Carei nr. 3',45.7540,21.2260,'Hidrant suprateran','defect','07.12.2026',None])
ws.append(['TM-0003','Timișoara','Str. Carei nr. 5',45.7543,21.2263,'Hidrant suprateran','funcțional','ieri',None])
ws.append(['TM-0004','Timișoara','Str. Carei nr. 7',45.7546,21.2266,'Hidrant subteran','neverificat',None,None])
ws['H2'].number_format='dd.mm.yyyy'
wb.save(xp)
try:
  with sync_playwright() as p:
    b=p.chromium.launch(); cons=[]
    ctx=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,accept_downloads=True); pg=ctx.new_page()
    pg.on('pageerror',lambda e:cons.append('PAGEERR '+str(e)))
    pg.goto('http://localhost:8768/index.html'); pg.wait_for_timeout(1500); pg.click('#infoOk')
    pg.evaluate('sessionStorage.setItem("hydrotm-admin","1")'); pg.reload(); pg.wait_for_timeout(2500)
    imp(pg,xp); pg.check('#impClr'); pg.wait_for_timeout(500)
    t=pg.text_content('.sheet')
    ok('Data ultimei verificări' in t.split('Coloane ignorate')[0],'coloana „Data ultimei verificări” recunoscută')
    ok('Notă verificare' in t.split('Coloane ignorate')[-1],'„Notă verificare” rămâne ignorată (nu e confundată cu data)')
    ok('data verificării nerecunoscută „ieri”' in t,'valoare greșită semnalată la avertismente')
    ok(stats(pg)==[4,0,0,0],f'4 surse noi {stats(pg)}')
    pg.click('.sheet [data-ok]'); pg.wait_for_timeout(800)
    V=pg.evaluate('Object.fromEntries(HydroTM.getData().surse.map(s=>[s.id,s.verif]))'); print('   verif:',V)
    ok(V=={'TM-0001':'2026-12-08','TM-0002':'2026-12-07','TM-0003':'','TM-0004':''},'date: Excel 08.12.2026, text 07.12.2026, greșit/gol → fără dată')
    # fișa
    pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
    pg.evaluate('HydroTM.openSheet(HydroTM.byId("TM-0001"))'); pg.wait_for_timeout(300)
    v=pg.locator('.sheet .verif')
    ok(v.count()==1 and v.inner_text()=='Ultima verificare: 08.12.2026','fișa: „Ultima verificare: 08.12.2026”')
    col=pg.evaluate("(()=>{const e=document.querySelector('.sheet .verif'),m=getComputedStyle(document.querySelector('.addr')).color;return [getComputedStyle(e).color,m,getComputedStyle(e).fontSize]})()")
    ok(col[0]==col[1] and col[2]=='13px',f'fișa: text gri, mic (aceeași culoare ca adresa, {col[2]})')
    pos=pg.evaluate("(()=>{const s=document.querySelector('.sheet'),v=s.querySelector('.verif'),k=[...s.children];return k.indexOf(v)>k.indexOf(s.querySelector('dl'))})()")
    ok(pos,'fișa: data e jos, după tip/racord/coordonate')
    pg.screenshot(path=OUT+'/50-fisa-verificare.png')
    pg.evaluate('HydroTM.openSheet(HydroTM.byId("TM-0004"))'); pg.wait_for_timeout(300)
    ok(pg.locator('.sheet .verif').count()==0,'fișa fără dată: nu apare rândul')
    # formular: „Azi”
    pg.click('.sheet [data-e]'); pg.wait_for_timeout(500)
    ok(pg.input_value('#af [name=verif]')=='','formular: câmp gol pentru TM-0004')
    pg.click('#af [data-azi]'); azi=pg.evaluate("(()=>{const d=new Date(),p=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())})()")
    ok(pg.input_value('#af [name=verif]')==azi,'formular: „Azi” pune data de azi')
    pg.screenshot(path=OUT+'/51-form-verificare.png',full_page=True)
    pg.click('#af button[type=submit]'); pg.wait_for_timeout(600)
    ok(pg.evaluate('HydroTM.byId("TM-0004").verif')==azi,'formular: data salvată')
    pg.click('.sheet [data-e]'); pg.wait_for_timeout(400)
    ok(pg.input_value('#af [name=verif]')==azi,'formular: data apare la editare')
    pg.fill('#af [name=verif]','2026-12-01'); pg.click('#af button[type=submit]'); pg.wait_for_timeout(600)
    ok(pg.evaluate('HydroTM.byId("TM-0004").verif')=='2026-12-01','formular: data schimbată')
    pg.click('.abar [data-a=hist]'); pg.wait_for_timeout(400)
    ok('ultima verificare' in pg.inner_text('.sheet') and '01.12.2026' in pg.inner_text('.sheet'),'istoric: „ultima verificare … → 01.12.2026”')
    # export + reimport
    pg.click('.abar [data-a=pub]'); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click('.sheet [data-x2]')
    ex=OUT+'/export-verif.xlsx'; dl.value.save_as(ex)
    w=openpyxl.load_workbook(ex).active; hdr=[c.value for c in w[1]]
    ok(hdr[14]=='Data ultimei verificări','exportul are coloana „Data ultimei verificări”')
    R={r[0].value:r for r in w.iter_rows(min_row=2)}
    c1=R['TM-0001'][14]
    ok(isinstance(c1.value,datetime.datetime) and c1.value.date()==datetime.date(2026,12,8) and c1.number_format=='dd.mm.yyyy','export: dată Excel 08.12.2026 (format ZZ.LL.AAAA)')
    ok(R['TM-0003'][14].value in (None,''),'export: fără dată → gol')
    imp(pg,ex); pg.uncheck('#impClr'); pg.wait_for_timeout(500)
    ok(stats(pg)==[0,0,4,0],f'reimport export: fără schimbări {stats(pg)}')
    pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
    # actualizare doar a datei (coloane ID + dată) → se schimbă doar data
    up=OUT+'/test-verif-update.xlsx'; wb=openpyxl.Workbook(); ws=wb.active
    ws.append(['ID','Data ultimei verificări']); ws.append(['TM-0002','08.12.2026']); wb.save(up)
    imp(pg,up); pg.uncheck('#impClr'); pg.wait_for_timeout(500)
    t=pg.text_content('.sheet')
    ok(stats(pg)==[0,1,0,0] and 'ultima verificare 07.12.2026 → 08.12.2026' in t,f'Excel doar cu ID + dată actualizează data ({stats(pg)})')
    pg.click('.sheet [data-ok]'); pg.wait_for_timeout(500)
    ok(pg.evaluate('HydroTM.byId("TM-0002").verif')=='2026-12-08' and pg.evaluate('HydroTM.byId("TM-0002").stare')=='defect','data actualizată, restul neschimbat')
    print('console:',cons[:5]); ok(not cons,'fără erori de script')
    b.close()
finally:
  srv.terminate()
print('\nREZULTAT:', 'TOATE OK' if not errs else f'{len(errs)} eșecuri: {errs}')
