# -*- coding: utf-8 -*-
"""Les « Univers » : le film suivant à travers les sagas (19/12/2026, question 28 : 1).

Le défaut de Kodi que jeje décrit : un film n'appartient qu'à UNE saga. Iron Man est dans la saga
Iron Man, donc Kodi ne sait pas qu'après lui vient L'Incroyable Hulk (univers Marvel). Ici :
  - un Univers = une liste ordonnée de films À NOUS, un film peut être dans plusieurs univers ;
  - un CATALOGUE d'univers connus (ordre de sortie au cinéma) sert à les préremplir depuis sa
    vidéothèque et à proposer ceux auxquels il n'aurait pas pensé (sa question du 19/12, 19h09) ;
  - le film suivant : d'abord l'univers du film, sinon sa saga Kodi (par date de sortie).

Un film de la vidéothèque correspond à une case du catalogue si un des motifs est dans son titre
(minuscules, sans accents ni ponctuation) ET si son année est à ±1 de celle de la case.
"""
import unicodedata

import coeur

# (motifs, annee) dans l'ordre de sortie au cinéma. Motifs en minuscules sans accents.
_MCU = [
    (['iron man'], 2008), (['hulk'], 2008), (['iron man'], 2010), (['thor'], 2011),
    (['captain america'], 2011), (['avengers'], 2012), (['iron man'], 2013), (['thor'], 2013),
    (['captain america'], 2014), (['gardiens de la galaxie', 'guardians of the galaxy'], 2014),
    (['avengers'], 2015), (['ant man'], 2015), (['captain america'], 2016), (['doctor strange'], 2016),
    (['gardiens de la galaxie', 'guardians of the galaxy'], 2017), (['spider man'], 2017), (['thor'], 2017),
    (['black panther'], 2018), (['avengers'], 2018), (['ant man'], 2018), (['captain marvel'], 2019),
    (['avengers'], 2019), (['spider man'], 2019), (['black widow'], 2021), (['shang chi'], 2021),
    (['eternels', 'eternals'], 2021), (['spider man'], 2021), (['doctor strange'], 2022), (['thor'], 2022),
    (['black panther'], 2022), (['ant man'], 2023), (['gardiens de la galaxie', 'guardians of the galaxy'], 2023),
    (['marvels'], 2023), (['deadpool'], 2024), (['captain america'], 2025), (['thunderbolts'], 2025),
    (['quatre fantastiques', 'fantastic four', 'premiers pas', 'first steps'], 2025),
]
_CONJURING = [
    (['conjuring'], 2013), (['annabelle'], 2014), (['conjuring'], 2016), (['annabelle'], 2017),
    (['nonne', 'nun'], 2018), (['llorona'], 2019), (['annabelle'], 2019), (['conjuring'], 2021),
    (['nonne', 'nun'], 2023), (['conjuring'], 2025),
]
_XMEN = [
    (['x men'], 2000), (['x men'], 2003), (['x men'], 2006), (['wolverine'], 2009), (['x men'], 2011),
    (['wolverine'], 2013), (['x men'], 2014), (['deadpool'], 2016), (['x men'], 2016), (['logan'], 2017),
    (['deadpool'], 2018), (['x men', 'phoenix'], 2019), (['mutants'], 2020),
]
_MONSTERVERSE = [
    (['godzilla'], 2014), (['kong'], 2017), (['godzilla'], 2019), (['godzilla', 'kong'], 2021),
    (['godzilla', 'kong'], 2024),
]
_WIZARDING = [
    (['harry potter'], 2001), (['harry potter'], 2002), (['harry potter'], 2004), (['harry potter'], 2005),
    (['harry potter'], 2007), (['harry potter'], 2009), (['harry potter'], 2010), (['harry potter'], 2011),
    (['animaux fantastiques', 'fantastic beasts'], 2016), (['animaux fantastiques', 'fantastic beasts'], 2018),
    (['animaux fantastiques', 'fantastic beasts'], 2022),
]
_TERRE_MILIEU = [
    (['seigneur des anneaux', 'lord of the rings'], 2001), (['seigneur des anneaux', 'lord of the rings'], 2002),
    (['seigneur des anneaux', 'lord of the rings'], 2003), (['hobbit'], 2012), (['hobbit'], 2013),
    (['hobbit'], 2014),
]
_ALIEN_PREDATOR = [
    (['alien'], 1979), (['aliens'], 1986), (['predator'], 1987), (['predator'], 1990), (['alien'], 1992),
    (['alien'], 1997), (['alien vs predator', 'aliens vs predator'], 2004),
    (['alien vs predator', 'aliens vs predator'], 2007), (['predators'], 2010), (['prometheus'], 2012),
    (['alien'], 2017), (['predator'], 2018), (['prey'], 2022), (['alien'], 2024), (['predator'], 2025),
]
_FAST = [
    (['furious'], 2001), (['furious'], 2003), (['furious'], 2006), (['furious'], 2009), (['furious'], 2011),
    (['furious'], 2013), (['furious'], 2015), (['furious'], 2017), (['hobbs'], 2019), (['furious'], 2021),
    (['furious'], 2023),
]
_ROCKY = [
    (['rocky'], 1976), (['rocky'], 1979), (['rocky'], 1982), (['rocky'], 1985), (['rocky'], 1990),
    (['rocky'], 2006), (['creed'], 2015), (['creed'], 2018), (['creed'], 2023),
]
_DC = [
    (['man of steel'], 2013), (['batman v superman', 'batman vs superman'], 2016), (['suicide squad'], 2016),
    (['wonder woman'], 2017), (['justice league'], 2017), (['aquaman'], 2018), (['shazam'], 2019),
    (['birds of prey'], 2020), (['wonder woman'], 2020), (['suicide squad'], 2021), (['black adam'], 2022),
    (['shazam'], 2023), (['flash'], 2023), (['blue beetle'], 2023), (['aquaman'], 2023),
]
_INCASSABLE = [(['incassable', 'unbreakable'], 2000), (['split'], 2016), (['glass'], 2019)]
_STAR_WARS = [
    (['star wars', 'guerre des etoiles'], 1977), (['star wars', 'empire contre attaque'], 1980),
    (['star wars', 'retour du jedi'], 1983), (['star wars', 'menace fantome'], 1999),
    (['star wars', 'attaque des clones'], 2002), (['star wars', 'revanche des sith'], 2005),
    (['star wars', 'reveil de la force'], 2015), (['rogue one'], 2016),
    (['star wars', 'derniers jedi'], 2017), (['solo'], 2018), (['star wars', 'ascension de skywalker'], 2019),
]
_SHREK = [
    (['shrek'], 2001), (['shrek'], 2004), (['shrek'], 2007), (['shrek'], 2010),
    (['chat potte', 'puss in boots'], 2011), (['chat potte', 'puss in boots'], 2022),
]
_MOCHE = [
    (['moche et mechant', 'despicable me'], 2010), (['moche et mechant', 'despicable me'], 2013),
    (['minions'], 2015), (['moche et mechant', 'despicable me'], 2017), (['minions'], 2022),
    (['moche et mechant', 'despicable me'], 2024),
]

CATALOGUE = [
    ('mcu', coeur.L(32249), _MCU),
    ('conjuring', coeur.L(32250), _CONJURING),
    ('xmen', coeur.L(32251), _XMEN),
    ('monsterverse', coeur.L(32252), _MONSTERVERSE),
    ('wizarding', coeur.L(32253), _WIZARDING),
    ('terre-milieu', coeur.L(32254), _TERRE_MILIEU),
    ('alien-predator', coeur.L(32255), _ALIEN_PREDATOR),
    ('fast', coeur.L(32256), _FAST),
    ('rocky', coeur.L(32257), _ROCKY),
    ('dc', coeur.L(32258), _DC),
    ('incassable', coeur.L(32259), _INCASSABLE),
    ('star-wars', coeur.L(32260), _STAR_WARS),
    ('shrek', coeur.L(32261), _SHREK),
    ('moche', coeur.L(32262), _MOCHE),
]
MINIMUM = 3                           # on ne propose un univers que s'il y a au moins 3 films


def norm(texte):
    """Minuscules, sans accents, la ponctuation devient espace : « Ant-Man et la Guêpe » -> « ant man et la guepe »."""
    texte = unicodedata.normalize('NFKD', texte or '')
    texte = ''.join(c for c in texte if not unicodedata.combining(c)).lower()
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in texte).split())


def annee_de(film):
    p = film.get('premiered') or ''
    if len(p) >= 4 and p[:4].isdigit():
        return int(p[:4])
    return int(film.get('year') or 0)


def reperer(cases, films, manquantes=None):
    """films = [{'movieid', 'title', 'premiered'/'year'}]. Rend les movieid dans l'ordre des cases.
    Une case prend au plus un film, un film ne sert qu'une fois (le doublon d'Annabelle ne compte qu'une fois).
    manquantes (liste, 21/12) : si donnée, reçoit (premier motif, année) de chaque case restée vide."""
    restants = [(f['movieid'], ' %s ' % norm(f.get('title') or f.get('label', '')), annee_de(f)) for f in films]
    trouves = []
    pris = set()
    for motifs, annee in cases:
        # l'annee exacte d'abord ; la tolerance ±1 seulement s'il n'y a rien d'exact
        # (mesure du 19/12 : sans cela Endgame 2019 prenait la place d'Infinity War 2018)
        for ecart_max in (0, 1):
            trouve = None
            for movieid, titre, a in restants:
                if movieid in pris or abs(a - annee) > ecart_max:
                    continue
                if any((' %s ' % m) in titre for m in motifs):
                    trouve = movieid
                    break
            if trouve is not None:
                trouves.append(trouve)
                pris.add(trouve)
                break
        else:
            if manquantes is not None:
                manquantes.append((motifs[0].title(), annee))
    return trouves


def cases_de(cle):
    """Les cases du catalogue pour un univers créé (par sa clé), ou None s'il n'en vient pas."""
    for c, nom, cases in CATALOGUE:
        if c == cle:
            return cases
    return None


def tous_les_films(rpc=None):
    rpc = rpc or coeur.rpc
    res = rpc('VideoLibrary.GetMovies', {'properties': ['title', 'premiered', 'setid']}) or {}
    return res.get('movies', [])


def propositions(films, donnees):
    """Les univers du catalogue trouvés dans la vidéothèque et pas encore créés."""
    deja = donnees.get('univers') or {}
    sortie = []
    for cle, nom, cases in CATALOGUE:
        if cle in deja:
            continue
        ids = reperer(cases, films)
        if len(ids) >= MINIMUM:
            sortie.append((cle, nom, ids))
    return sortie


def creer_automatiques(films, donnees):
    """TOUS les univers du catalogue trouvés dans la vidéothèque (3 films ou plus) se créent
    d'office - 21/12, jeje : « il aurait dû me proposer au moins Alien 3 ». Au départ (19/12)
    seuls MCU et Conjuring se créaient seuls (la constante AUTOMATIQUES, retirée : plus aucun
    appelant, rien de perdu - on garde la liste complète du catalogue). Un univers supprimé à la
    main reste supprimé : il est noté dans « univers_refuses ». Rend les noms créés."""
    crees = []
    univers = dict(donnees.get('univers') or {})
    refuses = donnees.get('univers_refuses') or []
    for cle, nom, ids in propositions(films, donnees):
        if cle in refuses:
            continue
        univers[cle] = {'nom': nom, 'films': ids}
        crees.append(coeur.L(32245) % (nom, len(ids)))
    if crees:
        donnees['univers'] = univers
        coeur.sauver(donnees)
    return crees


def mettre_a_jour(films, donnees):
    """Les univers du catalogue suivent la vidéothèque (21/12, le test de jeje avec Thor :
    un film AJOUTÉ après la création doit entrer dans son univers tout seul). Un film RETIRÉ
    à la main de l'univers (noté dans 'retires') ne revient jamais tout seul.
    Les films ajoutés à la main restent, en fin de liste. Rend les noms des univers changés."""
    changes = []
    univers = dict(donnees.get('univers') or {})
    for cle, u in univers.items():
        cases = cases_de(cle)
        if not cases:
            continue
        ids = reperer(cases, films)
        retires = u.get('retires') or []
        neuve = [i for i in ids if i not in retires]
        neuve += [i for i in u.get('films', []) if i not in neuve and i not in retires]
        if neuve != u.get('films', []):
            univers[cle] = dict(u, films=neuve)
            changes.append(u.get('nom', cle))
    if changes:
        donnees['univers'] = univers
        coeur.sauver(donnees)
    return changes


def film_suivant(movieid, donnees, rpc=None):
    """Le film d'après. D'abord l'univers du film (son ordre à nous), sinon sa saga Kodi par date
    de sortie. Rend (movieid, titre, contexte) ou None."""
    rpc = rpc or coeur.rpc
    movieid = int(movieid)
    for u in (donnees.get('univers') or {}).values():
        ids = u.get('films') or []
        if movieid in ids and ids.index(movieid) + 1 < len(ids):
            suivant = ids[ids.index(movieid) + 1]
            d = (rpc('VideoLibrary.GetMovieDetails', {'movieid': suivant, 'properties': ['title']}) or {})
            titre = (d.get('moviedetails') or {}).get('title', '')
            if titre:
                return suivant, titre, u.get('nom', coeur.L(32292))
    d = (rpc('VideoLibrary.GetMovieDetails', {'movieid': movieid,
                                              'properties': ['setid', 'set', 'premiered']}) or {})
    d = d.get('moviedetails') or {}
    setid = int(d.get('setid') or 0)
    if setid <= 0:
        return None
    meme_saga = [f for f in tous_les_films(rpc) if int(f.get('setid') or 0) == setid]
    meme_saga.sort(key=annee_de)
    ids = [int(f['movieid']) for f in meme_saga]
    if movieid in ids and ids.index(movieid) + 1 < len(ids):
        f = meme_saga[ids.index(movieid) + 1]
        return int(f['movieid']), f.get('title', ''), d.get('set') or coeur.L(32248)
    return None
