# -*- coding: utf-8 -*-
"""Le film suivant à la fin d'un film (19/12/2026, question 28 : 1).

À la TOUTE FIN du film — après le générique et les scènes cachées, jamais avant, pour ne pas
gâcher les scènes post-générique du MCU — une fenêtre propose le film d'après :
d'abord celui de l'Univers du film (univers.py), sinon celui de sa saga Kodi.
Décompte de 15 s, boutons Regarder maintenant / Arrêter. Pas de minuterie ici : un film est long.

Et PENDANT le générique d'un film aux scènes cachées repérées (question 29 : 3) : une petite
fenêtre « Passer le générique » saute à la prochaine scène. Rien ne saute tout seul : c'est un bouton.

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
        self.film_scenes = None    # movieid du film suivi pendant sa lecture
        self.scene_ouverte = False # la fenêtre « Passer le générique » est à l'écran
        self.refusees = set()      # scènes (index) où il a dit « Rester » : on ne rouvre pas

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

    # ------------------------------------------------------------------ pendant le film
    def pendant(self, f, r):
        """f = {'id', 'temps', 'generique', 'scenes'} du film en cours (ou None). Chaque seconde.
        Rend : ('ouvrir_scene', infos), ('fermer_scene',), et sur bouton sauter_scene() ci-dessous."""
        if not f or not f.get('scenes') or not r.get('scenes', True):
            return self.fermer_scene()
        if f['id'] != self.film_scenes:
            self.film_scenes = f['id']
            self.scene_ouverte = False
            self.refusees = set()
        t = f['temps']
        if f.get('generique') is None or t < f['generique']:
            return self.fermer_scene()
        prochaines = [(k, a, b) for k, (a, b) in enumerate(f['scenes']) if t < a - 1]
        dedans = any(a <= t < b for a, b in f['scenes'])
        if dedans or not prochaines:
            return self.fermer_scene()        # on est dans la scène, ou tout est passé
        k, a, b = prochaines[0]
        if k in self.refusees:
            return []
        self.prochaine = (k, a)
        if self.scene_ouverte:
            return []
        self.scene_ouverte = True
        reste = int(a - t)
        coeur.journal('films : scene cachee reperee a %d s, fenetre ouverte' % a)
        return [('ouvrir_scene', {'titre': 'Scène cachée dans %d min %02d s' % (reste // 60, reste % 60),
                                  'serie': 'OK = passer le générique'})]

    def sauter_scene(self):
        """Bouton « Passer le générique » : on saute juste avant la scène."""
        if not self.scene_ouverte:
            return []
        k, a = self.prochaine
        self.scene_ouverte = False
        coeur.journal('films : on saute a la scene cachee (%d s)' % a)
        return [('fermer_scene',), ('sauter_film', max(0.0, a - 1.0))]

    def rester(self):
        """Bouton « Rester » (ou Retour) : le générique continue, on ne redemande pas pour cette scène."""
        if self.scene_ouverte:
            self.refusees.add(self.prochaine[0])
        return self.fermer_scene()

    def fermer_scene(self):
        if self.scene_ouverte:
            self.scene_ouverte = False
            return [('fermer_scene',)]
        return []

    def regarder_maintenant(self):
        return self.lancer() if self.fenetre else []

    def arreter(self):
        self.fenetre = None
        return [('fermer',)]
