# Méthodes d’organisation

## Contrat et ligne éditoriale

Rubrique active : **Méthodes d’organisation**, slug `methodes-organisation`,
kind `method`, locale `fr-FR`, ordre 3. Public général, niveau découverte : organiser
son temps, clarifier ses priorités, coopérer en équipe et résoudre des problèmes.
Le premier lot et ses rappels ont été explicitement approuvés le 5 décembre 2026.
Les 27 publications de décembre 2026 et les 21 nouvelles cartes du 1er au 21 janvier 2027 sont versionnées dans `content/`.

La carte montre un titre (100 caractères maximum) et une idée clé (240 maximum).
Trois passages peuvent se déplier indépendamment :

- **Comment faire** : une à cinq étapes de 240 caractères maximum chacune ; référence
  facultative affichée dans ce volet.
- **Un exemple** : une situation concrète, 500 caractères maximum.
- **Le piège à éviter** : facultatif, 300 caractères maximum.

Les champs requis sont `title`, `summary`, `steps`, `example` ; `pitfall` et `source`
sont facultatifs (300 caractères maximum, `null` par défaut). Le texte reste échappé
par React, sans HTML éditorial. Les passages sont initialement repliés, y compris
dans les archives et les favoris ; un changement de publication réinitialise leur
état. Les boutons exposent leur état aux technologies d’assistance. Le dépliage est
immédiat ; la pile conserve son ajustement de hauteur et sa réduction des animations.

Les méthodes sont des outils adaptables, sans promesse de productivité garantie.
Préférer deux ou trois étapes courtes et un exemple concret. Les références nomment
des ouvrages ou ressources réels ; ne pas inventer d’attribution. L’identité du
sujet pour le contrôle des doublons est son titre normalisé ; relire aussi le sens
pour éviter deux cartes qui enseignent la même chose sous des titres différents.

## Répétitions et dates

La demande autorise les rappels : un petit catalogue peut revenir à plusieurs dates.
Le lot approuvé contient neuf sujets du 5 au 13 décembre 2026, repris du 14 au 22 puis
du 23 au 31. Chaque publication possède sa date absolue ; aucun cycle annuel ni
calcul depuis l’horloge du navigateur. Les archives restent inchangées.

Contrôler d’abord les sujets distincts contre toutes les archives de même kind et
langue et entre eux avec `find_duplicates`. Puis contrôler le lot daté complet :
ses répétitions doivent correspondre exactement au calendrier explicitement
approuvé. Documenter les reprises dans ce fichier lors de l’ajout. Le contrôle
ordinaire de doublons et `add_entry.py` continuent à refuser les répétitions
accidentelles ; les reprises autorisées se préparent en lot, comme pour les mots
2026. `make validate` conserve tous ses contrôles de schéma, dates et couverture.

Les méthodes sont parcourables immédiatement par balayage, indépendamment de
la date prévue pour leur mise en avant. La découverte propose une seule carte par
titre, référencée à sa première date. Les rappels suivants ne multiplient pas les
cartes du catalogue ; exclure un rappel déjà vu exclut aussi sa méthode.
La carte du jour reste choisie à sa date exacte. Les favoris et les avis déjà
enregistrés restent liés à leur publication datée, sans fusion ni suppression.
Après la fin de couverture, aucune carte n’est inventée : les archives restent
accessibles et « Recommencer » permet de revoir les cartes disponibles.

Le contrôle des neuf sujets distincts contre toutes les archives et entre eux ne
signale aucun doublon. Le contrôle des 27 dates identifie seulement les reprises
approuvées ci-dessous ; chaque rappel conserve exactement le même payload.

| Dates de décembre 2026 | Méthode |
| --- | --- |
| 5, 14, 23 | Les blocs de temps |
| 6, 15, 24 | La matrice d’Eisenhower |
| 7, 16, 25 | La prochaine action |
| 8, 17, 26 | La méthode Pomodoro |
| 9, 18, 27 | La règle des deux minutes |
| 10, 19, 28 | Le regroupement des tâches |
| 11, 20, 29 | La revue hebdomadaire |
| 12, 21, 30 | Les marges dans le calendrier |
| 13, 22, 31 | Les trois priorités du jour |

## Janvier 2027

Le lot ajoute 21 titres distincts, sans rappel ni remplacement de décembre :
organisation personnelle et d’équipe (1–6), Double Diamant (7), SAFe (8–12),
design thinking (13–15), méthodes agiles (16–18) et gestion du temps (19–21).
Le catalogue atteint 30 titres. Après le 21 janvier, le catalogue reste
consultable, même sans carte du jour programmée.

## Ajouts suivants et mise en ligne

1. Relire le lot approuvé, les archives et les contrôles de doublons.
2. Ajouter la déclaration et sa couverture exacte dans `content/collections.json`,
   puis les publications dans `content/methodes-organisation/<année>.json`.
3. Exécuter `make schemas`, `make validate`, `make check`, `make test`, `make build`
   et vérifier l’export `/methodes-organisation/` sous le basePath du dépôt.
4. Pour une mise en ligne demandée, appliquer d’abord `0003_method_kind`, synchroniser
   les contenus dans la base autorisée et reconstruire le front. Aucun déploiement
   n’est nécessaire pour tester le renderer ou les fixtures isolées.
