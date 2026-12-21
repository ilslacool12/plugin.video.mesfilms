# Journal des versions

Les débuts (0.2 à 1.0, fin novembre 2026) : construction de la base — historique des
films vus avec reprise, notes et recherche, tableau de bord, catégories de l'accueil,
synchronisation PC ↔ Raspberry Pi par dossier partagé. Le détail exact de chaque
version est dans l'historique git (onglet Tags).

## 1.x (décembre 2026)

- **1.0.0 — 1.1.1** : scan des fins d'épisodes et de films ; quand l'analyse ne sait
  pas, elle le dit (pas de fausse réponse).
- **1.2.0 — 1.3.3** : détection du générique de fin par analyse de la lumière de la
  vidéo (courbes enregistrées pour régler sur de vrais films) ; fenêtre « film
  suivant » avec jaquette ; carnet « Films à voir » (clic droit, retrait automatique
  une fois vu) ; les univers partagés du catalogue se créent tout seuls.
- **1.4.0** : les chapitres du fichier vidéo aident la détection (un chapitre nommé
  « générique » fait foi).
- **1.5.0 — 1.5.1** : page des films au générique introuvable (banc d'essai) ;
  « Films à voir » plaçable partout (lignes d'accueil, catégories, menu) ; molette
  de la souris rendue au défilement des lignes de l'accueil.
- **1.6.0 — 1.6.1** : sagas et univers séparés (ligne et case « Univers » à part) ;
  fiches grisées pour les films manquants d'un univers.
- **1.7.0 — 1.7.2** : jaquettes et résumés des films manquants récupérés sur TMDB
  (carnet local, pages toujours rapides) ; les univers suivent la vidéothèque
  (nouveaux films insérés, retraits respectés).
- **1.8.8** : les fiches « MANQUANT » déjà connues rattrapent leur date de sortie
  (sans elle, elles se rangeaient en tête de leur année).
- **1.8.7** : la page d'un univers range elle-même présents et MANQUANTS par date
  de sortie (le tri « Date » de Kodi trie par date d'ajout, sans sens pour un absent).
- **1.8.6** : les fiches « MANQUANT » d'un univers se rangent à leur vraie place
  (par date de sortie), plus en queue de liste.
- **1.8.5** : depuis une fiche ouverte dans Mes Films, le bouton « Saga » mène à la
  vraie saga (il ouvrait une page vide) ; la page Sagas retrouve ses sagas.
- **1.8.4** : un film ajouté à la vidéothèque entre dans son univers en quelques
  secondes (avant : jusqu'à une heure d'attente).
- **1.8.0 — 1.8.3** : bandeau « MANQUANT » composé sur la jaquette (traduit, voile
  blanc) ; navigation des tuiles corrigée (retour à la bonne page) ; enquête et
  correction du bouton « Options » invisible (défaut d'animation d'Estuary,
  contourné dans l'habillage compagnon).
