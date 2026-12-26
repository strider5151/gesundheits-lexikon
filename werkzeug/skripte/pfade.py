"""Gemeinsame Pfade. Alles relativ zum Repo – funktioniert unter Windows und Linux."""
import re
from datetime import datetime
from pathlib import Path
WERK = Path(__file__).resolve().parent.parent      # werkzeug/
SEITE = WERK.parent                                 # Repo-Wurzel = die Webseite
DATEN = WERK / 'daten'                              # öffentliche Stammdaten (im Repo)
PRIVAT = WERK / 'privat'                            # NICHT im Repo (.gitignore): Chat-Exporte, links.json, ergebnis.json, Rohdaten
PRIVAT.mkdir(exist_ok=True)

def version_hochzaehlen():
    """Neue Nummer für data.js/hilfe.js in index.html und sw.js, damit Handys und App (Service Worker) die neuen Dateien laden."""
    ver = datetime.now().strftime('%Y%m%d%H%M')
    for f in ('index.html', 'sw.js'):
        p = SEITE / f
        if p.exists():
            p.write_text(re.sub(r'((?:data|hilfe)\.js\?v=)[\w.-]+', lambda m: m.group(1) + ver, p.read_text(encoding='utf-8')), encoding='utf-8')
    return ver
