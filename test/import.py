# Test: import în formatul real (foile D1 și D2, Racord A/B/C), fișa, formularul și exportul cu racorduri.
# Opțional (Excelurile reale nu se urcă în depozit):
#   HYDROTM_XLSX=/cale/HydroTM-hidranti-Timis-2026.xlsx — Excelul unic (D1, D2 + foile județului);
#   HYDROTM_XLSX_TM=/cale/HydroTM-hidranti-2026.xlsx — Excelul vechi D1/D2 (datele publicate pe 07.12), ca să se simuleze importul peste ele;
#   HYDROTM_XLSX_PREV=/cale/Excelul-unic-anterior.xlsx — în loc de TM: Excelul unic deja publicat (ex. fără data verificării).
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
    real=os.environ.get('HYDROTM_XLSX'); tm=os.environ.get('HYDROTM_XLSX_TM'); prev=os.environ.get('HYDROTM_XLSX_PREV')
    if real and os.path.exists(real):
        import collections
        JUD=['Lugoj','Buziaș','Deta','Făget','Sânnicolau Mare']
        VER=any(c.value=='Data ultimei verificări' for c in openpyxl.load_workbook(real,read_only=True)['D1'][1])
        if prev and os.path.exists(prev):
            # starea publicată: Excelul unic anterior (1507 surse)
            imp(pg,prev); pg.check('#impClr'); pg.wait_for_timeout(2500); st=stats(pg)
            ok(st[0]==1507,f'Excel unic anterior: 1507 surse ({st})'); pg.click('.sheet [data-ok]'); pg.wait_for_timeout(2000)
            pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
            imp(pg,real); pg.uncheck('#impClr'); pg.wait_for_timeout(2500)
            t=pg.inner_text('.sheet'); st=stats(pg); print('   Excel unic peste cel publicat:',st)
            exp=[0,1507,0,36] if VER else [0,0,1507,36]
            ok(st==exp,f'Excel unic peste cel publicat: {exp} ({st})')
            if VER:
                tx=pg.text_content('.sheet'); upd=[l for l in tx.split('\n') if 'ultima verificare' in l]
                ok('ultima verificare — → 08.12.2026' in tx and tx.count('→')==tx.count('ultima verificare — → 08.12.2026'),'singura schimbare: ultima verificare — → 08.12.2026')
        elif tm and os.path.exists(tm):
            # starea de acum din aplicație: doar D1 + D2 (495 de surse)
            imp(pg,tm); pg.check('#impClr'); pg.wait_for_timeout(1500); st=stats(pg)
            ok(st[0]==495 and st[3]==2,f'Excel vechi D1/D2: 495 surse ({st})'); pg.click('.sheet [data-ok]'); pg.wait_for_timeout(1500)
            pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
            imp(pg,real); pg.uncheck('#impClr'); pg.wait_for_timeout(2500)
            t=pg.inner_text('.sheet'); st=stats(pg); print('   Excel unic peste D1/D2:',st); pg.screenshot(path=OUT+'/43-import-excel-unic.png',full_page=True)
            exp=[1012,495,0,36] if VER else [1012,0,495,36]
            ok(st==exp,f'Excel unic peste D1/D2: {exp} ({st})')
        else:
            imp(pg,real); pg.check('#impClr'); pg.wait_for_timeout(2500)
            t=pg.inner_text('.sheet'); st=stats(pg); print('   Excel unic:',st); pg.screenshot(path=OUT+'/43-import-excel-unic.png',full_page=True)
            ok(st[0]==1507 and st[3]==36,f'Excel unic: 1507 surse noi, 36 fără coordonate ({st})')
        ok(all(f'„{f}” ({n})' in t for f,n in [('D1',159),('D2',336),('Lugoj',53),('Buziaș',385),('Deta',151),('Făget',232),('Sânnicolau Mare',191)]),'Excel unic: toate cele 7 foi de date importate')
        ok('Foi neimportate: Legendă, De verificat, Ce am corectat, Excluse' in t,'foile de lucru ignorate: Legendă, De verificat, Ce am corectat, Excluse')
        pg.click('.sheet [data-ok]'); pg.wait_for_timeout(2500)
        S=pg.evaluate('HydroTM.getData().surse'); print('   racord:',collections.Counter(s['racord'] for s in S).most_common(6)); print('   aprox:',sum(1 for s in S if s['aprox']))
        T=[s for s in S if s['id'].startswith(('TM-','GIR-'))]
        if VER: ok(all(s.get('verif')=='2026-12-08' for s in S),'toate cele 1507 surse au data verificării 08.12.2026')
        ok(len(S)==1507 and len(T)==495 and sum(1 for s in T if s['localitate']=='Giroc')==21,f'1507 surse, din care 495 D1/D2 (21 în Giroc)')
        ok(collections.Counter(s['racord'] for s in T)['2×B + 1×A']==147 and sum(1 for s in T if s['racord']=='')==12,'D1/D2: racorduri neschimbate (147 × „2×B + 1×A”, 12 necunoscute)')
        sb=sorted(s['id'] for s in S if s['localitate']=='Sârbova'); print('   Sârbova:',sb)
        ok(len(sb)==8 and all(i.startswith('SRB-') for i in sb),'Sârbova: 8 hidranți, ID-uri SRB-…')
        ok(len({s['id'] for s in S})==len(S),'ID-uri unice')
        wr=openpyxl.load_workbook(real); fid={r[0] for f in ['D1','D2']+JUD for r in wr[f].iter_rows(min_row=2,values_only=True) if r[0] and r[3] is not None}
        if len(fid)==1507: ok(fid=={s['id'] for s in S},'ID-urile din Excelul unic sunt exact cele din aplicație')
        if pg.locator('.sheet [data-fill]').count():   # Excel fără ID-uri în foile județului → aplicația le generează
            with pg.expect_download() as dl: pg.click('.sheet [data-fill]')
            fx=OUT+'/unic-cu-ID.xlsx'; dl.value.save_as(fx)
            wbx=openpyxl.load_workbook(fx)
            ok(wbx.sheetnames==['Legendă','D1','D2']+JUD+['De verificat','Ce am corectat','Excluse'],'Excelul completat păstrează toate foile, în ordine')
            idj=[r[0] for f in JUD for r in wbx[f].iter_rows(min_row=2,values_only=True) if r[3] is not None]
            ok(len(idj)==1012 and all(idj),'Excelul completat: ID-uri scrise în foile județului')
            ok(wbx['D1'].cell(2,1).value=='TM-0001' and wbx['D1'].cell(2,18).value,'Excelul completat: D1 neatins (inclusiv linkul Google Maps)')
        else:                                          # Excel cu ID-urile deja trecute
            fx=real; ok(len(fid)==1507,'Excelul unic are deja toate ID-urile; nu e nevoie de Excelul completat')
        pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
        imp(pg,fx); pg.uncheck('#impClr'); pg.wait_for_timeout(2500); st=stats(pg)
        ok(st==[0,0,1507,36],f'reimportul Excelului completat nu dublează nimic ({st})')
        pg.evaluate('document.querySelectorAll(".sheet [data-x]").forEach(b=>b.click())')
        pg.screenshot(path=OUT+'/44-harta-real.png')
    print('console:',cons[:5]); ok(not cons,'fără erori de script')
    b.close()
finally:
  srv.terminate()
print('\nREZULTAT:', 'TOATE OK' if not errs else f'{len(errs)} eșecuri: {errs}')
