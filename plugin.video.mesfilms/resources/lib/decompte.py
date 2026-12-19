# -*- coding: utf-8 -*-
"""L'amorce de cinema avant de reprendre un film en cours.

Decompte 5-4-3-2-1 ; si personne ne touche a rien pendant ce temps, le film reprend.
Une touche (fleche, OK...) arrete le decompte : on choisit alors soi-meme.
Bouger la souris NE l'arrete PAS (demande de jeje, 28/11/2026 : on bouge forcement la main
en attendant) ; seul un clic sur un bouton compte.
Rend 'reprendre', 'recommencer', 'retirer' ou None (retour / echap).
"""
import threading

import xbmc
import xbmcgui

import coeur

BOUTONS = {21: 'reprendre', 22: 'recommencer', 23: 'retirer'}
SORTIES = (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK)
ACTION_MOUSE_MOVE = 107  # numero Kodi du mouvement de souris (forum Kodi, fil 220270)
SECONDES = 5


class Amorce(xbmcgui.WindowXMLDialog):
    def onInit(self):
        for cid, num in [(21, 32293), (22, 32294), (23, 32295)]:
            try:
                self.getControl(cid).setLabel(coeur.L(num))
            except Exception:
                pass
        self.choix = None
        self.touche = False
        f = self.film
        titre = f.get('title', '')
        if f.get('year'):
            titre += '  (%s)' % f['year']
        self.getControl(11).setLabel(titre)
        self.getControl(12).setImage((f.get('art') or {}).get('poster', ''))
        self.minutes = int(((f.get('resume') or {}).get('position') or 0) // 60)
        threading.Thread(target=self.decompter, daemon=True).start()

    def decompter(self):
        moniteur = xbmc.Monitor()
        for n in range(SECONDES, 0, -1):
            if self.touche or self.choix:
                return
            self.setProperty('mf_n', str(n))
            self.getControl(13).setLabel(coeur.L(32068) % (self.minutes, n))
            if moniteur.waitForAbort(1):
                return
        if not self.touche and not self.choix:
            self.choix = 'reprendre'
            self.close()

    def arreter_decompte(self):
        if not self.touche:
            self.touche = True
            self.setProperty('mf_n', '')
            self.getControl(13).setLabel(coeur.L(32069) % self.minutes)

    def onAction(self, action):
        if action.getId() == ACTION_MOUSE_MOVE:
            return  # la souris bouge : le decompte continue
        if action.getId() in SORTIES:
            self.touche = True
            self.close()
            return
        self.arreter_decompte()

    def onClick(self, control_id):
        if control_id in BOUTONS:
            self.choix = BOUTONS[control_id]
            self.close()


def ouvrir(movieid):
    film = coeur.un_film(movieid)
    if not film:
        return None
    fenetre = Amorce('mesfilms-decompte.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
    fenetre.film = film
    fenetre.doModal()
    choix = fenetre.choix
    del fenetre
    return choix
