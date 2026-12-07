# HydroTM

Adresa aplicației: **https://hydrotm.github.io/** (organizația GitHub `hydrotm`).

Hartă interactivă cu hidranții și sursele de apă din Timișoara și împrejurimi, pentru pompierii ISU Timiș.
Instrument informativ: verificați starea și poziția hidrantului la fața locului.

- Aplicația: `index.html` · modulul de administrare: `admin.js` · datele: `hidranti.json`
- Sursele: `src/` · build: `npm install && node build.js --final`, apoi se copiază `dist/*` în rădăcină (`--final` nu mai scrie `hidranti.json`, ca să nu suprascrie datele publicate).
- Datele reale și pozele se publică doar **criptate** (AES-256-GCM, cheie derivată cu PBKDF2-SHA256 din codul de acces comun). Codul se setează din admin → Publică.
- Teste: `test/run.py`, `test/form.py`, `test/swipe.py` (din rădăcină), `test/cod.py` (cod de acces).
