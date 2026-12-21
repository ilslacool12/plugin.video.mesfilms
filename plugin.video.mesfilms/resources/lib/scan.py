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

import xbmcvfs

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


def version_attendue(entree):
    """La version d'analyse qu'une entrée devrait porter : les films et les épisodes évoluent
    chacun à leur rythme (corriger la détection des films ne refait pas scanner 9 000 épisodes)."""
    return generique.VERSION_FILM if (entree or {}).get('film') else generique.VERSION


def resultat(fichier):
    r = resultats().get(fichier) or {}
    return r if r.get('version') == version_attendue(r) else {}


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


def chemin_lisible(fichier, windows=None, correspondance=None):
    """Le chemin Kodi d'un épisode, en chemin que ffmpeg sait ouvrir.
    1. la CORRESPONDANCE de la machine d'abord (19/12/2026, 21h25 : « les autres n'utiliseront
       peut-être qu'un RPi ») : (préfixe Kodi, préfixe machine), par ex.
       smb://titan/Multimedia -> /mnt/titan ; réglée dans Mes Films > Séries ;
    2. sinon Windows sait lire smb:// en \\\\serveur\\... ;
    3. un chemin local reste tel quel ; nfs://, upnp:// etc. rendent \'\' (illisible).
    """
    windows = sys.platform.startswith('win') if windows is None else windows
    if correspondance and correspondance[0] and correspondance[1] and fichier.startswith(correspondance[0]):
        return unquote(fichier.replace(correspondance[0], correspondance[1], 1))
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


def correspondance_reglee():
    import suite
    r = suite.reglages()
    return (r.get('chemin_kodi', ''), r.get('chemin_machine', ''))


# ------------------------------------------------------------------ le partage PC <-> Raspberry Pi
# (19/12/2026, 20h55 : « il faudrait aussi que ce soit compatible rpi ».) Le Pi ne scanne pas :
# le PC publie generiques.json dans un dossier partage du NAS, le Pi le recoit. Les chemins des
# episodes (smb://...) sont les memes vus des deux machines, donc les resultats marchent tels quels.
NOM_PARTAGE = 'mesfilms_generiques.json'


def _mtime_distant(url):
    try:
        if not xbmcvfs.exists(url):
            return 0
        return int(xbmcvfs.Stat(url).st_mtime())
    except Exception:
        return 0


def _mtime_local():
    try:
        return int(os.path.getmtime(FICHIER))
    except OSError:
        return 0


def publier(partage):
    """PC : pose la derniere version des resultats dans le dossier partage. Rend True si copie."""
    if not partage or not os.path.exists(FICHIER):
        return False
    url = partage.rstrip('/\\') + '/' + NOM_PARTAGE
    if xbmcvfs.copy(FICHIER, url):
        return True
    coeur.journal('partage : copie vers %s refusee' % url)
    return False


def recevoir(partage):
    """Pi (ou PC eteint longtemps) : prend la version du dossier partage si elle est plus recente.
    Rend True si on a recu du neuf."""
    if not partage:
        return False
    url = partage.rstrip('/\\') + '/' + NOM_PARTAGE
    distant = _mtime_distant(url)
    if distant <= _mtime_local() + 2:      # 2 s de marge : les horloges NAS/PC different un peu
        return False
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    temporaire = FICHIER + '.recu'
    if not xbmcvfs.copy(url, temporaire):
        coeur.journal('partage : copie depuis %s refusee' % url)
        return False
    # FUSION (21h25) : ce que l'autre machine a trouve s'AJOUTE au travail local, sans l'ecraser
    # (deux machines peuvent scanner chacune une partie de la videotheque).
    donnees = dict(resultats())
    try:
        with open(temporaire, 'r', encoding='utf-8') as f:
            recus = json.load(f)
    except (OSError, ValueError):
        recus = {}
    try:
        os.remove(temporaire)
    except OSError:
        pass
    neufs = 0
    for cle, valeur in recus.items():
        if not isinstance(valeur, dict) or valeur.get('version') != version_attendue(valeur):
            continue                          # vieille analyse de l'autre machine : on n'en veut pas
        if (donnees.get(cle) or {}).get('version') != version_attendue(valeur):
            donnees[cle] = valeur
            neufs += 1
    if not neufs:
        return False
    _ecrire(FICHIER, donnees)
    e = etat()
    e['message'] = coeur.L(32278) + time.strftime('%d/%m à %H:%M')
    _ecrire(ETAT, e)
    coeur.journal('partage : resultats recus (%d fiches)' % len(resultats()))
    return True


def analyser_un_film(ffmpeg, fichier_kodi, arret=None):
    """Analyse la lumiere d'UN film et note le resultat (generique + scenes cachees).
    Tourne aussi PENDANT la lecture (question 29 : 3) : l'analyse est legere (image minuscule)."""
    chemin = chemin_lisible(fichier_kodi, correspondance=correspondance_reglee())
    entree = {'intro': None, 'fin': None, 'scenes': [], 'film': True,
              'version': generique.VERSION_FILM}
    if not ffmpeg:
        return
    if not chemin:
        entree['erreur'] = coeur.L(32277)
    else:
        try:
            valeurs, difs, debut, duree, chapitres = generique.lumiere(ffmpeg, chemin, arret=arret)
            entree.update(generique.analyser_film(valeurs, debut))
            entree['duree'] = round(duree, 1)
            if valeurs:
                n = len(valeurs)
                entree['mesure'] = {                       # résumé pour diagnostiquer d'un coup d'œil
                    'sombre': round(100.0 * sum(1 for y in valeurs if y < generique.SOMBRE) / n),
                    'bouge': round(100.0 * sum(1 for d in difs if d > 3.0) / max(1, len(difs)))}
            chapitre = generique.chapitre_generique(chapitres, duree, entree['fin'])
            if chapitre is not None:              # le monteur parle : on se cale sur lui
                entree['fin'] = chapitre
                entree['scenes'] = [sc for sc in entree['scenes'] if sc[0] >= chapitre]
                entree['mesure'] = dict(entree.get('mesure') or {}, chapitre=True)
            garder_courbe(fichier_kodi, valeurs, difs, debut)
            coeur.journal('scan film : %s -> generique %s, %d scene(s) cachee(s)'
                          % (fichier_kodi.rsplit('/', 1)[-1], entree['fin'], len(entree['scenes'])))
        except InterruptedError:
            return
        except OSError as e:
            entree['erreur'] = str(e)
    donnees = dict(resultats())
    donnees[fichier_kodi] = entree
    _ecrire(FICHIER, donnees)


def garder_courbe(fichier_kodi, valeurs, difs, debut):
    """Garde la courbe brute (lumière + mouvement, 2 mesures/s) de la fin du film, pour pouvoir
    régler les seuils sur les VRAIS films (21/12). Quelques dizaines de Ko par film."""
    try:
        dossier = os.path.join(os.path.dirname(FICHIER), 'courbes')
        os.makedirs(dossier, exist_ok=True)
        nom = ''.join(c if c.isalnum() or c in ' .-' else '_'
                      for c in fichier_kodi.rsplit('/', 1)[-1])[:80] + '.json'
        with open(os.path.join(dossier, nom), 'w', encoding='utf-8') as f:
            json.dump({'fichier': fichier_kodi, 'debut': round(debut, 1), 'pas': 0.5,
                       'yavg': [round(v, 1) for v in valeurs],
                       'ydif': [round(d, 1) for d in difs]}, f)
    except OSError as erreur:                  # la courbe est un plus, jamais un frein
        coeur.journal('courbe : pas gardee (%s)' % erreur)


def films_de(rpc=None):
    rpc = rpc or coeur.rpc
    res = rpc('VideoLibrary.GetMovies', {'properties': ['title', 'file'],
                                         'sort': {'method': 'title'}}) or {}
    return [f['file'] for f in res.get('movies', []) if f.get('file')]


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
    total, fait = e.get('total', 0), e.get('fait', 0)
    if e.get('message') and not total:
        return e['message']
    if not total:
        return coeur.L(32270)
    prefixe = (e['message'] + ' — ') if e.get('message') else ''
    if fait >= total:
        return prefixe + coeur.L(32271) % total
    texte = prefixe + coeur.L(32272) % (fait, total, 100 * fait // total)
    if e.get('par_episode'):
        reste = (total - fait) * e['par_episode']
        texte += coeur.L(32273) % (reste // 3600, reste % 3600 // 60,
                                                                          heure(time.time() + reste))
    return texte


# ------------------------------------------------------------------ le fil du scan
class Scan(threading.Thread):
    """Écoute les saisons une par une. occupe() -> True quand une vidéo joue ; fini() -> Kodi se ferme."""

    def __init__(self, occupe, fini, reglage_ffmpeg, rpc=None, attendre=None, reglage_partage=None):
        super().__init__(daemon=True)
        self.occupe, self.fini = occupe, fini
        self.reglage_ffmpeg = reglage_ffmpeg
        self.reglage_partage = reglage_partage or (lambda: '')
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
            self.message(coeur.L(32275))
            return
        # chromaprint ne sert qu'au SON des series ; la LUMIERE des films marche avec tout ffmpeg
        # (un Raspberry Pi seul, sans la version « full », a quand meme films et scenes cachees)
        sans_son = generique.ffmpeg_sait_faire(ffmpeg)
        if sans_son:
            self.message(coeur.L(32274) + sans_son)
        toutes = [] if sans_son else saisons(self.rpc)
        films = films_de(self.rpc)
        total = sum(len(f) for _, f in toutes) + len(films)
        restantes = a_faire(toutes)
        fait = total - sum(len(f) for _, f in restantes) - sum(
            1 for f in films if (resultats().get(f) or {}).get('version') != generique.VERSION_FILM)
        e = {'total': total, 'fait': fait, 'par_episode': etat().get('par_episode', 0)}
        if sans_son:
            e['message'] = coeur.L(32274) + sans_son
        _ecrire(ETAT, e)
        rates_de_suite = reussis = 0
        for nom, fichiers in restantes:
            episodes = []
            for f in fichiers:
                while self.occupe() and not self.fini():
                    self.attendre(5)
                if self.fini():
                    return
                ep = generique.Episode(f, chemin_lisible(f, correspondance=correspondance_reglee()))
                debut = time.time()
                if not ep.fichier:
                    ep.erreur = coeur.L(32277)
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
                        self.message(coeur.L(32276) % ep.erreur)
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
            publier(self.reglage_partage())
            trouves = sum(1 for ep in episodes if (donnees.get(ep.cle) or {}).get('fin') is not None)
            coeur.journal('scan : %s -> generique trouve %d/%d (%s)' % (nom, trouves, len(fichiers), texte_etat(e)))
        # puis les FILMS (generique + scenes cachees), un par un, la nuit (question 29 : 3)
        for f in films:
            if (resultats().get(f) or {}).get('version') == generique.VERSION_FILM:
                continue
            while self.occupe() and not self.fini():
                self.attendre(5)
            if self.fini():
                return
            debut = time.time()
            analyser_un_film(ffmpeg, f, arret=lambda: self.occupe() or self.fini())
            if (resultats().get(f) or {}).get('version') != generique.VERSION_FILM:
                return                      # interrompu par une video : on reprendra la
            e['fait'] = e.get('fait', 0) + 1
            duree = time.time() - debut
            e['par_episode'] = round(duree if not e.get('par_episode') else 0.8 * e['par_episode'] + 0.2 * duree, 1)
            _ecrire(ETAT, e)
            if e['fait'] % 50 == 0:
                publier(self.reglage_partage())
        e['fait'] = e['total']
        _ecrire(ETAT, e)
        publier(self.reglage_partage())
