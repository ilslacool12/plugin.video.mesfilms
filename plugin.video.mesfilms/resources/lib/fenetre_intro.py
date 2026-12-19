# -*- coding: utf-8 -*-
"""La fenêtre de l'intro (mesfilms-intro.xml), ouverte par le service. Elle ne décide rien :
elle note le bouton choisi dans self.clic, le service le lit à la seconde suivante.
  mode demande : 31 Passer l'intro / 32 Toujours la passer pour <série> / 33 Garder l'intro pour la saison N
  mode passee  : 41 Revenir (5)
Retour (Échap) : ferme sans rien choisir (on redemandera à l'épisode suivant)."""
import xbmcgui

import coeur

SORTIES = (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK)
ACTION_MOUSE_MOVE = 107
CLICS = {31: 'une_fois', 32: 'toujours', 33: 'saison', 41: 'revenir'}


class Fenetre(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.clic = None

    def demander(self, serie, saison):
        self.mode = 'demande'
        self.setProperty('mf_mode', 'demande')
        self.setProperty('mf_entete', 'Intro de %s' % serie)
        self.setProperty('mf_bouton2', 'Toujours la passer pour %s' % serie)
        self.setProperty('mf_bouton3', 'Garder l\'intro pour la saison %d' % saison)

    def passee(self, secondes):
        self.mode = 'passee'
        self.setProperty('mf_mode', 'passee')
        self.compter(secondes)
        try:
            self.setFocusId(41)
        except Exception:
            pass

    def compter(self, secondes):
        self.setProperty('mf_revenir', 'Revenir (%d)' % secondes)

    def reste(self, pourcent):
        try:
            self.getControl(30).setPercent(max(0, min(100, pourcent)))
        except Exception:
            pass

    def onAction(self, action):
        if action.getId() == ACTION_MOUSE_MOVE:
            return
        if action.getId() in SORTIES:
            self.clic = 'fermer'

    def onClick(self, control_id):
        self.clic = CLICS.get(control_id)


def nouvelle():
    return Fenetre('mesfilms-intro.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
