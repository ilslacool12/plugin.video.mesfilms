# -*- coding: utf-8 -*-
"""La fenêtre « Épisode suivant » / « Bonne nuit » (mesfilms-suivant.xml), ouverte par le service.

Elle ne décide rien : elle affiche ce que suite.Suite lui dit et note le bouton choisi dans
self.clic ; le service le lit à la seconde suivante.
  mode suivant : [Regarder maintenant] [Arrêter]
  mode nuit    : [Bonne nuit]          [Encore un épisode]
Retour (Échap) = Arrêter en mode suivant, Bonne nuit en mode nuit.
"""
import xbmcgui

import coeur

SORTIES = (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK)
ACTION_MOUSE_MOVE = 107
CLICS = {'suivant': {21: 'maintenant', 22: 'arreter'}, 'nuit': {21: 'bonne_nuit', 22: 'encore'},
         'scene': {21: 'passer_generique', 22: 'rester'}}
TEXTES_MINUTERIE = {'e1': 'après 1 épisode', 'e2': 'après 2 épisodes', 'e3': 'après 3 épisodes',
                    'm30': 'après 30 min', 'm60': 'après 1 h', 'm120': 'après 2 h'}


class Fenetre(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.clic = None

    def remplir(self, genre, infos, minuterie, dernier):
        self.genre = genre
        self.setProperty('mf_genre', genre)
        infos = infos or {}
        self.setProperty('mf_titre', infos.get('titre', ''))
        self.setProperty('mf_serie', infos.get('serie', ''))
        if genre == 'nuit':
            self.setProperty('mf_entete', 'Bonne nuit')
            self.setProperty('mf_minuterie', 'Minuterie atteinte (%s) : la série s\'arrête après cet épisode.'
                             % TEXTES_MINUTERIE.get(minuterie, ''))
            self.setProperty('mf_bouton1', 'Bonne nuit')
            self.setProperty('mf_bouton2', 'Encore un épisode')
            return
        if genre == 'scene':
            self.setProperty('mf_entete', 'Générique de fin')
            self.setProperty('mf_minuterie', '')
            self.setProperty('mf_bouton1', 'Passer le générique')
            self.setProperty('mf_bouton2', 'Rester')
            return
        if infos.get('saison_change'):
            self.setProperty('mf_entete', 'Saison %d terminée · la saison %d commence'
                             % (infos['saison_finie'], infos['saison_suivante']))
        else:
            self.setProperty('mf_entete', 'Épisode suivant')
        self.setProperty('mf_minuterie', 'Minuterie : dernier épisode avant l\'arrêt' if dernier else '')
        self.setProperty('mf_bouton1', 'Regarder maintenant')
        self.setProperty('mf_bouton2', 'Arrêter')

    def compter(self, reste, total):
        self.setProperty('mf_reste', str(reste))
        fait = int(round(100.0 * (total - reste) / total / 5)) * 5
        self.setProperty('mf_roue', str(max(0, min(100, fait))))

    def onAction(self, action):
        if action.getId() == ACTION_MOUSE_MOVE:
            return
        if action.getId() in SORTIES:
            genre = getattr(self, 'genre', 'suivant')
            self.clic = {'suivant': 'arreter', 'nuit': 'bonne_nuit', 'scene': 'rester'}.get(genre, 'arreter')

    def onClick(self, control_id):
        self.clic = CLICS.get(getattr(self, 'genre', 'suivant'), {}).get(control_id)


def nouvelle():
    return Fenetre('mesfilms-suivant.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
