# -*- coding: utf-8 -*-
"""Le service de Mes Films : tourne en fond et note chaque film regardé.

Une ligne d'historique = un film de la bibliotheque, l'heure du debut, combien de
minutes ont ete vues, et s'il a ete vu jusqu'au bout (ou a 90 % au moins).
Les lancements de moins d'une minute ne sont pas notes (clic par erreur).
"""
import os
import sys
import time

import xbmc
import xbmcaddon
import xbmcvfs

sys.path.insert(0, os.path.join(
    xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'resources', 'lib'))
import coeur  # noqa: E402

SEUIL_FIN = 0.90       # vu a 90 % = vu en entier (le generique de fin ne compte pas)
MINIMUM_SECONDES = 60  # en dessous, on considere que c'etait un clic par erreur


def film_en_cours():
    """Demande a Kodi quel film de la bibliotheque est lu. Rend (movieid, titre, annee) ou None."""
    lecteurs = coeur.rpc('Player.GetActivePlayers') or []
    video = [l for l in lecteurs if l.get('type') == 'video']
    if not video:
        return None
    reponse = coeur.rpc('Player.GetItem', {'playerid': video[0]['playerid'],
                                           'properties': ['title', 'year']})
    item = (reponse or {}).get('item') or {}
    if item.get('type') != 'movie' or not item.get('id'):
        return None
    return int(item['id']), item.get('title', ''), item.get('year', 0)


class Moniteur(xbmc.Monitor):
    def onScanFinished(self, library):
        if library == 'video':
            coeur.prevenir_accueil()
            coeur.liste_recherche_perimee()

    def onCleanFinished(self, library):
        if library == 'video':
            coeur.prevenir_accueil()
            coeur.liste_recherche_perimee()

    def onNotification(self, sender, method, data):
        # Kodi annonce un changement de la bibliotheque (film marque vu depuis Kodi, fiche modifiee,
        # film retire...) : la liste de recherche prete n'est plus juste.
        if method in ('VideoLibrary.OnUpdate', 'VideoLibrary.OnRemove'):
            coeur.liste_recherche_perimee()


def refaire_liste_recherche(lecteur):
    """Refait la liste de recherche si elle manque, mais jamais pendant un film (pas de saccade)."""
    import index_recherche
    if index_recherche.existe() or lecteur.isPlaying():
        return
    try:
        debut = time.time()
        n = len(index_recherche.construire())
        coeur.journal('liste de recherche refaite : %d fiches en %.1f s' % (n, time.time() - debut))
    except Exception as erreur:  # le service ne doit jamais tomber
        coeur.journal('liste de recherche non refaite : %s' % erreur)


class Lecteur(xbmc.Player):
    def __init__(self):
        super().__init__()
        self.encours = None

    def onAVStarted(self):
        try:
            self.terminer(au_bout=False)  # un film en remplace un autre sans arret
            trouve = film_en_cours()
            if trouve:
                movieid, titre, annee = trouve
                self.encours = {'movieid': movieid, 'titre': titre, 'annee': annee,
                                'debut': time.strftime(coeur.FORMAT_DATE),
                                'position': 0.0, 'duree': 0.0}
                coeur.journal('debut de %s' % titre)
        except Exception as erreur:  # le service ne doit jamais tomber
            coeur.journal('erreur au debut de lecture : %s' % erreur)

    def onPlayBackEnded(self):
        self.terminer(au_bout=True)

    def onPlayBackStopped(self):
        self.terminer(au_bout=False)

    def suivre(self):
        """Appele toutes les 5 secondes : retient jusqu'ou on est arrive."""
        if not self.encours:
            return
        try:
            if self.isPlayingVideo():
                self.encours['position'] = self.getTime()
                if not self.encours['duree']:
                    self.encours['duree'] = self.getTotalTime()
        except Exception:
            pass  # le film vient de s'arreter entre deux questions

    def terminer(self, au_bout):
        e, self.encours = self.encours, None
        if not e:
            return
        coeur.prevenir_accueil()  # le film a peut-etre change de ligne (en cours, vu...)
        try:
            proportion = e['position'] / e['duree'] if e['duree'] else 0.0
            termine = au_bout or proportion >= SEUIL_FIN
            if e['position'] < MINIMUM_SECONDES and not termine:
                return
            coeur.ajouter_visionnage({
                'movieid': e['movieid'], 'titre': e['titre'], 'annee': e['annee'],
                'debut': e['debut'], 'fin': time.strftime(coeur.FORMAT_DATE),
                'minutes': int(e['position'] // 60), 'termine': termine})
            coeur.journal('visionnage note : %s (%s)' % (e['titre'], 'en entier' if termine else 'arrete'))
        except Exception as erreur:
            coeur.journal('erreur en fin de lecture : %s' % erreur)


def garder_molette_avec_son_habillage():
    """La molette intelligente n'a de sens qu'avec Estuary Perso : si on change d'habillage,
    on enleve le fichier de touches pour rendre la molette d'origine."""
    if xbmc.getSkinDir() != coeur.SKIN_PERSO and os.path.exists(xbmcvfs.translatePath(coeur.FICHIER_MOLETTE)):
        coeur.regler_molette(False)
        coeur.journal('habillage change : molette remise a la normale')


if __name__ == '__main__':
    moniteur = Moniteur()
    lecteur = Lecteur()
    while not moniteur.abortRequested():
        lecteur.suivre()
        garder_molette_avec_son_habillage()
        refaire_liste_recherche(lecteur)
        if moniteur.waitForAbort(5):
            break
    lecteur.terminer(au_bout=False)  # Kodi se ferme pendant un film
