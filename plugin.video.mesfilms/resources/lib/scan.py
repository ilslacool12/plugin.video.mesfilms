# -*- coding: utf-8 -*-
"""Le scan du son des séries, en fond, sur le PC (19/12/2026, question 24 : 1).

- Tourne dans le service, dans son propre fil, SEULEMENT quand rien ne joue : dès qu'une vidéo démarre,
  ffmpeg est coupé et le scan attend (l'épisode en cours sera réécouté plus tard).
- Une saison à la fois : on écoute tous ses épisodes, on compare, on note.
- Les résultats vont dans generiques.json (dans le dossier de Mes Films), un par fichier d'épisode :
  {"smb://titan/...": {"intro": [85.5, 125.7], "fin": 468.1, "duree": 518.9, "version": 1}}
- Avancement (demande du 21/11) : fait / total, %, temps restant et heure de fin, dans etat_scan.json.
"""
import json
import os
import shutil
import sys
import threading
import time
from urllib.parse import unquote

import coeur
import generique

FICHIER = os.path.join(coeur.DOSSIER, 'generiques.json')
ETAT = os.path.join(coeur.DOSSIER, 'etat_scan.json')
ENDROITS_FFMPEG = [r'C:\ffmpeg\bin\ffmpeg.exe', r'C:\Program Files\ffmpeg\bin\ffmpeg.exe',
                   os.path.join(coeur.DOSSIER, 'ffmpeg.exe')]
ESSAIS_RATES_MAX = 3      # 3 épisodes de suite illisibles au début = le PC ne lit pas le NAS : on s'arrête


# ------------------------------------------------------------------ les fichiers
def _lire(chemin, defaut):
    try:
        with open(chemin, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def _ecrire(chemin, donnees):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(donnees, f, ensure_ascii=False)
    os.replace(tmp, chemin)


_cache = {'mtime': None, 'donnees': {}}


def resultats():
    """Les résultats du scan (relus seulement si le fichier a changé)."""
    try:
        m = os.path.getmtime(FICHIER)
    except OSError:
        return {}
    if m != _cache['mtime']:
        _cache['donnees'], _cache['mtime'] = _lire(FICHIER, {}), m
    return _cache['donnees']


def resultat(fichier):
    r = resultats().get(fichier) or {}
    return r if r.get('version') == generique.VERSION else {}


def etat():
    return _lire(ETAT, {})


def oublier_serie(fichiers):
    """« Réécouter cette série » : on efface ses résultats, le scan la reprendra."""
    donnees = dict(resultats())
    for f in fichiers:
        donnees.pop(f, None)
    _ecrire(FICHIER, donnees)


# ------------------------------------------------------------------ ffmpeg et chemins
def trouver_ffmpeg(reglage=''):
    for c in [reglage, shutil.which('ffmpeg') or ''] + ENDROITS_FFMPEG:
        if c and os.path.isfile(c):
            return c
    return ''


def chemin_lisible(fichier, windows=None):
    """Le chemin Kodi d'un épisode, en chemin que ffmpeg sait ouvrir.
    smb://titan/Multimedia/x.mkv -> \\\\titan\\Multimedia\\x.mkv (Windows) ; un chemin local reste tel quel.
    Rend '' si ffmpeg ne peut pas le lire (nfs://, upnp://, smb sur le Raspberry Pi...)."""
    windows = sys.platform.startswith('win') if windows is None else windows
    if fichier.startswith('smb://'):
        if not windows:
            return ''
        reste = fichier[6:]
        if '@' in reste.split('/')[0]:          # smb://nom:motdepasse@titan/... : Windows a ses propres accès
            reste = reste.split('@', 1)[1]
        return '\\\\' + unquote(reste).replace('/', '\\')
    if '://' in fichier:
        return ''
    return fichier


# ------------------------------------------------------------------ la liste des saisons
def saisons(rpc=None):
    """Toutes les saisons de la bibliothèque : [(nom, [(fichier, titre), ...]), ...] dans l'ordre."""
    rpc = rpc or coeur.rpc
    series = (rpc('VideoLibrary.GetTVShows', {'properties': ['title']}) or {}).get('tvshows', [])
    tout = []
    for s in sorted(series, key=lambda x: x.get('title', '').lower()):
        eps = (rpc('VideoLibrary.GetEpisodes', {'tvshowid': s['tvshowid'],
               'properties': ['season', 'episode', 'file']}) or {}).get('episodes', [])
        par_saison = {}
        for e in eps:
            if int(e.get('season', 0)) > 0 and e.get('file'):
                par_saison.setdefault(int(e['season']), []).append(e)
        for n in sorted(par_saison):
            liste = sorted(par_saison[n], key=lambda e: int(e['episode']))
            tout.append(('%s saison %d' % (s.get('title', ''), n), [e['file'] for e in liste]))
    return tout


def a_faire(toutes):
    fait = resultats()
    return [(nom, fichiers) for nom, fichiers in toutes
            if any((fait.get(f) or {}).get('version') != generique.VERSION for f in fichiers)]


def heure(t):
    return time.strftime('%Hh%M', time.localtime(t))


def texte_etat(e=None):
    """Une ligne en clair pour le menu Séries."""
    e = etat() if e is None else e
    if e.get('message'):
        return e['message']
    total, fait = e.get('total', 0), e.get('fait', 0)
    if not total:
        return 'pas encore commencé'
    if fait >= total:
        return 'terminé : %d épisodes écoutés' % total
    texte = '%d / %d épisodes (%d %%)' % (fait, total, 100 * fait // total)
    if e.get('par_episode'):
        reste = (total - fait) * e['par_episode']
        texte += ' · reste ~%d h %02d · fini vers %s (si rien ne joue)' % (reste // 3600, reste % 3600 // 60,
                                                                          heure(time.time() + reste))
    return texte


# ------------------------------------------------------------------ le fil du scan
class Scan(threading.Thread):
    """Écoute les saisons une par une. occupe() -> True quand une vidéo joue ; fini() -> Kodi se ferme."""

    def __init__(self, occupe, fini, reglage_ffmpeg, rpc=None, attendre=None):
        super().__init__(daemon=True)
        self.occupe, self.fini = occupe, fini
        self.reglage_ffmpeg = reglage_ffmpeg
        self.rpc = rpc
        self.attendre = attendre or time.sleep

    def run(self):
        try:
            self.tourner()
        except Exception as erreur:  # le service ne doit jamais tomber
            coeur.journal('scan : arret sur erreur %s' % erreur)

    def message(self, texte):
        e = etat()
        e['message'] = texte
        _ecrire(ETAT, e)
        coeur.journal('scan : ' + texte)

    def tourner(self):
        ffmpeg = trouver_ffmpeg(self.reglage_ffmpeg())
        if not ffmpeg:
            self.message('en attente : ffmpeg introuvable sur ce PC (voir « Où est ffmpeg »)')
            return
        raison = generique.ffmpeg_sait_faire(ffmpeg)
        if raison:
            self.message('en attente : ' + raison)
            return
        toutes = saisons(self.rpc)
        total = sum(len(f) for _, f in toutes)
        restantes = a_faire(toutes)
        fait = total - sum(len(f) for _, f in restantes)
        e = {'total': total, 'fait': fait, 'par_episode': etat().get('par_episode', 0)}
        _ecrire(ETAT, e)
        rates_de_suite = reussis = 0
        for nom, fichiers in restantes:
            episodes = []
            for f in fichiers:
                while self.occupe() and not self.fini():
                    self.attendre(5)
                if self.fini():
                    return
                ep = generique.Episode(f, chemin_lisible(f))
                debut = time.time()
                if not ep.fichier:
                    ep.erreur = 'chemin que ffmpeg ne sait pas lire'
                else:
                    try:
                        ep.ecouter(ffmpeg, arret=lambda: self.occupe() or self.fini())
                    except InterruptedError:
                        coeur.journal('scan : une video demarre, scan en pause')
                        return
                episodes.append(ep)
                if ep.erreur:
                    rates_de_suite += 1
                    if rates_de_suite >= ESSAIS_RATES_MAX and not reussis:
                        self.message('arrêté : le PC n\'arrive pas à lire les fichiers (%s)' % ep.erreur)
                        return
                else:
                    rates_de_suite = 0
                    reussis += 1
                    duree = time.time() - debut
                    e['par_episode'] = round(duree if not e['par_episode'] else 0.8 * e['par_episode'] + 0.2 * duree, 1)
            donnees = dict(resultats())
            donnees.update(generique.analyser_saison(episodes))
            _ecrire(FICHIER, donnees)
            e['fait'] = e.get('fait', 0) + len(fichiers)
            e.pop('message', None)
            _ecrire(ETAT, e)
            trouves = sum(1 for ep in episodes if (donnees.get(ep.cle) or {}).get('fin') is not None)
            coeur.journal('scan : %s -> generique trouve %d/%d (%s)' % (nom, trouves, len(fichiers), texte_etat(e)))
        e['fait'] = e['total']
        _ecrire(ETAT, e)
