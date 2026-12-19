# -*- coding: utf-8 -*-
"""Le menu de Mes Films (Extensions vidéo -> Mes Films)."""
import os
import sys
from urllib.parse import parse_qsl, urlencode

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

sys.path.insert(0, os.path.join(
    xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'resources', 'lib'))
import coeur  # noqa: E402

BASE = sys.argv[0]
HANDLE = int(sys.argv[1])
PARAMS = dict(parse_qsl(sys.argv[2][1:]))


def lien(**parametres):
    return BASE + '?' + urlencode(parametres)


def dossier(libelle, **parametres):
    xbmcplugin.addDirectoryItem(HANDLE, lien(**parametres),
                                xbmcgui.ListItem(label=libelle), isFolder=True)


def ligne_film(film, donnees, libelle=None):
    item = xbmcgui.ListItem(label=libelle or coeur.etiquette(film, donnees))
    art = film.get('art') or {}
    item.setArt({'poster': art.get('poster', ''), 'thumb': art.get('poster', ''),
                 'fanart': art.get('fanart', '')})
    info = item.getVideoInfoTag()
    info.setTitle(film.get('title', ''))
    if film.get('year'):
        info.setYear(int(film['year']))
    texte = coeur.commentaire(donnees, film['movieid'])
    resume = film.get('plot', '')
    if texte:
        resume = 'MON COMMENTAIRE : %s\n\n%s' % (texte, resume)
    info.setPlot(resume)
    info.setUserRating(int(film.get('userrating') or 0))
    info.setPlaycount(int(film.get('playcount') or 0))
    # 0.5.7 : sans « c'est un film », Estuary dessinait un DOSSIER sur les films pas encore vus
    # (MESURE dans Variables.xml : icône dossier si dossier + type vide + pas vu).
    info.setMediaType('movie')
    info.setDbId(int(film['movieid']))
    # Un clic ouvre la fiche (fenetre de choix), il ne change pas de page.
    xbmcplugin.addDirectoryItem(HANDLE, lien(action='fiche', id=film['movieid']), item, isFolder=True)


def fin(contenu='movies'):
    # Essai du 28/11/2026 : sans cela Kodi retriait mes listes à sa façon (« Trier par : Date »)
    # et le classement de la recherche était perdu. L'ordre de Mes Films vient en premier.
    xbmcplugin.addSortMethod(HANDLE, xbmcplugin.SORT_METHOD_UNSORTED)
    xbmcplugin.addSortMethod(HANDLE, xbmcplugin.SORT_METHOD_LABEL)
    if contenu:
        xbmcplugin.setContent(HANDLE, contenu)
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)


# ---------------------------------------------------------------- les pages

def accueil():
    dossier('Tous mes films', action='tous')
    dossier('Historique (ce que j\'ai regardé)', action='historique')
    dossier('Mes catégories', action='categories')
    dossier('Mes notes et commentaires', action='notes')
    dossier('Rechercher par mot clé', action='recherche')
    dossier('Organiser mon accueil', action='organiser')
    dossier('Séries : épisode suivant et minuterie', action='series')
    dossier('Films qui se suivent : sagas et univers', action='univers')
    dossier('Testeur du glisser (souris)', action='testeur_glisser')
    fin(contenu=None)


def page_tous():
    donnees = coeur.charger()
    for film in coeur.tous_les_films():
        ligne_film(film, donnees)
    fin()


def page_historique():
    donnees = coeur.charger()
    films = {f['movieid']: f for f in coeur.tous_les_films()}
    for v in sorted(donnees['historique'], key=lambda v: v.get('debut', ''), reverse=True):
        film = films.get(v.get('movieid'))
        if not film:
            continue  # film retire de la bibliotheque
        etat = ('retiré à la main' if v.get('a_la_main') else 'en entier') if v.get('termine') \
            else 'arrêté à %s min' % v.get('minutes', 0)
        libelle = '%s   %s (%s)   - %s' % (coeur.date_lisible(v.get('debut')),
                                          film.get('title', ''), film.get('year', ''), etat)
        ligne_film(film, donnees, libelle)
    dossier('Vus avant Mes Films (dernière date connue de Kodi)', action='avant')
    fin()


def page_avant():
    donnees = coeur.charger()
    vus = [f for f in coeur.tous_les_films() if f.get('playcount')]
    vus.sort(key=lambda f: f.get('lastplayed') or '', reverse=True)
    for film in vus:
        libelle = '%s   %s' % (coeur.date_lisible(film.get('lastplayed')), coeur.etiquette(film, donnees))
        ligne_film(film, donnees, libelle)
    fin()


def page_categories():
    categories = coeur.toutes_les_categories()
    for nom, nombre in categories.items():
        dossier('%s   (%s)' % (nom, nombre), action='categorie', nom=nom)
    if not categories:
        xbmcgui.Dialog().notification(coeur.NOM, 'Aucune catégorie : ouvre la fiche d\'un film pour en créer une')
    fin(contenu=None)


def page_categorie(nom):
    donnees = coeur.charger()
    for film in coeur.tous_les_films():
        if nom in (film.get('tag') or []):
            ligne_film(film, donnees)
    fin()


def page_notes():
    donnees = coeur.charger()
    notes = [f for f in coeur.tous_les_films()
             if f.get('userrating') or coeur.commentaire(donnees, f['movieid'])]
    notes.sort(key=lambda f: (-(f.get('userrating') or 0), coeur.plat(f.get('title', ''))))
    for film in notes:
        ligne_film(film, donnees)
    fin()


def page_recherche():
    clavier = xbmc.Keyboard('', 'Rechercher un thème, un titre... (ex. : feu, requin, braquage)')
    clavier.doModal()
    xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    if clavier.isConfirmed() and clavier.getText().strip():
        # On ouvre une page de resultats a part : revenir en arriere ou
        # rafraichir ne redemandera pas le clavier.
        xbmc.executebuiltin('Container.Update(%s)' % lien(action='resultats', q=clavier.getText().strip()))


def ligne_serie(serie):
    """Une série trouvée : un clic l'ouvre dans la bibliothèque de Kodi."""
    titre = serie.get('title', '')
    if serie.get('year'):
        titre += ' (%s)' % serie['year']
    item = xbmcgui.ListItem(label=titre + '   [série]')
    art = serie.get('art') or {}
    item.setArt({'poster': art.get('poster', ''), 'thumb': art.get('poster', ''),
                 'fanart': art.get('fanart', '')})
    info = item.getVideoInfoTag()
    info.setTitle(serie.get('title', ''))
    info.setPlot(serie.get('plot', ''))
    xbmcplugin.addDirectoryItem(HANDLE, 'videodb://tvshows/titles/%s/' % serie['tvshowid'], item, isFolder=True)


def separateur(texte):
    xbmcplugin.addDirectoryItem(HANDLE, lien(action='rien'), xbmcgui.ListItem(label=texte), isFolder=True)


def lister(fiches, donnees):
    for f in fiches:
        if f.sorte == 'movie':
            ligne_film(f.element, donnees)
        else:
            ligne_serie(f.element)


def chrono(etape, depart):
    """0.5.9 : mesure du délai signalé le 28/11 (5 s entre OK et la liste). Écrit dans kodi.log."""
    import time
    xbmc.log('[Mes Films] chrono %-28s %.2f s' % (etape, time.time() - depart), xbmc.LOGINFO)


def tout_cherchable(progres=None):
    """Tous les films et séries prêts pour la recherche (liste gardée prête : index_recherche.py)."""
    import time, index_recherche
    t = time.time()
    fiches = index_recherche.fiches(progres) if progres else index_recherche.fiches()
    chrono('liste %s (%d fiches)' % ('refaite' if index_recherche.DERNIERE_REFAITE else 'prete relue', len(fiches)), t)
    return fiches


def page_chercher(section=''):
    """La loupe de l'accueil (Estuary Perso 1.2.6) : le clavier s'ouvre PAR-DESSUS l'accueil, puis
    une page de résultats neuve. Avant (1.2.5), le clavier vivait dans une page que Kodi gardait en
    mémoire : revenir à la loupe ramenait l'ancien mot (signalé par jeje le 28/11).
    section = rubrique de l'accueil sélectionnée : movies -> films seuls, tvshows -> séries seules."""
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    quoi = {'movies': 'films', 'tvshows': 'series'}.get(section, 'tout')
    invite = {'films': 'Rechercher un FILM', 'series': 'Rechercher une SÉRIE'}.get(quoi, 'Rechercher')
    clavier = xbmc.Keyboard('', invite + ' : un thème, un titre... (ex. : feu, requin, braquage)')
    clavier.doModal()
    if not (clavier.isConfirmed() and clavier.getText().strip()):
        return
    texte = clavier.getText().strip()
    import time
    debut = time.time()
    # Question 18 (28/11) : proposer la suite du mot tapé (thèmes, mots, titres, acteurs...).
    import suggestions
    # Barre d'avancement (28/11 : « ce qui est grave c'est ne rien voir pendant ce temps »).
    import roue
    barre = roue.Roue('Je cherche « %s »...' % texte)
    progres = barre.avancer
    try:
        donnees = coeur.charger()
        fiches = [f for f in tout_cherchable(progres) if quoi == 'tout' or f.sorte == ('movie' if quoi == 'films' else 'tvshow')]
        progres(92, 'Je cherche les acteurs et les titres...')
        t = time.time()
        choix = suggestions.proposer(texte, fiches, coeur.categories_perso(donnees))
        chrono('suggestions (dont acteurs)', t)
        progres(100, 'Voilà !')
    finally:
        barre.fermer()
    chrono('TOTAL avant la liste', debut)
    adresse = lien(action='resultats', q=texte, quoi=quoi)
    if choix:
        lignes = ['Chercher « %s » tel quel' % texte] + [c[0] for c in choix]
        n = xbmcgui.Dialog().select('« %s » : tu cherches...' % texte, lignes)
        if n < 0:
            return
        if n > 0:
            libelle, sorte, valeur = choix[n - 1]
            adresse = (lien(action='resultats', q=valeur, quoi=quoi) if sorte == 'q'
                       else lien(action='personne', role=sorte, nom=valeur))
    xbmc.executebuiltin('ActivateWindow(Videos,%s,return)' % adresse)


def page_personne(role, nom):
    """Les films (et séries, pour un acteur) d'une personne, du plus récent au plus ancien."""
    import recherche
    donnees = coeur.charger()
    filtre = {'field': role, 'operator': 'is', 'value': nom}
    films = (coeur.rpc('VideoLibrary.GetMovies', {'properties': coeur.PROPRIETES, 'filter': filtre,
                       'sort': {'method': 'year', 'order': 'descending'}}) or {}).get('movies', [])
    fiches = [recherche.Fiche(f, 'movie', coeur.commentaire(donnees, f['movieid'])) for f in films]
    if role == 'actor':
        series = (coeur.rpc('VideoLibrary.GetTVShows', {'properties': coeur.PROPRIETES_SERIE, 'filter': filtre,
                            'sort': {'method': 'year', 'order': 'descending'}}) or {}).get('tvshows', [])
        if series and fiches:
            lister(fiches, donnees)
            separateur('———  Séries  ———')
            fiches = []
        fiches += [recherche.Fiche(s, 'tvshow') for s in series]
    if not fiches and not films:
        xbmcgui.Dialog().notification(coeur.NOM, 'Rien trouvé pour %s' % nom)
    lister(fiches, donnees)
    fin()


def page_trier(phrase, quoi='tout'):
    """« Trier ce thème » : une seule liste à cocher pour tous les films trouvés.
    Ce que tu coches est retiré (ou remonté) pour tout le thème, une fois pour toutes ;
    un film que tu ne coches pas ne change pas."""
    import recherche
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    if not phrase:
        # Lancé depuis le menu Options d'Estuary Perso : la recherche est dans l'adresse de la page affichée.
        from urllib.parse import urlparse, parse_qs
        adresse = xbmc.getInfoLabel('Container.FolderPath')
        parametres = parse_qs(urlparse(adresse).query)
        phrase = (parametres.get('q') or [''])[0]
        quoi = (parametres.get('quoi') or [quoi])[0]
    if not phrase:
        xbmcgui.Dialog().notification(coeur.NOM, 'Ouvre d\'abord une recherche, puis Options > Trier ce thème')
        return
    theme = recherche.cle_theme(phrase)
    choix = xbmcgui.Dialog().select('Trier le thème « %s »' % theme,
                                    ['Retirer des films de ce thème', 'Remonter des films en tête de ce thème'])
    if choix < 0:
        return
    sorte = ('exclus', 'remontes')[choix]
    sortes = {'films': ['movie'], 'series': ['tvshow']}.get(quoi, ['movie', 'tvshow'])
    trouves = recherche.tout_trouver(phrase, [f for f in tout_cherchable() if f.sorte in sortes])
    if not trouves:
        return
    groupes = recherche.groupes_de(phrase)
    donnees = coeur.charger()
    tri = donnees.setdefault('tri_themes', {}).setdefault(theme, {'exclus': [], 'remontes': []})
    deja = set(tri.get(sorte, []))
    lignes, preselection = [], []
    for i, (points, sur, f) in enumerate(trouves):
        titre = f.element.get('title', '')
        if f.element.get('year'):
            titre += ' (%s)' % f.element['year']
        if f.sorte == 'tvshow':
            titre += '   [série]'
        item = xbmcgui.ListItem(label=titre, label2=f.raison(groupes))
        art = f.element.get('art') or {}
        item.setArt({'thumb': art.get('poster', ''), 'icon': art.get('poster', '')})
        lignes.append(item)
        if f.cle in deja:
            preselection.append(i)
    titre = ('Coche les films à RETIRER de « %s »' if sorte == 'exclus' else 'Coche les films à REMONTER dans « %s »') % theme
    coches = xbmcgui.Dialog().multiselect(titre, lignes, preselect=preselection, useDetails=True)
    if coches is None:
        return                                   # Annuler : rien ne change
    if not coches and preselection and not xbmcgui.Dialog().yesno(
            coeur.NOM, 'Tu as tout décoché : remettre tous ces films comme avant ?'):
        return
    tri[sorte] = [trouves[i][2].cle for i in coches]
    autre = 'remontes' if sorte == 'exclus' else 'exclus'
    tri[autre] = [c for c in tri.get(autre, []) if c not in tri[sorte]]   # un film n'est pas les deux à la fois
    coeur.sauver(donnees)
    xbmcgui.Dialog().notification(coeur.NOM, 'Tri de « %s » enregistré' % theme)
    xbmc.executebuiltin('Container.Refresh')


def page_classique():
    """Ligne « Recherche Kodi classique » : la fenêtre de recherche d'origine d'Estuary."""
    xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    xbmc.executebuiltin('ActivateWindow(1107)')


def page_resultats(phrase, quoi='tout', plus=False):
    import time
    debut = time.time()
    try:
        _page_resultats(phrase, quoi, plus)
    finally:
        chrono('TOTAL page de resultats', debut)


def _page_resultats(phrase, quoi='tout', plus=False):
    """Films et séries séparés, comme la recherche de Kodi : quoi = films, series ou tout
    (tout = les films, puis une ligne « Séries », puis les séries).
    Les films où le mot n'est QUE dans le résumé sont repliés sous une ligne « Voir aussi »
    (question 17, 28/11 : sur « feu », tu en avais retiré 20 sur 23) ; plus=True les montre."""
    import recherche
    donnees = coeur.charger()
    tri = donnees.get('tri_themes', {}).get(recherche.cle_theme(phrase), {})
    fiches = tout_cherchable()
    sortes = {'films': ['movie'], 'series': ['tvshow']}.get(quoi, ['movie', 'tvshow'])
    rien = True
    for sorte in sortes:
        surs, moins_surs, resume_seul = recherche.chercher(phrase, [f for f in fiches if f.sorte == sorte], tri)
        if not surs and not moins_surs and not resume_seul:
            continue
        if len(sortes) > 1 and sorte == 'tvshow':
            separateur('———  Séries  ———')
        rien = False
        lister(surs, donnees)
        if moins_surs:
            separateur('———  Moins sûr (le thème n\'est qu\'évoqué)  ———')
            lister(moins_surs, donnees)
        if resume_seul and plus:
            separateur('———  Seulement dans le résumé  ———')
            lister(resume_seul, donnees)
        elif resume_seul:
            n = len(resume_seul)
            xbmcplugin.addDirectoryItem(HANDLE, lien(action='resultats', q=phrase, quoi=quoi, plus='1'), xbmcgui.ListItem(
                label='Voir aussi %d %s où le mot n\'est que dans le résumé' % (n, ('série' if sorte == 'tvshow' else 'film') + ('s' if n > 1 else ''))),
                isFolder=True)
    if rien:
        xbmcgui.Dialog().notification(coeur.NOM, 'Rien trouvé pour « %s »' % phrase)
    # « Trier ce thème » est dans le menu Options (Estuary Perso), demandé le 28/11 : plus en bas de liste.
    xbmcplugin.addDirectoryItem(HANDLE, lien(action='classique'),
                                xbmcgui.ListItem(label='Recherche Kodi classique (titres seulement)'), isFolder=True)
    fin()


def page_esprit(movieid):
    """« Dans le même esprit » : les films et séries de ta bibliothèque les plus proches de ce film."""
    import recherche
    donnees = coeur.charger()
    fiches = tout_cherchable()
    cible = next((f for f in fiches if f.sorte == 'movie' and f.id == movieid), None)
    proches = recherche.meme_esprit(cible, fiches) if cible else []
    if not proches:
        xbmcgui.Dialog().notification(coeur.NOM, 'Pas assez d\'indices pour trouver des films proches')
    lister(proches, donnees)
    fin()


# ---------------------------------------------------------------- lignes de l'accueil

def film_jouable(film, donnees):
    """Un film tel que l'accueil l'affiche : un clic le lance, comme un film de la bibliothèque."""
    item = xbmcgui.ListItem(label=film.get('title', ''))
    art = film.get('art') or {}
    item.setArt({'poster': art.get('poster', ''), 'thumb': art.get('poster', ''),
                 'fanart': art.get('fanart', '')})
    info = item.getVideoInfoTag()
    info.setDbId(int(film['movieid']))
    info.setMediaType('movie')
    info.setTitle(film.get('title', ''))
    if film.get('year'):
        info.setYear(int(film['year']))
    info.setPlot(film.get('plot', ''))
    info.setUserRating(int(film.get('userrating') or 0))
    info.setPlaycount(int(film.get('playcount') or 0))
    reprise = film.get('resume') or {}
    if reprise.get('position'):
        info.setResumePoint(float(reprise['position']), float(reprise.get('total') or 0))
    item.setProperty('IsPlayable', 'true')
    xbmcplugin.addDirectoryItem(HANDLE, film.get('file', ''), item, isFolder=False)


def page_ligne(sorte):
    import random
    donnees = coeur.charger()
    films = coeur.tous_les_films()
    if sorte == 'encours':
        choix = coeur.films_en_cours(films)
    elif sorte == 'recents':
        choix = [f for f in films if not f.get('playcount')]
        choix.sort(key=lambda f: f.get('dateadded') or '', reverse=True)
    elif sorte == 'nonvus':
        choix = [f for f in films if not f.get('playcount')]
        random.shuffle(choix)
    elif sorte == 'aleatoire':
        choix = list(films)
        random.shuffle(choix)
    elif sorte == 'historique':
        par_id = {f['movieid']: f for f in films}
        choix, deja = [], set()
        for v in sorted(donnees['historique'], key=lambda v: v.get('debut', ''), reverse=True):
            if v.get('movieid') in par_id and v['movieid'] not in deja:
                deja.add(v['movieid'])
                choix.append(par_id[v['movieid']])
    elif sorte == 'notes':
        choix = [f for f in films if f.get('userrating')]
        choix.sort(key=lambda f: -f['userrating'])
    else:
        choix = []
    for film in choix[:20]:
        film_jouable(film, donnees)
    xbmcplugin.setContent(HANDLE, 'movies')
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)


def page_organiser(deja_fini=False):
    if HANDLE >= 0 and not deja_fini:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    dialogue = xbmcgui.Dialog()
    if xbmc.getSkinDir() != coeur.SKIN_PERSO:
        dialogue.ok(coeur.NOM, 'L\'organisation de l\'accueil ne marche qu\'avec l\'habillage « Estuary Perso ».')
        return
    ordre = coeur.ordre_accueil()
    depart = list(ordre)
    while True:
        options = ['%s. %s' % (i + 1, coeur.NOMS_LIGNES[c]) for i, c in enumerate(ordre)]
        options += ['>> Enregistrer et recharger l\'accueil', '>> Remettre l\'ordre d\'origine', '>> Quitter sans rien changer',
                    '>> Molette de la souris : %s' % ('INTELLIGENTE (cliquer pour revenir à la normale)'
                                                     if coeur.molette_active() else 'normale (cliquer pour la rendre intelligente)')]
        n = dialogue.select('Organiser mon accueil (choisis une ligne)', options)
        if n < 0 or n == len(ordre) + 2:
            return
        if n == len(ordre) + 3:
            allumer = not coeur.molette_active()
            coeur.regler_molette(allumer)
            dialogue.notification(coeur.NOM, 'Molette intelligente allumée' if allumer else 'Molette normale')
            continue
        if n == len(ordre):
            break
        if n == len(ordre) + 1:
            ordre = list(coeur.ACCUEIL_ORIGINE)
            continue
        action = dialogue.select(coeur.NOMS_LIGNES[ordre[n]], ['Monter', 'Descendre',
                                 'Remplacer par une autre ligne', 'Vider cet emplacement'])
        if action == 0 and n > 0:
            ordre[n - 1], ordre[n] = ordre[n], ordre[n - 1]
        elif action == 1 and n < len(ordre) - 1:
            ordre[n + 1], ordre[n] = ordre[n], ordre[n + 1]
        elif action == 2:
            k = dialogue.select('Mettre quelle ligne ici ?', [nom for _, nom in coeur.LIGNES])
            if k >= 0:
                ordre[n] = coeur.LIGNES[k][0]
        elif action == 3:
            ordre[n] = 'vide'
    if ordre == depart:
        return
    coeur.ecrire_accueil(ordre)
    xbmc.executebuiltin('ReloadSkin()')


def page_series():
    """Réglages des séries (19/12/2026) : épisode suivant, minuterie, scan du son, réglage par série."""
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    import scan
    import suite
    dialogue = xbmcgui.Dialog()
    noms = dict(suite.MINUTERIES)
    while True:
        r = suite.reglages()
        ffmpeg = scan.trouver_ffmpeg(r.get('ffmpeg', ''))
        options = ['Enchaîner l\'épisode suivant (et la saison suivante) : %s' % ('OUI' if r['enchainer'] else 'non'),
                   'Minuterie de sommeil : %s' % noms.get(r['minuterie'], 'Jamais'),
                   'Scan du son (trouve intro et générique) : %s — %s'
                   % ('OUI' if r.get('scan', True) else 'non', scan.texte_etat()),
                   'Où est ffmpeg : %s' % (ffmpeg or 'introuvable (cliquer pour le montrer)'),
                   'Réglage par série (si le scan se trompe ou ne trouve rien)...',
                   'Sans scan ni réglage : la fenêtre s\'ouvre %d s avant la fin' % r['avance'],
                   '>> Fermer']
        n = dialogue.select('Séries', options)
        if n < 0 or n == 6:
            return
        if n == 0:
            suite.ecrire_reglages(enchainer=not r['enchainer'])
        elif n == 1:
            cles = [c for c, _ in suite.MINUTERIES]
            k = dialogue.select('Arrêter la série...', [nom for _, nom in suite.MINUTERIES],
                                preselect=cles.index(r['minuterie']) if r['minuterie'] in cles else 0)
            if k >= 0:
                suite.ecrire_reglages(minuterie=cles[k])
        elif n == 2:
            suite.ecrire_reglages(scan=not r.get('scan', True))
        elif n == 3:
            choix = dialogue.browse(1, 'Montre-moi ffmpeg.exe (dans le dossier bin)', 'files', '.exe')
            if choix:
                import generique
                raison = generique.ffmpeg_sait_faire(choix)
                if raison:
                    dialogue.ok(coeur.NOM, raison)
                else:
                    suite.ecrire_reglages(ffmpeg=choix)
                    dialogue.notification(coeur.NOM, 'ffmpeg trouvé : le scan démarre quand rien ne joue')
        elif n == 4:
            reglage_par_serie(dialogue)
        elif n == 5:
            k = dialogue.select('Ouvrir la fenêtre combien de secondes avant la fin ?',
                                ['%d secondes' % a for a in suite.AVANCES],
                                preselect=suite.AVANCES.index(r['avance']) if r['avance'] in suite.AVANCES else 0)
            if k >= 0:
                suite.ecrire_reglages(avance=suite.AVANCES[k])


def reglage_par_serie(dialogue):
    """Pour une série : son intro (passer / regarder / demander) et son générique de fin
    (le scan, ou N secondes avant la fin), ou la faire réécouter."""
    import scan
    import suite
    series = sorted((coeur.rpc('VideoLibrary.GetTVShows', {'properties': ['title']}) or {}).get('tvshows', []),
                    key=lambda x: x.get('title', '').lower())
    if not series:
        return
    k = dialogue.select('Quelle série ?', [x.get('title', '') for x in series])
    if k < 0:
        return
    serie = series[k]
    cle = str(serie['tvshowid'])
    eps = (coeur.rpc('VideoLibrary.GetEpisodes', {'tvshowid': serie['tvshowid'], 'properties': ['file']})
           or {}).get('episodes', [])
    fichiers = [e['file'] for e in eps if e.get('file')]
    noms_intro = {'passer': 'toujours la passer', None: 'me demander (à chaque nouvelle saison)'}
    while True:
        r = suite.reglages()
        trouves = sum(1 for f in fichiers if scan.resultat(f).get('fin') is not None)
        intros = sum(1 for f in fichiers if scan.resultat(f).get('intro'))
        actuel = (r.get('avance_series') or {}).get(cle)
        choix_intro = (r.get('intro_series') or {}).get(cle)
        gardees = sorted(int(k.split(':s')[1]) for k, v in (r.get('intro_series') or {}).items()
                         if k.startswith(cle + ':s') and v == 'regarder')
        texte_intro = noms_intro.get(choix_intro)
        if choix_intro != 'passer' and gardees:
            texte_intro = 'gardée pour la saison %s, sinon me demander' % ', '.join(str(x) for x in gardees)
        options = ['Intro : %s  (trouvée par le scan dans %d/%d épisodes)'
                   % (texte_intro, intros, len(fichiers)),
                   'Générique de fin : %s' % ('%d s avant la fin, toujours' % actuel if actuel else
                                              'le scan (trouvé dans %d/%d épisodes)' % (trouves, len(fichiers))),
                   'Réécouter cette série (effacer son scan)',
                   '>> Retour']
        n = dialogue.select(serie.get('title', ''), options)
        if n < 0 or n == 3:
            return
        if n == 0:
            cles = ['passer', None]
            m = dialogue.select('L\'intro de %s' % serie.get('title', ''), [noms_intro[c] for c in cles],
                                preselect=0 if choix_intro == 'passer' else 1)
            if m >= 0:
                # « me demander » efface aussi les saisons gardées : on repart de zéro pour cette série
                tout = {k: v for k, v in (r.get('intro_series') or {}).items()
                        if k != cle and not k.startswith(cle + ':s')}
                if cles[m]:
                    tout[cle] = cles[m]
                suite.ecrire_reglages(intro_series=tout)
        elif n == 1:
            secondes = [20, 30, 40, 60, 90, 120, 180]
            m = dialogue.select('Le générique de fin de %s' % serie.get('title', ''),
                                ['Le scan du son (sinon le réglage général)'] +
                                ['%d s avant la fin, toujours' % x for x in secondes],
                                preselect=secondes.index(actuel) + 1 if actuel in secondes else 0)
            if m >= 0:
                tout = dict(r.get('avance_series') or {})
                if m == 0:
                    tout.pop(cle, None)
                else:
                    tout[cle] = secondes[m - 1]
                suite.ecrire_reglages(avance_series=tout)
        elif n == 2:
            scan.oublier_serie(fichiers)
            dialogue.notification(coeur.NOM, '%s sera réécoutée au prochain scan' % serie.get('title', ''))


def page_scenes_cachees():
    """Le répertoire des films à scènes cachées, rempli par le scan (question 29 : 3)."""
    import scan
    reperes = {f: v for f, v in scan.resultats().items() if v.get('film') and v.get('scenes')}
    donnees = coeur.charger()
    for film in coeur.tous_les_films():
        v = reperes.get(film.get('file', ''))
        if not v:
            continue
        combien = len(v['scenes'])
        ligne_film(film, donnees, libelle='%s   —   %d scène%s cachée%s'
                   % (coeur.etiquette(film, donnees), combien, 's' if combien > 1 else '', 's' if combien > 1 else ''))
    fin()


def page_univers():
    """Le film suivant pour les films (19/12/2026, question 28 : 1) : marche/arrêt, les Univers
    créés (MCU, Conjuring... un film peut être dans plusieurs), et les propositions du catalogue."""
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    import suite
    import univers
    dialogue = xbmcgui.Dialog()
    bibliotheque = univers.tous_les_films()
    noms = {int(f['movieid']): '%s (%s)' % (f.get('title', ''), univers.annee_de(f) or '?') for f in bibliotheque}
    donnees = coeur.charger()
    crees = univers.creer_automatiques(bibliotheque, donnees)
    if crees:
        dialogue.ok(coeur.NOM, 'Univers créés depuis ta vidéothèque :\n' + '\n'.join(crees))
    while True:
        donnees = coeur.charger()
        r = suite.reglages(donnees)
        existants = sorted((donnees.get('univers') or {}).items(), key=lambda x: x[1].get('nom', ''))
        proposes = univers.propositions(bibliotheque, donnees)
        import scan
        avec_scenes = sum(1 for v in scan.resultats().values() if v.get('film') and v.get('scenes'))
        options = ['À la fin d\'un film, proposer le suivant de sa saga ou de son univers : %s'
                   % ('OUI' if r.get('films', True) else 'non'),
                   'Scènes cachées (bouton « Passer le générique ») : %s — %d films repérés'
                   % ('OUI' if r.get('scenes', True) else 'non', avec_scenes),
                   'Voir les films à scènes cachées']
        options += ['%s  —  %d films' % (u.get('nom', cle), len(u.get('films') or [])) for cle, u in existants]
        options += ['+ Créer : %s  (%d films trouvés chez toi)' % (nom, len(ids)) for _, nom, ids in proposes]
        options += ['>> Fermer']
        n = dialogue.select('Films qui se suivent', options)
        if n < 0 or n == len(options) - 1:
            return
        if n == 0:
            suite.ecrire_reglages(films=not r.get('films', True))
        elif n == 1:
            suite.ecrire_reglages(scenes=not r.get('scenes', True))
        elif n == 2:
            xbmc.executebuiltin('ActivateWindow(Videos,%s,return)' % lien(action='scenes_cachees'))
            return
        elif n <= len(existants) + 2:
            retoucher_univers(dialogue, existants[n - 3][0], noms, bibliotheque)
        else:
            cle, nom, ids = proposes[n - 3 - len(existants)]
            tout = dict(donnees.get('univers') or {})
            tout[cle] = {'nom': nom, 'films': ids}
            donnees['univers'] = tout
            coeur.sauver(donnees)


def retoucher_univers(dialogue, cle, noms, bibliotheque):
    """Un univers : monter / descendre / retirer un film, en ajouter un, ou supprimer l'univers."""
    import univers
    while True:
        donnees = coeur.charger()
        u = (donnees.get('univers') or {}).get(cle)
        if not u:
            return
        ids = list(u.get('films') or [])
        options = ['%2d. %s' % (k + 1, noms.get(i, 'film retiré de la vidéothèque (%s)' % i))
                   for k, i in enumerate(ids)]
        options += ['+ Ajouter un film...', '- Supprimer cet univers', '>> Retour']
        n = dialogue.select(u.get('nom', cle), options)
        if n < 0 or n == len(ids) + 2:
            return
        if n == len(ids):
            clavier = xbmc.Keyboard('', 'Le titre (ou un bout) du film à ajouter')
            clavier.doModal()
            if not clavier.isConfirmed() or not clavier.getText().strip():
                continue
            bout = univers.norm(clavier.getText())
            trouves = [f for f in bibliotheque
                       if bout in univers.norm(f.get('title', '')) and int(f['movieid']) not in ids]
            if not trouves:
                dialogue.notification(coeur.NOM, 'Aucun film de la vidéothèque ne porte ce nom')
                continue
            k = dialogue.select('Ajouter lequel ? (il ira en dernier, à déplacer ensuite)',
                                [noms[int(f['movieid'])] for f in trouves])
            if k >= 0:
                ids.append(int(trouves[k]['movieid']))
        elif n == len(ids) + 1:
            if dialogue.yesno(coeur.NOM, 'Supprimer « %s » ? (les films restent dans la vidéothèque)' % u.get('nom', cle)):
                tout = dict(donnees.get('univers') or {})
                tout.pop(cle, None)
                donnees['univers'] = tout
                coeur.sauver(donnees)
                return
            continue
        else:
            geste = dialogue.select(noms.get(ids[n], str(ids[n])), ['Monter', 'Descendre', 'Retirer de cet univers'])
            if geste == 0 and n > 0:
                ids[n - 1], ids[n] = ids[n], ids[n - 1]
            elif geste == 1 and n < len(ids) - 1:
                ids[n + 1], ids[n] = ids[n], ids[n + 1]
            elif geste == 2:
                ids.pop(n)
            else:
                continue
        u['films'] = ids
        tout = dict(donnees.get('univers') or {})
        tout[cle] = u
        donnees['univers'] = tout
        coeur.sauver(donnees)


def page_categories_accueil():
    """Contenu de la ligne Catégories de l'accueil, dans l'ordre choisi dans le tableau (28/11)."""
    toutes = coeur.toutes_les_cases()
    for cle in coeur.ordre_cases():
        nom, chemin, icone = toutes[cle]
        item = xbmcgui.ListItem(label=nom)
        item.setArt({'icon': icone, 'thumb': icone})
        xbmcplugin.addDirectoryItem(HANDLE, chemin, item, isFolder=not chemin.startswith('plugin://plugin.video.mesfilms/?action=organiser'))
    fin(contenu='')


def page_ranger():
    """« Organiser l'accueil » : le tableau où l'on fait glisser les lignes (editeur.py, 28/11/2026)."""
    if xbmc.getSkinDir() != coeur.SKIN_PERSO:
        page_organiser()          # hors Estuary Perso : l'ancien menu explique poliment
        return
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    import editeur
    if editeur.ouvrir():
        page_organiser(deja_fini=True)   # bouton « Réglages » : molette, ordre d'origine


# (28/11/2026) L'éditeur glissé DANS l'accueil (Estuary Perso 1.3.0-1.3.2 : Monter / Descendre / Retirer /
# Terminé sur chaque ligne) a été retiré : ses boutons passaient sous les affiches et jeje restait bloqué.
# Plus aucun bouton ne l'appelait (habillage 1.3.3) -> ses actions (deplacer, retirer_ligne, ajouter_ligne,
# fin_edition) sont retirées. Ce qu'il faisait est repris par le tableau (editeur.py), dans sa propre fenêtre.


def page_encours(movieid):
    """Clic sur un film de la ligne « Films en cours » : l'amorce de cinéma et ses trois choix."""
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    import decompte
    choix = decompte.ouvrir(movieid)
    if choix == 'reprendre':
        coeur.rpc('Player.Open', {'item': {'movieid': movieid}, 'options': {'resume': True}})
    elif choix == 'recommencer':
        coeur.rpc('Player.Open', {'item': {'movieid': movieid}, 'options': {'resume': False}})
    elif choix == 'retirer':
        if coeur.marquer_fini(movieid):
            xbmcgui.Dialog().notification(coeur.NOM, 'Retiré des films en cours')


def page_nettoyer():
    """Case « Nettoyer » au bout de la ligne « Films en cours » : on coche, tout part d'un coup."""
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    films = coeur.films_en_cours()
    if not films:
        xbmcgui.Dialog().notification(coeur.NOM, 'Aucun film en cours')
        return
    lignes = []
    for f in films:
        r = f.get('resume') or {}
        lignes.append('%s (%s)  -  arrêté à %s min' % (f.get('title', ''), f.get('year', ''),
                                                     int((r.get('position') or 0) // 60)))
    coches = xbmcgui.Dialog().multiselect('Retirer des films en cours (marquer comme vus)', lignes)
    if not coches:
        return
    retires = sum(1 for i in coches if coeur.marquer_fini(films[i]['movieid']))
    xbmcgui.Dialog().notification(coeur.NOM, '%s film(s) retiré(s) des films en cours' % retires)


def page_fiche(movieid):
    xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
    if coeur.ouvrir_fiche(movieid):
        xbmc.executebuiltin('Container.Refresh')


PAGES = {
    'tous': lambda p: page_tous(),
    'historique': lambda p: page_historique(),
    'avant': lambda p: page_avant(),
    'categories': lambda p: page_categories(),
    'categorie': lambda p: page_categorie(p.get('nom', '')),
    'notes': lambda p: page_notes(),
    'recherche': lambda p: page_recherche(),
    'resultats': lambda p: page_resultats(p.get('q', ''), p.get('quoi', 'tout'), p.get('plus') == '1'),
    'esprit': lambda p: page_esprit(int(p.get('id', 0))),
    'chercher': lambda p: page_chercher(p.get('section', '')),
    'personne': lambda p: page_personne(p.get('role', 'actor'), p.get('nom', '')),
    'classique': lambda p: page_classique(),
    'trier': lambda p: page_trier(p.get('q', ''), p.get('quoi', 'tout')),
    'rien': lambda p: xbmcplugin.endOfDirectory(HANDLE, succeeded=False),
    'fiche': lambda p: page_fiche(int(p.get('id', 0))),
    'ligne': lambda p: page_ligne(p.get('type', '')),
    'testeur_glisser': lambda p: (xbmcplugin.endOfDirectory(HANDLE, succeeded=False), __import__('glisser').ouvrir()),
    'organiser': lambda p: page_ranger(),
    'categories_accueil': lambda p: page_categories_accueil(),
    'reglages_accueil': lambda p: page_organiser(),
    'series': lambda p: page_series(),
    'univers': lambda p: page_univers(),
    'scenes_cachees': lambda p: page_scenes_cachees(),
    'encours': lambda p: page_encours(int(p.get('id', 0))),
    'nettoyer': lambda p: page_nettoyer(),
}

PAGES.get(PARAMS.get('action'), lambda p: accueil())(PARAMS)
