# Architecture

## Périmètre

```text
Navigateur → GitHub Pages (Next.js exporté)
     └────→ Render (FastAPI) → Neon (PostgreSQL)
Git content/ → validation → synchronisation transactionnelle → Neon
```

`apps/web/src/app/[slug]` est généré au build pour chaque collection active de
`content/collections.json`. La date est un paramètre de recherche (`?date=2025-01-01`),
donc GitHub Pages sert la même page quelle que soit la date. Les données sont chargées
dans le navigateur ; le build ne contacte pas l'API. Next.js ajoute le `basePath` aux
liens et assets. Les requêtes API utilisent une URL absolue indépendante.

## Modèle

`DailyCollection` contient slug unique, nom, description, kind, locale, active et sort_order.
`DailyEntry` contient collection_id, publication_date, payload JSONB, created_at et updated_at.
La contrainte unique `(collection_id, publication_date)` garantit un contenu par jour et
collection et indexe les recherches par date et les archives.

Les kinds `word`, `quote`, `riddle`, `method` sont enregistrés dans `collections/registry.py`.
Pydantic interdit les champs inconnus et les chaînes vides. Les réponses OpenAPI sont
des unions discriminées par `kind`. Le front reproduit cette union et rend le payload
via un switch exhaustif. Aucun HTML éditorial n'est injecté.

`method` contient `title`, `summary`, `steps`, `example` et les champs facultatifs
`pitfall` et `source`. Son renderer garde les étapes, l’exemple et le piège à éviter
dans des volets indépendants, initialement repliés. La migration `0003_method_kind`
étend la contrainte SQL sans modifier les publications existantes. La collection
d’organisation contient neuf méthodes, reprises aux dates approuvées du 5 au 31 décembre 2026 ; voir
[le contrat éditorial](content/organisation.md).

La collection est déclarée dans le manifeste éditorial. L'API la lit depuis la base après
synchronisation ; le front lit le manifeste au build pour ses routes et sa navigation.
Ajouter une collection exige donc une synchronisation et un build du front.

## Dates et absences

L'API calcule aujourd'hui avec `zoneinfo` et `APP_TIMEZONE=Europe/Paris`, y compris en heure
d'été. Les publications utilisent des dates SQL exactes. L'historique prend les dates
strictement antérieures à `before`, par défaut aujourd'hui, dans l'ordre décroissant.
Une date future peut être consultée explicitement : ce jalon ne gère pas d'embargo éditorial.

Une publication absente renvoie 404 ; l'accueil indique `entry: null` pour cette collection.
Le front conserve l'accès aux archives. Les données sont rechargées à la navigation ou au
rechargement de page ; une page laissée ouverte n'est pas rafraîchie automatiquement à minuit.

## Contenu

`content/<slug>/<année>.json` contient `{publication_date, payload}`. Les plages `coverage`
du manifeste déclarent les périodes que l'équipe s'engage à remplir. La validation contrôle
les trous dans ces plages, les chevauchements, les dates hors couverture, les doublons,
les années de fichiers et les schémas de payload. Une démonstration peut ainsi couvrir trois
jours sans prétendre couvrir toute une année.

`sync-content` valide tout avant de se connecter, puis effectue une transaction d'upsert.
Les identifiants et dates de création restent stables ; `updated_at` change seulement si le
payload change. Aucune suppression : retirer une ligne JSON ne l'efface pas de la base.
Pour masquer une collection, garder sa déclaration avec `active: false`. Le kind d'une
collection existante est immuable ; un nouveau kind exige un nouveau slug.

Alembic gère uniquement le schéma. Le fichier historique words.json est converti en 365
entrées de 2025 sans changer les termes, définitions ou exemples. Streamlit et l'ancien
script d'ajout sont retirés ; leurs versions précédentes restent dans Git.

## Organisation API

- `api/routes/` : HTTP, paramètres et réponses.
- `services/` : règles de lecture, assemblage des réponses et erreurs d'absence.
- `repositories/` : requêtes SQLAlchemy.
- `models/` : tables ; `schemas/` : contrats HTTP ; `collections/` : schémas des payloads.
- `content.py` : validation, import et synchronisation, sans endpoints d'écriture.
- `feedback_report.py` : export agrégé des votes pour la préparation éditoriale.
- `duplicates.py` : comparaison des nouveaux lots à toutes les années et entre eux.

Les sessions sont courtes et le pool vérifie les connexions avant réutilisation. Les erreurs
SQL deviennent des 503 génériques sans exposer requêtes ni chaînes de connexion. `/health`
vérifie la connexion. Les migrations sont obligatoires avant le lancement du service.

## Avis et favoris

Chaque carte propose « J’aime » / « Je n’aime pas ». L’API accepte uniquement
`PUT /api/v1/collections/{slug}/entries/{date}/feedback` avec `{vote: "like"}`,
`{vote: "dislike"}` ou `{vote: null}` pour retirer le vote. Le lecteur est un UUID
aléatoire envoyé dans `X-Reader-Id`, conservé dans le `localStorage` du navigateur.
La base conserve son SHA-256 dans `entry_feedback`, avec une contrainte unique
par publication et lecteur. Les nouvelles tentatives sont idempotentes, un vote
remplace l’autre et les écritures ne modifient jamais le contenu éditorial.

`GET` sur le même endpoint restaure le vote. `GET /api/v1/feedback/favorites`
renvoie uniquement les cartes aimées par ce lecteur, par date décroissante,
avec `limit` (1 à 100, défaut 20) et `offset` (0 à 10000). Ces réponses utilisent
`Cache-Control: no-store`, sans cache de secours. Une carte préchargée inactive
ne charge aucun avis. L’interface n’annonce un enregistrement qu’après succès.
Les cartes désactivées et absentes renvoient 404 et sont exclues des favoris.

La route statique `/favorites/` montre les cartes aimées et permet de les retirer.
Sans compte, les favoris sont propres au navigateur et ne se transfèrent pas
automatiquement entre appareils. Effacer son stockage perd l’accès à cette identité.
Sans stockage disponible, l’identité ne dure que la session. Un UUID anonyme n’est
pas une authentification : il ne garantit pas une seule voix par personne et ne
doit pas protéger de données sensibles.

`make feedback-report COLLECTION=<slug>` lit la base configurée et écrit
`work/feedback/report.json` : payloads, dates et nombres de votes, sans identifiant.
Le skill éditorial consulte ce rapport avant de proposer les futurs contenus ;
il distingue absence de votes et export indisponible. Il n’y a pas de génération
automatique au clic, ni de modification du tirage des cartes déjà publiées.

`make check-duplicates COLLECTION=<slug> DRAFT=<lot.json>` compare les sujets
du lot à toutes les archives de même kind et langue, y compris les dates futures
déjà planifiées. Les doublons exacts bloquent ; les variantes numériques et
formulations proches demandent une revue éditoriale du sens et du mécanisme.
`add_entry.py` refuse aussi ces trois catégories avant toute écriture.
`make validate` conserve son contrôle des dates, payloads et couvertures ; il
ne réécrit pas les répétitions historiques existantes. L’audit des nouveaux lots
est distinct et obligatoire dans le skill, même pour un ajout annuel en masse.

## Vérification

Les tests couvrent les dates exactes, le passage d'année, Paris hiver/été, les archives,
les collections inconnues/inactives, CORS, les erreurs de base, les schémas, la couverture,
les doublons et l'idempotence. La CI teste aussi PostgreSQL 17 (JSONB, migrations et double
synchronisation). Les tests React couvrent les payloads et les erreurs/absences. Le build
est exécuté sous `/GPT-mot-du-jour-app` pour vérifier l'export en sous-répertoire.

## Découverte et cache navigateur

`GET /api/v1/collections/{slug}/discover?limit=12&exclude=YYYY-MM-DD` fournit
un lot aléatoire (1 à 20 éléments, 100 dates exclues maximum, paramètre répété).
La sélection porte sur une seule collection active et les publications jusqu’à
aujourd’hui inclus, calculé par l’API à Paris. Le hasard est appliqué en SQL ;
aucune date vide n’est tirée. Une collection épuisée renvoie un tableau vide.

Les collections `method` proposent à la place leur catalogue complet, y compris
les méthodes dont la mise en avant est planifiée à une date future. Le tirage
regroupe les rappels par titre et renvoie la première publication de chaque méthode
comme référence stable. Une date exclue retire aussi les autres rappels de cette
même méthode. La carte du jour et les archives gardent leurs dates exactes.
Le cache navigateur conserve également ce catalogue sans le filtrer par la date
du jour. La pile reconnaît une méthode par son titre pour éviter de présenter
successivement deux rappels identiques. « Recommencer » ouvre un nouveau parcours.

Les cartes proposent un balayage horizontal, des boutons et les flèches clavier
lorsque la carte a le focus. Retour permet de relire le parcours courant. Les 30
dernières dates vues par collection sont conservées sur cet appareil ; les dates
encore connues dans la session sont aussi exclues (jusqu’à 100 au total). Après
épuisement, « Recommencer » autorise explicitement leur réapparition. Les lots
chargés sont consommés localement et leurs publications peuvent être réutilisées
en cas de panne réseau après rechargement. Sans stockage disponible, la session continue de fonctionner.

Le cache `localStorage` est versionné, séparé par URL d’API et limité à 200
réponses/publications. Une publication datée est conservée sept jours. Au retour
sur l’accueil ou une collection, les dernières cartes enregistrées s’affichent
immédiatement avec leur date de publication et un message d’actualisation. Les
réponses « aujourd’hui » sont toujours revalidées en arrière-plan auprès du
serveur, sans déduire la date actuelle de l’horloge du navigateur. Une première
carte encore intacte est actualisée ; un parcours commencé reste en place.
Les archives se chargent indépendamment et ne bloquent pas la carte principale ;
leurs listes ont une fraîcheur de 60 secondes.
Une réponse expirée de moins de sept jours peut dépanner en cas de panne réseau
ou d’erreur serveur, avec un message explicite. Les erreurs 4xx ne sont pas
masquées. Les réponses « aujourd’hui » conservent la date fournie par l’API.
Une panne conserve les cartes déjà affichées avec une possibilité de réessayer ;
le retour de la connexion déclenche aussi une nouvelle tentative. Les données
persistées mal formées ou expirées sont ignorées.

`GET /api/v1/schedule` renvoie en un lot le jour courant de Paris et les sept
jours calendaires suivants (`days`, huit objets au format de `/today`). Une
collection sans publication pour une date est représentée avec `entry: null`.
Le navigateur enregistre ce lot séparément du cache de découverte, au montage,
au retour au premier plan ou à la reconnexion, avec une revalidation au plus
toutes les quinze minutes pour le même jour. Hors ligne, la date civile de
Paris sert à choisir une carte déjà prévue par le serveur. Le sélecteur
« Choisir une date » ouvre les publications préchargées à leur date exacte.
Les cartes futures ordinaires ne sont pas ajoutées au tirage aléatoire.

Le build génère un service worker avec la liste et la version des fichiers
exportés. Il conserve les routes et leurs assets statiques, même lors d’une
réouverture hors ligne, sans intercepter les requêtes API. Les deux caches
doivent être préparés lors d’une visite connectée ; le navigateur peut les
effacer s’il manque de place ou si le stockage est désactivé.

Après 3,5 secondes d’attente réseau, une notification refermable explique que le
service peut redémarrer après une pause. Elle disparaît à la fin des appels lents.
Le front ne peut pas distinguer un démarrage à froid d’une connexion lente et ne
prétend donc pas le diagnostiquer. Le délai d’expiration est de 90 secondes pour
laisser le temps au service de redémarrer ; les erreurs restent réessayables.

Le tirage consomme des lots choisis aléatoirement dans toute l’histoire publiée de
la collection. Une réserve de 24 cartes de découverte maximum est conservée
entre les visites, en plus des publications déjà consultées. Les cartes
enregistrées non vues récemment sont utilisables immédiatement (douze maximum
au démarrage), pendant qu’un lot est demandé en arrière-plan. La réserve est complétée lorsqu’il reste au
plus trois cartes, sans remplacer la prévisualisation déjà affichée. Les dates
en réserve sont exclues du tirage suivant ; les lots reçus sont fusionnés sans
doublons. Quand aucune carte n’est disponible localement, la navigation attend
la requête en cours. Pendant la recherche d’une nouvelle carte, un squelette remplace
la précédente. Le geste transforme la carte entière et toute interruption du
pointeur restaure sa position. Couverture éditoriale 2026 : voir `docs/content/2026.md`.

## Pile de cartes

`DiscoveryDeck` gère les publications et leur historique ; `SwipeStack` gère
les gestes et le mouvement avec Motion (`motion/react`). Les deux couches sont
indexées par date : la carte préchargée conserve son élément DOM et son contenu
quand elle passe au premier plan. Elle reste `inert`, masquée aux lecteurs
d’écran et non comptée comme vue tant qu’elle n’est qu’une prévisualisation.

Motion gère le suivi horizontal, la rotation, le retour par ressort et la sortie
latérale. À 24 % de la largeur (seuil borné entre 56 et 96 px), le geste engage la
sortie même si le doigt reste posé ; un geste rapide d’au moins 30 px peut aussi
la déclencher au relâchement. L’opacité reste à 1 jusqu’à la sortie complète des
coins de la carte hors du viewport. Le reset du déplacement intervient dans un
effet de layout après promotion, pour éviter de réafficher l’ancienne carte.

Les deux couches partagent une hauteur calculée depuis le contenu naturel de la
carte active, avec les mêmes emplacements réservés pour les commandes. Une
prévisualisation plus longue n’allonge pas la carte affichée ; le cadre s’ajuste
après sa promotion. Sur mobile, la sélection de collection remplace les titres
répétés et la navigation du header. L’indice et la réponse des énigmes se révèlent
indépendamment à la demande.
Cette hauteur est figée pendant le geste et la sortie. Les ajustements suivants
(contenu long, réponse d’énigme, changement de largeur) sont animés par ressort,
sans étirer le texte. L’échelle et le décalage de la carte dessous rejoignent
progressivement leur valeur finale à mesure que celle du dessus s’éloigne.

Sur la première carte sans historique, les deux directions découvrent une
publication. Ensuite, la droite revient dans le parcours. Les gestes courts,
verticaux ou interrompus ramènent la carte en place ; une interruption après
engagement ne révoque pas la navigation. La requête doit réussir avant de lancer
la sortie ; un échec conserve la carte. Les boutons et le clavier utilisent le
même parcours. La préférence de réduction des animations supprime les ressorts
et la sortie animée.

## Raccourci sur l’écran d’accueil

Le site et son raccourci s’appellent « Smart Feed ».
Son symbole généré associe un cerveau à un livre ouvert et reprend la palette du
site. La description du raccourci inclut les méthodes d’organisation. Le manifeste statique et les icônes
sont dans `apps/web/public/`. Le manifeste résout ses chemins relativement à son
URL et garde un identifiant stable. Le layout préfixe ses balises de métadonnées
avec le même `NEXT_PUBLIC_BASE_PATH` que l’export Next.js. Pour refaire les
exports, voir le skill
`web-app-identity`.
