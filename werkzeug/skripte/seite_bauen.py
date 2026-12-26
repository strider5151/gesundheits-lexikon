#!/usr/bin/env python3
"""Schritt 4: Baut aus eintraege_final.json das Datenpaket der Seite (data.js).

Seit 08.11.2026 werden Bilder, Vorschaubilder und Transkripte aus rechtlichen Gründen NICHT mehr veröffentlicht.
Sie landen in werkzeug/privat/offline_medien/ (thumbs/, transkripte/, bilder/) – nur für private Zwecke.
data.js behält die Pfade (im, big, tr), damit gespeicherte Offline-Versionen auf den Handys weiter funktionieren.
Fehlen die privaten Medien auf diesem Rechner, werden die Pfade aus der vorhandenen data.js übernommen.

Aufruf:  python seite_bauen.py                   (Stand = heute)
         python seite_bauen.py --gleicher-stand  (nur neu bauen, keine neuen Inhalte)"""
import json, os, re, sys
from datetime import date
from pfade import PRIVAT, DATEN, SEITE, version_hochzaehlen
import klassifizieren as k

SRC = str(PRIVAT)      # entpackte Sammler-ZIP (thumbs/, transkripte/) – fehlt etwas, wird das Vorhandene der Seite weiterverwendet
OUT = str(SEITE)
MED = str(PRIVAT / 'offline_medien')   # nicht öffentlich
for _d in ('thumbs', 'transkripte', 'bilder'): os.makedirs(f'{MED}/{_d}', exist_ok=True)

# Bisherige data.js: Medien-Pfade und Stand daraus weiterverwenden
ALT = {}; ALT_STAND = None
if (SEITE / 'data.js').exists():
    _alt = json.loads((SEITE / 'data.js').read_text(encoding='utf-8').split('=', 1)[1].rstrip().rstrip(';'))
    ALT = {e['id']: e for e in _alt['entries']}; ALT_STAND = _alt['stand']

o = json.load(open(DATEN / 'eintraege_final.json', encoding='utf-8'))
tot = json.load(open(DATEN / 'tote_links.json', encoding='utf-8')) if (DATEN / 'tote_links.json').exists() else {}
if tot:
    vorher = len(o); o = [e for e in o if e['key'] not in tot]; print(vorher - len(o), 'tote Links weggelassen (siehe daten/tote_links.json)')
bad = re.compile(r'(\+?\d[\d /-]{6,}\d|telefon|tel\.|termin|whatsapp|e-?mail|kontaktier|buchen|gutschein|link in|beschreibung|abonn|newsletter|'
                 r'kostenlos(e|en)? (webinar|erstgespräch|gespräch|ebook|guide)|jetzt (anmelden|sichern|kaufen)|rabatt|code:?\s|sparen mit|%)', re.I)

def clean_desc(d):
    if not d: return None
    parts = re.split(r'(?<=[.!?…])\s+', d)
    nd = ' '.join(x for x in parts if not bad.search(x)).strip()
    nd = re.sub(r'[\U0001F300-\U0001FAFF☀-➿]+', '', nd)
    nd = re.sub(r'\s*[-_=*]{3,}\s*', ' ', nd)           # Trennlinien
    nd = re.sub(r'([?!])\.(?=\s|$)', r'\1', nd)         # „Frage?.“ -> „Frage?“
    nd = re.sub(r'^[\s.,;:!?)|–-]+', '', nd).strip()    # Satzzeichen-Reste am Anfang
    return nd if len(nd) >= 25 else None

def clean_title(t):
    return re.sub(r'\s+', ' ', re.sub(r'\s*[–-]\s*\|\s*', ' – ', t)).strip()   # „Titel – | Autor“ (Blinkist)

ents = []
for e in o:
    eid = e['id']
    # Vorschaubild
    im = None
    t = e.get('thumbnail') or e.get('thumb')
    tp = f'{SRC}/{t}' if t else None
    dst = f'{MED}/thumbs/{eid}.jpg'
    if os.path.exists(dst):
        im = f'thumbs/{eid}.jpg'
    elif tp and os.path.exists(tp):
        try:
            from PIL import Image
            x = Image.open(tp).convert('RGB')
            if e['kind'] == 'youtube' and abs(x.size[0] / x.size[1] - 4 / 3) < 0.02 and not e.get('short'):
                w, h = x.size; ch = int(w * 9 / 16); top = (h - ch) // 2; x = x.crop((0, top, w, top + ch))
            x.thumbnail((480, 480)); x.save(dst, quality=72, optimize=True, progressive=True); im = f'thumbs/{eid}.jpg'
        except Exception as err:
            print('Vorschaubild nicht verarbeitet:', eid, err)
    if im is None and eid in ALT: im = ALT[eid].get('im')
    # Transkript
    tr = False
    trp = f"{SRC}/{e['transkript']}" if e.get('transkript') else None
    if trp and os.path.exists(trp):
        z = json.load(open(trp, encoding='utf-8'))
        rows = [[int(r['t']), r['text']] for r in z if r.get('text')]
        if rows:
            open(f'{MED}/transkripte/{eid}.js', 'w', encoding='utf-8').write(
                'LEX_T(' + json.dumps(eid) + ',' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ');')
            tr = True
    elif os.path.exists(f'{MED}/transkripte/{eid}.js'):
        tr = True
    if not tr and ALT.get(eid, {}).get('tr'): tr = True
    kp = [[c['t'], c['titel']] for c in (e.get('kapitel') or []) if c.get('titel') and not re.match(r'<?untitled chapter', c['titel'], re.I)]
    x = {'id': eid, 't': e['typ'], 'a': e['area'], 'c': e['cats'], 'ti': clean_title(e['titel']), 'd': clean_desc(e.get('beschreibung')),
         'u': e['url'], 'do': e['domain'], 'ch': e.get('kanal'), 'du': e.get('dauer'), 'l': e.get('lang'), 'im': im, 'tr': tr,
         'kp': kp if len(kp) >= 2 else None, 'dt': e.get('datum'), 'g': e.get('chats'), 'n': e.get('n', 1),
         'tg': [t for t in (e.get('yt_tags') or []) if len(t) < 30][:8], 'k': e['kind']}
    if e['kind'] == 'youtube':
        x['yt'] = e['key'].split(':', 1)[1]
    if e.get('short'): x['sh'] = True
    ents.append({kk: v for kk, v in x.items() if v not in (None, [], '', False) or kk == 'tr'})

# Gleiche Adresse mehrfach (z. B. nur anderer Anhang im Link): zusammenfassen. Alte ids in 'al', damit Favoriten und Links weiter gehen.
def adresse(x):
    return x['u'] if x['k'] == 'youtube' else re.sub(r'^https?://(www\.)?', '', x['u']).split('#')[0].split('?utm_')[0].rstrip('/')
nach_url = {}; einmalig = []
for x in ents:
    da = nach_url.setdefault(adresse(x), x)
    if da is x: einmalig.append(x); continue
    da.setdefault('al', []).append(x['id']); da['n'] = da.get('n', 1) + x.get('n', 1)
    da['g'] = da.get('g', []) + [g for g in x.get('g', []) if g not in da.get('g', [])]
if len(ents) != len(einmalig): print(len(ents) - len(einmalig), 'doppelte Adressen zusammengefasst')
ents = einmalig

# Bilder (bereits verarbeitet im ersten Durchlauf)
imgs = json.load(open(DATEN / 'bilder_eintraege.json', encoding='utf-8'))
fehlt = 0
for b in imgs:
    for f in (b['im'], b['big']):
        if not os.path.exists(f'{MED}/{f}'): fehlt += 1
if fehlt: print(fehlt, 'Bilddateien fehlen hier (nur privat relevant)')
ents += [{kk: v for kk, v in b.items() if kk != 's'} for b in imgs]   # 's' = abgelesener Bildtext: nie veröffentlichen (Urheberrecht)

cats = [{'id': c[0], 'area': c[1], 'de': c[2]} for c in k.KAT] + [{'id': 'allgemein', 'area': 'health', 'de': 'Allgemeines'}]
stand = ALT_STAND if '--gleicher-stand' in sys.argv and ALT_STAND else date.today().strftime('%d.%m.%Y')
data = {'stand': stand, 'entries': ents, 'cats': cats}
open(f'{OUT}/data.js', 'w', encoding='utf-8').write('window.LEX=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
version_hochzaehlen()
print(len(ents), 'Einträge;', sum(1 for e in ents if e.get('tr')), 'Transkripte')
