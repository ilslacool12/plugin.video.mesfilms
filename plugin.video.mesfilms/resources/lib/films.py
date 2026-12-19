# -*- coding: utf-8 -*-
"""Le film suivant à la fin d'un film (19/12/2026, question 28 : 1).

À la TOUTE FIN du film — après le générique et les scènes cachées, jamais avant, pour ne pas
gâcher les scènes post-générique du MCU — une fenêtre propose le film d'après :
d'abord celui de l'Univers du film (univers.py), sinon celui de sa saga Kodi.
Décompte de 15 s, boutons Regarder maintenant / Arrêter. Pas de minuterie ici : un film est long.

Comme suite.py : cette logique ne parle pas à Kodi, le service branche les vraies fenêtres.
"""
import time

import coeur
import univers

DECOMPTE = 15


class SuiteFilms(object):
    def __init__(self, maintenant=time.time):
        self.maintenant = maintenant
        self.fenetre = None        # (movieid suivant, heure de fin du décompte)

    def fin_film(self, movieid, r, donnees, rpc=None, suivant_de=None):
        """Le film vient de finir tout seul. Rend les ordres : ('ouvrir','suivant',infos), ('compte',n)."""
        self.fenetre = None
        if not r.get('films', True):
            return []
        trouve = (suivant_de or univers.film_suivant)(movieid, donnees, rpc)
        if not trouve:
            return []
        suivant, titre, contexte = trouve
        self.fenetre = (int(suivant), self.maintenant() + DECOMPTE)
        coeur.journal('films : fin du film, on propose %s (%s)' % (titre, contexte))
        return [('ouvrir', 'suivant', {'titre': titre, 'serie': contexte, 'saison_change': False}),
                ('compte', DECOMPTE)]

    def seconde(self):
        if not self.fenetre:
            return []
        suivant, fin = self.fenetre
        reste = int(round(fin - self.maintenant()))
        if reste <= 0:
            return self.lancer()
        return [('compte', reste)]

    def lancer(self):
        suivant, _ = self.fenetre
        self.fenetre = None
        coeur.journal('films : on enchaine le film %d' % suivant)
        return [('fermer',), ('lancer_film', suivant)]

    def regarder_maintenant(self):
        return self.lancer() if self.fenetre else []

    def arreter(self):
        self.fenetre = None
        return [('fermer',)]
