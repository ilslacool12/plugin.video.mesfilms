# Mes Films — extension Kodi

**La mémoire de votre vidéothèque.** Mes Films retient ce que vous avez vu, ce que vous
voulez voir, et connaît vos films mieux que vous : sagas, univers partagés, et même les
scènes cachées après le générique.

*In French — this Kodi add-on remembers watched movies, keeps a watch-later notebook,
builds saga/universe collections (with “missing movie” cards from TMDB), and detects
end credits to offer the next movie of the saga. English translation included
(strings in 10 languages). See the English summary at the bottom.*

## Ce que fait l'extension

- **Historique** : chaque film vu est noté (quand, combien de fois), avec reprise
  là où vous vous étiez arrêté.
- **Films à voir** : un carnet pour les « celui-là a l'air bien, mais pas ce soir » —
  clic droit sur n'importe quel film, retiré tout seul une fois le film vu.
- **Sagas et univers** : les sagas de votre vidéothèque, regroupées proprement, et les
  univers partagés (le MCU, Alien + Predator, Conjuring…) créés automatiquement.
- **Les films qui manquent** : si votre univers Conjuring n'a pas « La Dame Blanche »,
  une fiche grisée vous le dit — jaquette et résumé récupérés sur TMDB, avec un
  bandeau « MANQUANT » traduit dans votre langue.
- **Fin de film intelligente** : l'extension repère le générique de fin (analyse de la
  lumière de la vidéo + chapitres du fichier) et vous propose alors le film suivant de
  la saga — jaquette à l'appui — ou d'ajouter à « Films à voir ». Elle sait aussi
  s'il y a une scène cachée après le générique et vous laisse jusqu'au bout.
- **Recherche intelligente** : tapez un thème, un mot-clé, un genre, un réalisateur,
  un bout de titre ou d'année — la recherche fouille aussi les résumés et vos propres
  commentaires et catégories, avec suggestions immédiates (liste préparée à l'avance).
- **Tableau de bord** : notes personnelles sur chaque film, catégories à soi, et un
  accueil qui se range comme on veut (avec l'habillage compagnon « Estuary Perso »).

## Installation

1. Kodi 21 (Omega) ou plus récent.
2. Installer le zip de l'extension : dossier [versions](versions/) (ou page
   Releases) → le `plugin.video.mesfilms-X.Y.Z.zip` le plus récent → dans Kodi :
   Paramètres > Extensions > Installer depuis un fichier zip.
3. **ffmpeg** est nécessaire pour la détection du générique de fin (c'est l'outil
   libre de référence pour lire les vidéos ; l'extension ne fait que le lancer).
   Sous Windows, une seule commande dans l'invite de commandes : `winget install ffmpeg`
   — sous Linux/LibreELEC il est en général déjà là.

Sans ffmpeg, tout le reste fonctionne ; seules la détection du générique et les
jaquettes composées « MANQUANT » se mettent en attente.

## Vie privée

Tout reste chez vous : l'historique et les carnets sont des fichiers locaux dans le
profil Kodi. Les seules requêtes réseau vont vers TMDB (jaquettes et résumés des
films manquants).

Ce produit utilise l'API TMDB sans être approuvé ni certifié par TMDB.

## Historique des versions

Chaque version livrée depuis le premier jour est là : un commit daté par version
dans l'historique git, et son zip installable dans le dossier [versions](versions/).
Le détail de ce qui a changé est dans [CHANGELOG.md](CHANGELOG.md).

## Licence

GPL-2.0 ou ultérieure (voir [LICENSE](LICENSE)). Développé par ilslacool12,
avec l'aide de Claude (Anthropic).

---

## English summary

Mes Films (“My Movies”) is a French-first Kodi 21 add-on (UI strings translated into
10 languages) that: tracks watched movies with resume points; keeps a right-click
“watch later” notebook; auto-builds saga and shared-universe collections and shows
greyed-out “MISSING” cards (TMDB artwork + localized banner) for movies you don't own;
detects end credits (video luminance analysis via ffmpeg + file chapters) to offer the
next movie of the saga, and knows whether a post-credits scene is worth staying for.
Everything is stored locally; the only network calls are to TMDB.
This product uses the TMDB API but is not endorsed or certified by TMDB.
