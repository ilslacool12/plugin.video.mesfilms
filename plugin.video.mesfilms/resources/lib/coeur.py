# -*- coding: utf-8 -*-
"""Coeur de Mes Films : tout ce que le menu, le clic droit et le service partagent.

Ou sont rangees les donnees :
  - la note /10 et les categories -> dans la bibliotheque de Kodi elle-meme
    (champs "userrating" et "tag"), pour qu'elles suivent quand la bibliotheque
    deviendra commune ;
  - le commentaire et l'historique -> dans mesfilms.json, dossier de donnees de
    l'addon (Kodi n'a pas de champ pour un texte libre ni pour une liste de dates).
"""
import json
import os
import time
import unicodedata

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon()


def L(num):
    """Texte traduit (resources/language/.../strings.po). Le français est la langue d'origine."""
    return ADDON.getLocalizedString(num)

ADDON_ID = ADDON.getAddonInfo('id')
NOM = ADDON.getAddonInfo('name')
DOSSIER = xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))
FICHIER = os.path.join(DOSSIER, 'mesfilms.json')

# Proprietes demandees a Kodi pour chaque film (noms de la doc JSON-RPC de Kodi).
PROPRIETES = ['title', 'originaltitle', 'year', 'plot', 'genre', 'tag',
              'director', 'playcount', 'lastplayed', 'userrating', 'art',
              'file', 'dateadded', 'resume', 'setid', 'set', 'premiered']

FORMAT_DATE = '%Y-%m-%d %H:%M'

# ---- L'accueil de l'habillage Estuary Perso : 10 emplacements de lignes Films.
# Ces cles et cet ordre d'origine sont les MEMES que dans l'habillage
# (generer_accueil.py) : si on en change un, on change l'autre.
SKIN_PERSO = 'skin.estuary.perso'
NB_EMPLACEMENTS = 10
LIGNES = [('categories', L(32018)), ('encours', L(32010)),
          ('recents', L(32011)), ('nonvus', L(32012)),
          ('aleatoire', L(32013)), ('historique', L(32015)),
          ('notes', L(32014)), ('genres', L(32016)), ('sagas', L(32017)),
          ('avoir', L(32310)), ('universrow', L(32321)), ('vide', L(32019))]
NOMS_LIGNES = dict(LIGNES)
ACCUEIL_ORIGINE = ['categories', 'encours', 'recents', 'nonvus', 'aleatoire',
                   'historique', 'genres', 'sagas', 'vide', 'vide']


def ordre_accueil():
    """Les 10 emplacements tels que l'habillage les montre (vide dans Kodi = ordre d'origine)."""
    ordre = []
    for i in range(1, NB_EMPLACEMENTS + 1):
        valeur = xbmc.getInfoLabel('Skin.String(mf_ligne_%d)' % i)
        ordre.append(valeur if valeur in NOMS_LIGNES else ACCUEIL_ORIGINE[i - 1])
    return ordre


def ecrire_accueil(ordre):
    for i, cle in enumerate(ordre, start=1):
        xbmc.executebuiltin('Skin.SetString(mf_ligne_%d,%s)' % (i, cle))


# ------------------------------------------------- ligne Catégories et menu de gauche dans l'ordre choisi (28/11)
# Cases à nous dans la ligne Catégories (avant : ajoutées par l'habillage, toujours en tête)
CASES_MES_FILMS = [
    ('mf_historique', L(32015), 'plugin://plugin.video.mesfilms/?action=historique', 'mesfilms/historique.png'),
    ('mf_mesfilms', 'Mes Films', 'plugin://plugin.video.mesfilms/', 'mesfilms/mesfilms.png'),
    ('mf_organiser', L(32033), 'plugin://plugin.video.mesfilms/?action=organiser', 'mesfilms/organiser.png'),
    ('mf_avoir', L(32310), 'plugin://plugin.video.mesfilms/?action=a_voir', 'mesfilms/avoir.png'),
    ('mf_univers', L(32321), 'plugin://plugin.video.mesfilms/?action=univers_accueil', 'mesfilms/univers.png'),
]
# Menu de gauche d'Estuary : identifiants et noms (ordre d'origine ; patch_menu.py le mesure dans l'habillage)
MENU = [('movies', L(32020)), ('tvshows', L(32021)), ('music', L(32022)), ('disc', L(32024)),
        ('musicvideos', L(32023)), ('livetv', 'TV'), ('radio', L(32026)), ('games', L(32027)),
        ('addons', L(32028)), ('pictures', L(32029)), ('video', L(32030)), ('favorites', L(32031)),
        ('weather', L(32032)),
        # 28/11 22h41 : les nôtres, absents d'origine, à ajouter depuis le tableau (+ Ajouter)
        ('mf_historique', L(32015)), ('mf_mesfilms', 'Mes Films'), ('mf_organiser', L(32033)),
        ('mf_avoir', L(32310))]
MENU_ORIGINE = 13
NOMS_MENU = dict(MENU)


def cases_kodi():
    """Les cases que Kodi met dans la ligne Catégories (Genres, Années, Acteurs...), telles qu'il les donne."""
    res = rpc('Files.GetDirectory', {'directory': 'library://video/movies/', 'media': 'video',
                                     'properties': ['thumbnail']}) or {}
    cases = []
    for f in res.get('files', []):
        chemin = f.get('file', '')
        cle = chemin.rstrip('/').split('/')[-1].replace('.xml', '') or chemin
        cases.append((cle, f.get('label', cle), chemin, f.get('thumbnail') or 'DefaultFolder.png'))
    return cases


def toutes_les_cases():
    """{cle: (nom, chemin, icone)} : les cases de Kodi + les nôtres."""
    return dict((c, (n, ch, ic)) for c, n, ch, ic in cases_kodi() + CASES_MES_FILMS)


def ordre_cases(donnees=None):
    """Ordre choisi dans le tableau ; une case nouvelle de Kodi s'ajoute à la fin ; une case retirée n'apparaît pas."""
    donnees = donnees or charger()
    existantes = toutes_les_cases()
    choisi = donnees.get('cases_accueil')
    if choisi is None:                                   # jamais réglé : les nôtres d'abord, comme avant
        return [c for c, n, ch, ic in CASES_MES_FILMS] + [c for c, n, ch, ic in cases_kodi()]
    ordre = [c for c in choisi.get('ordre', []) if c in existantes]
    retirees = set(choisi.get('retirees', []))
    return ordre + [c for c in existantes if c not in ordre and c not in retirees]


def ordre_menu():
    ordre = []
    for i in range(1, len(MENU) + 1):
        v = xbmc.getInfoLabel('Skin.String(mf_menu_%d)' % i)
        if v in NOMS_MENU or v == 'vide':
            ordre.append(v)
        else:                                   # jamais réglé : l'ordre d'Estuary, rien après
            ordre.append(MENU[i - 1][0] if i <= MENU_ORIGINE else 'vide')
    return ordre


def ecrire_menu(ordre):
    ordre = list(ordre) + ['vide'] * (len(MENU) - len(ordre))
    for i, cle in enumerate(ordre, start=1):
        xbmc.executebuiltin('Skin.SetString(mf_menu_%d,%s)' % (i, cle))


def journal(message):
    xbmc.log('[%s] %s' % (ADDON_ID, message), xbmc.LOGINFO)


# ---------------------------------------------------------------- Kodi (JSON-RPC)

def rpc(methode, params=None):
    """Pose une question a Kodi. Rend le resultat, ou None si Kodi repond une erreur."""
    demande = {'jsonrpc': '2.0', 'id': 1, 'method': methode}
    if params is not None:
        demande['params'] = params
    reponse = json.loads(xbmc.executeJSONRPC(json.dumps(demande)))
    if methode.endswith('.SetMovieDetails'):
        liste_recherche_perimee()           # note, categorie, fini... : la liste de recherche est a refaire
    if 'error' in reponse:
        journal(L(32290) % (methode, reponse['error']))
        return None
    return reponse.get('result')


def tous_les_films():
    resultat = rpc('VideoLibrary.GetMovies', {
        'properties': PROPRIETES,
        'sort': {'method': 'title', 'ignorearticle': True}})
    return (resultat or {}).get('movies', [])


PROPRIETES_SERIE = ['title', 'originaltitle', 'year', 'plot', 'genre', 'tag', 'art']


def toutes_les_series():
    resultat = rpc('VideoLibrary.GetTVShows', {
        'properties': PROPRIETES_SERIE,
        'sort': {'method': 'title', 'ignorearticle': True}})
    return (resultat or {}).get('tvshows', [])


def un_film(movieid):
    resultat = rpc('VideoLibrary.GetMovieDetails',
                   {'movieid': int(movieid), 'properties': PROPRIETES})
    return (resultat or {}).get('moviedetails')


def ecrire_note(movieid, note):
    return rpc('VideoLibrary.SetMovieDetails',
               {'movieid': int(movieid), 'userrating': int(note)}) is not None


# Kodi range dans le meme champ « tag » TES categories et les MOTS-CLES du site de films (TMDb,
# en anglais, des dizaines par film : mesure du 28/11/2026 sur « Le Seigneur des anneaux »).
# Tes categories sont donc tenues dans une liste a part (mesfilms.json, « categories ») ;
# seules celles-la s'affichent, et les mots-cles ne sont JAMAIS effaces.

def categories_perso(donnees=None):
    donnees = donnees or charger()
    if 'categories' not in donnees:
        # Premiere fois : on reprend les categories deja creees avec Mes Films 0.1 a 0.4.
        # SUPPOSE : les mots-cles du site sont en minuscules, les tiennes commencent par une majuscule.
        noms = set()
        for film in tous_les_films():
            noms.update(t for t in film.get('tag') or [] if t[:1].isupper())
        donnees['categories'] = sorted(noms, key=plat)
        sauver(donnees)
    return set(donnees['categories'])


def ecrire_categories(film, choisies):
    """Remplace TES categories du film par « choisies », en gardant ses mots-cles du site de films."""
    donnees = charger()
    perso = categories_perso(donnees)
    for nom in choisies:
        if nom not in perso:
            donnees['categories'].append(nom)
    sauver(donnees)
    perso |= set(choisies)
    mots_cles = [t for t in film.get('tag') or [] if t not in perso]
    return rpc('VideoLibrary.SetMovieDetails',
               {'movieid': int(film['movieid']), 'tag': mots_cles + list(choisies)}) is not None


def toutes_les_categories(films=None):
    """Tes categories (jamais les mots-cles du site), avec le nombre de films de chacune."""
    perso = categories_perso()
    compte = {nom: 0 for nom in perso}
    for film in (films if films is not None else tous_les_films()):
        for tag in film.get('tag') or []:
            if tag in perso:
                compte[tag] += 1
    return dict(sorted(((n, c) for n, c in compte.items() if c), key=lambda kv: plat(kv[0])))


# ---------------------------------------------------------------- mesfilms.json

def charger():
    donnees = {}
    if os.path.exists(FICHIER):
        try:
            with open(FICHIER, 'r', encoding='utf-8') as f:
                donnees = json.load(f)
        except (OSError, ValueError) as erreur:
            # Fichier abime : on le met de cote au lieu de l'ecraser,
            # pour ne jamais perdre les commentaires et l'historique.
            copie = FICHIER + '.abime-' + time.strftime('%Y%m%d-%H%M%S')
            try:
                os.replace(FICHIER, copie)
            except OSError:
                pass
            journal('mesfilms.json illisible (%s), mis de cote sous %s' % (erreur, copie))
            donnees = {}
    donnees.setdefault('version', 1)
    donnees.setdefault('commentaires', {})
    donnees.setdefault('historique', [])
    donnees.setdefault('a_voir', [])
    return donnees


def liste_recherche_perimee():
    try:
        os.remove(os.path.join(DOSSIER, 'index_recherche.bin'))
    except OSError:
        pass


def sauver(donnees):
    liste_recherche_perimee()               # commentaire, categories... changent ce que la recherche trouve
    os.makedirs(DOSSIER, exist_ok=True)
    temporaire = FICHIER + '.tmp'
    with open(temporaire, 'w', encoding='utf-8') as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
    os.replace(temporaire, FICHIER)


def commentaire(donnees, movieid):
    return (donnees['commentaires'].get(str(movieid)) or {}).get('texte', '')


def ecrire_commentaire(movieid, texte, film=None):
    donnees = charger()
    cle = str(movieid)
    if texte.strip():
        donnees['commentaires'][cle] = {
            'texte': texte.strip(),
            'titre': (film or {}).get('title', ''),
            'annee': (film or {}).get('year', 0),
            'maj': time.strftime(FORMAT_DATE)}
    else:
        donnees['commentaires'].pop(cle, None)
    sauver(donnees)


def dans_a_voir(donnees, movieid):
    return any(int(e.get('id', 0)) == int(movieid) for e in donnees.get('a_voir', []))


def ajouter_a_voir(movieid, film=None):
    """Met le film dans le carnet « Films à voir » (21/12/2026). Rend False s'il y était déjà."""
    donnees = charger()
    if dans_a_voir(donnees, movieid):
        return False
    film = film or un_film(movieid) or {}
    donnees['a_voir'].insert(0, {'id': int(movieid), 'titre': film.get('title', ''),
                                 'annee': film.get('year', 0), 'ajoute': time.strftime(FORMAT_DATE)})
    sauver(donnees)
    prevenir_accueil()                      # la ligne « Films à voir » de l'accueil se remet à jour
    journal('a voir : + %s' % film.get('title', movieid))
    return True


def retirer_a_voir(movieid):
    """Retire le film du carnet (à la main, ou tout seul quand le film a été vu en entier)."""
    donnees = charger()
    restants = [e for e in donnees['a_voir'] if int(e.get('id', 0)) != int(movieid)]
    if len(restants) == len(donnees['a_voir']):
        return False
    donnees['a_voir'] = restants
    sauver(donnees)
    prevenir_accueil()
    journal('a voir : - %s' % movieid)
    return True


def prevenir_accueil():
    """Change la propriete mf_maj de l'accueil : les lignes En cours, Recents, Historique
    et Mieux notes de l'habillage Estuary Perso se redemandent alors toutes seules.
    (Aleatoire et Non vus ne bougent pas : elles ont leur bouton Rafraichir.)"""
    xbmcgui.Window(10000).setProperty('mf_maj', str(time.time()))


def marquer_fini(movieid):
    """« Retirer des films en cours » = comme si on l'avait vu jusqu'au bout :
    une vue de plus, plus de point de reprise, et une ligne « terminé à la main » dans l'historique."""
    film = un_film(movieid)
    if not film:
        return False
    ok = rpc('VideoLibrary.SetMovieDetails', {
        'movieid': int(movieid), 'playcount': int(film.get('playcount') or 0) + 1,
        'resume': {'position': 0, 'total': 0}}) is not None
    if ok:
        maintenant = time.strftime(FORMAT_DATE)
        reprise = film.get('resume') or {}
        ajouter_visionnage({'movieid': int(movieid), 'titre': film.get('title', ''),
                            'annee': film.get('year', 0), 'debut': maintenant, 'fin': maintenant,
                            'minutes': int((reprise.get('position') or 0) // 60),
                            'termine': True, 'a_la_main': True})
        prevenir_accueil()
    return ok


def films_en_cours(films=None):
    films = films if films is not None else tous_les_films()
    choix = [f for f in films if (f.get('resume') or {}).get('position')]
    choix.sort(key=lambda f: f.get('lastplayed') or '', reverse=True)
    return choix


# ---- Molette de la souris sur l'accueil (question 10, 28/11/2026)
FICHIER_MOLETTE = 'special://profile/keymaps/mesfilms_molette.xml'
TOUCHES_MOLETTE = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Ecrit par Mes Films : sur l'accueil seulement, la molette fait defiler la ligne (Gauche / Droite).
     21/12/2026 : « le defilement de gauche a droite sur une ligne avec la roulette me manque » -
     le blocage des fleches du 19/12 etait repare dans l'habillage (navigation), pas par la molette,
     donc la molette peut rendre son defilement. Le passage d'une ligne a l'autre : fleches ou survol.
     Pour revenir a la molette d'origine de Kodi : Mes Films > Organiser mon accueil > Molette. -->
<keymap>
  <home>
    <mouse>
      <wheelup>Left</wheelup>
      <wheeldown>Right</wheeldown>
    </mouse>
  </home>
</keymap>
"""


def molette_active():
    return xbmc.getCondVisibility('Skin.HasSetting(mf_molette)')


def regler_molette(allumer):
    chemin = xbmcvfs.translatePath(FICHIER_MOLETTE)
    if allumer:
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, 'w', encoding='utf-8') as f:
            f.write(TOUCHES_MOLETTE)
        xbmc.executebuiltin('Skin.SetBool(mf_molette)')
    else:
        if os.path.exists(chemin):
            os.remove(chemin)
        xbmc.executebuiltin('Skin.Reset(mf_molette)')
    xbmc.executebuiltin('Action(reloadkeymaps)')


def mettre_a_jour_molette():
    """Molette allumée avec un ancien fichier de touches (Gauche/Droite, avant le 19/12/2026) :
    on le réécrit. Rend True si on l'a changé."""
    chemin = xbmcvfs.translatePath(FICHIER_MOLETTE)
    if not molette_active() or not os.path.exists(chemin):
        return False
    with open(chemin, 'r', encoding='utf-8') as f:
        if f.read() == TOUCHES_MOLETTE:
            return False
    regler_molette(True)
    return True


def ajouter_visionnage(entree):
    donnees = charger()
    donnees['historique'].append(entree)
    sauver(donnees)


def visionnages(donnees, movieid):
    return [v for v in donnees['historique'] if v.get('movieid') == int(movieid)]


# ---------------------------------------------------------------- texte

def plat(texte):
    """Minuscules et sans accents : 'Été' et 'ete' se trouvent l'un l'autre."""
    texte = unicodedata.normalize('NFKD', texte or '')
    return ''.join(c for c in texte if not unicodedata.combining(c)).lower()

# (La recherche par mot clé de la 0.1 - chercher / texte_cherchable - est remplacée par
#  recherche.py en 0.5.0 : par thème, films ET séries. Elle n'a plus d'appelant, retirée.)


# ---------------------------------------------------------------- affichage

def date_lisible(texte):
    """'2026-11-27 20:15' ou '2026-11-27 20:15:00' -> '27/11/2026 20:15'."""
    try:
        return time.strftime('%d/%m/%Y %H:%M', time.strptime(texte[:16], FORMAT_DATE))
    except (ValueError, TypeError):
        return texte or ''


def etiquette(film, donnees):
    titre = film.get('title', '?')
    if film.get('year'):
        titre = '%s (%s)' % (titre, film['year'])
    extras = []
    if film.get('userrating'):
        extras.append('%s/10' % film['userrating'])
    vus = film.get('playcount') or 0
    if vus == 1:
        extras.append('vu')
    elif vus > 1:
        extras.append(L(32057) % vus)
    if commentaire(donnees, film.get('movieid')):
        extras.append('commentaire')
    return titre + ('   [' + ' - '.join(extras) + ']' if extras else '')


# ---------------------------------------------------------------- la fiche d'un film

def ouvrir_fiche(movieid):
    """Fenetre de choix pour un film. Rend True si quelque chose a change."""
    dialogue = xbmcgui.Dialog()
    change = False
    while True:
        film = un_film(movieid)
        if not film:
            dialogue.notification(NOM, L(32066))
            return change
        film['movieid'] = int(movieid)
        donnees = charger()
        texte = commentaire(donnees, movieid)
        perso = categories_perso(donnees)
        cats = [t for t in film.get('tag') or [] if t in perso]
        nb_vus = len(visionnages(donnees, movieid))

        choix = [
            ('lire', L(32040)),
            ('note', L(32041) % ('%s/10' % film['userrating'] if film.get('userrating') else 'aucune')),
            ('texte', L(32044) % (texte[:50] + ('...' if len(texte) > 50 else '') if texte else 'aucun')),
        ]
        if texte:
            choix.append(('relire', L(32046)))
        choix += [
            ('esprit', L(32087)),
            ('cats', L(32047) % (', '.join(cats) if cats else 'aucune')),
            ('vus', L(32052) % nb_vus),
            ('fermer', 'Fermer'),
        ]
        titre = film.get('title', '')
        if film.get('year'):
            titre += ' (%s)' % film['year']
        position = dialogue.select(titre, [c[1] for c in choix])
        if position < 0 or choix[position][0] == 'fermer':
            return change
        action = choix[position][0]

        if action == 'lire':
            rpc('Player.Open', {'item': {'movieid': int(movieid)}})
            return change

        if action == 'note':
            actuelle = int(film.get('userrating') or 0)
            options = [L(32043)] + ['%s/10' % n for n in range(1, 11)]
            n = dialogue.select(L(32042) % film.get('title', ''), options, preselect=actuelle)
            if n >= 0 and n != actuelle:
                change = ecrire_note(movieid, n) or change

        elif action == 'texte':
            clavier = xbmc.Keyboard(texte, L(32045))
            clavier.doModal()
            if clavier.isConfirmed():
                ecrire_commentaire(movieid, clavier.getText(), film)
                change = True

        elif action == 'relire':
            dialogue.textviewer(film.get('title', ''), texte)

        elif action == 'cats':
            change = choisir_categories(film) or change

        elif action == 'vus':
            montrer_visionnages(film, donnees)

        elif action == 'esprit':
            xbmc.executebuiltin('ActivateWindow(Videos,"plugin://%s/?action=esprit&id=%s",return)'
                                % (ADDON_ID, int(movieid)))
            return change


def choisir_categories(film):
    dialogue = xbmcgui.Dialog()
    perso = categories_perso()
    actuelles = [t for t in film.get('tag') or [] if t in perso]
    existantes = sorted(perso, key=plat)
    for c in actuelles:
        if c not in existantes:
            existantes.append(c)
    options = [L(32049)] + existantes
    deja = [i + 1 for i, c in enumerate(existantes) if c in actuelles]
    choisis = dialogue.multiselect(L(32048) % film.get('title', ''), options, preselect=deja)
    if choisis is None:
        return False
    nouvelles = [existantes[i - 1] for i in choisis if i > 0]
    if 0 in choisis:
        clavier = xbmc.Keyboard('', L(32050))
        clavier.doModal()
        if clavier.isConfirmed():
            nom = clavier.getText().strip()
            if nom and nom not in nouvelles:
                nouvelles.append(nom)
    if sorted(nouvelles) == sorted(actuelles):
        return False
    return ecrire_categories(film, nouvelles)


def montrer_visionnages(film, donnees):
    lignes = []
    for v in sorted(visionnages(donnees, film['movieid']), key=lambda v: v.get('debut', ''), reverse=True):
        if v.get('a_la_main'):
            etat = L(32062)
        elif v.get('termine'):
            etat = L(32058)
        else:
            etat = L(32060) % v.get('minutes', 0)
        lignes.append('%s  -  %s' % (date_lisible(v.get('debut')), etat))
    if not lignes:
        lignes.append(L(32054))
    if film.get('playcount'):
        lignes.append('')
        lignes.append(L(32056) % (
            film['playcount'], date_lisible(film.get('lastplayed'))))
    xbmcgui.Dialog().textviewer(L(32053) % film.get('title', ''), '\n'.join(lignes))
