# -*- coding: utf-8 -*-
"""Le clic droit « Ajouter aux films à voir » sur n'importe quel film de la vidéothèque
(21/12/2026). Déclaré dans addon.xml (point kodi.context.item), visible sur les films.
S'il y est déjà, on le retire - le même geste fait l'aller et le retour."""
import os
import sys

import xbmc
import xbmcgui

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resources', 'lib'))
import coeur  # noqa: E402


def principal():
    dbid = xbmc.getInfoLabel('ListItem.DBID')
    if not dbid.isdigit():
        return
    movieid = int(dbid)
    if coeur.dans_a_voir(coeur.charger(), movieid):
        coeur.retirer_a_voir(movieid)
        xbmcgui.Dialog().notification(coeur.NOM, coeur.L(32314))
    else:
        film = coeur.un_film(movieid) or {}
        coeur.ajouter_a_voir(movieid, film)
        xbmcgui.Dialog().notification(coeur.NOM, coeur.L(32313) % film.get('title', ''))


if __name__ == '__main__':
    principal()
