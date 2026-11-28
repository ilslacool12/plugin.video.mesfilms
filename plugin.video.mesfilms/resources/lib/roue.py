# -*- coding: utf-8 -*-
"""La roue d'avancement (28/11/2026, demande de jeje : « une roue qui se remplit en % »).

Une petite fenetre par-dessus l'accueil : l'anneau bleu se remplit, le % au centre, une phrase
dessous qui dit ce qu'on fait, et une comete qui tourne sans arret pour montrer que ca vit meme
quand on attend Kodi. Dessin : dessiner_roue.py (21 images roue_0 a roue_100 + roue_comete).

Si la fenetre ne peut pas s'ouvrir (habillage different...), on retombe sur la barre de Kodi.
"""
import xbmcgui

import coeur


class _Fenetre(xbmcgui.WindowXMLDialog):
    pass


class Roue(object):
    def __init__(self, message=''):
        self.fenetre = None
        self.barre = None
        try:
            self.fenetre = _Fenetre('mesfilms-roue.xml', coeur.ADDON.getAddonInfo('path'), 'Default', '1080i')
            self.avancer(0, message)
            self.fenetre.show()
        except Exception as erreur:
            coeur.journal('roue impossible (%s) : barre de Kodi a la place' % erreur)
            self.fenetre = None
            self.barre = xbmcgui.DialogProgress()
            self.barre.create(coeur.NOM, message)

    def avancer(self, pourcent, message):
        pourcent = max(0, min(100, int(pourcent)))
        if self.fenetre is not None:
            self.fenetre.setProperty('mf_pct', str(pourcent))
            self.fenetre.setProperty('mf_pas', str(pourcent // 5 * 5))
            self.fenetre.setProperty('mf_msg', message)
        elif self.barre is not None:
            self.barre.update(pourcent, message)

    def fermer(self):
        if self.fenetre is not None:
            self.fenetre.close()
        elif self.barre is not None:
            self.barre.close()
