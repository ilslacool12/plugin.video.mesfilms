# -*- coding: utf-8 -*-
"""Trouver l'intro et le générique de fin des séries en comparant le SON des épisodes (19/12/2026).

Question 24 : 1 (le scan + un réglage par série en secours), et « Passer l'intro ».

L'idée (la même que le module Intro Skipper de Jellyfin) :
  la musique de l'intro et celle du générique sont les mêmes d'un épisode à l'autre ;
  on prend une « empreinte sonore » du début et de la fin de chaque épisode, on compare deux épisodes
  d'une même saison, et le morceau qui revient dans les deux, c'est l'intro (au début) ou le générique (à la fin).

L'empreinte est faite par ffmpeg (son format « chromaprint ») : une suite de nombres, un tous les
PAS secondes. MESURE le 19/12 dans le labo : 0,1238 s par nombre (2402 - 463 nombres pour 240 s).
Deux nombres « pareils » = qui diffèrent de SEUIL_BITS bits au plus sur 32.

Rien ici ne parle à Kodi : on donne un chemin de fichier lisible par ffmpeg, on reçoit des secondes.
"""
import re
import struct
import subprocess
import sys

import coeur

PAS = 0.1238                 # secondes par nombre d'empreinte (MESURE)
FENETRE_FIN = 360            # on écoute les 6 dernières minutes
FENETRE_INTRO_MAX = 600      # et au plus les 10 premières minutes (ou le premier quart de l'épisode)
SEUIL_BITS = 6               # au plus 6 bits différents sur 32 = même son
TROU_MAX = int(3.5 / PAS)    # un passage commun peut avoir des trous de 3,5 s (bruit, dialogue par-dessus)
INTRO_MIN, INTRO_MAX = 12, 150
# MESURE dans le labo le 19/12 (5 faux épisodes) : la fin d'un passage trouvé tombe ~1,6 s trop tôt
# (l'empreinte « déborde »). On ajoute 1 s à la fin de l'intro : « Passer l'intro » tombe juste avant
# le début de l'épisode, jamais dedans. Le début (intro, générique) tombe ~0,6 s trop tôt : sans danger.
CORRECTION_FIN_INTRO = 1.0
FIN_MIN = 10
VERSION = 1                  # change si la façon de calculer change : tout sera rescanné

# --- les FILMS : générique et scènes cachées par la LUMIÈRE (19/12/2026, question 29 : 3).
# Un film est seul, rien à comparer au son. Mais son générique est SOMBRE (texte sur fond noir)
# et une scène cachée est une île CLAIRE au milieu. On regarde la luminosité moyenne des
# 12 dernières minutes, en tout petit (160x90, 2 images/s). MESURÉ au labo le 19/12 : générique
# et scène trouvés à la seconde près sur un faux film, logo du studio ignoré.
FENETRE_FILM = 720           # on regarde les 12 dernières minutes
SOMBRE = 48                  # luminosité moyenne (0-255) en dessous de laquelle l'image est « sombre »
SCENE_MAX = 180              # une plage claire plus longue que ça = le film lui-même, pas une scène
SCENE_MIN = 10               # une scène cachée dure au moins 10 s (le logo de fin, plus court, est ignoré)
GENERIQUE_MIN = 20           # une plage sombre plus courte n'est pas un générique
VERSION_FILM = 6             # version de l'analyse des films (5 : un générique se reconnaît à sa
                             # lumière STABLE - du texte sur fond noir, la quantité de lumière ne
                             # bouge pas. MESURÉ sur la vraie courbe de Star Wars (21/12) : écart
                             # de 2,9 sur le générique, 8 à 9 sur les scènes sombres du film.
                             # La version 4 (secousses d'image) prenait un générique qui défile
                             # plein écran pour de l'action : retirée, plus aucun appelant.)
PLAT = 5.0                   # écart-type de lumière en dessous duquel une plage sombre est « plate »
CHAPITRE_PROCHE = 120        # un chapitre muet n'affine la fin trouvée que s'il est à moins de 2 min


def chapitre_generique(chapitres, duree, fin_lumiere=None):
    """Le début du générique d'après les chapitres du fichier (question 33, réponse 1 avec sa
    méfiance) : un chapitre NOMMÉ « générique / credits / ... » dans le dernier quart d'heure
    est une parole d'évangile - c'est le monteur qui parle, même quand le texte défile sur la
    scène finale. Un chapitre SANS NOM, lui, ne prouve rien : il ne sert qu'à affiner, à
    l'image près, une fin déjà trouvée par la lumière (à moins de CHAPITRE_PROCHE secondes)."""
    import suite
    for d, titre in chapitres:
        if titre and suite.CHAPITRE_GENERIQUE.search(titre) \
                and duree - d <= 1500 and d > duree * 0.5:
            return round(d, 1)
    if fin_lumiere is not None:
        proches = [d for d, titre in chapitres if abs(d - fin_lumiere) <= CHAPITRE_PROCHE
                   and d > duree * 0.5]
        if proches:
            return round(min(proches, key=lambda d: abs(d - fin_lumiere)), 1)
    return None


def duree_du_fichier(ffmpeg, fichier):
    """La durée du fichier et ses chapitres [(début en s, titre), ...], lus dans ce que ffmpeg
    dit du fichier (sans rien décoder). Les chapitres sont des marque-pages posés par celui qui
    a fabriqué le fichier : un début, et parfois un nom - pas un code normalisé."""
    sortie = subprocess.run([ffmpeg, '-hide_banner', '-nostdin', '-i', fichier],
                            capture_output=True, timeout=60, **_sans_fenetre())
    texte = sortie.stderr.decode('utf-8', 'replace')
    chapitres, debut = [], None
    for ligne in texte.splitlines():
        m = re.search(r'Chapter #[\d:.]+: start ([\d.]+)', ligne)
        if m:
            if debut is not None:
                chapitres.append((debut, ''))
            debut = float(m.group(1))
            continue
        m = re.search(r'title\s*:\s*(.+)', ligne)
        if m is not None and debut is not None:
            chapitres.append((debut, m.group(1).strip()))
            debut = None
    if debut is not None:
        chapitres.append((debut, ''))
    return duree_de(texte), chapitres


def lumiere(ffmpeg, fichier, arret=None):
    """La luminosité moyenne des 12 dernières minutes, 2 mesures par seconde.
    Rend (valeurs, différences, début de la fenêtre, durée, chapitres). Mesure k à début + k * 0,5 s."""
    duree, chapitres = duree_du_fichier(ffmpeg, fichier)
    if not duree:
        raise OSError('durée illisible')
    debut = max(0.0, duree - FENETRE_FILM)
    cmd = [ffmpeg, '-hide_banner', '-nostdin', '-ss', '%.2f' % debut, '-i', fichier,
           '-map', '0:v:0', '-an', '-sn',
           '-vf', ('fps=2,scale=160:90,signalstats'
                   ',metadata=print:key=lavfi.signalstats.YAVG:file=-'
                   ',metadata=print:key=lavfi.signalstats.YDIF:file=-'),
           '-f', 'null', '-']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **_sans_fenetre())
    while True:
        try:
            sortie, erreur = proc.communicate(timeout=1)
            break
        except subprocess.TimeoutExpired:
            if arret and arret():
                proc.kill()
                proc.communicate()
                raise InterruptedError
    valeurs, difs = [], []
    for ligne in (sortie + erreur).decode('utf-8', 'replace').splitlines():
        for liste, cle in ((valeurs, 'lavfi.signalstats.YAVG='), (difs, 'lavfi.signalstats.YDIF=')):
            if cle in ligne:
                try:
                    liste.append(float(ligne.rsplit('=', 1)[1]))
                except ValueError:
                    pass
    if proc.returncode != 0 and not valeurs:
        texte = erreur.decode('utf-8', 'replace').strip().splitlines()
        raise OSError(texte[-1] if texte else 'ffmpeg a échoué')
    return valeurs, difs, debut, duree, chapitres


def analyser_film(valeurs, debut, pas=0.5):
    """Découpe la lumière en plages et remonte depuis la fin du film :
    rend {'fin': début du générique ou None, 'scenes': [[a, b], ...]}.
    Un générique = une plage SOMBRE et PLATE (du texte sur fond noir : la quantité de lumière
    ne bouge pas - l'idée de jeje du 21/12, « un générique c'est du texte », mesurée sans OCR).
    Le film = une plage claire de plus de SCENE_MAX secondes, ou une plage sombre qui FLUCTUE
    (chaque plan d'un film change l'éclairage). Une plage sombre est redécoupée DE L'INTÉRIEUR
    entre sa partie qui fluctue et sa partie plate, pour les films qui passent de l'action au
    générique sans un seul plan clair. Si on ne voit pas le film dans la fenêtre, on avoue
    qu'on ne sait pas (fin: None) plutôt que d'ouvrir une fenêtre en plein film."""
    if not valeurs:
        return {'fin': None, 'scenes': []}
    n = len(valeurs)
    cumul, cumul2 = [0.0], [0.0]
    for v in valeurs:
        cumul.append(cumul[-1] + v)
        cumul2.append(cumul2[-1] + v * v)

    def ecart(a, b):
        m = (cumul[b] - cumul[a]) / (b - a)
        return max(0.0, (cumul2[b] - cumul2[a]) / (b - a) - m * m) ** 0.5

    demi = int(15 / pas)                           # la platitude se juge sur ~30 s autour du point
    plages = []
    d, etat = 0, valeurs[0] < SOMBRE
    for k, y in enumerate(valeurs[1:], 1):
        s = y < SOMBRE
        if s != etat:
            plages.append((d, k, etat))
            d, etat = k, s
    plages.append((d, n, etat))
    morceaux = []                                  # (a, b, sombre, plat)
    for a, b, sombre in plages:
        if not sombre:
            morceaux.append((a, b, False, False))
            continue
        d, etat = a, ecart(max(a, a - demi), min(b, a + demi)) <= PLAT
        for k in range(a + 1, b):
            e = ecart(max(a, k - demi), min(b, k + demi)) <= PLAT
            if e != etat:
                morceaux.append((d, k, True, etat))
                d, etat = k, e
        morceaux.append((d, b, True, etat))
    chaine, film_vu = [], False
    for a, b, sombre, plat in reversed(morceaux):
        if (not sombre and (b - a) * pas > SCENE_MAX) or \
                (sombre and not plat and (b - a) * pas >= 15):
            film_vu = True                         # ça, c'est le film lui-même
            break
        chaine.insert(0, (a, b, sombre, plat))
    if not film_vu:
        return {'fin': None, 'scenes': []}         # rien qui ressemble au film : on ne sait pas
    generiques = [p for p in chaine if p[2] and p[3] and (p[1] - p[0]) * pas >= GENERIQUE_MIN]
    if not generiques:
        return {'fin': None, 'scenes': []}
    scenes = [[round(debut + a * pas, 1), round(debut + b * pas, 1)]
              for a, b, sombre, plat in chaine if not sombre and (b - a) * pas >= SCENE_MIN
              and a > generiques[0][0]]
    return {'fin': round(debut + generiques[0][0] * pas, 1), 'scenes': scenes}


class PasDeFfmpeg(Exception):
    pass


def _sans_fenetre():
    """Sous Windows, ne pas faire clignoter une fenêtre noire à chaque appel de ffmpeg."""
    if sys.platform.startswith('win'):
        return {'creationflags': 0x08000000}   # CREATE_NO_WINDOW
    return {}


def ffmpeg_sait_faire(ffmpeg):
    """Rend None si ce ffmpeg sait faire des empreintes, sinon la raison en clair."""
    try:
        sortie = subprocess.run([ffmpeg, '-hide_banner', '-muxers'], capture_output=True, timeout=20,
                                **_sans_fenetre())
    except (OSError, subprocess.SubprocessError):
        return coeur.L(32279) % ffmpeg
    if b'chromaprint' not in sortie.stdout:
        return coeur.L(32280)
    return None


def duree_de(texte_erreur):
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', texte_erreur)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def empreinte(ffmpeg, fichier, debut=None, depuis_fin=None, duree=None, arret=None):
    """Empreinte d'un morceau du son. debut = secondes depuis le début ; depuis_fin = secondes avant la fin.
    Rend (liste de nombres, durée totale du fichier). arret() -> True interrompt (une vidéo démarre)."""
    cmd = [ffmpeg, '-hide_banner', '-nostdin']
    if depuis_fin:
        cmd += ['-sseof', '-%d' % depuis_fin]
    elif debut:
        cmd += ['-ss', '%.2f' % debut]
    cmd += ['-i', fichier]
    if duree:
        cmd += ['-t', '%.2f' % duree]
    cmd += ['-map', '0:a:0', '-vn', '-sn', '-ac', '1', '-f', 'chromaprint', '-fp_format', 'raw', '-']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **_sans_fenetre())
    while True:
        try:
            sortie, erreur = proc.communicate(timeout=1)
            break
        except subprocess.TimeoutExpired:
            if arret and arret():
                proc.kill()
                proc.communicate()
                raise InterruptedError
    texte = erreur.decode('utf-8', 'replace')
    if proc.returncode != 0:
        raise OSError(texte.strip().splitlines()[-1] if texte.strip() else 'ffmpeg a échoué')
    n = len(sortie) // 4
    return list(struct.unpack('<%dI' % n, sortie[:n * 4])), duree_de(texte)


def _bits(x):
    return bin(x).count('1')


def passage_commun(a, b):
    """Le plus long passage de son commun à a et b. Rend (debut_a, fin_a, debut_b, fin_b) en nombres
    d'empreinte, ou None. Étape 1 : chaque nombre identique « vote » pour un décalage entre a et b.
    Étape 2 : pour les meilleurs décalages, on suit les nombres presque pareils et on garde le plus long."""
    if not a or not b:
        return None
    index = {}
    for j, v in enumerate(b):
        index.setdefault(v, []).append(j)
    votes = {}
    for i, v in enumerate(a):
        for j in index.get(v, ()):
            votes[j - i] = votes.get(j - i, 0) + 1
    candidats = [d for d, n in sorted(votes.items(), key=lambda x: -x[1])[:6] if n >= 3]
    meilleur = None
    for d in candidats:
        pareils = [i for i in range(max(0, -d), min(len(a), len(b) - d)) if _bits(a[i] ^ b[i + d]) <= SEUIL_BITS]
        if not pareils:
            continue
        groupe = [pareils[0]]
        for i in pareils[1:] + [None]:
            if i is not None and i - groupe[-1] <= TROU_MAX:
                groupe.append(i)
                continue
            debut, fin = _resserrer(groupe)
            if fin > debut and (meilleur is None or fin - debut > meilleur[1] - meilleur[0]):
                meilleur = (debut, fin, debut + d, fin + d)
            if i is not None:
                groupe = [i]
    return meilleur


def _resserrer(groupe, largeur=16):
    """Les bords d'un passage commun : on enlève les quelques nombres « pareils par hasard » collés
    au passage par la tolérance aux trous. Un bord est gardé quand, sur les 2 s qui suivent (ou précèdent),
    au moins la moitié des nombres sont pareils. (Essai du 19/12 : sans cela, 3 à 4 s de trop.)"""
    present = set(groupe)
    a, b = 0, len(groupe) - 1
    while a < b and sum(1 for k in range(groupe[a], groupe[a] + largeur) if k in present) < largeur // 2:
        a += 1
    while b > a and sum(1 for k in range(groupe[b] - largeur + 1, groupe[b] + 1) if k in present) < largeur // 2:
        b -= 1
    return groupe[a], groupe[b]


def secondes(n):
    return n * PAS


class Episode(object):
    """Les empreintes d'un épisode : son début et sa fin."""

    def __init__(self, cle, fichier):
        self.cle, self.fichier = cle, fichier
        self.debut = self.fin = None
        self.duree = 0.0
        self.erreur = None

    def ecouter(self, ffmpeg, arret=None):
        try:
            self.fin, self.duree = empreinte(ffmpeg, self.fichier, depuis_fin=FENETRE_FIN, arret=arret)
            longueur = min(FENETRE_INTRO_MAX, self.duree / 4) if self.duree else FENETRE_INTRO_MAX
            self.debut, _ = empreinte(ffmpeg, self.fichier, debut=0, duree=longueur, arret=arret)
        except InterruptedError:
            raise
        except OSError as e:
            self.erreur = str(e)


def analyser_saison(episodes):
    """episodes = liste d'Episode déjà écoutés, dans l'ordre. Rend {cle: {'intro': [a, b] ou None,
    'fin': secondes ou None}}. Chaque épisode est comparé au suivant (au précédent pour le dernier),
    et au deuxième d'après si le premier ne donne rien."""
    bons = [e for e in episodes if not e.erreur and e.fin is not None]
    res = {}
    for k, e in enumerate(bons):
        voisins = [bons[x] for x in (k + 1, k - 1, k + 2, k - 2) if 0 <= x < len(bons) and x != k]
        intro = fin = None
        for v in voisins:
            if intro is None:
                p = passage_commun(e.debut, v.debut)
                if p and INTRO_MIN <= secondes(p[1] - p[0]) <= INTRO_MAX:
                    intro = [round(secondes(p[0]), 1), round(secondes(p[1]) + CORRECTION_FIN_INTRO, 1)]
            if fin is None:
                p = passage_commun(e.fin, v.fin)
                if p and secondes(p[1] - p[0]) >= FIN_MIN:
                    # le passage est compté depuis le début des 6 dernières minutes
                    fin = round(max(0.0, e.duree - FENETRE_FIN) + secondes(p[0]), 1)
            if intro is not None and fin is not None:
                break
        res[e.cle] = {'intro': intro, 'fin': fin, 'duree': round(e.duree, 1), 'version': VERSION}
    for e in episodes:
        if e.erreur:
            res[e.cle] = {'intro': None, 'fin': None, 'erreur': e.erreur, 'version': VERSION}
    return res
