# Mes Films — extension Kodi

**La mémoire de votre vidéothèque.** Mes Films retient ce que vous avez vu, ce que vous
voulez voir, et connaît vos films mieux que vous : sagas, univers partagés, et même les
scènes cachées après le générique.

*In French — this Kodi add-on remembers watched movies, keeps a watch-later notebook,
builds saga/universe collections (with “missing movie” cards from TMDB), and detects
end credits to offer the next movie of the saga. English translation included
(strings in 10 languages). See the English summary at the bottom.*

## Ce que fait l'extension

### Vos films, suivis
- **Historique** : chaque visionnage est noté (quand, combien de fois, vu en entier ou
  arrêté à la minute près), avec reprise là où vous vous étiez arrêté.
- **Notes, commentaires et catégories à vous** : une note sur 10, un commentaire libre,
  et vos propres catégories (« soirée frissons », « à montrer aux enfants »…).
- **Films à voir** : un carnet pour les « celui-là a l'air bien, mais pas ce soir » —
  clic droit sur n'importe quel film, retiré tout seul une fois le film vu.

### La recherche intelligente
- Tapez un thème (« feu », « requin », « braquage »), un titre, un **acteur**, un
  réalisateur, un genre ou un mot de résumé : les suggestions arrivent en tapant,
  classées par force (dans le titre, votre commentaire, le thème, ou seulement le résumé),
  avec les séries à part et des propositions « dans le même esprit ».
- Vos commentaires et catégories comptent comme des indices de premier rang.
- **Tri d'un thème** : remontez vos préférés en tête d'un thème, retirez les intrus —
  l'extension s'en souvient.

### Fins de films : sagas, univers, scènes cachées
- **Sagas et univers** : les sagas de votre vidéothèque regroupées proprement, et les
  univers partagés (le MCU, Alien + Predator, Conjuring…) créés et tenus à jour tout seuls.
- **Les films qui manquent** : une fiche grisée au bandeau « MANQUANT » (traduit dans
  votre langue), jaquette et résumé pris sur TMDB, pour chaque film absent d'un univers.
- **Générique de fin détecté** (analyse de la lumière de la vidéo + chapitres du
  fichier) : au générique, une fenêtre propose le film suivant de la saga — jaquette à
  l'appui — ou l'ajout à « Films à voir ». Jamais de lancement forcé pour un film.
- **Scènes cachées** : l'extension sait s'il reste une scène après le générique,
  affiche le compte à rebours et vous laisse passer le générique ou rester jusqu'au bout.

### Les séries, en mode canapé
- **Épisode suivant enchaîné** (et saison suivante), avec fenêtre de fin d'épisode
  et compte à rebours réglable.
- **Scan du son** : l'extension écoute vos épisodes et trouve toute seule l'intro et le
  générique de chaque série — bouton **« Passer l'intro »** (une fois, toujours, ou par
  saison), réglage fin par série si besoin.
- **Minuterie de sommeil** : « Bonne nuit » après 1, 2, 3 épisodes ou 30 min, 1 h, 2 h.
- **PC + Raspberry Pi** : les résultats du scan se partagent par un dossier commun
  (NAS) — le Pi du salon profite du travail fait par le PC.

### Un accueil à votre main (avec l'habillage compagnon « Estuary Perso »)
- **Organiser mon accueil** : choisissez, montez, descendez, remplacez ou videz les
  lignes de l'accueil (films en cours, ajoutés récemment, non vus, aléatoires, mieux
  notés, historique, genres, sagas, univers, films à voir…), les cases de catégories
  et le menu de gauche — sans toucher un fichier.
- **Molette intelligente** : la molette de la souris suit la direction de la ligne
  (gauche-droite sur l'accueil), débrayable d'un clic.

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
