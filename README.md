# Chaque jour · Mot du jour

Une application de découvertes quotidiennes : mots français, citations et énigmes, avec consultation par date et archives. Monorepo léger inspiré de [gb](https://github.com/gbaratie/gb) et [kahin](https://github.com/gbaratie/kahin).

La rubrique **Méthodes d’organisation** propose des cartes synthétiques avec étapes,
exemple et piège à éviter dépliables. Neuf méthodes sont publiées du 5 au 31 décembre
2026, avec un rappel tous les neuf jours. Voir [le contrat éditorial](docs/content/organisation.md).
Le catalogue des neuf méthodes est parcourable immédiatement par balayage ; les dates
servent à choisir la méthode mise en avant du jour, sans limiter le catalogue.

| Composant | Stack | Hébergement cible |
| --- | --- | --- |
| `apps/web` | Next.js, React, TypeScript, MUI, export statique | GitHub Pages |
| `apps/api` | FastAPI, Pydantic, SQLAlchemy, Alembic | Render |
| Base | PostgreSQL / JSONB | Neon |
| `content/` | JSON versionné et validé | Source éditoriale |

## Démarrage local

Prérequis : Python 3.12+, Node 22+, npm, make.

```sh
make install
make migrate
make sync-content
make dev-api
# Autre terminal :
make dev-web
```

Front : http://localhost:3000 ; API : http://localhost:8000/docs.
Sans `DATABASE_URL`, le développement utilise SQLite dans `work/daily.db`.
Pour PostgreSQL/Neon, exporter `DATABASE_URL` avant les migrations, la synchronisation et le démarrage. Voir `.env.example` ; le shell doit exporter ses valeurs.
La production utilise PostgreSQL avec TLS et JSONB ; SQLite est une facilité locale.

```sh
make check          # Contenu, Ruff, TypeScript et ESLint
make test           # API + composants React
make build          # apps/web/out/ ; aucun appel API au build
make add-entry COLLECTION=mot-du-jour DATE=2026-11-05
```

La dernière commande crée un brouillon dans `work/drafts/`. Le compléter puis relancer avec `PAYLOAD=work/drafts/mot-du-jour-2026-11-05.json` pour ajouter l'entrée validée.

## API de lecture

```text
GET /health
GET /api/v1/collections
GET /api/v1/today
GET /api/v1/collections/{slug}
GET /api/v1/collections/{slug}/today
GET /api/v1/collections/{slug}/entries?limit=30&before=2026-11-04
GET /api/v1/collections/{slug}/entries/{date}
```

Dates exactes ; `before` exclusif ; historique du plus récent au plus ancien ; `limit` de 1 à 100. Le jour courant suit Europe/Paris. Une publication absente renvoie 404, une date invalide 422, une base indisponible 503. `/today` garde les collections sans publication avec `entry: null`.

## Avis et favoris

Les boutons « J’aime » et « Je n’aime pas » enregistrent un avis modifiable par carte.
Les cartes aimées se retrouvent dans **Mes favoris**, via le cœur dans l’en-tête.
Sans compte, les favoris sont liés au navigateur utilisé.

`make feedback-report COLLECTION=enigme-du-jour` exporte les avis collectifs depuis
la base configurée dans `work/feedback/report.json`. Le skill de création s’en sert
pour orienter les futures propositions, en vérifiant les doublons dans toutes les
années. Contrôle d’un nouveau lot :

```sh
make check-duplicates COLLECTION=enigme-du-jour DRAFT=work/drafts/lot.json
```

Les seuls endpoints d’écriture sont les votes (`PUT` sur la publication suivie de
`/feedback`, avec `X-Reader-Id` et `{vote: "like" | "dislike" | null}`). Les favoris
sont lus via `GET /api/v1/feedback/favorites` avec la même identité. Déployer la
migration `0002_entry_feedback` avant ce front ; le démarrage Render l’applique.

## Contenu migré

Les 365 publications de mots de 2025 sont conservées dans `content/mot-du-jour/2025.json`.
En 2026, les trois collections comptent chacune 365 publications datées du 1er janvier
au 31 décembre. Les reprises de mots sont des entrées datées distinctes, pas une
répétition annuelle automatique. Voir le [bilan éditorial 2026](docs/content/2026.md).

Archives : `/mot-du-jour/?date=2025-01-01`.

Streamlit est remplacé par le front Next.js et les nouvelles routes `/api/v1` sont utilisées. Une passerelle sur l'ancien service Render conserve `/motdujour` et `/historique` pour les anciens clients, en lisant l'API principale. Voir [la transition](docs/DEPLOYMENT.md#transition). L'import réutilisable :

```sh
scripts/import-legacy-words --source /chemin/words.json
```

Il refuse les années incomplètes, les doublons et l'écrasement des fichiers déjà migrés.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Déploiement Render, Neon et GitHub Pages](docs/DEPLOYMENT.md)
- [Ajouter des entrées](docs/agents/ADD_ENTRIES.md)
- [Ajouter une collection ou un kind](docs/agents/ADD_COLLECTION.md)
- [Instructions pour les agents](AGENTS.md)

Les configurations de déploiement sont fournies ; aucun service ni secret n'est créé par les commandes de développement.

## Skills éditoriaux

- [Compléter les contenus du jour](.agents/skills/completer-contenus-du-jour/SKILL.md) : auditer les jours manquants, proposer uniquement dates et sujets à validation, puis ajouter les contenus complets après accord. Fonctionne pour tous les thèmes et respecte les schémas et la couverture.
- [Créer un thème du jour](.agents/skills/creer-theme-du-jour/SKILL.md) : créer une collection ou un kind avec ses données, son API et son rendu, puis utiliser le premier skill pour les contenus.

Exemples : « Utilise completer-contenus-du-jour pour remplir les énigmes de janvier » ; « Utilise creer-theme-du-jour pour ajouter la recette du jour ».
