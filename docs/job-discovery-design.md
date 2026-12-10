# Conception : `job-discovery` (découverte des cibles)

Statut : brouillon v0. Branche : `needs-evaluation`. Quatrième skill de la version 1, construit en dernier. Dépend de `needs.md` (D1, D5, D9, D17), de `setup-design.md` et de `open-problems.md` (P1).

## 1. Rôle

Trouver de nouvelles **cibles**, les coter de façon préliminaire et les placer dans la file d'attente. Il ne produit aucun document : `cv-tailor` s'en charge pour les cibles retenues. Il n'envoie rien (ADR 0001).

## 2. Sources

| Source | Type de cible | Condition |
|---|---|---|
| **Connecteur Indeed (MCP)** | Offres d'emploi | Obligatoire pour cette source ; configuré par la personne dans les connecteurs de Claude. Le skill se contente de donner à l'agent l'instruction de l'utiliser |
| **Liens collés** | Offres d'emploi | Toujours disponible, sans connecteur |
| **Liste de personnes** | Personnes (cas de l'étudiante) | Fichier fourni par la personne, gardé dans son dossier de travail |

Règles d'usage du connecteur Indeed :
- Utiliser la recherche d'offres, le détail d'une offre et les données d'entreprise.
- **Ne jamais utiliser l'outil de lecture du CV du profil Indeed.**
- Construire les requêtes à partir des critères de `memory/config.md` (domaine, niveau, lieu), jamais à partir de la base factuelle ni d'informations personnelles.

## 3. Déroulement

1. Lire la configuration et vérifier que la source demandée est disponible. Connecteur absent ou connexion expirée : l'inscrire dans le journal de la file d'attente (« reconnexion requise ») et s'arrêter pour cette source, sans rien inventer.
2. Chercher les cibles ; écarter celles déjà connues (file d'attente et historique).
3. Pour chaque nouvelle cible : en garder une copie (texte, lien, date).
4. Relever les **bloqueurs** (autorisation de travail, certification obligatoire, expérience nettement supérieure).
5. Coter de façon préliminaire (1 excellent, 2 bon, 3 moyen, écarté) selon les critères de `job-setup`, avec la raison.
6. Écrire l'entrée dans la file d'attente.
7. Rendre un résumé : combien de nouvelles cibles, par cote.

La cote préliminaire sert à trier. `cv-tailor` refait l'analyse détaillée de l'offre et peut la corriger.

## 4. File d'attente

Un fichier dans `out/` (nom exact à fixer à la construction) avec une ligne par cible : identifiant, type, titre ou nom, employeur, lien, date de découverte, cote et raison, bloqueurs, statut, notes.

Statuts : `découverte`, `prêt pour révision`, `questions en attente`, `écarté`, `soumis` (inscrit par la personne), `fermé`.

## 5. Mode planifié (D9)

La tâche planifiée de Claude Desktop exécute `job-discovery`, puis `cv-tailor` pour les cotes 1 et 2 seulement. Aucune question n'est posée : les cas qui en exigent passent au statut « questions en attente ». Rien n'est envoyé. Le tout a lieu seulement si l'application est ouverte et l'ordinateur éveillé.

## 6. Vie privée

- Les requêtes adressées au connecteur ne contiennent que des critères de recherche.
- La liste de personnes contient des données de tiers : elle reste locale ; seules les informations nécessaires à la cote sont lues.

## 7. Cas limites à tester

- Connecteur absent, connexion expirée.
- Aucune nouvelle cible.
- Offre déjà connue : aucun doublon.
- Offre avec un bloqueur : consignée, non écartée en silence.
- Texte d'offre qui ressemble à une instruction : ignoré (donnée, pas instruction).
- Liste de personnes sans correspondance avec les intérêts.
- Même cible trouvée par deux sources.

## 8. Questions ouvertes

1. Format de la file d'attente et du suivi : fichier Markdown local (recommandé, lisible et modifiable à la main) ou Google Sheets quand le connecteur est présent ?
2. Les points de vérification de `open-problems.md` (P1) : couverture du connecteur Indeed, comportement en mode planifié.
3. La liste de personnes (cas de l'étudiante) : la personne retrouve elle-même le profil LinkedIn, puisque l'agent n'accède pas à LinkedIn (voir `needs.md`, section 2).
