# -*- coding: utf-8 -*-
"""La fenêtre « Film suivant » (mesfilms-film.xml), ouverte par le service pendant le générique
d'un film (21/12/2026, dessin validé). Jaquette + trois boutons, rien ne se lance tout seul.

Comme fenetre_suite : elle n'exécute rien, elle note le bouton choisi dans self.clic.
"""
import xbmcgui

import coeur

SORTIES = (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK)
ACTION_MOUSE_MOVE = 107
CLICS = {21: 'maintenant', 22: 'a_voir', 23: 'rien'}


class FenetreFilm(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.clic = None

    def remplir(self, infos, affiche):
        infos = infos or {}
        self.setProperty('mf_entete', coeur.L(32318))
        self.setProperty('mf_titre', infos.get('titre', ''))
        self.setProperty('mf_serie', infos.get('serie', ''))
        self.setProperty('mf_affiche', affiche or '')
        self.setProperty('mf_bouton1', coeur.L(32201))
        self.setProperty('mf_bouton2', coeur.L(32311))
        self.setProperty('mf_bouton3', coeur.L(32312))

    def onAction(self, action):
        if action.getId() == ACTION_MOUSE_MOVE:
            return
        if action.getId() in SORTIES:
            self.clic = 'rien'

    def onClick(self, control_id):
        self.clic = CLICS.get(control_id)


def nouvelle():
    return FenetreFilm('mesfilms-film.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
