# -*- coding: utf-8 -*-
"""Dictionnaire de themes pour la recherche de Mes Films.

Un mot tape (cle, en minuscules sans accents) est elargi a tous ses « cousins » :
  - des racines francaises : cherchees au debut des mots du titre et du resume
    (« incendi » trouve incendie, incendies, incendiaire) ;
  - des mots-cles anglais du site de films (TMDb), ranges par Kodi dans les « tags ».
Les mots anglais ne s'affichent jamais : ils servent seulement a trouver.

Pour ajouter un theme : une ligne de plus, cle -> liste de mots. Les cles sont aussi
cherchees telles quelles, donc un mot absent du dictionnaire fonctionne quand meme.
"""

THEMES = {
    # --- feu, catastrophes, secours
    # 28/11 : mesure sur la bibliotheque de jeje (130 films pour « feu ») -> « brul » retire
    # (« Terre brulee », « creme brulee »...) ; mots-cles anglais = ceux vraiment presents chez lui.
    'feu': ['feu', 'incendi', 'flamme', 'pompier', 'brasier', 'pyromane',
            'fire', 'firefighter', 'firefighting', 'firemen', 'fire brigade', 'fire department', 'fire station', 'fire chief',
            'arson', 'arsonist', 'arson investigation', 'arson investigator', 'house fire', 'forest fire', 'wildfire',
            'firestorm', 'burning building', 'trapped in burning building', 'smoke jumpers', 'inferno', 'blaze'],
    'flamme': ['flamme', 'feu', 'incendi', 'brasier', 'fire', 'flame', 'house fire', 'forest fire', 'wildfire',
               'firestorm', 'burning building', 'trapped in burning building', 'inferno', 'blaze'],
    'incendie': ['incendi', 'feu', 'flamme', 'pompier', 'pyromane', 'fire', 'arson', 'arsonist', 'wildfire', 'forest fire',
                 'house fire', 'firefighter', 'firefighting', 'firestorm', 'burning building', 'trapped in burning building', 'blaze'],
    'pompier': ['pompier', 'caserne', 'incendi', 'secouris',
                'firefighter', 'firefighting', 'firemen', 'fire brigade', 'fire department', 'fire station', 'fire chief', 'smoke jumpers'],
    'catastrophe': ['catastroph', 'seisme', 'tremblement', 'tsunami', 'ouragan', 'tornade', 'eruption', 'volcan',
                    'disaster', 'earthquake', 'tsunami', 'hurricane', 'tornado', 'volcano', 'natural disaster'],
    'secours': ['secour', 'sauvet', 'urgence', 'ambulanc', 'rescue', 'paramedic', 'emergency'],
    'hopital': ['hopital', 'medecin', 'chirurgi', 'infirmi', 'urgence',
                'hospital', 'doctor', 'surgeon', 'nurse', 'medical'],
    # --- eau, mer, nature
    'eau': ['eau', 'mer', 'ocean', 'naufrag', 'noyad', 'inondation', 'riviere',
            'water', 'sea', 'ocean', 'shipwreck', 'flood', 'river', 'drowning'],
    'mer': ['mer', 'ocean', 'bateau', 'navire', 'marin', 'plage', 'ile',
            'sea', 'ocean', 'ship', 'boat', 'sailor', 'island', 'beach'],
    'bateau': ['bateau', 'navire', 'voilier', 'paquebot', 'sous-marin', 'equipage',
               'ship', 'boat', 'sailing', 'submarine', 'sailor', 'navy'],
    'requin': ['requin', 'shark', 'great white shark'],
    'montagne': ['montagne', 'alpinis', 'everest', 'sommet', 'escalade', 'avalanche',
                 'mountain', 'mountaineering', 'climbing', 'everest', 'avalanche'],
    'animal': ['animal', 'animaux', 'chien', 'chat', 'cheval', 'loup', 'ours',
               'animal', 'dog', 'cat', 'horse', 'wolf', 'bear'],
    'chien': ['chien', 'dog', 'puppy'],
    'cheval': ['cheval', 'chevaux', 'horse', 'horse riding'],
    'dinosaure': ['dinosaur', 'jurassi', 'dinosaur', 'prehistoric'],
    'jungle': ['jungle', 'foret', 'amazon', 'jungle', 'rainforest'],
    'desert': ['desert', 'sahara', 'desert'],
    'neige': ['neige', 'hiver', 'glace', 'froid', 'snow', 'winter', 'ice', 'arctic'],
    # --- aviation, espace, transports
    'avion': ['avion', 'pilote', 'aviation', 'vol ', 'aeroport', 'crash',
              'airplane', 'plane', 'pilot', 'aviation', 'plane crash', 'airport', 'fighter pilot'],
    'aviation': ['avion', 'pilote', 'aviation', 'airplane', 'pilot', 'aviation', 'fighter pilot'],
    'parachute': ['parachut', 'chute libre', 'skydiving', 'parachute'],
    'espace': ['espace', 'spatial', 'astronaute', 'planete', 'galaxi', 'vaisseau', 'lune', 'mars',
               'space', 'outer space', 'astronaut', 'spaceship', 'planet', 'space travel', 'moon', 'mars'],
    'extraterrestre': ['extraterrestre', 'alien', 'ovni', 'invasion',
                       'alien', 'extraterrestrial', 'ufo', 'alien invasion', 'first contact'],
    'voiture': ['voiture', 'course', 'pilote', 'automobile', 'poursuite',
                'car', 'car race', 'racing', 'car chase', 'race car driver'],
    'moto': ['moto', 'motard', 'motorcycle', 'biker'],
    'train': ['train', 'railway', 'train'],
    # --- guerre, armes, histoire
    'guerre': ['guerre', 'soldat', 'bataille', 'armee', 'front', 'militaire',
               'war', 'soldier', 'battle', 'army', 'military', 'world war ii', 'world war i', 'vietnam war'],
    'soldat': ['soldat', 'militaire', 'armee', 'commando', 'soldier', 'military', 'army', 'special forces'],
    'nazi': ['nazi', 'hitler', 'resistance', 'occupation', 'nazi', 'world war ii', 'holocaust', 'gestapo'],
    'vietnam': ['vietnam', 'vietnam war', 'vietnam veteran'],
    'samourai': ['samoura', 'japon', 'samurai', 'feudal japan', 'ninja'],
    'chevalier': ['chevalier', 'moyen age', 'medieval', 'chateau', 'knight', 'medieval', 'middle ages', 'castle'],
    'pirate': ['pirate', 'corsaire', 'tresor', 'pirate', 'treasure'],
    'western': ['western', 'cowboy', 'shérif', 'sherif', 'far west', 'indien', 'western', 'cowboy', 'sheriff',
                'wild west', 'native american', 'frontier', 'gunslinger'],
    'indien': ['indien', 'amerindien', 'tribu', 'native american', 'tribe', 'frontier', 'mohican', 'sioux', 'cherokee'],
    'antiquite': ['romain', 'empereur', 'gladiateur', 'egypte', 'pharaon', 'grece',
                  'ancient rome', 'gladiator', 'roman empire', 'ancient egypt', 'ancient greece'],
    'histoire': ['histori', 'epoque', 'siecle', 'roi ', 'reine', 'historical', 'period drama', 'biography',
                 'based on true story', 'king', 'queen'],
    'vrai': ['histoire vraie', 'faits reels', 'inspire de', 'based on true story', 'true story', 'biography', 'biopic'],
    # --- crime, police, espionnage
    'police': ['polic', 'flic', 'inspecteur', 'commissaire', 'enquet', 'detective',
               'police', 'cop', 'detective', 'investigation', 'police officer'],
    'enquete': ['enquet', 'meurtre', 'detective', 'mystere', 'investigation', 'murder', 'detective', 'mystery'],
    'braquage': ['braquage', 'casse', 'cambriol', 'vol ', 'heist', 'bank robbery', 'robbery', 'thief'],
    'mafia': ['mafia', 'gang', 'parrain', 'cartel', 'mafia', 'gangster', 'organized crime', 'mob', 'cartel'],
    'prison': ['prison', 'evasion', 'detenu', 'penitencier', 'prison', 'prison escape', 'inmate', 'escape'],
    'drogue': ['drogue', 'trafic', 'cartel', 'drug', 'drug dealer', 'cocaine', 'drug cartel'],
    'espion': ['espion', 'agent secret', 'cia', 'kgb', 'spy', 'secret agent', 'espionage', 'cia', 'mi6'],
    'tueur': ['tueur', 'assassin', 'serial', 'hitman', 'assassin', 'serial killer', 'contract killer'],
    'vengeance': ['vengeance', 'venger', 'revenge', 'vengeance'],
    'avocat': ['avocat', 'proces', 'tribunal', 'lawyer', 'trial', 'courtroom', 'courtroom drama'],
    # --- peur, fantastique, sf
    'horreur': ['horreur', 'epouvante', 'terreur', 'horror', 'slasher', 'haunted', 'gore'],
    'fantome': ['fantome', 'hante', 'esprit', 'ghost', 'haunted house', 'haunting', 'possession'],
    'vampire': ['vampire', 'dracula', 'vampire'],
    'zombie': ['zombie', 'mort-vivant', 'morts-vivants', 'zombie', 'zombie apocalypse', 'undead'],
    'loup-garou': ['loup-garou', 'werewolf'],
    'demon': ['demon', 'diable', 'exorcis', 'demon', 'devil', 'exorcism', 'satan'],
    'sorciere': ['sorci', 'magie', 'magicien', 'witch', 'witchcraft', 'wizard', 'magic'],
    'magie': ['magie', 'magicien', 'sorci', 'magic', 'wizard', 'magician', 'illusionist'],
    'dragon': ['dragon', 'dragon'],
    'robot': ['robot', 'androide', 'intelligence artificielle', 'cyborg',
              'robot', 'android', 'artificial intelligence', 'cyborg'],
    'futur': ['futur', 'dystopi', 'apocalyp', 'future', 'dystopia', 'post-apocalyptic future', 'apocalypse'],
    'apocalypse': ['apocalyp', 'fin du monde', 'survivant', 'apocalypse', 'end of the world', 'post-apocalyptic future', 'survival'],
    'temps': ['voyage dans le temps', 'passe', 'futur', 'time travel', 'time loop', 'time machine'],
    'virus': ['virus', 'epidemie', 'pandemie', 'contamin', 'virus', 'epidemic', 'pandemic', 'outbreak'],
    'super-heros': ['super-heros', 'super heros', 'pouvoir', 'superhero', 'super power', 'marvel cinematic universe (mcu)', 'dc extended universe (dceu)'],
    'monstre': ['monstre', 'creature', 'monster', 'creature', 'kaiju', 'giant monster'],
    # --- sentiments, vie
    'amour': ['amour', 'amoureu', 'romance', 'couple', 'mariage', 'love', 'romance', 'wedding', 'love affair'],
    'mariage': ['mariage', 'noce', 'wedding', 'marriage'],
    'famille': ['famille', 'pere', 'mere', 'fils', 'fille', 'frere', 'soeur',
                'family', 'father', 'mother', 'son', 'daughter', 'siblings', 'family relationships'],
    'enfant': ['enfant', 'gamin', 'garcon', 'fillette', 'child', 'kid', 'children', 'boy', 'girl'],
    'amitie': ['amitie', 'ami', 'copain', 'friendship', 'best friend', 'buddy'],
    'noel': ['noel', 'christmas', 'santa claus'],
    'ecole': ['ecole', 'lycee', 'college', 'universite', 'eleve', 'professeur',
              'school', 'high school', 'college', 'teacher', 'student'],
    'sport': ['sport', 'match', 'equipe', 'champion', 'sports', 'team', 'competition'],
    'boxe': ['boxe', 'boxeur', 'combat', 'boxing', 'boxer', 'fight'],
    'football': ['football', 'foot ', 'soccer', 'football'],
    'musique': ['musique', 'musicien', 'chanteur', 'groupe', 'concert', 'rock',
                'music', 'musician', 'singer', 'band', 'concert', 'musical'],
    'danse': ['danse', 'danseu', 'dance', 'dancing', 'ballet'],
    'cuisine': ['cuisin', 'chef', 'restaurant', 'cooking', 'chef', 'restaurant', 'food'],
    'voyage': ['voyage', 'road trip', 'periple', 'road trip', 'journey', 'travel'],
    'survie': ['survi', 'naufrag', 'perdu', 'survival', 'stranded', 'survivor'],
    'handicap': ['handicap', 'aveugle', 'sourd', 'fauteuil', 'disability', 'blind', 'deaf', 'wheelchair'],
    'maladie': ['maladie', 'cancer', 'mourant', 'illness', 'cancer', 'terminal illness', 'disease'],
    # --- tons
    'comedie': ['comedi', 'drole', 'humour', 'comedy', 'parody', 'spoof'],
    'drole': ['comedi', 'drole', 'humour', 'comedy', 'parody'],
    'action': ['action', 'explosion', 'fusillade', 'action hero', 'shootout', 'explosion'],
    'suspense': ['suspense', 'thriller', 'suspense', 'thriller', 'tension'],
}



# Mots de la MEME FAMILLE : le tri que tu fais sur l'un vaut pour les autres
# (trier « feu » trie aussi « flamme » et « incendie »). Mot absent : il est sa propre famille.
FAMILLES = {
    'feu': 'feu', 'feux': 'feu', 'flamme': 'feu', 'flammes': 'feu', 'incendie': 'feu', 'incendies': 'feu',
}


# Mots ANGLAIS : ils ne servent qu'a comparer les mots-cles du site de films (TMDb), jamais le
# titre, le resume ou ton commentaire. Mesure du 28/11 sur ta bibliotheque : « son » (anglais : fils)
# trouvait 1937 resumes francais, « car » 85, « fire » trouvait « firent ».
# Les mots qui existent dans les deux langues (police, prison, dragon...) ne sont PAS dans cette liste.
ANGLAIS = set(['action hero', 'airplane', 'airport', 'alien invasion', 'ancient egypt', 'ancient greece', 'ancient rome', 'android', 'arctic', 'army', 'arson', 'arson investigation', 'arson investigator', 'arsonist', 'astronaut', 'bank robbery', 'based on true story', 'battle', 'beach', 'bear', 'best friend', 'biker', 'biography', 'blaze', 'blind', 'boat', 'boxer', 'boxing', 'boy', 'buddy', 'burning', 'burning building', 'car', 'car chase', 'car race', 'castle', 'cat', 'chef', 'child', 'children', 'christmas', 'climbing', 'cocaine', 'college', 'comedy', 'contract killer', 'cooking', 'cop', 'courtroom', 'courtroom drama', 'dance', 'dancing', 'daughter', 'dc extended universe (dceu)', 'deaf', 'devil', 'disability', 'disaster', 'disease', 'doctor', 'dog', 'drowning', 'drug', 'drug cartel', 'drug dealer', 'dystopia', 'earthquake', 'emergency', 'end of the world', 'epidemic', 'escape', 'espionage', 'exorcism', 'extraterrestrial', 'family', 'family relationships', 'far west', 'father', 'feudal japan', 'fight', 'fighter pilot', 'fire', 'fire brigade', 'fire chief', 'fire department', 'fire station', 'firefighter', 'firefighting', 'firemen', 'firestorm', 'first contact', 'flame', 'flood', 'food', 'forest fire', 'friendship', 'frontier', 'future', 'ghost', 'giant monster', 'girl', 'gladiator', 'gore', 'great white shark', 'gunslinger', 'haunted', 'haunted house', 'haunting', 'heist', 'high school', 'historical', 'hitman', 'holocaust', 'horror', 'horse', 'horse riding', 'hospital', 'house fire', 'hurricane', 'ice', 'illness', 'illusionist', 'inferno', 'inmate', 'investigation', 'island', 'journey', 'kid', 'king', 'knight', 'lawyer', 'love', 'love affair', 'magic', 'magician', 'marriage', 'marvel cinematic universe (mcu)', 'military', 'mob', 'monster', 'moon', 'mother', 'motorcycle', 'mountain', 'mountaineering', 'murder', 'music', 'musical', 'musician', 'mystery', 'native american', 'natural disaster', 'navy', 'nurse', 'organized crime', 'outbreak', 'outer space', 'pandemic', 'paramedic', 'parody', 'period drama', 'pilot', 'plane', 'plane crash', 'planet', 'police officer', 'possession', 'post-apocalyptic future', 'prehistoric', 'prison escape', 'puppy', 'queen', 'race car driver', 'racing', 'railway', 'rainforest', 'rescue', 'revenge', 'river', 'road trip', 'robbery', 'roman empire', 'sailing', 'sailor', 'samurai', 'santa claus', 'school', 'sea', 'secret agent', 'serial killer', 'shark', 'sheriff', 'ship', 'shipwreck', 'shootout', 'siblings', 'singer', 'skydiving', 'slasher', 'smoke jumpers', 'snow', 'soccer', 'soldier', 'son', 'space', 'space travel', 'spaceship', 'special forces', 'spoof', 'sports', 'spy', 'stranded', 'student', 'submarine', 'super power', 'superhero', 'surgeon', 'survival', 'survivor', 'teacher', 'terminal illness', 'thief', 'time loop', 'time machine', 'time travel', 'tornado', 'trapped in burning building', 'travel', 'treasure', 'trial', 'tribe', 'ufo', 'undead', 'vietnam veteran', 'vietnam war', 'volcano', 'war', 'water', 'wedding', 'werewolf', 'wheelchair', 'wild west', 'wildfire', 'winter', 'witch', 'witchcraft', 'wizard', 'wolf', 'world war i', 'world war ii', 'zombie apocalypse'])
