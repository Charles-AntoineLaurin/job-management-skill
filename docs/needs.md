# Évaluation des besoins

Statut : v2, alignée sur la séance de clarification (« grill-with-docs ») du 2026-12-10. En cas de contradiction avec un autre document, celui-ci et `GLOSSARY.md` font foi. Branche : `needs-evaluation`.

Documents liés : `GLOSSARY.md`, `docs/adr/0001-agent-never-submits.md`, `docs/setup-design.md`, `docs/profile-interview-design.md`, `docs/cv-tailor-design.md`, `docs/job-discovery-design.md`, `docs/open-problems.md`, `docs/reference/original-skill.md` (skill d'origine).

## 0. Décisions prises

| # | Décision |
|---|---|
| D1 | **L'agent ne soumet et n'envoie jamais rien, sur aucune plateforme** (ADR 0001). Il prépare le dossier complet ; la personne soumet. Remplace le « mode semi-automatique » initial. |
| D2 | **Tout texte destiné à une plateforme est préparé pour que la personne le colle** (candidature, message d'introduction, titre et résumé LinkedIn, réponses de formulaire). Aucune action automatisée dans LinkedIn, Indeed ou un site carrières. |
| D3 | **Le skill ne livre aucun gabarit de CV.** Il explique à l'agent qu'il en recevra un de l'utilisateur et qu'il doit en produire des copies sans modifier l'original. |
| D4 | **Langue de travail : celle de l'utilisateur.** Les documents suivent la langue de l'offre ou du destinataire. Les fichiers `SKILL.md` sont rédigés en anglais ; la documentation du projet (`docs/`) en français. |
| D5 | **Fonctionner sans connecteur par défaut** (fichiers locaux), et utiliser les connecteurs présents. Deux exceptions : un gabarit Google Docs exige le connecteur Google Drive/Docs ; `job-discovery` exige le connecteur Indeed (D17). |
| D6 | **Skill de mise en place `job-setup`** : lancé une fois, pose les questions de base (langue, objectif, domaine, gabarit, dossier de travail). Inspiré de `setup-matt-pocock-skills`. |
| D7 | **Entrevue de profil `profile-interview`** : rondes de questions, lecture des documents avant de demander, pas de réponse recommandée sur les faits. |
| D8 | **Mémoire** : fichiers Markdown dans `memory/` du dossier de travail (D11), y compris `config.md`. Un skill n'a pas de stockage propre. Le chemin du dossier de travail est la seule valeur dans `userConfig`. |
| D9 | **Planification : tâches planifiées de Claude Desktop** (machine locale, dossier de travail local). Un plugin ne peut pas livrer de cron : `job-setup` guide la personne. |
| D10 | **Gabarits supportés : Word (.docx) et Google Docs.** |
| D11 | **Dossiers de données, deux modes.** *Développement (A)* : tout dans le repo, avec `skills/`, `memory/` et `out/`, ces deux derniers ignorés par git. *Production (B)* : plugin installé ; `memory/` et `out/` dans un dossier de travail choisi à l'installation (`userConfig`), qui sert aussi de dossier à la tâche planifiée. Aucun chemin absolu dans les skills. |
| D12 | **Gabarit : aucune structure supposée.** L'agent analyse le gabarit, en tire une *carte du gabarit* confirmée par la personne, remplit des copies et valide visuellement le rendu. Gabarit inutilisable : il le dit et propose d'en construire un simple. |
| D13 | **Portée : uniquement les demandes liées à l'emploi.** Qui veut adapter le projet à autre chose le forke. |
| D14 | **Un seul profil par dossier de travail.** Deux personnes, deux dossiers. |
| D15 | **Vocabulaire** : *Demande*, *Cible* (voir `GLOSSARY.md`). |
| D16 | **Version 1 = quatre skills** : `job-setup`, `profile-interview`, `cv-tailor`, `job-discovery`. Viennent ensuite, dans cet ordre : `cover-letter` (skill séparé), `outreach` (repérer des personnes dans une liste et rédiger les messages d'introduction), `linkedin-profile` (texte du profil). |
| D17 | **`job-discovery` ne traite que les offres** : aller chercher les offres disponibles et lire leurs descriptions, avec le connecteur Indeed (MCP). Il ne découpe pas de listes de personnes. Le skill se limite à donner à l'agent l'instruction de l'utiliser ; la configuration du connecteur est une condition d'utilisation de cette source. Jamais l'outil de lecture du CV du profil Indeed. Les points à vérifier sont dans `open-problems.md` (P1). |
| D18 | **Ordre de construction** : `profile-interview`, `cv-tailor`, `job-setup`, puis `job-discovery`. |
| D19 | **Le CV est toujours généré depuis la base factuelle confirmée**, jamais en modifiant un CV existant. Seules les entrées confirmées sont utilisables. En mode planifié, un CV n'est produit que pour les cotes 1 et 2. |
| D21 | **`cv-tailor` n'accepte que des offres en version 1.** Une cible de type secteur ou personne (cas de l'étudiante) sera traitée avec `outreach`, sur un cas réel. |
| D22 | **Rangement des livrables** : un dossier par cible, à plat dans `out/applications/`, nommé `<AAAA-MM-JJ>_<employeur>_<poste>` (date de découverte, caractères spéciaux retirés, suffixe en cas de doublon). Tout est conservé : copie de l'offre, correspondance, CV Word et PDF, traçabilité, lettre. Le PDF à envoyer s'appelle `CV - <nom> - <employeur>.pdf`. |
| D23 | **Gabarit Google Docs** (seulement si la personne connecte Google Docs) : copie dans un dossier `Candidatures` du Drive, créé après accord de la personne pendant `job-setup` ; lien et export PDF conservés dans le dossier de la cible. |
| D24 | **Jamais d'écrasement** : chaque nouvelle version d'un document garde un suffixe (`_v2`, `_v3`) ; la file d'attente indique la version validée. |
| D25 | **L'agent ne supprime jamais rien.** Une offre fermée passe au statut « fermé » ; seule la personne supprime ou archive, manuellement. |
| D26 | **`cover-letter` : skill séparé, sans gabarit.** Il génère un Word simple (bloc expéditeur tiré de l'identité, date, destinataire, corps, signature) et un PDF. Un gabarit de lettre pourra s'ajouter plus tard. |
| D27 | **La motivation vient de la personne.** Le skill lui demande en une ou deux questions pourquoi cet employeur et ce poste ; sa réponse est enregistrée dans le dossier de la cible et le paragraphe correspondant est tracé comme « dit par la personne ». Les faits restent tracés à la base confirmée. |
| D28 | **Pas de lettre en mode sans personne.** La tâche planifiée prépare seulement les CV ; la lettre se fait à la demande, une offre à la fois. |
| D29 | **Forme : une page, trois courts paragraphes au plus, environ 250 mots, sans formules toutes faites.** Accroche et motivation, deux réalisations les plus pertinentes, conclusion. |
| D30 | **La lettre exige le dossier de la cible** (`posting.md` et `match.md` de `cv-tailor`). Sinon, le skill renvoie vers l'adaptation du CV. |
| D31 | **Déclenchement par le modèle possible, mais seulement** quand la personne parle de lettre ou que `match.md` indique que l'offre en demande une. |
| D32 | **`linkedin-profile` : skill séparé, quatre sections de texte** : le titre, le « À propos », une description par expérience (jusqu'à trois puces de réalisations) et la liste des compétences. La formation et les certifications sont recopiées de la base sans texte rédigé. |
| D33 | **Résultat : un fichier Markdown dans `out/linkedin/`**, un bloc par section à copier-coller, avec le nombre de caractères. Jamais d'écrasement (suffixes de version). Ni Word ni PDF. |
| D34 | **Profil existant** : la personne colle son texte actuel (ou fournit l'export officiel de ses données LinkedIn) ; le skill le compare à la base, propose une version mise à jour et liste les changements. Une affirmation du profil actuel absente de la base confirmée est signalée, jamais recopiée en silence. **L'agent ne va jamais lire le profil sur LinkedIn.** |
| D35 | **Le positionnement vient de la personne** : une ou deux questions, réponses enregistrées avec la date ; sans réponse, aucun énoncé de positionnement. Ton selon `voice.md`, langue de la configuration (une seconde version sur demande). |
| D36 | **Exclusions** : jamais de coordonnées, rien de « à ne jamais enregistrer », aucun nom de tiers, aucun chiffre absent de la base ; les entrées « à confirmer » ne sont pas utilisées. |
| D37 | **Déclenchement par le modèle possible** quand la personne parle de son profil LinkedIn ; pas de mode sans personne. Les limites de longueur des champs sont vérifiées dans la documentation officielle avant d'être écrites. |
| D20 | **Le skill original est conservé comme référence** (`docs/reference/original-skill.md`) ; ses modules entrevue d'embauche, références, offre et démission sont hors de la version 1. |

## 1. Objectif

Un ensemble de skills **génériques** pour les demandes liées à l'emploi (candidature à une offre, candidature spontanée, prise de contact). Les cas d'usage changent par les données, l'objectif et les sources ; les règles et les étapes restent les mêmes. Ajouter un cas d'usage doit se faire en écrivant un nouveau module, sans modifier le noyau.

## 2. Cas d'usage

### CU1 : candidat qui postule en continu (auteur du projet)
1. L'agent apprend à connaître la personne : expériences, compétences, réalisations (`profile-interview`).
2. Un gabarit de CV fourni par la personne sert de base.
3. Une tâche planifiée trouve les nouvelles offres du domaine (`job-discovery`, connecteur Indeed).
4. Pour chaque offre retenue : CV adapté sans rien inventer (`cv-tailor`) ; lettre de motivation courte plus tard (`cover-letter`).
5. Les documents sont rangés dans un dossier créé par l'agent.
6. La personne vérifie, puis **soumet elle-même** (D1).
7. Plus tard : texte de mise à jour du profil LinkedIn à coller (`linkedin-profile`).

### CU2 : étudiante en recherche d'alternance
1. Entrée : liste d'anciens étudiants avec leur rôle actuel, fournie par l'école.
2. Plus tard : l'agent repère les personnes dont le rôle correspond aux intérêts et fournit nom, entreprise et rôle (`outreach`, pas `job-discovery`).
3. **La personne retrouve elle-même le profil LinkedIn** : l'agent n'y accède pas (D2).
4. Plus tard : l'agent rédige un message d'introduction que la personne colle (`outreach`).
5. L'agent adapte le CV au secteur de la personne trouvée (`cv-tailor`) et le range dans son dossier.

La version 1 ne sert le CU2 que par `profile-interview` et `cv-tailor`. Le repérage des personnes arrive avec `outreach`, qui sert de test de généricité du noyau.

### Le noyau commun
**source de cibles → évaluation → adaptation des documents → préparation pour la personne → suivi**

| Brique | CU1 | CU2 |
|---|---|---|
| Base factuelle | oui | oui |
| Source de cibles | offres (`job-discovery`) | liste de personnes (`outreach`) |
| Évaluation | cote 1/2/3 | correspondance avec les intérêts |
| Adaptation de documents | CV (puis lettre) | CV |
| Préparation | dossier prêt à soumettre | message prêt à coller (plus tard) |
| Suivi | file d'attente | file d'attente |
| Validation humaine | avant toute soumission | avant tout message |

## 3. Contraintes retenues

### 3.1 Aucune soumission par l'agent
Voir D1 et `docs/adr/0001-agent-never-submits.md`. LinkedIn interdit explicitement les robots et les extensions de navigateur ; Indeed interdit l'automatisation dans son processus de candidature et peut restreindre un compte sans motif. Une tâche planifiée ne peut de toute façon ni se connecter ni passer un CAPTCHA.

### 3.2 Données personnelles
- Le profil et la base factuelle ne doivent jamais être dans le repo : `memory/` et `out/` sont ignorés par git.
- La liste de personnes du CU2 contient des données de tiers : elle reste locale, et on envoie le minimum aux services externes.
- Les requêtes au connecteur Indeed ne contiennent que des critères de recherche (D17).

### 3.3 « Ne rien inventer »
Mécanisme vérifiable : chaque affirmation d'un document renvoie à une réalisation confirmée (identifiant R). Une phrase sans identifiant bloque la livraison. Détail dans `profile-interview-design.md` et `cv-tailor-design.md`.

### 3.4 Planification
- Tâches planifiées de Claude Desktop (D9) : actives seulement si l'application est ouverte et l'ordinateur éveillé.
- Aucune question n'est posée en mode planifié : les cas qui en exigent passent au statut « questions en attente ».
- L'extension Chrome n'est pas documentée pour les exécutions planifiées : on ne dépend d'aucun navigateur.

## 4. Les skills de la version 1

| Skill | Déclenchement | Rôle | Conception |
|---|---|---|---|
| `job-setup` | par l'utilisateur | Configuration initiale | `setup-design.md` |
| `profile-interview` | par l'utilisateur | Apprendre à connaître la personne, bâtir la base factuelle | `profile-interview-design.md` |
| `cv-tailor` | par le modèle | CV adapté à une offre, à partir de la base confirmée | `cv-tailor-design.md` |
| `job-discovery` | par l'utilisateur ou la tâche planifiée | Chercher les offres, lire leurs descriptions, les coter, tenir la file d'attente | `job-discovery-design.md` |

Les skills ayant un effet de bord (mise en place, découverte) ne se déclenchent pas seuls. Ceux qui aident (adaptation du CV) peuvent se déclencher seuls. Mêmes conventions que le repo de Matt Pocock (source américaine, lue directement, non recoupée) : `SKILL.md` courts, références dans des fichiers voisins.

Structure de données de la personne (hors du repo, D11) :

```
dossier de travail/
  memory/      config.md, template-map.md, templates/, profile/ (identity, experiences, achievements, skills, education, voice, open-questions)
  out/         file d'attente, un dossier par cible (offre copiée, correspondance, CV, PDF, traçabilité)
```

## 5. Par rapport au skill original

**Repris :** règles absolues (sauf celles sur la soumission en ligne), correspondance exigence → preuve, limite de deux pages, vérification visuelle du PDF, dossier par candidature, statuts de suivi.

**Retiré :** l'étape « remplir la candidature en ligne » et les notes par plateforme (Workday, SuccessFactors…) ; le profil rempli dans le `SKILL.md` ; les hypothèses québécoises codées en dur.

**Hors version 1 :** entrevue d'embauche, références, offre, démission.

**Ajouté :** `job-setup`, `profile-interview`, traçabilité des affirmations, découverte par connecteur, file d'attente, mode planifié.

## 6. Critères de succès

- Chaque phrase d'un document généré renvoie à une réalisation confirmée ; aucune compétence, outil, chiffre ou certification absent de la base n'apparaît.
- `cv-tailor` produit des CV valides, conformes à la limite de pages, avec trois gabarits fictifs de structures différentes.
- Mode planifié : aucune question posée, aucune demi-adaptation produite, rien envoyé.
- Un nouveau cas d'usage (candidature spontanée) s'ajoute sans modifier le noyau ; sinon la généricité a échoué.

## 7. Questions ouvertes

1. Nom exact et colonnes du fichier de file d'attente (format Markdown local, Google Sheets en option) : voir `job-discovery-design.md`.
2. Jeu de gabarits et de profils fictifs de test (2 ou 3 gabarits de structures très différentes), versionnés à part de `memory/`.
3. Problèmes ouverts à régler à l'implémentation : `docs/open-problems.md`.

## 8. Connecteurs

| Connecteur | Rôle | Statut |
|---|---|---|
| Indeed (MCP, bêta) | Source d'offres de `job-discovery` | Requis pour cette source (D17), à vérifier (P1) |
| Google Drive / Docs | Gabarit et copies Google Docs | Requis pour ce format (D10) |
| Gmail | Lecture d'alertes courriel, brouillons | Recommandé |
| Google Sheets | Suivi | Optionnel |
| Google Calendar | Rappels de suivi | Optionnel |
| Notion, Claude Docs | Alternatives | Optionnel |
| Slack, Asana, Linear, HubSpot, monday.com, Figma, Canva, Box, Intercom | | Peu pertinents |

Le connecteur Indeed n'apparaît pas dans la liste de cette session et n'est pas livrable par un plugin : la personne l'ajoute dans ses connecteurs, et `job-setup` en vérifie la présence. Aucun connecteur LinkedIn.

## 9. Mémoire, configuration et planification dans Claude Code

Source : documentation de Claude Code (code.claude.com), lue le 2026-12-10. Documentation du fabricant, non recoupée avec d'autres sources.

**Mémoire et données**
- Un skill n'a **pas de stockage propre**. La mémoire automatique de Claude Code appartient au projet.
- Un plugin dispose d'un répertoire de données, `${CLAUDE_PLUGIN_DATA}`, effacé à la désinstallation sauf `--keep-data`. Nous ne l'utilisons pas : la mémoire vit dans le dossier de travail de la personne (D8, D11).
- `${CLAUDE_PLUGIN_ROOT}` change à chaque version : ne jamais y écrire d'état.
- Un `CLAUDE.md` à la racine d'un plugin n'est pas chargé : les instructions vont dans un skill.

**Configuration à l'installation**
- `userConfig` dans `plugin.json` : champs typés avec titre, description, valeur par défaut, `required`, `sensitive`. Boîte de dialogue à l'installation ; rouverte par `/plugin configure`.
- Utilisé uniquement pour le chemin du dossier de travail ; le reste est dans `memory/config.md`.

**Planification**
- Un plugin ne peut pas livrer de cron.
- Tâches planifiées du bureau : sur la machine, dans un dossier local, seulement si l'application est ouverte et l'ordinateur éveillé ; un passage de rattrapage dans les 7 jours.
- Tâches dans le nuage : clone frais du repo sans fichiers locaux, connecteurs claude.ai seulement.
- Tâches de session : actives seulement pendant que Claude Code tourne.

**Conséquences**
- `job-setup` explique la tâche planifiée et aide à la créer.
- La file d'attente est dans le dossier de travail, lisible même quand la tâche a tourné sans session ouverte.
