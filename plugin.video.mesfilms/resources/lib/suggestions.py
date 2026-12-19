# -*- coding: utf-8 -*-
"""Suggestions de la loupe (question 18, 28/11/2026 - « comme Google ») - etape 1 :
tu tapes « braqu » puis OK, et Mes Films propose la suite : themes, mots de tes resumes,
titres, acteurs, realisateurs, tes categories. L'etape 2 (la liste qui change a chaque lettre)
viendra apres.

Acteurs : demandes a Kodi avec un filtre « l'acteur contient ... » (MESURE dans la doc et les
exemples du forum Kodi : VideoLibrary.GetMovies accepte filter field=actor operator=contains).
Mesure du 28/11 sur ta bibliotheque : « tom c » -> Tom Cruise (40 films) en tete.
"""
from coeur import plat, rpc
from themes import THEMES
import coeur

MAXI = {'theme': 4, 'categorie': 3, 'mot': 4, 'titre': 4, 'acteur': 5, 'realisateur': 3}
MOT_MINI = 4            # un mot de resume doit avoir au moins 4 lettres (pas « son », « car »...)
LIMITE_KODI = 400       # au plus 400 films demandes a Kodi pour trouver les acteurs


def _commence(nom, tape):
    """« tom c » commence un mot de « Tom Cruise » ; « braqu » commence « braquage »."""
    return (' ' + plat(nom)).find(' ' + tape) >= 0


def proposer(texte, fiches, categories=()):
    """Rend une liste de (libelle, sorte, valeur). sorte = 'q' (recherche de mots) ou
    'actor' / 'director' (films d'une personne). Vide si rien a proposer."""
    tape = plat(texte).strip()
    if len(tape) < 2:
        return []
    sortie, vus = [], set()

    def ajoute(libelle, sorte, valeur):
        cle = (sorte, plat(valeur))
        if cle not in vus:
            vus.add(cle)
            sortie.append((libelle, sorte, valeur))

    # 1. Themes du dictionnaire (sans les pluriels « feux », « incendies » : doublons, mesure du 28/11)
    themes = sorted({t for t in THEMES if _commence(t, tape)}, key=len)
    for t in themes[:MAXI['theme']]:
        ajoute(coeur.L(32105) % t, 'q', t)

    # 2. Tes categories
    for c in sorted((c for c in categories if _commence(c, tape)), key=plat)[:MAXI['categorie']]:
        ajoute(coeur.L(32106) % c, 'q', c)

    # 3. Mots de tes resumes et titres (francais), classes par nombre de films
    compte = {}
    for f in fiches:
        for m in set(f.mots_resume) | set(f.mots_titre):
            if len(m) >= MOT_MINI and m.startswith(tape) and m.isalpha():
                compte[m] = compte.get(m, 0) + 1
    # un mot present dans un seul film n'est pas une suggestion (« feuillage », « requis » : mesure du 28/11)
    compte = {m: n for m, n in compte.items() if n >= 2}
    for m, n in sorted(compte.items(), key=lambda x: (-x[1], x[0]))[:MAXI['mot']]:
        ajoute((coeur.L(32107) if n > 1 else coeur.L(32108)) % (m, n), 'q', m)

    # 4. Titres
    titres = [f for f in fiches if _commence(f.element.get('title', ''), tape)]
    titres.sort(key=lambda f: plat(f.element.get('title', '')))
    for f in titres[:MAXI['titre']]:
        an = ' %s' % f.element['year'] if f.element.get('year') else ''
        genre = coeur.L(32113) if f.sorte == 'tvshow' else coeur.L(32299)
        ajoute('%s   (%s%s)' % (f.element.get('title', ''), genre, an), 'q', f.element.get('title', ''))

    # 5. Realisateurs (deja connus de chaque fiche)
    reals = {}
    for f in fiches:
        for r in f.element.get('director') or []:
            if _commence(r, tape):
                reals[r] = reals.get(r, 0) + 1
    for r, n in sorted(reals.items(), key=lambda x: (-x[1], x[0]))[:MAXI['realisateur']]:
        ajoute((coeur.L(32111) if n > 1 else coeur.L(32112)) % (r, n), 'director', r)

    # 6. Acteurs (demandes a Kodi, a partir de 3 lettres)
    if len(tape) >= 3:
        import time, xbmc
        t = time.time()
        res = rpc('VideoLibrary.GetMovies', {
            'properties': ['cast'],
            'filter': {'field': 'actor', 'operator': 'contains', 'value': texte.strip()},
            'limits': {'start': 0, 'end': LIMITE_KODI}}) or {}
        xbmc.log('[Mes Films] chrono %-28s %.2f s' % ('acteurs demandes a Kodi', time.time() - t), xbmc.LOGINFO)
        acteurs = {}
        for film in res.get('movies', []):
            for a in {p.get('name', '') for p in film.get('cast') or []}:
                if a and _commence(a, tape):
                    acteurs[a] = acteurs.get(a, 0) + 1
        for a, n in sorted(acteurs.items(), key=lambda x: (-x[1], x[0]))[:MAXI['acteur']]:
            ajoute((coeur.L(32109) if n > 1 else coeur.L(32110)) % (a, n), 'actor', a)
    return sortie
