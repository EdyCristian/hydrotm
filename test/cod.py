# Test: cod de acces comun — date și poze criptate, deblocare, link cu cod, schimbarea codului
import subprocess, sys, time, json, os, shutil, zipfile, tempfile
from playwright.sync_api import sync_playwright
from dec import dec, dec_photo
D=os.path.dirname(os.path.abspath(__file__)); OUT=D+'/shots'; os.makedirs(OUT,exist_ok=True)
SRV=tempfile.mkdtemp(prefix='hydrotm-'); shutil.copytree(D+'/../dist',SRV,dirs_exist_ok=True)
for f in ['strazi.json','strazi-geo.json']: shutil.copy(D+'/'+f, SRV+'/'+f)
srv=subprocess.Popen([sys.executable,'-m','http.server','8766','-d',SRV],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
U='http://localhost:8766/index.html'
errs=[]
def ok(c,m):
    print(('OK  ' if c else 'FAIL')+' '+m); c or errs.append(m)
def deploy(path):
    if path.endswith('.zip'): zipfile.ZipFile(path).extractall(SRV)
    else: shutil.copy(path, SRV+'/hidranti.json')
C1,C2='Bega Iarna 2026','K7QM-4XPA-93TR'
try:
  with sync_playwright() as p:
    b=p.chromium.launch(); cons=[]
    def newpg(**kw):
        c=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,accept_downloads=True,**kw); g=c.new_page()
        g.on('pageerror',lambda e:cons.append('PAGEERR '+str(e))); return g
    # ---------- admin: poză + cod + publicare ----------
    A=newpg(); A.goto(U); A.wait_for_timeout(1500); A.click('#infoOk')
    A.evaluate('sessionStorage.setItem("hydrotm-admin","1")'); A.reload(); A.wait_for_timeout(2500)
    A.evaluate('HydroTM.openSheet(HydroTM.byId("TM-0001"))'); A.wait_for_timeout(300)
    A.click('.sheet [data-e]'); A.wait_for_timeout(500); A.check('#af [name=foto]')
    with A.expect_file_chooser() as fc: A.click('#af [data-addf]')
    fc.value.set_files([D+'/poza.jpg']); A.wait_for_timeout(3000)
    A.click('#af button[type=submit]'); A.wait_for_timeout(800)
    A.click('.abar [data-a=pub]'); A.wait_for_timeout(300)
    ok('Nu există încă un cod' in A.inner_text('#codsec'),'admin: fără cod la început')
    A.click('#codsec [data-cod]'); A.wait_for_timeout(200)
    gen=A.input_value('#codsec input[name=c]'); ok(len(gen)==14 and gen[4]=='-' and gen[9]=='-','cod generat automat: '+gen)
    A.click('#codsec [data-gen]'); ok(A.input_value('#codsec input[name=c]')!=gen,'„Generează altul” schimbă codul')
    A.fill('#codsec input[name=c]',C1); A.click('#codsec .pri'); A.wait_for_timeout(2500)
    A.screenshot(path=OUT+'/30-admin-cod.png', full_page=True)
    N=A.evaluate('HydroTM.getData().surse.length')
    with A.expect_download() as dl: A.click('.sheet [data-p]')
    zp=OUT+'/pub-cod1.zip'; dl.value.save_as(zp); deploy(zp)
    env=json.load(open(SRV+'/hidranti.json')); J=dec(env,C1)
    ok(len(J['surse'])==N and 'TM-0001.jpg' in J['fk'],'Python decriptează datele publicate (cod 1)')
    pb=open(SRV+'/poze/TM-0001.jpg','rb').read(); ok(pb[:4]==b'HTE1' and dec_photo(pb,J['fk']['TM-0001.jpg'])[:2]==b'\xff\xd8','poza publicată e criptată')
    # ---------- coleg nou: cere codul ----------
    P=newpg(); P.goto(U); P.wait_for_timeout(2000)
    ok(P.locator('#codBox').is_visible(),'coleg: apare caseta „Cod de acces”')
    ok(P.evaluate('HydroTM.getData().surse.length')==0 and P.locator('.hp').count()==0,'fără cod: niciun hidrant pe hartă')
    P.screenshot(path=OUT+'/31-cod.png')
    P.fill('#codIn','gresit-123'); P.click('#codOk'); P.wait_for_timeout(2500)
    ok('Cod greșit' in P.inner_text('#codMsg'),'cod greșit respins')
    P.fill('#codIn','bega-iarna-2026'); P.click('#codOk'); P.wait_for_timeout(2500)
    ok(not P.locator('#codBox').is_visible() and P.evaluate('HydroTM.getData().surse.length')==N,'cod corect (altă scriere: mici + cratime) → date deblocate')
    ok(P.locator('.hp, .cl').count()>0,'pinii apar')
    if P.locator('#info').is_visible(): P.click('#infoOk')
    P.evaluate('HydroTM.openSheet(HydroTM.byId("TM-0001"))'); P.wait_for_timeout(1200)
    ok(P.evaluate("(()=>{const i=document.querySelector('.sheet .photo img');return !!i&&i.src.startsWith('blob:')&&i.naturalWidth>0})()"),'poza criptată se vede în fișă')
    P.screenshot(path=OUT+'/32-fisa-poza.png')
    P.reload(); P.wait_for_timeout(2000)
    ok(not P.locator('#codBox').is_visible() and P.evaluate('HydroTM.getData().surse.length')==N,'după reîncărcare: nu mai cere codul')
    # ---------- link cu cod ----------
    L=newpg(); L.goto(U+'#cod=BEGAIARNA2026'); L.wait_for_timeout(2500)
    ok(not L.locator('#codBox').is_visible() and L.evaluate('HydroTM.getData().surse.length')==N,'link cu cod: deblocat fără tastare')
    ok(L.evaluate('location.hash')=='','codul e scos din bara de adrese')
    # ---------- admin schimbă codul ----------
    A.reload(); A.wait_for_timeout(2500)
    ok(A.locator('.abar').is_visible() and A.evaluate('HydroTM.getData().surse.length')==N,'admin: datele criptate se deschid singure pe dispozitivul lui')
    A.click('.abar [data-a=pub]'); A.wait_for_timeout(300)
    ok('actual' in A.inner_text('#codsec') and 'Bega Iarna 2026' in A.inner_text('#codsec'),'admin: codul actual afișat')
    A.click('#codsec [data-cod]'); A.wait_for_timeout(200); A.fill('#codsec input[name=c]',C2); A.click('#codsec .pri'); A.wait_for_timeout(2500)
    ok('intră în vigoare după publicare' in A.inner_text('#codsec'),'cod nou: în așteptarea publicării')
    A.reload(); A.wait_for_timeout(2500)
    ok(A.evaluate('HydroTM.getData().surse.length')==N,'admin: până la publicare se deschide în continuare cu codul vechi')
    A.click('.abar [data-a=pub]'); A.wait_for_timeout(300)
    with A.expect_download() as dl: A.click('.sheet [data-p]')
    jp=OUT+'/hidranti-cod2.json'; dl.value.save_as(jp); deploy(jp)
    J2=dec(json.load(open(jp)),C2); ok(len(J2['surse'])==N,'Python decriptează cu codul nou')
    try: dec(json.load(open(jp)),C1); ok(False,'codul vechi nu mai merge')
    except Exception: ok(True,'codul vechi nu mai merge (Python)')
    P.reload(); P.wait_for_timeout(2500)
    ok(P.locator('#codBox').is_visible() and 's-a schimbat' in P.inner_text('#codTxt'),'coleg: „Codul de acces s-a schimbat”')
    P.screenshot(path=OUT+'/33-cod-schimbat.png')
    P.fill('#codIn',C1); P.click('#codOk'); P.wait_for_timeout(2500); ok('Cod greșit' in P.inner_text('#codMsg'),'codul vechi respins')
    P.fill('#codIn','k7qm4xpa93tr'); P.click('#codOk'); P.wait_for_timeout(2500)
    ok(P.evaluate('HydroTM.getData().surse.length')==N,'codul nou acceptat')
    P.evaluate('HydroTM.openSheet(HydroTM.byId("TM-0001"))'); P.wait_for_timeout(1200)
    ok(P.evaluate("(()=>{const i=document.querySelector('.sheet .photo img');return !!i&&i.naturalWidth>0})()"),'poza veche se vede și după schimbarea codului')
    A.reload(); A.wait_for_timeout(2500); A.click('.abar [data-a=pub]'); A.wait_for_timeout(300)
    ok('actual' in A.inner_text('#codsec') and 'K7QM-4XPA-93TR' in A.inner_text('#codsec'),'admin: codul nou devine „actual” după ce apare pe găzduire')
    print('console:',cons[:5]); ok(not cons,'fără erori de script')
    b.close()
finally:
  srv.terminate(); shutil.rmtree(SRV,ignore_errors=True)
print('\nREZULTAT:', 'TOATE OK' if not errs else f'{len(errs)} eșecuri: {errs}')
