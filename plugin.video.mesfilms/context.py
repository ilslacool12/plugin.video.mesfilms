# -*- coding: utf-8 -*-
"""Clic droit sur un film, n'importe où dans Kodi -> « Ma fiche (Mes Films) »."""
import os
import sys

import xbmc
import xbmcaddon
import xbmcvfs

sys.path.insert(0, os.path.join(
    xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'resources', 'lib'))
import coeur  # noqa: E402

if __name__ == '__main__':
    movieid = sys.listitem.getVideoInfoTag().getDbId()
    if movieid and movieid > 0:
        if coeur.ouvrir_fiche(movieid):
            xbmc.executebuiltin('Container.Refresh')
