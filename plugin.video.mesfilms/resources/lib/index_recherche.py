# -*- coding: utf-8 -*-
"""La liste de recherche PRETE A L'EMPLOI (0.6.0, 28/11/2026).

MESURE du 28/11 (chronometre de la 0.5.9 dans ton kodi.log) : 3,19 s entre OK et les suggestions,
dont 1,72 s pour demander tes 3962 films a Kodi et 0,96 s pour les preparer - a chaque recherche.
Maintenant la liste preparee est gardee dans un fichier (index_recherche.bin, dossier de Mes Films) :
la relire prend 0,33 s (mesure sur la copie de ta bibliotheque).

Le fichier est EFFACE des que quelque chose change : un film modifie par Mes Films (note,
commentaire, categorie, fini), un fichier mesfilms.json sauve, ou un message de Kodi (mise a jour
de la bibliotheque, film marque vu depuis Kodi, scan, nettoyage). Le service le refait ensuite
tout seul, hors lecture de film ; s'il manque, la recherche le refait (comme avant, ~3 s).
"""
import os
import pickle
import time

import coeur

FICHIER = os.path.join(coeur.DOSSIER, 'index_recherche.bin')
# Change si la version de Mes Films change : une ancienne liste n'est jamais relue par une nouvelle version.
FORMAT = 'mesfilms-%s-1' % coeur.ADDON.getAddonInfo('version')
# Mesure du 28/11 (kodi.log) : le chronometre disait « relue » alors que la liste venait d'une
# ancienne version et etait refaite (6,95 s). On retient donc ce qui s'est vraiment passe.
DERNIERE_REFAITE = False


def effacer():
    try:
        os.remove(FICHIER)
    except OSError:
        pass


def _rien(pourcent, texte):
    pass


def construire(progres=_rien):
    """Demande tout a Kodi, prepare les fiches, les ecrit. Rend la liste.
    progres(pourcent, texte) : pour la barre d'avancement (demande de jeje le 28/11 : « ne rien voir
    pendant ce temps, on croit qu'il se passe rien »)."""
    import recherche
    progres(5, 'Je lis ta bibliothèque dans Kodi...')
    donnees = coeur.charger()
    perso = coeur.categories_perso(donnees)
    films, series = coeur.tous_les_films(), coeur.toutes_les_series()
    tout = [(f, 'movie') for f in films] + [(s, 'tvshow') for s in series]
    progres(45, 'Je prépare %d films et séries...' % len(tout))
    fiches = []
    for i, (element, sorte) in enumerate(tout):
        if sorte == 'movie':
            fiches.append(recherche.Fiche(element, 'movie', coeur.commentaire(donnees, element['movieid']), perso))
        else:
            fiches.append(recherche.Fiche(element, 'tvshow', '', perso))
        if i % 250 == 0:
            progres(45 + 45 * i // max(len(tout), 1), 'Je prépare tes films : %d / %d' % (i, len(tout)))
    progres(90, 'Je range la liste pour la prochaine fois...')
    try:
        os.makedirs(coeur.DOSSIER, exist_ok=True)
        temporaire = FICHIER + '.tmp'
        with open(temporaire, 'wb') as f:
            pickle.dump((FORMAT, fiches), f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(temporaire, FICHIER)
    except OSError as erreur:
        coeur.journal('liste de recherche non ecrite : %s' % erreur)
    return fiches


def fiches(progres=_rien):
    """La liste prete si elle existe et vient de cette version, sinon on la refait."""
    try:
        if existe():
            progres(5, 'Je relis ta liste de films...')
        with open(FICHIER, 'rb') as f:
            format_lu, liste = pickle.load(f)
        if format_lu == FORMAT:
            globals()['DERNIERE_REFAITE'] = False
            return liste
    except Exception:            # absente, abimee, ou d'une autre version : on refait
        pass
    globals()['DERNIERE_REFAITE'] = True
    return construire(progres)


def existe():
    return os.path.exists(FICHIER)
