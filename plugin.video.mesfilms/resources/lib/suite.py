# -*- coding: utf-8 -*-
"""Séries : enchaîner l'épisode suivant (et la saison suivante), avec une minuterie de sommeil.

Décidé avec jeje le 19/12/2026 (question 22 : 1 ; question 23 : « si 1 h arrive, on finit l'épisode ») :
  - pendant le générique de fin, une fenêtre en bas à droite : « Épisode suivant dans 8 s »,
    Regarder maintenant / Arrêter ; sans rien toucher, l'épisode suivant démarre ;
  - au dernier épisode d'une saison, elle annonce et lance le 1er de la saison suivante ;
  - minuterie (Réglages) : arrêter après 1, 2, 3 épisodes, ou 30 min, 1 h, 2 h ; quand elle est
    atteinte, l'épisode en cours se termine, puis plus rien : fenêtre « Bonne nuit » (Encore un épisode).

Où commence le générique ? Voir debut_generique : chapitre nommé, réglage par série, scan du son
(scan.py / generique.py, question 24), sinon X secondes avant la fin (40 s d'origine).
La fenêtre ne s'ouvre jamais avant la moitié de l'épisode (un chapitre « fin » mal nommé).

La logique (Suite) ne parle pas à Kodi directement : on lui donne de quoi lire l'épisode en cours,
l'heure, la fenêtre et le lecteur. Le service (service.py) branche les vrais ; les essais, des faux.
"""
import re
import time

import coeur

DECOMPTE = 10                      # secondes de la fenêtre avant de lancer l'épisode suivant
MINUTERIES = [('jamais', coeur.L(32162)), ('e1', coeur.L(32163)), ('e2', coeur.L(32164)),
              ('e3', coeur.L(32165)), ('m30', coeur.L(32166)), ('m60', coeur.L(32167)),
              ('m120', coeur.L(32168))]
AVANCES = [20, 30, 40, 60, 90, 120]
REGLAGES_ORIGINE = {'enchainer': True, 'minuterie': 'jamais', 'avance': 40,
                    'scan': True, 'ffmpeg': '', 'avance_series': {}, 'intro_series': {},
                    'films': True, 'scenes': True, 'partage': '',
                    'chemin_kodi': '', 'chemin_machine': ''}
# Intro, série par série (19/12/2026, 17h36) : « je n'ai pas envie de cliquer à chaque épisode (...)
# pas pour toutes les séries, il y a des séries dont j'aime l'intro ». Choix retenu pour toutes les saisons :
#   clé « 7 »    = 'passer'   -> sautée toute seule dans toute la série (avec « Revenir » 5 s) ;
#   clé « 7:s2 » = 'regarder' -> gardée pour la saison 2 seulement (17h41 : « tu peux aimer l'intro sur
#                  les 20 premiers épisodes puis en avoir marre ») : à la saison 3, on redemande ;
#   rien         -> on demande, une fois, pendant l'intro.


def choix_intro(r, serie, saison):
    tout = r.get('intro_series') or {}
    if tout.get(str(serie)) == 'passer':
        return 'passer'
    if tout.get('%s:s%d' % (serie, int(saison))) == 'regarder':
        return 'regarder'
    return None
CHAPITRE_GENERIQUE = re.compile(r'\b(g[ée]n[ée]rique|cr[ée]dits?|end|ending|fin|outro)\b', re.I)


def reglages(donnees=None):
    r = dict(REGLAGES_ORIGINE)
    r.update((donnees or coeur.charger()).get('series', {}))
    return r


def ecrire_reglages(**changes):
    donnees = coeur.charger()
    r = reglages(donnees)
    r.update(changes)
    donnees['series'] = r
    coeur.sauver(donnees)


def episode_suivant(tvshowid, saison, episode, rpc=None):
    """Le prochain épisode de la série : le suivant de la saison, sinon le 1er de la saison d'après.
    Les épisodes spéciaux (saison 0) ne sont jamais enchaînés."""
    rpc = rpc or coeur.rpc
    res = rpc('VideoLibrary.GetEpisodes', {
        'tvshowid': int(tvshowid), 'properties': ['season', 'episode', 'title', 'showtitle'],
        'sort': {'method': 'episode', 'order': 'ascending'}}) or {}
    tous = sorted((e for e in res.get('episodes', []) if int(e.get('season', 0)) > 0),
                  key=lambda e: (int(e['season']), int(e['episode'])))
    for e in tous:
        if (int(e['season']), int(e['episode'])) > (int(saison), int(episode)):
            return e
    return None


class Suite(object):
    """Suit la lecture seconde par seconde et décide : rien, fenêtre « suivant », ou « bonne nuit »."""

    def __init__(self, maintenant=time.time):
        self.maintenant = maintenant
        self.session = None        # {'debut': heure, 'vus': épisodes lus ce soir, 'grace': encore permis jusqu'à}
        self.dernieres_infos = None
        self.traite = None         # épisode pour lequel la fenêtre a déjà été ouverte
        self.fenetre = None        # ('suivant'|'nuit', épisode suivant, heure de fin du décompte)
        self.attendu = None        # épisode qu'on vient de lancer nous-mêmes
        self.intro_vue = None      # épisode dont l'intro est déjà réglée (sautée, regardée, répondue)
        self.intro_ouverte = False # la demande « Passer l'intro ? » est à l'écran

    # ------------------------------------------------------------------ le lecteur
    def debut_lecture(self, ep):
        """Un épisode démarre. Lancé par nous : la soirée continue. Lancé à la main : nouvelle soirée.
        Kodi peut aussi enchaîner tout seul (son réglage « lire la vidéo suivante » quand on lance depuis
        une liste) : si c'est l'épisode que notre fenêtre annonçait, la soirée continue ; et si la
        minuterie avait dit « Bonne nuit », on l'arrête aussitôt. Rend une liste d'ordres."""
        ordres = []
        annonce = self.fenetre[1] if self.fenetre else None
        de_kodi = bool(ep and annonce and int(annonce['episodeid']) == ep.get('id'))
        if ep and (self.attendu and ep.get('id') == self.attendu or de_kodi) and self.session:
            if de_kodi and self.fenetre[0] == 'nuit':
                coeur.journal('series : Kodi enchainait tout seul malgre la minuterie, on arrete')
                ordres = [('fermer',), ('stop',)]
            else:
                self.session['vus'] += 1
                ordres = [('fermer',)] if de_kodi else []
        else:
            self.session = {'debut': self.maintenant(), 'vus': 1, 'grace': 0} if ep else None
        self.attendu = None
        self.traite = None
        self.fenetre = None
        self.intro_vue = None
        self.intro_ouverte = False
        return ordres

    def minuterie_atteinte(self, r):
        m = r.get('minuterie', 'jamais')
        if m == 'jamais' or not self.session:
            return False
        if self.session['vus'] < self.session['grace']:     # « Encore un épisode » accordé
            return False
        if m.startswith('e'):
            return self.session['vus'] >= int(m[1:])
        return self.maintenant() - self.session['debut'] >= int(m[1:]) * 60

    def debut_generique(self, ep, r):
        """À quelle seconde commence le générique de cet épisode ? Dans cet ordre :
        1. un chapitre du fichier nommé générique / credits / end / fin (rend 'chapitre') ;
        2. un réglage pour CETTE série (Séries > Réglage par série) : il remplace le scan ;
        3. le scan du son (generiques.json) ;
        4. le réglage général (40 s avant la fin d'origine)."""
        par_serie = (r.get('avance_series') or {}).get(str(ep.get('serie')))
        if par_serie:
            return ep['total'] - int(par_serie)
        if ep.get('fin_scan'):
            return ep['fin_scan']
        return ep['total'] - r['avance']

    def generique(self, ep, r):
        """Est-on dans le générique de fin ?"""
        if not ep['total'] or ep['temps'] < ep['total'] / 2:
            return False
        if ep.get('nb_chapitres', 0) > 1 and CHAPITRE_GENERIQUE.search(ep.get('chapitre') or ''):
            return True
        return ep['temps'] >= self.debut_generique(ep, r)

    def dernier_annonce(self, r):
        """Le prochain épisode sera-t-il le dernier de la soirée ? (minuterie en épisodes seulement :
        une minuterie en temps ne sait pas d'avance si le suivant finira avant l'heure.)"""
        m = r.get('minuterie', 'jamais')
        if not self.session or not m.startswith('e'):
            return False
        prochain = self.session['vus'] + 1
        return prochain >= int(m[1:]) and prochain >= self.session['grace']

    def fin_lecture(self, au_bout):
        """L'épisode s'arrête. Fini tout seul pendant le décompte : on lance le suivant tout de suite
        (générique plus court que le décompte). Arrêté à la main : on annule tout."""
        if not self.fenetre:
            return []
        genre, suivant, _ = self.fenetre
        if genre == 'suivant' and au_bout:
            return self.lancer(suivant)
        self.fenetre = None
        if not au_bout:
            self.session = None
        return [('fermer',)]

    # ------------------------------------------------------------------ l'intro
    def intro(self, ep, r):
        """Pendant l'intro trouvée par le scan. Rend des ordres :
        ('sauter', seconde, retour) = aller à la fin de l'intro, « Revenir » ramène à retour ;
        ('demander_intro', infos)   = première fois pour cette série : on demande ;
        ('fermer_intro',)           = l'intro est finie (ou on a sauté) : fermer la demande."""
        zone = ep.get('intro')
        if not zone or self.intro_vue == ep['id']:
            return []
        debut, fin = zone
        if ep['temps'] < debut or ep['temps'] >= fin - 3:
            if self.intro_ouverte and ep['temps'] >= fin - 3:
                self.intro_ouverte = False
                self.intro_vue = ep['id']
                return [('fermer_intro',)]
            return []
        choix = choix_intro(r, ep['serie'], ep['saison'])
        if choix == 'regarder':
            self.intro_vue = ep['id']
            return []
        if choix == 'passer':
            self.intro_vue = ep['id']
            coeur.journal('series : intro passee (%s)' % ep.get('titre_serie', ''))
            return [('sauter', fin, debut)]
        if not self.intro_ouverte:
            self.intro_ouverte = True
            return [('demander_intro', {'serie': ep.get('titre_serie', ''), 'saison': int(ep['saison']),
                                        'fin': fin, 'debut': debut})]
        return []

    def reponse_intro(self, ep, reponse):
        """La réponse dans la fenêtre de l'intro : 'une_fois' (passer cette fois), 'toujours' (passer,
        pour toute la série), 'saison' (la garder pour cette saison ; on redemandera à la suivante)."""
        self.intro_ouverte = False
        self.intro_vue = ep['id']
        ordres = [('fermer_intro',)]
        if reponse in ('toujours', 'saison'):
            choix = dict(reglages().get('intro_series') or {})
            if reponse == 'toujours':
                choix[str(ep['serie'])] = 'passer'
            else:
                choix['%s:s%d' % (ep['serie'], int(ep['saison']))] = 'regarder'
            ecrire_reglages(intro_series=choix)
            coeur.journal('series : intro de %s -> %s' % (ep.get('titre_serie', ''), reponse))
        if reponse in ('une_fois', 'toujours') and ep.get('intro'):
            ordres.append(('sauter', ep['intro'][1], ep['intro'][0]))
        return ordres

    # ------------------------------------------------------------------ chaque seconde
    def seconde(self, ep, r, suivant_de):
        """ep = épisode en cours (dict) ou None. Rend une liste d'ordres pour le service :
        ('ouvrir', genre, infos), ('compte', secondes), ('fermer',), ('lancer', episodeid)."""
        ordres = []
        if not ep:
            return ordres
        if self.fenetre:
            genre, suivant, fin = self.fenetre
            if genre == 'suivant':
                reste = int(round(fin - self.maintenant()))
                if reste <= 0:
                    ordres += self.lancer(suivant)
                else:
                    ordres.append(('compte', reste))
            return ordres
        if not r['enchainer'] or self.traite == ep['id'] or not self.generique(ep, r):
            return ordres
        self.traite = ep['id']
        suivant = suivant_de(ep['serie'], ep['saison'], ep['episode'])
        if not suivant:
            coeur.journal('series : %s fini, pas d\'episode suivant' % ep.get('titre_serie', ''))
            return ordres
        if self.minuterie_atteinte(r):
            self.fenetre = ('nuit', suivant, None)
            coeur.journal('series : minuterie atteinte, on s\'arrete apres cet episode')
            return [('ouvrir', 'nuit', self.infos(ep, suivant))]
        self.fenetre = ('suivant', suivant, self.maintenant() + DECOMPTE)
        return [('ouvrir', 'suivant', self.infos(ep, suivant)), ('compte', DECOMPTE)]

    def infos(self, ep, suivant):
        saison = int(suivant['season']) != int(ep['saison'])
        self.dernieres_infos = {'titre': 'S%02dE%02d · %s' % (int(suivant['season']), int(suivant['episode']), suivant.get('title', '')),
                'serie': suivant.get('showtitle') or ep.get('titre_serie', ''),
                'saison_change': saison, 'saison_finie': int(ep['saison']), 'saison_suivante': int(suivant['season'])}
        return self.dernieres_infos

    # ------------------------------------------------------------------ les boutons
    def lancer(self, suivant):
        self.fenetre = None
        self.attendu = int(suivant['episodeid'])
        coeur.journal('series : on enchaine S%02dE%02d' % (int(suivant['season']), int(suivant['episode'])))
        return [('fermer',), ('lancer', self.attendu)]

    def regarder_maintenant(self):
        if not self.fenetre:
            return []
        return self.lancer(self.fenetre[1])

    def arreter(self):
        """« Arrêter » : pas d'épisode suivant ; celui-ci va jusqu'au bout."""
        self.fenetre = None
        coeur.journal('series : enchainement arrete par toi')
        return [('fermer',)]

    def encore_un(self):
        """« Encore un épisode » sur l'écran Bonne nuit : la minuterie accorde un de plus."""
        if not self.fenetre or self.fenetre[0] != 'nuit':
            return []
        if self.session:
            self.session['grace'] = self.session['vus'] + 1
        coeur.journal('series : encore un episode accorde')
        suivant = self.fenetre[1]
        self.fenetre = ('suivant', suivant, self.maintenant() + DECOMPTE)
        return [('fermer',), ('ouvrir', 'suivant', self.dernieres_infos), ('compte', DECOMPTE)]
