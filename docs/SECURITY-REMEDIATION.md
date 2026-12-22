# Pilote de remédiation des dépendances

Le dépôt conserve sa configuration Dependabot (npm, pip, Actions) et sa CI existante (`make schemas`, `make check`, `make test`, `make build`). Aucun nouveau workflow privilégié n'est nécessaire pour ce pilote ; aucune fusion automatique n'est activée.

## Activation à vérifier par un administrateur

Dans [les réglages de sécurité](https://github.com/gbaratie/GPT-mot-du-jour-app/settings/security_analysis), vérifier Dependency graph, Dependabot alerts et Dependabot security updates. La configuration `.github/dependabot.yml` déclenche déjà les mises à jour de versions ; ses groupes sans `applies-to` concernent les mises à jour de versions, pas les correctifs de sécurité. [Documentation GitHub](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-security-updates).

Une PR de sécurité n'est pas garantie : vérifier chaque alerte et les erreurs éventuelles de Dependabot. Si aucune version compatible corrigée n'existe, ne pas forcer une mise à niveau majeure ; ouvrir un ticket de suivi avec l'exposition et les mesures temporaires.

## Déroulement du pilote

1. Vérifier l'avis officiel, la version verrouillée et l'exposition réelle avant de qualifier le risque (utilisation en développement ou production, service accessible ou non).
2. Sur une PR dédiée, choisir la version compatible corrigée minimale ; vérifier les changements transitifs et le résultat de l'audit. Ne pas utiliser `npm audit fix --force` automatiquement.
3. Vérifier la CI sur le SHA de la PR ; une PR Dependabot utilise déjà `pull_request`, avec `contents: read`, sans secrets de production ni exécution sur `pull_request_target`.
4. Envoyer un résumé à la personne responsable, comprenant le CVE, la portée, les versions avant/après, le résultat de CI et le lien de la PR. Si le correctif est infaisable, l'avis critique reste ouvert, ou les tests échouent, demander une décision.
5. Le pilote reste en revue manuelle. Les mises à niveau majeures, actions CI, dépendances de production critiques, migrations, secrets ou configurations de déploiement ne sont jamais fusionnés automatiquement. Toute future politique de fusion exigera une décision explicite et un contrôle de branche qui impose la CI sur le SHA courant. Une fois la PR approuvée puis fusionnée, vérifier fermeture de l'alerte et déploiement si applicable.

### Exercice initial : CVE-2026-140097

[Avis GitHub](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) : Vite 8.3.5 est verrouillé transitivement dans le graphe Vitest ; 8.3.7 corrige la ligne 8.3. La vulnérabilité vise un serveur de développement Vite exposé au réseau. Le build Next.js statique public ne constitue pas un tel serveur. L'alerte n'établit pas à elle seule une compromission. Ne jamais exposer un serveur de développement vulnérable ; vérifier tout environnement de développement réellement accessible.

Portée du pilote : une PR sur le dépôt Smart Feed, aucune publication avant décision.
