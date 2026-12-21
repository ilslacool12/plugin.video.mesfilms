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
import xbmcgui
import xbmcvfs

sys.path.insert(0, os.path.join(
    xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'resources', 'lib'))
import coeur  # noqa: E402
import suite  # noqa: E402

REVENIR = 5            # secondes pendant lesquelles « Revenir » reste après une intro sautée
SEUIL_FIN = 0.90       # vu a 90 % = vu en entier (le generique de fin ne compte pas)
MINIMUM_SECONDES = 60  # en dessous, on considere que c'etait un clic par erreur


def film_en_cours():
    """Demande a Kodi quel film de la bibliotheque est lu. Rend (movieid, titre, annee) ou None."""
    lecteurs = coeur.rpc('Player.GetActivePlayers') or []
    video = [l for l in lecteurs if l.get('type') == 'video']
    if not video:
        return None
    reponse = coeur.rpc('Player.GetItem', {'playerid': video[0]['playerid'],
                                           'properties': ['title', 'year', 'file']})
    item = (reponse or {}).get('item') or {}
    if item.get('type') != 'movie' or not item.get('id'):
        return None
    return int(item['id']), item.get('title', ''), item.get('year', 0), item.get('file', '')


def episode_en_cours(lecteur):
    """L'épisode de série lu en ce moment, avec où on en est. None si ce n'est pas un épisode."""
    lecteurs = coeur.rpc('Player.GetActivePlayers') or []
    video = [l for l in lecteurs if l.get('type') == 'video']
    if not video:
        return None
    reponse = coeur.rpc('Player.GetItem', {'playerid': video[0]['playerid'],
                                           'properties': ['tvshowid', 'season', 'episode', 'showtitle', 'file']})
    item = (reponse or {}).get('item') or {}
    if item.get('type') != 'episode' or not item.get('id') or int(item.get('tvshowid') or -1) < 0:
        return None
    try:
        temps, total = lecteur.getTime(), lecteur.getTotalTime()
    except Exception:
        return None
    try:
        nb = int(xbmc.getInfoLabel('Player.ChapterCount') or 0)
    except ValueError:
        nb = 0
    import scan
    trouve = scan.resultat(item.get('file', ''))
    return {'id': int(item['id']), 'serie': int(item['tvshowid']), 'saison': int(item.get('season') or 0),
            'fin_scan': trouve.get('fin'), 'intro': trouve.get('intro'),
            'episode': int(item.get('episode') or 0), 'titre_serie': item.get('showtitle', ''),
            'temps': temps, 'total': total, 'nb_chapitres': nb,
            'chapitre': xbmc.getInfoLabel('Player.ChapterName') if nb > 1 else ''}


class Series(object):
    """Branche suite.Suite (qui décide) sur le vrai lecteur et la vraie fenêtre."""

    def __init__(self, lecteur):
        self.lecteur = lecteur
        self.suite = suite.Suite()
        self.fenetre = None
        self.ep = None
        self.intro = None          # la fenêtre de l'intro (demande ou « Intro passée »)
        self.revenir = None        # (heure de fin des 5 s, seconde où revenir)

    def debut(self):
        self.fermer_intro()
        self.ep = episode_en_cours(self.lecteur)
        ordres = self.suite.debut_lecture(self.ep)
        self.fermer()
        self.executer(ordres)

    def fin(self, au_bout):
        self.fermer_intro()
        if self.ep is None and not self.suite.fenetre:
            return
        self.ep = None
        self.executer(self.suite.fin_lecture(au_bout))

    def seconde(self):
        if self.ep is None:
            return
        try:
            r = suite.reglages()
            if self.fenetre and self.fenetre.clic:
                clic, self.fenetre.clic = self.fenetre.clic, None
                ordres = {'maintenant': self.suite.regarder_maintenant, 'arreter': self.suite.arreter,
                          'encore': self.suite.encore_un,
                          'bonne_nuit': lambda: [('fermer',)]}[clic]()
                self.executer(ordres, r)
                return
            if self.intro and self.intro.clic:
                clic, self.intro.clic = self.intro.clic, None
                self.clic_intro(clic)
                return
            self.compter_revenir()
            ep = episode_en_cours(self.lecteur)
            if ep:
                self.ep = ep
                self.executer(self.suite.intro(ep, r), r)
                if self.intro and getattr(self.intro, 'mode', '') == 'demande' and ep.get('intro'):
                    a, b = ep['intro']
                    self.intro.reste(100.0 * (b - ep['temps']) / max(1.0, b - a))
            self.executer(self.suite.seconde(ep, r, suite.episode_suivant), r)
        except Exception as erreur:  # le service ne doit jamais tomber
            coeur.journal('series : erreur %s' % erreur)

    def executer(self, ordres, r=None):
        for ordre in ordres:
            if ordre[0] == 'ouvrir':
                import fenetre_suite
                self.fermer()
                self.fenetre = fenetre_suite.nouvelle()
                self.fenetre.show()
                self.fenetre.clic = None
                r = r or suite.reglages()
                self.fenetre.remplir(ordre[1], ordre[2], r['minuterie'], self.suite.dernier_annonce(r))
            elif ordre[0] == 'compte' and self.fenetre:
                self.fenetre.compter(ordre[1], suite.DECOMPTE)
            elif ordre[0] == 'fermer':
                self.fermer()
            elif ordre[0] == 'lancer':
                coeur.rpc('Player.Open', {'item': {'episodeid': ordre[1]}})
            elif ordre[0] == 'demander_intro':
                import fenetre_intro
                self.fermer_intro()
                self.intro = fenetre_intro.nouvelle()
                self.intro.show()
                self.intro.clic = None
                self.intro.demander(ordre[1]['serie'], ordre[1]['saison'])
            elif ordre[0] == 'fermer_intro':
                self.fermer_intro()
            elif ordre[0] == 'sauter':
                import fenetre_intro
                self.lecteur.seekTime(float(ordre[1]))
                self.fermer_intro()
                self.intro = fenetre_intro.nouvelle()
                self.intro.show()
                self.intro.clic = None
                self.intro.passee(REVENIR)
                self.revenir = (time.time() + REVENIR, float(ordre[2]))
            elif ordre[0] == 'stop':
                self.ep = None
                self.lecteur.stop()

    def clic_intro(self, clic):
        if clic == 'revenir' and self.revenir:
            self.lecteur.seekTime(self.revenir[1])
            coeur.journal('series : on revient au debut de l intro')
            self.fermer_intro()
        elif clic == 'fermer':
            self.suite.intro_ouverte = False
            self.suite.intro_vue = self.ep['id'] if self.ep else None
            self.fermer_intro()
        elif clic in ('une_fois', 'toujours', 'saison') and self.ep:
            self.fermer_intro()
            self.executer(self.suite.reponse_intro(self.ep, clic))

    def compter_revenir(self):
        if not self.revenir:
            return
        reste = int(round(self.revenir[0] - time.time()))
        if reste <= 0:
            self.fermer_intro()
        elif self.intro:
            self.intro.compter(reste)

    def fermer_intro(self):
        self.revenir = None
        if self.intro:
            try:
                self.intro.close()
            except Exception:
                pass
            self.intro = None

    def fermer(self):
        if self.fenetre:
            try:
                self.fenetre.close()
            except Exception:
                pass
            self.fenetre = None


class Films(object):
    """Branche films.SuiteFilms (le film suivant, sagas et univers) sur la vraie fenetre."""

    def __init__(self, lecteur):
        import films
        self.lecteur = lecteur
        self.suite = films.SuiteFilms()
        self.fenetre = None
        self.scene = None          # la fenetre « Passer le generique »
        self.encours = None        # (movieid, fichier) du film en lecture

    def demarre(self, movieid, fichier):
        """Un film demarre : on le suit pour ses scenes cachees, et si le PC ne l'a pas encore
        analyse, on l'analyse TOUT DE SUITE en fond (question 29 : 3) - le film dure plus d'une
        heure, l'analyse une minute : le bouton sera pret bien avant le generique."""
        self.encours = (int(movieid), fichier)
        self.suite.cherche = None     # le film change : on recherchera son suivant a lui
        self.suite.propose = None
        import scan
        import suite
        r = suite.reglages()
        if not r.get('scenes', True) or scan.resultat(fichier):
            return
        import threading
        threading.Thread(target=scan.analyser_un_film, daemon=True,
                         args=(scan.trouver_ffmpeg(r.get('ffmpeg', '')), fichier)).start()

    def fin(self, movieid, au_bout):
        self.encours = None
        self.fermer_scene()
        if not au_bout:
            self.fermer()
            self.suite.fenetre = None
            return
        try:
            import suite
            self.executer(self.suite.fin_film(movieid, suite.reglages(), coeur.charger()))
        except Exception as erreur:  # le service ne doit jamais tomber
            coeur.journal('films : erreur %s' % erreur)

    def seconde(self):
        self.pendant()
        if self.suite.fenetre is None:
            return
        try:
            if self.fenetre and self.fenetre.clic:
                clic, self.fenetre.clic = self.fenetre.clic, None
                self.executer({'maintenant': self.suite.regarder_maintenant,
                               'a_voir': self.suite.a_voir}.get(clic, self.suite.rien)())
        except Exception as erreur:
            coeur.journal('films : erreur %s' % erreur)

    def pendant(self):
        """Pendant la lecture d'un film : la fenetre « Passer le generique » (scenes cachees)."""
        try:
            if self.scene and self.scene.clic:
                clic, self.scene.clic = self.scene.clic, None
                self.executer(self.suite.sauter_scene() if clic == 'passer_generique' else self.suite.rester())
                return
            f = None
            if self.encours and self.lecteur.isPlayingVideo():
                import scan
                res = scan.resultat(self.encours[1])
                if res.get('scenes') or res.get('fin') is not None:
                    f = {'id': self.encours[0], 'temps': self.lecteur.getTime(),
                         'generique': res.get('fin'), 'scenes': res.get('scenes') or []}
            import suite
            r = suite.reglages()
            self.executer(self.suite.pendant(f if (f and f['scenes']) else None, r))
            self.executer(self.suite.pendant_film(f, r))
        except Exception as erreur:  # le service ne doit jamais tomber
            coeur.journal('films : erreur scene %s' % erreur)

    def executer(self, ordres):
        for ordre in ordres:
            if ordre[0] == 'ouvrir_film':
                import fenetre_film
                self.fermer()
                affiche = ((coeur.un_film(ordre[1]) or {}).get('art') or {}).get('poster', '')
                self.fenetre = fenetre_film.nouvelle()
                self.fenetre.show()
                self.fenetre.clic = None
                self.fenetre.remplir(ordre[2], affiche)
            elif ordre[0] == 'noter_a_voir':
                film = coeur.un_film(ordre[1]) or {}
                coeur.ajouter_a_voir(ordre[1], film)
                xbmcgui.Dialog().notification(coeur.NOM, coeur.L(32313) % film.get('title', ''))
            elif ordre[0] == 'fermer':
                self.fermer()
            elif ordre[0] == 'lancer_film':
                coeur.rpc('Player.Open', {'item': {'movieid': ordre[1]}})
            elif ordre[0] == 'ouvrir_scene':
                import fenetre_suite
                self.fermer_scene()
                self.scene = fenetre_suite.nouvelle()
                self.scene.show()
                self.scene.clic = None
                self.scene.remplir('scene', ordre[1], 'jamais', False)
            elif ordre[0] == 'fermer_scene':
                self.fermer_scene()
            elif ordre[0] == 'sauter_film':
                self.lecteur.seekTime(float(ordre[1]))

    def fermer(self):
        if self.fenetre:
            try:
                self.fenetre.close()
            except Exception:
                pass
            self.fenetre = None

    def fermer_scene(self):
        if self.scene:
            try:
                self.scene.close()
            except Exception:
                pass
            self.scene = None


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


class Scanneur(object):
    """Toute machine (PC ou Raspberry Pi) : reçoit d'abord le travail de l'autre machine via le
    dossier partagé, puis scanne elle-même si son réglage « scan » est allumé et que ffmpeg marche."""

    def __init__(self, lecteur, moniteur):
        self.lecteur, self.moniteur = lecteur, moniteur
        self.fil = None
        self.prochain = time.time() + 60      # laisser Kodi démarrer tranquillement

    def tour(self):
        if time.time() < self.prochain or self.lecteur.isPlaying():
            return
        import scan
        import suite
        r = suite.reglages()
        if self.fil and self.fil.is_alive():
            return
        try:
            if scan.recevoir(r.get('partage', '')):   # le travail de l'autre machine s'ajoute au notre
                coeur.prevenir_accueil()
        except Exception as erreur:           # le service ne doit jamais tomber
            coeur.journal('partage : erreur %s' % erreur)
        try:
            import univers
            films_biblio = univers.tous_les_films()
            crees = univers.creer_automatiques(films_biblio, coeur.charger())
            if crees:                         # 21/12 : « il aurait du me proposer au moins Alien 3 »
                coeur.journal('univers crees tout seuls : %s' % ' | '.join(crees))
            changes = univers.mettre_a_jour(films_biblio, coeur.charger())
            if changes:                       # un film ajoute a la videotheque entre dans son univers
                coeur.journal('univers mis a jour : %s' % ' | '.join(changes))
                coeur.prevenir_accueil()
            import tmdb
            tmdb.completer_univers()          # les fiches TMDB des films manquants, en fond
        except Exception as erreur:
            coeur.journal('univers : erreur %s' % erreur)
        if not r.get('scan', True):
            self.prochain = time.time() + 3600
            return
        # 21h25 : « les autres n'utiliseront peut-etre qu'un RPi » - toute machine avec un ffmpeg
        # qui marche peut scanner, Windows n'est plus un privilege. Sans ffmpeg (ou sans la
        # correspondance de chemin), le scan s'arrete tout seul avec un message clair.
        self.fil = scan.Scan(occupe=self.lecteur.isPlaying, fini=self.moniteur.abortRequested,
                             reglage_ffmpeg=lambda: suite.reglages().get('ffmpeg', ''),
                             reglage_partage=lambda: suite.reglages().get('partage', ''))
        self.fil.start()
        self.prochain = time.time() + 600     # s'il s'arrête (vidéo, erreur), on réessaie dans 10 min
        if scan.etat().get('fait') == scan.etat().get('total'):
            self.prochain = time.time() + 3600


def refaire_liste_recherche(lecteur):
    """Refait la liste de recherche si elle manque, mais jamais pendant un film (pas de saccade),
    ni pendant que Kodi met a jour sa videotheque (19/12/2026, MESURE dans le kodi.log de jeje :
    chaque film ajoute perimait la liste, qui etait refaite en boucle toutes les 10 s pendant tout
    le scan de Kodi ; on attend la fin du scan - onScanFinished previent deja)."""
    import index_recherche
    if index_recherche.existe() or lecteur.isPlaying() or xbmc.getCondVisibility('Library.IsScanningVideo'):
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
        self.series = Series(self)
        self.films = Films(self)

    def onAVStarted(self):
        self.films.fin(0, au_bout=False)   # une lecture demarre : la fenetre « film suivant » se ferme
        try:
            self.series.debut()
        except Exception as erreur:
            coeur.journal('series : erreur au debut %s' % erreur)
        try:
            self.terminer(au_bout=False)  # un film en remplace un autre sans arret
            trouve = film_en_cours()
            if trouve:
                movieid, titre, annee, fichier = trouve
                self.films.demarre(movieid, fichier)
                self.encours = {'movieid': movieid, 'titre': titre, 'annee': annee, 'fichier': fichier,
                                'debut': time.strftime(coeur.FORMAT_DATE),
                                'position': 0.0, 'duree': 0.0}
                coeur.journal('debut de %s' % titre)
        except Exception as erreur:  # le service ne doit jamais tomber
            coeur.journal('erreur au debut de lecture : %s' % erreur)

    def onPlayBackEnded(self):
        self.terminer(au_bout=True)
        self.series.fin(au_bout=True)

    def onPlayBackStopped(self):
        self.terminer(au_bout=False)
        self.series.fin(au_bout=False)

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
        if au_bout:
            self.films.fin(e['movieid'], au_bout=True)   # fin d'un film : proposer le suivant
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
            if termine:
                coeur.retirer_a_voir(e['movieid'])   # vu en entier : il sort du carnet « à voir »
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
    if coeur.mettre_a_jour_molette():
        coeur.journal('molette : fichier de touches mis a jour (haut/bas)')
    moniteur = Moniteur()
    lecteur = Lecteur()
    scanneur = Scanneur(lecteur, moniteur)
    tour = 0
    dialogue_actif = [None]

    def mouchard_dialogue():
        """MOUCHARD 21/12 18h26 (bouton Options invisible) : note chaque changement de
        « boîte de dialogue active » avec son numéro - c'est la condition qui cache le bouton
        Options d'Estuary. À retirer une fois le coupable nommé."""
        actif = xbmc.getCondVisibility('System.HasActiveModalDialog')
        if actif != dialogue_actif[0]:
            dialogue_actif[0] = actif
            coeur.journal('mouchard : dialogue actif=%s, fenetre dialogue=%d, fenetre=%d'
                          % (actif, xbmcgui.getCurrentWindowDialogId(),
                             xbmcgui.getCurrentWindowId()))

    while not moniteur.abortRequested():
        try:
            mouchard_dialogue()
        except Exception:
            pass
        lecteur.series.seconde()          # les séries : chaque seconde (décompte de la fenêtre)
        lecteur.films.seconde()           # le film suivant : pareil
        if tour % 5 == 0:                 # le reste : toutes les 5 secondes, comme avant
            lecteur.suivre()
            garder_molette_avec_son_habillage()
            refaire_liste_recherche(lecteur)
            scanneur.tour()   # PC : scanner et publier ; Raspberry Pi : recevoir du dossier partagé
        tour += 1
        if moniteur.waitForAbort(1):
            break
    lecteur.terminer(au_bout=False)  # Kodi se ferme pendant un film
