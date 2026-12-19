# -*- coding: utf-8 -*-
"""Le tableau pour ranger l'accueil (28/11/2026).

Apres le « Testeur du glisser » (28/11 22h22, jeje : « ca marche ») : Kodi donne bien a Mes Films la
position de la souris pendant qu'on fait glisser (action 106, puis 109 au lacher).
Fenetre a part (mesfilms-ranger.xml) : une carte par ligne de l'accueil, de haut en bas.
  - souris : on appuie sur une carte et on la fait GLISSER ; les autres s'ecartent ; on lache = posee ;
  - telecommande / clic simple : OK = prendre la carte, haut/bas (ou molette) = la deplacer, OK = la poser ;
  - Retirer a droite de chaque carte ; + Ajouter ; Reglages = l'ancien menu (molette, ordre d'origine) ;
  - Termine = on enregistre et l'accueil est redessine UNE fois ; Annuler / Retour = rien ne change.
Le testeur a montre que la case repartait du centre de la souris : ici on garde l'endroit ou on a
attrape la carte (decalage note au debut du glisser).
"""
import xbmc
import xbmcgui

import coeur

HAUT, PAS, Y0, X0 = 52, 60, 230, 360          # carte : hauteur, ecart d'une carte a l'autre, 1re carte
CARTE, RETIRER = 101, 201                        # numeros des boutons (101-110, 201-210)
TERMINE, ANNULER, AJOUTER, REGLAGES = 300, 301, 302, 303
ONGLET, SOULIGNE = 310, 320                      # 310-312 : Lignes, Categories, Menu de gauche
GLISSER, FIN_GLISSER, MOLETTE_HAUT, MOLETTE_BAS = 106, 109, 104, 105
HAUT_TOUCHE, BAS_TOUCHE = 3, 4
SORTIR = (9, 10, 92)
NB = 14                                          # cartes dans la fenetre
LIGNES, CASES, MENU = 0, 1, 2
AIDE = ['Les lignes de l\'accueil, de haut en bas. Glisse une carte, ou OK / haut / bas / OK.',
        'Les cases de la ligne Catégories : en haut = à gauche sur l\'accueil.',
        'Le menu de gauche (Films, Séries...), de haut en bas.']


class Tableau(xbmcgui.WindowXMLDialog):
    def onInit(self):
        # les textes figés de la fenêtre, dans la langue de Kodi (19/12/2026)
        for cid, num in [(305, 32296), (310, 32148), (311, 32018), (312, 32149),
                         (300, 32150), (301, 32151), (302, 32152), (303, 32153)]:
            try:
                self.getControl(cid).setLabel(coeur.L(num))
            except Exception:
                pass
        for cid in range(201, 215):
            try:
                self.getControl(cid).setLabel(coeur.L(32297))
            except Exception:
                pass
        tout = coeur.ordre_accueil()
        self.listes = [[c for c in tout if c != 'vide'],
                       coeur.ordre_cases(),
                       [c for c in coeur.ordre_menu() if c != 'vide']]
        self.depart = [list(l) for l in self.listes]
        self.cases = coeur.toutes_les_cases()
        self.onglet = LIGNES
        self.lignes = self.listes[LIGNES]
        self.enregistrer = False
        self.tenue = None            # index de la carte qu'on tient (clavier) ou qu'on glisse (souris)
        self.glisse = False          # True pendant un glisser a la souris
        self.decalage = 0
        self.echelle = 1080.0 / (xbmcgui.getScreenHeight() or 1080)
        self.fantome = self.getControl(400)
        self.fantome_texte = self.getControl(401)
        self.fantome.setVisible(False)
        self.changer_onglet(LIGNES)
        coeur.journal('tableau : ouvert, accueil : %s' % ','.join(self.lignes))

    def nom(self, cle):
        if self.onglet == LIGNES:
            return coeur.NOMS_LIGNES[cle]
        if self.onglet == CASES:
            return self.cases[cle][0] if cle in self.cases else cle
        return coeur.NOMS_MENU.get(cle, cle)

    def changer_onglet(self, onglet):
        self.lacher_sans_dessin()
        self.onglet = onglet
        self.lignes = self.listes[onglet]
        for k in range(3):
            self.getControl(SOULIGNE + k).setVisible(k == onglet)
        self.getControl(20).setLabel(AIDE[onglet])
        self.dessiner()

    # ----------------------------------------------------------------- dessin
    def dessiner(self, trou=None):
        """Une carte par ligne ; trou = place vide (la carte qu'on tient y atterrira)."""
        montrees = list(self.lignes)
        if trou is not None and self.tenue is not None:
            ligne = montrees.pop(self.tenue)
            montrees.insert(trou, None)
        for i in range(NB):
            carte, retirer = self.getControl(CARTE + i), self.getControl(RETIRER + i)
            if i < len(montrees):
                carte.setVisible(True)
                retirer.setVisible(montrees[i] is not None)
                carte.setLabel('·   ·   ·' if montrees[i] is None else '≡   %s' % self.nom(montrees[i]))
            else:
                carte.setVisible(False)
                retirer.setVisible(False)

    def montrer_fantome(self, y, index):
        self.fantome_texte.setLabel('≡   %s' % self.nom(self.lignes[self.tenue]))
        self.fantome.setPosition(X0, int(y))
        self.fantome.setVisible(True)

    def place_sous(self, y):
        return max(0, min(len(self.lignes) - 1, int(round((y - Y0) / float(PAS)))))

    # ----------------------------------------------------------------- souris
    def onAction(self, action):
        n = action.getId()
        if n == GLISSER:
            y = action.getAmount2() * self.echelle
            if not self.glisse:                       # debut du glisser : quelle carte ?
                index = int((y - Y0) // PAS)
                if not (0 <= index < len(self.lignes)) or (y - Y0) - index * PAS > HAUT:
                    return
                self.glisse, self.tenue = True, index
                self.decalage = (y - Y0) - index * PAS   # garder l'endroit ou on l'a attrapee
            haut_carte = y - self.decalage
            self.montrer_fantome(haut_carte, self.tenue)
            self.dessiner(trou=self.place_sous(haut_carte))
            return
        if n == FIN_GLISSER and self.glisse:
            y = action.getAmount2() * self.echelle
            self.poser(self.place_sous(y - self.decalage))
            return
        if self.tenue is not None and not self.glisse:   # carte prise au clavier
            if n in (HAUT_TOUCHE, MOLETTE_HAUT, BAS_TOUCHE, MOLETTE_BAS):
                sens = -1 if n in (HAUT_TOUCHE, MOLETTE_HAUT) else 1
                cible = max(0, min(len(self.lignes) - 1, self.tenue + sens))
                self.lignes.insert(cible, self.lignes.pop(self.tenue))
                self.tenue = cible
                self.dessiner()
                self.montrer_fantome(Y0 + cible * PAS, cible)
                self.setFocus(self.getControl(CARTE + cible))
                return
        if n in SORTIR:
            if self.tenue is not None:
                self.lacher()
                return
            self.close()

    def poser(self, place):
        ligne = self.lignes.pop(self.tenue)
        self.lignes.insert(place, ligne)
        coeur.journal('tableau : %s glissee en %d -> %s' % (ligne, place + 1, ','.join(self.lignes)))
        self.lacher()
        self.setFocus(self.getControl(CARTE + place))

    def lacher_sans_dessin(self):
        self.tenue, self.glisse = None, False
        self.fantome.setVisible(False)

    def lacher(self):
        self.lacher_sans_dessin()
        self.dessiner()

    # ----------------------------------------------------------------- clics
    def onClick(self, numero):
        if CARTE <= numero < CARTE + NB:
            i = numero - CARTE
            if self.tenue is None:                   # prendre
                self.tenue = i
                self.montrer_fantome(Y0 + i * PAS, i)
                coeur.journal('tableau : %s prise (clavier)' % self.lignes[i])
            else:                                    # poser
                coeur.journal('tableau : %s posee en %d' % (self.lignes[self.tenue], self.tenue + 1))
                self.lacher()
        elif RETIRER <= numero < RETIRER + NB:
            i = numero - RETIRER
            # « Organiser l'accueil » peut partir : il reste toujours dans Système (roue dentée) et dans
            # Interface > Habillage > Configurer (Estuary Perso 1.4.2, demande du 28/11 22h45).
            # « Films » reste : c'est la page qui porte toutes les lignes de l'accueil.
            if self.lignes[i] == 'movies':
                xbmcgui.Dialog().notification(coeur.NOM, coeur.L(32145))
                return
            coeur.journal('tableau : retirer %s' % self.lignes[i])
            self.lignes.pop(i)
            self.lacher()
            self.setFocus(self.getControl(CARTE + max(0, min(i, len(self.lignes) - 1))))
        elif numero == AJOUTER:
            if self.onglet == LIGNES:
                possibles = [c for c, nom in coeur.LIGNES if c != 'vide']
                maxi = coeur.NB_EMPLACEMENTS
            elif self.onglet == CASES:
                possibles, maxi = list(self.cases), NB
            else:
                possibles, maxi = [c for c, nom in coeur.MENU], NB
            if len(self.lignes) >= maxi:
                xbmcgui.Dialog().notification(coeur.NOM, coeur.L(32146) % maxi)
                return
            absentes = [c for c in possibles if c not in self.lignes]
            if not absentes:
                xbmcgui.Dialog().notification(coeur.NOM, coeur.L(32089))
                return
            k = xbmcgui.Dialog().select(coeur.L(32147), [self.nom(c) for c in absentes])
            if k >= 0:
                self.lignes.append(absentes[k])
                coeur.journal('tableau : ajouter %s' % absentes[k])
                self.lacher()
        elif numero == TERMINE:
            self.enregistrer = True
            self.close()
        elif numero == ANNULER:
            self.close()
        elif ONGLET <= numero < ONGLET + 3:
            self.changer_onglet(numero - ONGLET)
            coeur.journal('tableau : onglet %d' % (numero - ONGLET))
        elif numero == REGLAGES:
            self.reglages = True
            self.close()


def ouvrir():
    t = Tableau('mesfilms-ranger.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
    t.reglages = False
    t.doModal()
    if t.enregistrer:
        redessiner = False
        lignes, cases, menu = t.listes
        if lignes != t.depart[LIGNES]:
            coeur.ecrire_accueil(lignes + ['vide'] * (coeur.NB_EMPLACEMENTS - len(lignes)))
            redessiner = True
        if cases != t.depart[CASES]:
            donnees = coeur.charger()
            donnees['cases_accueil'] = {'ordre': cases, 'retirees': [c for c in t.cases if c not in cases]}
            coeur.sauver(donnees)
            redessiner = True
        if menu != t.depart[MENU]:
            coeur.ecrire_menu(menu)
            redessiner = True
        coeur.journal('tableau : termine -> lignes %s | cases %s | menu %s' % (','.join(lignes), ','.join(cases), ','.join(menu)))
        if redessiner:
            xbmc.executebuiltin('ReloadSkin()')
    reglages = t.reglages
    del t
    return reglages
