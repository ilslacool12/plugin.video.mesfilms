# -*- coding: utf-8 -*-
"""Recherche par theme et « Dans le meme esprit » (films et series de la bibliotheque).

Chaque film ou serie est decoupe en mots (titre, annee, resume, genres, realisateur, ton commentaire,
mots-cles du site de films) : tout ce que cherchait deja la recherche de la 0.1, plus les mots-cles.
- Recherche : chaque mot tape est elargi par le dictionnaire de themes (themes.py) ;
  un resultat doit repondre a TOUS les mots tapes ; il est classe par points (voir POINTS_*),
  les mots-cles du film pesant le plus ; trouve seulement dans le resume ou le genre, il va dans « moins sur ».
- Meme esprit : points pour chaque mot-cle et genre en commun, un mot rare (peu de films
  l'ont) valant plus qu'un mot courant ; les 25 plus proches.
"""
import math

from coeur import plat
from themes import THEMES, FAMILLES


def mots(texte):
    propre = ''.join(c if c.isalnum() or c == '-' else ' ' for c in plat(texte))
    return propre.split()


# Expressions ou un mot du theme ne veut PAS dire le theme (essai de jeje du 28/11/2026 :
# « A propos d'Henry » sortait pour « feu » a cause d'un « coup de feu »). On les efface du
# resume avant de chercher. Une ligne de plus ici si un autre faux ami apparait.
FAUX_AMIS = ['coup de feu', 'coups de feu', 'arme a feu', 'armes a feu', 'cessez-le-feu', 'cessez le feu',
             'faire feu', 'ouvre le feu', 'ouvrent le feu', 'ouvrir le feu', 'feu vert', 'feu rouge',
             'feux de la rampe', 'pret a faire feu']

# Points (essai du 28/11/2026 : le thème doit peser plus quand il est dans les mots-clés du film
# que quand il traîne une fois dans le résumé)
POINTS_MOT_CLE = 5      # par mot-cle du film qui appartient au theme (3 au plus)
POINTS_TITRE = 4
POINTS_RESUME = 2       # par mot du theme trouve dans le resume (3 au plus)
POINTS_GENRE = 2
POINTS_COMMENTAIRE = 4


def _dans_liste(terme, liste):
    """Mot entier pour les termes courts ou anglais ; debut de mot pour les racines (>= 4 lettres)."""
    if len(terme) <= 3:
        return terme in liste
    return any(m.startswith(terme) for m in liste)


class Fiche(object):
    """Un film ou une serie, pret a etre cherche."""
    def __init__(self, element, sorte, commentaire=''):
        self.element = element
        self.sorte = sorte                      # 'movie' ou 'tvshow'
        self.id = element.get('movieid') if sorte == 'movie' else element.get('tvshowid')
        self.cle = '%s:%s' % (sorte, self.id)    # nom du film dans tes tris par theme
        self.tags = [plat(t) for t in element.get('tag') or []]
        self.genres = [plat(g) for g in element.get('genre') or []]
        self.mots_tags = set(m for t in self.tags for m in mots(t))
        resume = ' ' + plat(element.get('plot', '')) + ' '
        for faux in FAUX_AMIS:
            resume = resume.replace(' ' + faux + ' ', ' ').replace(' ' + faux + ',', ' ').replace(' ' + faux + '.', ' ')
        self.resume = resume
        self.mots_resume = mots(resume)
        titre = '%s %s %s' % (element.get('title', ''), element.get('originaltitle', ''), element.get('year') or '')
        self.titre = plat(titre)
        self.mots_titre = mots(titre)
        self.mots_genres = mots(' '.join(self.genres))
        self.commentaire = plat(commentaire)
        self.mots_commentaire = mots(commentaire)
        self.realisateur = mots(' '.join(element.get('director') or []))

    def mot_cle(self, terme):
        """Les mots-cles (anglais) se comparent MOT ENTIER : « fire » ne trouve pas « fired »."""
        if ' ' in terme or '-' in terme:
            return any(terme == t or (' ' + terme + ' ') in (' ' + t + ' ') for t in self.tags)
        if terme in self.mots_tags or (terme + 's') in self.mots_tags or (terme + 'es') in self.mots_tags:
            return True                          # pluriel : « requin » trouve la categorie « Requins »
        return len(terme) >= 6 and any(m.startswith(terme) for m in self.mots_tags)   # racine longue : « incendi »

    def points(self, termes):
        """(points, direct) d'un groupe de termes (un mot tape et ses cousins).
        direct = le mot touche un mot-cle, le titre, mon commentaire ou le realisateur ;
        trouve SEULEMENT dans le resume ou le genre, le film va dans « moins sur »."""
        cles = sum(1 for t in termes if self.mot_cle(t))
        resume = sum(1 for t in termes if ((' ' + t) in self.resume if (' ' in t) else _dans_liste(t, self.mots_resume)))
        titre = any(_dans_liste(t, self.mots_titre) for t in termes if ' ' not in t)
        genre = any(_dans_liste(t, self.mots_genres) for t in termes if ' ' not in t)
        comm = any(_dans_liste(t, self.mots_commentaire) for t in termes if ' ' not in t)
        real = any(_dans_liste(t, self.realisateur) for t in termes if ' ' not in t)
        total = (POINTS_MOT_CLE * min(cles, 3) + POINTS_RESUME * min(resume, 3) +
                 POINTS_TITRE * titre + POINTS_GENRE * (genre or real) + POINTS_COMMENTAIRE * comm)
        return total, bool(cles or titre or comm or real)


    def raison(self, groupes):
        """Pourquoi ce film est trouve, en francais (les mots-cles anglais ne s'affichent pas)."""
        cles, titre, comm, real, genre, resume = 0, False, False, False, False, []
        for termes in groupes:
            cles += sum(1 for t in termes if self.mot_cle(t))
            simples = [t for t in termes if ' ' not in t]
            titre = titre or any(_dans_liste(t, self.mots_titre) for t in simples)
            comm = comm or any(_dans_liste(t, self.mots_commentaire) for t in simples)
            real = real or any(_dans_liste(t, self.realisateur) for t in simples)
            genre = genre or any(_dans_liste(t, self.mots_genres) for t in simples)
            for t in simples:
                for m in self.mots_resume:
                    if (m == t if len(t) <= 3 else m.startswith(t)) and m not in resume:
                        resume.append(m)
        morceaux = []
        if cles:
            morceaux.append('%d mot%s-clé%s du film sur le thème' % (cles, 's' if cles > 1 else '', 's' if cles > 1 else ''))
        if titre:
            morceaux.append('dans le titre')
        if comm:
            morceaux.append('dans ton commentaire')
        if real:
            morceaux.append('réalisateur')
        if resume:
            dans = 'résumé : « %s »' % ', '.join(resume[:3])
            morceaux.append(dans if morceaux else 'seulement dans le ' + dans)
        if genre and not morceaux:
            morceaux.append('seulement par son genre')
        return ' - '.join(morceaux)


def famille(mot):
    mot = plat(mot).strip()
    if mot in FAMILLES:
        return FAMILLES[mot]
    if (len(mot) > 4 and mot[-1] in 'sx') or (len(mot) == 4 and mot[-1] == 'x'):
        return mot[:-1]
    return mot


def cle_theme(phrase):
    """Nom du theme sous lequel ton tri est garde : « Feux » et « incendie » donnent « feu »."""
    return ' '.join(famille(m) for m in mots(phrase))


def elargir(mot):
    mot = plat(mot).strip()
    termes = [mot]
    if (len(mot) > 4 and mot[-1] in 'sx') or (len(mot) == 4 and mot[-1] == 'x'):
        termes.append(mot[:-1])                  # pluriel tape : « pompiers » -> « pompier », « feux » -> « feu »
    for cle in (mot, termes[-1], famille(mot)):
        termes += [plat(t).strip() for t in THEMES.get(cle, [])]
    vus, uniques = set(), []
    for t in termes:
        if t and t not in vus:
            vus.add(t)
            uniques.append(t)
    return uniques


def tout_trouver(phrase, fiches):
    """Tous les films trouves, sans ton tri : [(points, sur, fiche)], du plus proche au plus loin."""
    groupes = [elargir(m) for m in mots(phrase)]
    if not groupes:
        return []
    resultats = []
    for f in fiches:
        total, sur = 0, True
        for termes in groupes:
            p, direct = f.points(termes)
            if p == 0:
                break
            total += p
            sur = sur and direct
        else:
            resultats.append((total, sur, f))
    resultats.sort(key=lambda r: (-r[0], plat(r[2].element.get('title', ''))))
    return resultats


def groupes_de(phrase):
    return [elargir(m) for m in mots(phrase)]


def chercher(phrase, fiches, tri=None):
    """Rend (surs, moins_surs), chacun classe du plus proche au plus loin.
    tri = ce que tu as decide pour ce theme : {'exclus': [...], 'remontes': [...]}.
    Un film exclu disparait ; un film remonte passe en tete des surs."""
    tri = tri or {}
    exclus, remontes = set(tri.get('exclus', [])), tri.get('remontes', [])
    resultats = [r for r in tout_trouver(phrase, fiches) if r[2].cle not in exclus]
    en_tete = [f for p, s, f in resultats if f.cle in remontes]
    reste = [r for r in resultats if r[2].cle not in remontes]
    return (en_tete + [f for p, s, f in reste if s], [f for p, s, f in reste if not s])


def meme_esprit(cible, fiches, combien=25):
    n = max(len(fiches), 1)
    frequence = {}
    for f in fiches:
        for mot in set(f.tags) | {'g:' + g for g in f.genres}:
            frequence[mot] = frequence.get(mot, 0) + 1
    def signature(f):
        return set(f.tags) | {'g:' + g for g in f.genres}
    a_moi = signature(cible)
    classement = []
    for f in fiches:
        if f.sorte == cible.sorte and f.id == cible.id:
            continue
        communs = a_moi & signature(f)
        score = sum(math.log(n / frequence[m]) * (0.5 if m.startswith('g:') else 1.0) for m in communs)
        if score > 0:
            classement.append((score, f))
    classement.sort(key=lambda r: -r[0])
    return [f for _, f in classement[:combien]]
