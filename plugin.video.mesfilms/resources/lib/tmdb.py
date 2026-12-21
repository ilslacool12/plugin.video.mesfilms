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
                    'resume': r.get('overview') or ''}
    return None


def fiche(motif, annee, reseau=False):
    """La fiche du carnet pour « motif (annee) » - ou None. reseau=True (le service, en fond) :
    va la chercher chez TMDB si le carnet ne l'a pas encore."""
    carnet = _lire()
    cle = '%s|%d' % (motif.lower(), annee)
    entree = carnet.get(cle)
    if entree is not None:
        if entree.get('titre') or not reseau \
                or time.time() - entree.get('quand', 0) < RETENTER_APRES:
            return entree if entree.get('titre') else None
    if not reseau or not CLE:
        return None
    try:
        trouvee = _telecharger(motif, annee)
    except Exception as erreur:          # pas de réseau, TMDB en panne... : on réessaiera
        coeur.journal('tmdb : %s (%d) -> %s' % (motif, annee, erreur))
        return None
    carnet[cle] = dict(trouvee or {}, quand=int(time.time()))
    _ecrire()
    return trouvee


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
            if deja is None and fiche(motif, annee, reseau=True) is not None:
                ramenees += 1
    if ramenees:
        coeur.journal('tmdb : %d fiche(s) de films manquants ramenees' % ramenees)
        coeur.prevenir_accueil()
    return ramenees
