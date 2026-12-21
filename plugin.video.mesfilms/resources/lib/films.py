# -*- coding: utf-8 -*-
"""Le film suivant pendant le générique d'un film (19/12/2026, question 28 : 1 ; refait le
21/12/2026 sur sa demande : jaquette, pas de lancement automatique, et le carnet « Films à voir »).

Quelques secondes après le début du générique (repéré par le scan), une fenêtre propose le film
d'après — d'abord celui de l'Univers du film (univers.py), sinon celui de sa saga Kodi — avec sa
jaquette et trois boutons : Regarder maintenant / Ajouter aux films à voir / Ne rien faire.
RIEN ne se lance tout seul : le générique (et la scène cachée s'il y en a une) va au bout.
Si le générique n'est pas repéré, la fenêtre s'ouvre à la toute fin du film, pareil.
S'il y a des scènes cachées, leur fenêtre passe d'abord ; le film suivant attend la dernière scène.

Et PENDANT le générique d'un film aux scènes cachées repérées (question 29 : 3) : une petite
fenêtre « Passer le générique » saute à la prochaine scène. Rien ne saute tout seul : c'est un bouton.

Comme suite.py : cette logique ne parle pas à Kodi, le service branche les vraies fenêtres.
"""
import time

import coeur
import univers

APRES_GENERIQUE = 5        # la fenêtre « film suivant » s'ouvre tant de secondes après le générique


class SuiteFilms(object):
    def __init__(self, maintenant=time.time):
        self.maintenant = maintenant
        self.fenetre = None        # movieid du film suivant proposé (fenêtre à l'écran)
        self.cherche = None        # (movieid du film en cours, ce que film_suivant a trouvé)
        self.propose = None        # movieid du film pour lequel la fenêtre a déjà été proposée
                                   # (une seule proposition par film : « Ne rien faire » = la paix)
        self.film_scenes = None    # movieid du film suivi pendant sa lecture
        self.scene_ouverte = False # la fenêtre « Passer le générique » est à l'écran
        self.refusees = set()      # scènes (index) où il a dit « Rester » : on ne rouvre pas

    def _suivant(self, movieid, donnees=None, rpc=None):
        """Le film d'après (univers puis saga), cherché une seule fois par film."""
        if not self.cherche or self.cherche[0] != int(movieid):
            self.cherche = (int(movieid),
                            univers.film_suivant(int(movieid), donnees or coeur.charger(), rpc))
        return self.cherche[1]

    def _ouvrir(self, trouve):
        suivant, titre, contexte = trouve
        self.fenetre = int(suivant)
        coeur.journal('films : on propose %s (%s)' % (titre, contexte))
        return [('ouvrir_film', int(suivant), {'titre': titre, 'serie': contexte})]

    def fin_film(self, movieid, r, donnees, rpc=None, suivant_de=None):
        """Le film vient de finir tout seul. Si la fenêtre n'est pas déjà là (générique non
        repéré), on l'ouvre maintenant - sans décompte : rien ne se lance tout seul (21/12)."""
        if self.fenetre is not None or self.propose == int(movieid):
            return []
        if not r.get('films', True):
            return []
        self.propose = int(movieid)
        trouve = suivant_de(movieid, donnees, rpc) if suivant_de \
            else self._suivant(movieid, donnees, rpc)
        if not trouve:
            return []
        return self._ouvrir(trouve)

    def regarder_maintenant(self):
        if self.fenetre is None:
            return []
        suivant, self.fenetre = self.fenetre, None
        coeur.journal('films : on enchaine le film %d' % suivant)
        return [('fermer',), ('lancer_film', suivant)]

    def a_voir(self):
        """Bouton « Ajouter aux films à voir » : au carnet, et la fenêtre se ferme."""
        if self.fenetre is None:
            return []
        suivant, self.fenetre = self.fenetre, None
        return [('fermer',), ('noter_a_voir', suivant)]

    def rien(self):
        """Bouton « Ne rien faire » (ou Retour) : la fenêtre se ferme, le générique continue."""
        self.fenetre = None
        return [('fermer',)]

    # ------------------------------------------------------------------ pendant le film
    def pendant_film(self, f, r, donnees=None, rpc=None):
        """La fenêtre « film suivant » pendant le générique (21/12) : ~5 s après son début,
        et APRÈS la dernière scène cachée s'il y en a - pour ne rien gâcher."""
        if not f or self.fenetre is not None or self.propose == int(f['id']) \
                or not r.get('films', True):
            return []
        g = f.get('generique')
        t = f['temps']
        if g is None or t < g + APRES_GENERIQUE:
            return []
        scenes = f.get('scenes') or []
        if scenes and t < scenes[-1][1] + 2:       # la dernière scène n'est pas passée
            return []
        trouve = self._suivant(f['id'], donnees, rpc)
        if not trouve:
            return []
        self.propose = int(f['id'])
        return self._ouvrir(trouve)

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
        return [('ouvrir_scene', {'titre': coeur.L(32221) % (reste // 60, reste % 60),
                                  'serie': coeur.L(32222)})]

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


