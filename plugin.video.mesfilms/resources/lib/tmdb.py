# -*- coding: utf-8 -*-
"""Les fiches TMDB des films MANQUANTS d'un univers (21/12/2026, question 34 : 1).

Le même système que le récupérateur officiel de Kodi : la clé de L'AUTEUR est dans le code,
les utilisateurs n'ont rien à créer. Ce produit utilise l'API TMDB sans être approuvé ni
certifié par TMDB (mention demandée par leurs conditions, affichée dans les réglages).

Tout passe par un CARNET local (tmdb.json dans le profil) : le service remplit le carnet en
fond (une requête par film manquant, une seule fois), les pages ne lisent QUE le carnet -
jamais de réseau pendant l'affichage, et tout marche pareil hors ligne.
"""
import json
import os
import time
import urllib.parse
import urllib.request

import coeur

CLE = '999038352943a6b9985c0c530ef4fefb'   # la clé TMDB de jeje (compte ilslacool12, 21/12/2026)
ADRESSE = 'https://api.themoviedb.org/3/search/movie'
IMAGES = 'https://image.tmdb.org/t/p/w342'
FICHIER = os.path.join(coeur.DOSSIER, 'tmdb.json')
RETENTER_APRES = 7 * 24 * 3600   # un échec se retente au bout d'une semaine

_carnet = None


def _lire():
    global _carnet
    if _carnet is None:
        _carnet = {}
        if os.path.exists(FICHIER):
            try:
                with open(FICHIER, 'r', encoding='utf-8') as f:
                    _carnet = json.load(f)
            except (OSError, ValueError):
                _carnet = {}
    return _carnet


def _ecrire():
    os.makedirs(coeur.DOSSIER, exist_ok=True)
    temporaire = FICHIER + '.tmp'
    with open(temporaire, 'w', encoding='utf-8') as f:
        json.dump(_carnet, f, ensure_ascii=False)
    os.replace(temporaire, FICHIER)


def _telecharger(motif, annee):
    """Demande à TMDB le film « motif (annee) », en français. Rend la fiche ou None."""
    params = urllib.parse.urlencode({'api_key': CLE, 'query': motif, 'year': annee,
                                     'language': 'fr-FR'})
    with urllib.request.urlopen(ADRESSE + '?' + params, timeout=6) as reponse:
        donnees = json.loads(reponse.read().decode('utf-8'))
    for r in donnees.get('results') or []:
        if abs(int((r.get('release_date') or '0000')[:4] or 0) - annee) <= 1:
            return {'titre': r.get('title') or motif,
                    'affiche': (IMAGES + r['poster_path']) if r.get('poster_path') else '',
                    'resume': r.get('overview') or '',
                    'date': r.get('release_date') or ''}
    return None


def fiche(motif, annee, reseau=False):
    """La fiche du carnet pour « motif (annee) » - ou None. reseau=True (le service, en fond) :
    va la chercher chez TMDB si le carnet ne l'a pas encore."""
    carnet = _lire()
    cle = '%s|%d' % (motif.lower(), annee)
    entree = carnet.get(cle)
    if entree is not None:
        if entree.get('titre') and 'date' not in entree and reseau and CLE:
            pass          # 21/12 : vieille fiche sans date de sortie -> on la complete ci-dessous
        elif entree.get('titre') or not reseau \
                or time.time() - entree.get('quand', 0) < RETENTER_APRES:
            return entree if entree.get('titre') else None
    if not reseau or not CLE:
        return None
    try:
        trouvee = _telecharger(motif, annee)
    except Exception as erreur:          # pas de réseau, TMDB en panne... : on réessaiera
        coeur.journal('tmdb : %s (%d) -> %s' % (motif, annee, erreur))
        return None
    # fusion avec l'ancienne entree : l'affiche deja composee (locale) se garde
    entree = dict(entree or {}, **dict(trouvee or {}, quand=int(time.time())))
    if trouvee is None:
        entree.setdefault('date', '')     # echec : ne pas retenter a chaque ouverture de page
    if trouvee and trouvee.get('affiche') and not entree.get('locale'):
        locale = composer(cle, trouvee['affiche'])
        if locale:
            entree['locale'] = locale
    carnet[cle] = entree
    _ecrire()
    return entree if entree.get('titre') else None


def composer(cle, url):
    """Fabrique l'affiche composée d'un film manquant (21/12, sa demande « effet visuel ») :
    la vraie jaquette + voile blanc léger + bandeau diagonal « MANQUANT » dans la langue de
    Kodi, posés par ffmpeg. Rend le chemin local, ou None (alors on garde la jaquette nue)."""
    import scan
    import suite
    import generique
    ffmpeg = scan.trouver_ffmpeg(suite.reglages().get('ffmpeg', ''))
    if not ffmpeg:
        return None
    calque = os.path.join(coeur.ADDON.getAddonInfo('path'), 'resources', 'media',
                          'bandeaux', coeur.L(32326) + '.png')
    if not os.path.exists(calque):
        calque = os.path.join(coeur.ADDON.getAddonInfo('path'), 'resources', 'media',
                              'bandeaux', 'en_gb.png')
    dossier = os.path.join(coeur.DOSSIER, 'manquants')
    os.makedirs(dossier, exist_ok=True)
    sortie = os.path.join(dossier, ''.join(c if c.isalnum() else '_' for c in cle) + '.jpg')
    temporaire = sortie + '.brut'
    try:
        with urllib.request.urlopen(url, timeout=10) as r, open(temporaire, 'wb') as f:
            f.write(r.read())
        import subprocess
        subprocess.run([ffmpeg, '-y', '-hide_banner', '-loglevel', 'error',
                        '-i', temporaire, '-i', calque,
                        '-filter_complex', '[0:v]scale=342:513[p];[p][1:v]overlay=0:0',
                        sortie], check=True, timeout=60, **generique._sans_fenetre())
        return sortie
    except Exception as erreur:
        coeur.journal('tmdb : affiche composee ratee (%s)' % erreur)
        return None
    finally:
        try:
            os.remove(temporaire)
        except OSError:
            pass


def completer_univers():
    """Remplit le carnet pour TOUS les films manquants des univers créés (appelé par le
    service, en fond, toutes les heures - seules les fiches absentes partent en requête).
    Rend le nombre de fiches ramenées."""
    if not CLE:
        return 0
    import univers
    donnees = coeur.charger()
    films = coeur.tous_les_films()
    ramenees = 0
    for cle_u in (donnees.get('univers') or {}):
        cases = univers.cases_de(cle_u)
        if not cases:
            continue
        absentes = []
        univers.reperer(cases, films, manquantes=absentes)
        for motif, annee in absentes:
            deja = fiche(motif, annee)
            # 21/12 21h04 (MESURE chez jeje : 0 fiche sur 21 avec une date) : une fiche deja
            # au carnet sautait l'appel reseau, donc le rattrapage de la date ne partait
            # jamais. On rappelle aussi quand la date manque.
            if deja is None or 'date' not in deja:
                if fiche(motif, annee, reseau=True) is not None:
                    ramenees += 1
            elif deja.get('affiche') and not deja.get('locale'):
                locale = composer('%s|%d' % (motif.lower(), annee), deja['affiche'])
                if locale:                        # fiche d'avant la 1.8.0 : on lui pose le bandeau
                    deja['locale'] = locale
                    _ecrire()
                    ramenees += 1
    if ramenees:
        coeur.journal('tmdb : %d fiche(s) de films manquants ramenees' % ramenees)
        coeur.prevenir_accueil()
    return ramenees
