# -*- coding: utf-8 -*-
"""Recherche par theme et « Dans le meme esprit » (films et series de la bibliotheque).

Chaque film ou serie est decoupe en mots (titre, annee, resume, genres, realisateur, ton commentaire,
mots-cles du site de films) : tout ce que cherchait deja la recherche de la 0.1, plus les mots-cles.
- Recherche : chaque mot tape est elargi par le dictionnaire de themes (themes.py) ;
  un resultat doit repondre a TOUS les mots tapes ; il est classe par points :
  mot-cle, titre ou ton commentaire = 3, genre, resume ou realisateur = 2.
- Meme esprit : points pour chaque mot-cle et genre en commun, un mot rare (peu de films
  l'ont) valant plus qu'un mot courant ; les 25 plus proches.
"""
import math

from coeur import plat
from themes import THEMES


def mots(texte):
    propre = ''.join(c if c.isalnum() or c == '-' else ' ' for c in plat(texte))
    return propre.split()


class Fiche(object):
    """Un film ou une serie, pret a etre cherche."""
    def __init__(self, element, sorte, commentaire=''):
        self.element = element
        self.sorte = sorte                      # 'movie' ou 'tvshow'
        self.id = element.get('movieid') if sorte == 'movie' else element.get('tvshowid')
        self.tags = [plat(t) for t in element.get('tag') or []]
        self.genres = [plat(g) for g in element.get('genre') or []]
        self.champs = {
            'tags': (mots(' '.join(self.tags)), ' | '.join(self.tags), 3),
            'titre': (mots('%s %s %s' % (element.get('title', ''), element.get('originaltitle', ''), element.get('year') or '')),
                      plat(element.get('title', '') + ' ' + element.get('originaltitle', '')), 3),
            'commentaire': (mots(commentaire), plat(commentaire), 3),
            'realisateur': (mots(' '.join(element.get('director') or [])), plat(' '.join(element.get('director') or [])), 2),
            'genres': (mots(' '.join(self.genres)), ' | '.join(self.genres), 2),
            'resume': (mots(element.get('plot', '')), plat(element.get('plot', '')), 2),
        }

    def points(self, terme):
        meilleur = 0
        for liste, joint, poids in self.champs.values():
            if (' ' in terme or '-' in terme) and terme in joint:
                trouve = True
            elif len(terme) <= 3:
                trouve = terme in liste
            else:
                trouve = any(m.startswith(terme) for m in liste)
            if trouve:
                meilleur = max(meilleur, poids)
        return meilleur


def elargir(mot):
    mot = plat(mot).strip()
    termes = [mot]
    if len(mot) > 4 and mot[-1] in 'sx':          # pluriel tape : « pompiers » -> « pompier »
        termes.append(mot[:-1])
    for cle in (mot, mot[:-1] if len(mot) > 4 else mot):
        termes += [plat(t) for t in THEMES.get(cle, [])]
    vus, uniques = set(), []
    for t in termes:
        if t and t not in vus:
            vus.add(t)
            uniques.append(t)
    return uniques


def chercher(phrase, fiches):
    groupes = [elargir(m) for m in mots(phrase)]
    if not groupes:
        return []
    resultats = []
    for f in fiches:
        total = 0
        for termes in groupes:
            score = max(f.points(t) for t in termes)
            if score == 0:
                break
            total += score + sum(1 for t in termes[1:] if f.points(t)) * 0.1  # plus de cousins = plus proche
        else:
            resultats.append((total, f))
    resultats.sort(key=lambda r: (-r[0], plat(r[1].element.get('title', ''))))
    return [f for _, f in resultats]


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
