# -*- coding: utf-8 -*-
"""Testeur du glisser (28/11/2026, jeje : « VERIFIE ! »).

Verifie dans le code source de Kodi (28/11) :
  - un mouvement de souris arrive a Mes Films (onAction) seulement si un controle a le focus ;
  - pour la souris, getAmount1() / getAmount2() = position X / Y du pointeur ;
  - numeros : 100 clic gauche, 106 glisser, 107 souris qui bouge, 109 fin du glisser.
Ce testeur le verifie DANS SON Kodi : la case orange suit la souris pendant qu'on glisse,
et chaque evenement est note dans kodi.log.
"""
import xbmcgui

import coeur

NOMS = {100: 'clic gauche', 106: 'GLISSER', 107: 'souris bouge', 109: 'FIN DU GLISSER',
        103: 'double clic', 108: 'clic long'}
SORTIR = (9, 10, 92, 110)          # retour, menu precedent, retour (nav), effacer


class Testeur(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.vus = {}
        self.case = self.getControl(30)
        self.texte = self.getControl(20)
        self.largeur = float(xbmcgui.getScreenWidth()) or 1920.0
        coeur.journal('testeur glisser : ouvert (ecran %d x %d)' % (xbmcgui.getScreenWidth(), xbmcgui.getScreenHeight()))

    def onAction(self, action):
        n = action.getId()
        if n in SORTIR:
            coeur.journal('testeur glisser : ferme ; vu : %s' % self.vus)
            self.close()
            return
        if 100 <= n <= 109:
            x, y = action.getAmount1(), action.getAmount2()
            nom = NOMS.get(n, 'souris %d' % n)
            self.vus[nom] = self.vus.get(nom, 0) + 1
            if n != 107 or self.vus[nom] % 20 == 1:          # le mouvement simple : 1 ligne sur 20
                coeur.journal('testeur glisser : %s x=%.0f y=%.0f' % (nom, x, y))
            self.texte.setLabel('%s  -  x = %.0f   y = %.0f' % (nom, x, y))
            if n == 106:
                k = 1920.0 / self.largeur                    # position ecran -> coordonnees de la fenetre (1080i)
                self.case.setPosition(int(x * k) - 100, int(y * k) - 100)


def ouvrir():
    t = Testeur('mesfilms-glisser.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
    t.doModal()
    del t
