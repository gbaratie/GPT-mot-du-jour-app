---
name: web-app-identity
description: Concevoir un nom court et une identité visuelle de site, générer une icône et l’intégrer aux raccourcis iOS et Android avec apple-touch-icon, favicon et Web App Manifest. Utiliser pour remplacer des initiales par défaut ou améliorer une icône d’écran d’accueil.
---

# Identité et icônes d’une application web

## 1. Partir du projet

Lire ses instructions et sa page d’entrée, identifier public, promesse, vocabulaire et palette. Distinguer le nom affiché du nom institutionnel, du dépôt et de l’identifiant d’installation. Conserver les intitulés pédagogiques et les liens existants. Pour un site déjà installé, préserver son `id` de manifeste ; changer le nom ne doit pas créer une autre application.

Conserver le titre et le nom court demandés par l’auteur ; ne proposer une nouvelle marque que lorsqu’il la souhaite. Lire le profil local du projet s’il existe : les choix de marque et les chemins de déploiement ne sont pas partagés entre projets. Si un nom est à imaginer, le choisir court, facile à prononcer et lisible sous une icône ; un sous-titre conserve le contexte. Expliquer le choix en une phrase. Poser seulement les questions réellement bloquantes et poursuivre les choix réversibles déjà autorisés. Ne pas présenter une proposition créative comme une marque déposée ou un domaine disponible.

Lorsqu’un rappel institutionnel est demandé, consulter et regarder les références officielles actuelles avant de composer. Distinguer leurs éléments reconnaissables (palette, silhouette, typographie) de la représentation propre au projet. Garder la provenance de la référence et décrire le résultat comme une identité de cours, sans prétendre être un nouveau logo officiel de l’établissement. Respecter les artworks institutionnels si on les réutilise tels quels.

## 2. Concevoir et générer l’image

Utiliser l’outil de génération d’images pour un nouveau symbole ou ses modifications créatives ; inspecter le résultat avant intégration. Demander une image carrée d’au moins 1024 px, fond opaque jusqu’aux bords, symbole central simple et fortement contrasté, sans petit texte, mockup de téléphone, coins arrondis préfabriqués ni bordure extérieure. L’OS applique sa forme.

Pour Android, conserver tous les éléments essentiels dans le cercle central de rayon 40 % de la largeur. Cibler un symbole dans un diamètre de 60 % pour garder une marge. Éviter les traits fins ; inspecter à 32 et 64 px. Si le dessin est trop grand, régénérer ou modifier avec le générateur ; ne pas seulement déclarer `maskable`.

Préserver le fichier original, le prompt et la date dans le dossier de conception privé. Le public peut recevoir le master utile et les formats d’installation. Créditer le statut d’image générée, sans inventer de licence ni de marque officielle. Le redimensionnement technique ne doit pas modifier le dessin.

## 3. Exporter les formats

Le script fourni nécessite Python 3 et Pillow déjà disponibles dans l’environnement. Il réalise uniquement les exports techniques :

```bash
python <skill-root>/scripts/export-icons.py <source.png> <dossier-public-icons>
```

Il refuse les images non carrées, trop petites ou transparentes ; il produit `icon-1024.png`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png` (180), `favicon-32.png`, `favicon-16.png` et `favicon.ico`. **Il ne certifie pas la zone de sécurité du dessin** : vérifier celle-ci visuellement avant l’export.

## 4. Intégrer sans casser les chemins

Dans le `<head>` de la page d’entrée :

```html
<meta name="apple-mobile-web-app-title" content="Nom court">
<meta name="theme-color" content="#00205B">
<link rel="apple-touch-icon" sizes="180x180" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="icons/favicon-16.png">
<link rel="icon" href="icons/favicon.ico" sizes="any">
<link rel="manifest" href="manifest.webmanifest">
```

Créer un manifeste JSON UTF-8 avec `id`, `name`, `short_name`, `lang`, `start_url`, `scope`, `display`, `theme_color`, `background_color` et des icônes PNG de 192 et 512 px (`purpose: "any"`), plus une 512 dédiée `purpose: "maskable"`. Pour un nouveau site à la racine d’un dépôt GitHub Pages, `id`, `start_url` et `scope` peuvent valoir `./`. Les URL d’icônes se résolvent **depuis le manifeste**, pas depuis chaque page HTML. Éviter les URL `/icons/...` qui ignorent le sous-chemin du dépôt.

Choisir `display` selon l’usage ; `standalone` convient à un portail installé. Sur iOS, le mode autonome peut aussi être déclaré par `apple-mobile-web-app-capable`; le tester avec le lecteur existant et les zones sûres. Ne pas ajouter un verrouillage d’orientation. Un manifeste ne crée ni cache hors ligne, ni notifications, ni garantie de proposition d’installation dans tous les navigateurs. Ne pas ajouter un service worker inutile pour une simple icône.

Si les raccourcis vers des pages internes sont concernés, prévoir aussi leurs liens d’icônes avec des chemins relatifs corrects. Ne pas rediriger silencieusement leurs raccourcis vers l’accueil. Avec un framework qui génère les métadonnées, utiliser son mécanisme natif et contrôler le HTML exporté plutôt que d’ajouter un second jeu de balises. Inspecter les exports canoniques et la séparation des sources privées avant publication.

Pour un défaut d’ajout iOS, distinguer la vignette du partage de l’icône de l’écran d’accueil. Contrôler les fichiers réellement servis, types MIME et redirections ; une émulation de viewport n’exerce pas le dialogue natif. Si nécessaire, publier une copie `apple-touch-icon.png` à la racine du site et une URL de PNG nouvelle pour contourner un cache, sans changer l’identifiant d’installation. Un chemin absolu doit inclure le préfixe GitHub Pages du projet. Présenter ces changements comme des mesures de compatibilité tant que l’installation réelle ne les confirme pas ; ne pas attribuer automatiquement l’échec à un cache ou à un navigateur intégré.

## 5. Vérifier et livrer

- Vérifier dimensions, opacité et décodage de chaque PNG/ICO ; visualiser le symbole à petite taille et sous masque rond/carré arrondi. La prévisualisation CSS d’un masque n’est pas un test sur appareil.
- Servir le résultat par HTTP au sous-chemin réel du déploiement ; vérifier les URL résolues des liens HTML, du manifeste, de ses icônes et de `start_url`. Aucun 404, console vide, nom court et UTF-8 corrects.
- Inspecter la page sur ordinateur et téléphone et vérifier ses liens existants. Un navigateur Chromium simulant un téléphone ne valide pas une installation native iOS/Android ; distinguer les vérifications réellement effectuées.
- Fournir un aperçu, le nom retenu et le lien du skill. Préciser qu’un raccourci natif créé séparément dans l’app Raccourcis n’est pas modifié par ce travail. Respecter l’autorisation de publication de la session ; une demande de conception ne vaut pas systématiquement fusion dans `main`.
- Pour un ancien raccourci web : après déploiement, le retirer puis ajouter à nouveau le site si l’icône reste en cache. Un raccourci créé avec une image personnalisée dans l’app Raccourcis doit être modifié dans cette app ; les métadonnées du site ne remplacent pas son image imposée.

## Références

Vérifier les comportements récents dans les documentations primaires : [Apple, icônes et titre des Web Clips](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/ConfiguringWebApplications/ConfiguringWebApplications.html), [web.dev, manifeste](https://web.dev/learn/pwa/web-app-manifest), [W3C, zone sûre maskable](https://www.w3.org/TR/appmanifest/#icon-masks). Apple Archive décrit les métadonnées historiques ; les options d’installation peuvent évoluer selon iOS et le navigateur.
