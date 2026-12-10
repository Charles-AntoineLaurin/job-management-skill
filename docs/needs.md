# Évaluation des besoins

Statut : brouillon v1, décisions de la première ronde intégrées. Branche : `needs-evaluation`.

## 0. Décisions prises

| # | Décision |
|---|---|
| D1 | **Mode semi-automatique.** Le cron découvre, cote et prépare (CV, lettre) dans une file d'attente. Rien ne part sans validation de la personne. |
| D2 | **LinkedIn : textes préparés que la personne colle elle-même** (messages d'introduction, titre, résumé, expériences). Aucune action automatisée dans l'interface LinkedIn. Même principe pour Indeed et les autres plateformes : l'agent prépare, la personne soumet. |
| D3 | **Le skill ne livre aucun gabarit de CV.** Il explique à l'agent qu'il en recevra un de l'utilisateur et qu'il doit en produire des copies sans modifier l'original. |
| D4 | **Langue : celle de l'utilisateur.** Les CV et messages suivent la langue de l'offre ou du destinataire. Rien de codé en dur pour le français ou le Québec. |
| D5 | **Fonctionner sans connecteur** (fichiers locaux seulement), et utiliser les connecteurs quand ils sont présents. Voir section 8. |
| D6 | **Configuration au démarrage** : un skill de mise en place, lancé une fois, pose les questions de base (domaine, objectif, langue, emplacement des données, suivi). Inspiré de `setup-matt-pocock-skills`. |
| D7 | **L'agent s'adapte et questionne** : entrevue initiale par rondes de questions, avec une réponse recommandée à chaque question, pour faire ressortir ce qui vaut la peine d'aller dans le CV. |
| D9 | **Planification par les tâches planifiées de Claude Desktop** (machine locale, dossier local). Voir section 9. |
| D10 | **Gabarits supportés : Word (.docx) et Google Docs.** Word : copie locale du fichier. Google Docs : copie via le connecteur Google Drive/Docs, donc ce format exige le connecteur (exception à D5). |
| D11 | **Dossiers de données : deux modes.** *Développement (A)* : tout dans le repo, avec `skills/`, `memory/` (stockage de la mémoire) et `out/` (tous les fichiers générés) ; `memory/` et `out/` sont ignorés par git (`.gitignore`). *Production (B)* : plugin installé, et `memory/` et `out/` dans un dossier de travail choisi par l'utilisateur à l'installation (`userConfig`), qui sert aussi de dossier à la tâche planifiée. Les skills ne doivent jamais supposer un chemin absolu : ils lisent l'emplacement du dossier de travail depuis la configuration. |
| D12 | **Gabarit : le skill ne suppose aucune structure.** À la réception d'un gabarit (Word ou Google Docs), l'agent l'analyse (sections, styles, zones à remplir, limite de pages, langue), en tire une *carte du gabarit* enregistrée dans `memory/`, la fait confirmer par la personne, puis remplit des copies. L'original n'est jamais modifié. Si le gabarit est inutilisable (mise en page rigide, PDF numérisé, format non supporté), l'agent le dit et propose de construire un gabarit simple à partir de la mémoire. Validation visuelle du rendu obligatoire. |
| D8 | **Mémoire** : l'agent doit apprendre à connaître la personne et s'en souvenir. Un skill n'a pas de stockage propre. Mécanisme retenu : le répertoire de données du plugin (`${CLAUDE_PLUGIN_DATA}`) pour le profil et la base de réalisations, configuré à l'installation par `userConfig` (voir section 9). |

## 1. Objectif

Un skill **générique** pour le domaine « application de demandes » (emploi, alternance, prise de contact). Il doit couvrir plusieurs cas d'usage sans réécriture, en séparant ce qui change (données, objectif, canaux) de ce qui reste (règles, étapes).

## 2. Cas d'usage

### CU1 : candidat qui postule en continu (auteur du projet)
1. L'agent apprend à connaître la personne : expériences, compétences, réalisations.
2. Un gabarit de CV existant sert de base.
3. Une tâche planifiée (cron) lit les nouvelles offres du domaine de compétence.
4. Pour chaque offre pertinente : adaptation du CV (sans rien inventer) et lettre de motivation courte si nécessaire.
5. Le CV et la lettre sont sauvegardés dans un dossier créé par l'agent.
6. Vérification par la personne avant l'envoi.
7. Envoi de la candidature via un site comme Indeed.
8. Mise à jour du profil LinkedIn à partir des informations fournies.

### CU2 : étudiante en recherche d'alternance
1. Entrée : liste d'anciens étudiants avec leur rôle actuel (fournie par l'école).
2. L'agent repère les personnes dont le rôle correspond aux intérêts de l'étudiante.
3. Il les retrouve sur LinkedIn.
4. Il rédige et envoie un message d'introduction.
5. Il adapte le CV au secteur de la personne trouvée.
6. Il sauvegarde le CV dans ses dossiers personnels.

### Ce que les deux cas ont en commun (le noyau générique)
| Brique | CU1 | CU2 |
|---|---|---|
| Profil + base factuelle | oui | oui |
| Source de cibles | offres d'emploi | liste d'anciens |
| Évaluation de pertinence | cote 1/2/3 | correspondance avec les intérêts |
| Adaptation de documents | CV + lettre | CV |
| Canal de contact | formulaire de candidature | message LinkedIn |
| Classement des livrables | dossier par cible | dossier par cible |
| Suivi | tableau | tableau |
| Point de validation humaine | avant envoi | avant envoi |

Conclusion : les variantes se ramènent à **source de cibles → évaluation → adaptation → canal → suivi**. C'est le modèle à retenir pour le noyau.

## 3. Points à trancher avant de construire

Ces points viennent de la confrontation de tes besoins avec le skill original et avec les contraintes des plateformes. Ce sont des risques, pas des refus.

### 3.1 Envoi automatique vs. règles du skill original
Le skill original interdit : créer un compte, entrer un mot de passe, résoudre un CAPTCHA, soumettre sans confirmation, et note que le téléversement de fichiers par navigateur échoue souvent. Un cron qui envoie seul est incompatible avec ces règles.
- Indeed et LinkedIn interdisent l'automatisation dans leurs conditions d'utilisation. Risque : restriction ou fermeture du compte, ce qui est pire que de perdre du temps.
- Une tâche planifiée n'a pas de personne devant l'écran pour se connecter ou passer un CAPTCHA.

**Décision (D1) : semi-automatique.** Le cron fait la découverte, la cote, le brouillon du CV et de la lettre, puis les met en file d'attente. L'envoi se fait par la personne ou dans une session interactive, après sa validation. La validation est obligatoire plutôt qu'optionnelle.

### 3.2 LinkedIn : messages et profil
- Les messages envoyés automatiquement à des inconnus (CU2) sont le comportement le plus susceptible de faire restreindre un compte.
- **Décision (D2) :** l'agent identifie les personnes, rédige le message et prépare le texte. La personne le colle et l'envoie elle-même.
- Mise à jour du profil : l'agent produit le texte (titre, résumé, expériences) à partir de la base factuelle. La personne le colle dans LinkedIn.
- Il n'existe pas de connecteur LinkedIn ni Indeed dans l'environnement actuel, ce qui confirme ce choix.

### 3.3 Données personnelles
- Le profil et la base de réalisations sont sensibles : ils ne doivent pas être dans le repo (le skill original les mettait dans le SKILL.md, à corriger). Les placer dans un dossier local ignoré par git.
- La liste d'anciens du CU2 contient des données de tiers (noms, employeurs). Elle reste locale, et on évite d'en envoyer plus que nécessaire à des services externes.

### 3.4 « Ne rien inventer »
Une règle écrite ne suffit pas. Il faut un mécanisme vérifiable : chaque affirmation d'un CV ou d'une lettre renvoie à une entrée de la base factuelle (identifiant de réalisation). Tout ce qui n'a pas de source est signalé avant validation.

### 3.5 Cron
- Un cron ne gère pas les sessions authentifiées dans un navigateur. Les tâches planifiées ne font que du travail sans connexion (lecture d'offres publiques, brouillons).
- Les résultats vont dans une file d'attente à réviser, pas directement vers l'extérieur.
- Où tourne le cron et ce qui persiste entre deux exécutions : à confirmer (section 7).

## 4. Architecture proposée

Deux types de skills, comme dans le repo de Matt Pocock (source américaine, lue directement, non recoupée) :
- **Déclenchés par l'utilisateur seulement** (`disable-model-invocation: true`) : mise en place, lancement d'une candidature, préparation d'un envoi. Les actions qui ont un effet externe.
- **Déclenchés par le modèle** : adaptation d'un CV, rédaction d'une lettre ou d'un message, évaluation d'une offre.

```
skill/
  setup/SKILL.md            # D6 : configuration initiale, une fois
  SKILL.md                  # court : règles absolues, modèle en 5 étapes, aiguillage
  references/
    profile-schema.md       # structure du profil et de la base factuelle
    scoring.md              # grille de cotation, configurable
    channels/
      job-boards.md         # Indeed, sites carrières, ATS (repris de l'original)
      linkedin.md           # contraintes, messages, profil
    playbooks/
      continuous-apply.md   # CU1
      networking-outreach.md# CU2
    interview-offer.md      # entrevue, offre (repris de l'original, hors CU)
  templates/                # structures de lettre et de message seulement ; aucun gabarit de CV (D3)
  scripts/                  # étapes déterministes (rendu PDF, suivi, file d'attente)
```

Données de la personne, **hors du repo** : profil, base de réalisations, gabarit de CV fourni par l'utilisateur, suivi, dossiers de candidatures. La configuration personnelle va dans un fichier local ignoré par git, pas dans `CLAUDE.md` comme le fait le skill de Matt Pocock.

Le gabarit de CV : l'agent ne le modifie jamais. Chaque candidature produit une copie dans son propre dossier.

Principe de généricité : `SKILL.md` ne connaît que les cinq étapes. Les canaux et les scénarios sont des modules chargés selon le contexte. Ajouter un cas d'usage = ajouter un playbook, pas modifier le noyau.

## 5. Ce qu'on garde, retire ou ajoute par rapport à l'original

**Garder :** règles absolues, correspondance exigence → preuve, limite de deux pages, vérification visuelle du PDF, dossier par candidature, suivi des statuts, notes par plateforme (Workday, SuccessFactors…).

**Retirer ou déplacer :**
- Profil et parcours remplis dans `SKILL.md` : à sortir vers des données locales.
- Hypothèses québécoises (préavis de démission, tutoiement/vouvoiement, langue française par défaut) : à rendre configurables (D4).
- Étapes entrevue, références, offre et démission : utiles mais hors des deux cas d'usage. À isoler dans un module séparé, éventuellement un autre skill.

**Ajouter :**
- Apprentissage du profil : entrevue de départ par rondes de questions avec réponse recommandée, puis mise à jour progressive (D7, D8).
- Skill de mise en place (D6).
- Mode planifié avec file d'attente de validation.
- Playbook de prise de contact (CU2) et brouillons de messages.
- Traçabilité de chaque affirmation vers la base factuelle.
- Mise à jour du profil LinkedIn.

## 6. Critères de succès (à affiner)

- CU1 : à partir de 3 offres réelles, le skill produit CV + lettre sans aucune affirmation hors base factuelle, et met le tout en file d'attente sans rien envoyer.
- CU2 : à partir d'une liste de 20 personnes fictives, le skill en retient celles qui correspondent aux intérêts, avec la raison, et produit des brouillons de messages.
- Aucun envoi externe sans validation explicite.
- Un troisième cas d'usage (ex. : candidature spontanée, stage) s'ajoute en écrivant uniquement un playbook.

## 7. Questions ouvertes

1. ~~Mémoire~~ : résolue, voir section 9. Reste à décider si le profil vit dans `${CLAUDE_PLUGIN_DATA}` (effacé à la désinstallation, sauf `--keep-data`) ou dans un dossier choisi par l'utilisateur via `userConfig` (recommandé : survit à tout et reste visible pour la personne).
2. Formats de gabarit à supporter (Word, LaTeX, HTML, Google Docs) : le skill doit-il être indifférent au format, ou en supporter une liste précise ?
3. Où tourne le cron : tâche planifiée du bureau (machine allumée, accès aux fichiers locaux) ou dans le nuage (clone frais du repo, pas de fichiers locaux, connecteurs claude.ai seulement). Voir section 9. Pour un profil local, le bureau est le choix naturel.
4. Emplacement par défaut des données personnelles hors du repo, et comment le skill de mise en place le propose.
5. Troisième cas d'usage : non pas à construire, mais à utiliser comme **test de généricité** (voir section 6). Critère : s'il exige une modification du noyau, la généricité a échoué. Candidats : candidature spontanée (cible = entreprise, pas d'offre) et un cas hors emploi (bourse, demande de logement).
6. Jeu de gabarits de test fictifs (2 ou 3, de structures très différentes, avec de fausses données) à versionner dans un dossier de tests, séparé de `memory/`.

Résolues : mode semi-automatique (D1), textes à coller pour LinkedIn (D2), gabarit fourni par l'utilisateur (D3), langue de l'utilisateur (D4).

## 8. Connecteurs

Disponibles dans l'environnement actuel, par ordre de recommandation :

| Connecteur | Rôle | Statut |
|---|---|---|
| Gmail | Brouillons de courriels de candidature, suivi des réponses | Recommandé |
| Google Drive / Docs | Stocker le gabarit et les copies de CV | Recommandé |
| Google Sheets | Tableau de suivi des candidatures | Recommandé |
| Google Calendar | Entrevues, rappels de suivi | Utile |
| Notion, Claude Docs | Alternatives pour le suivi et les documents | Optionnel |
| Slack, Asana, Linear, HubSpot, monday.com, Figma, Canva, Box, Intercom | | Peu pertinents |

Aucun connecteur LinkedIn ni Indeed. Principe D5 : tout fonctionne en fichiers locaux ; un connecteur est une amélioration, jamais une condition. Le skill de mise en place détecte ce qui est disponible et le propose.

## 9. Mémoire, configuration et planification dans Claude Code

Source : documentation de Claude Code (code.claude.com), lue le 2026-12-10. C'est la documentation du fabricant, donc la seule source faisant autorité sur son propre produit ; non recoupée avec d'autres sources.

**Mémoire et données**
- Un skill n'a **pas de stockage propre**. La mémoire automatique (`~/.claude/projects/<projet>/memory/`) appartient au projet, pas au skill ou au plugin.
- Un plugin dispose d'un répertoire de données persistant, `${CLAUDE_PLUGIN_DATA}` (`~/.claude/plugins/data/<id>/`). Il survit aux mises à jour et est supprimé à la désinstallation, sauf `--keep-data`.
- `${CLAUDE_PLUGIN_ROOT}` change à chaque version : ne jamais y écrire d'état.
- Un `CLAUDE.md` à la racine d'un plugin n'est pas chargé : les instructions vont dans un skill.

**Configuration à l'installation**
- `userConfig` dans `plugin.json` : champs typés (texte, nombre, booléen, dossier, fichier) avec titre, description, valeur par défaut, option `required` et `sensitive`.
- Une boîte de dialogue s'affiche à l'installation ; elle se rouvre avec `/plugin configure`.
- Convient à : langue, domaine, dossier des données, chemin du gabarit de CV. Complète le skill de mise en place (D6) pour les questions qui demandent une conversation.

**Planification**
- **Un plugin ne peut pas livrer de cron.** Aucun composant de planification n'existe. L'utilisateur crée la tâche, et le skill de mise en place peut le guider ou la proposer.
- Tâches planifiées du bureau : s'exécutent sur la machine, dans un dossier local, seulement si l'application est ouverte et l'ordinateur éveillé. Un passage de rattrapage dans les 7 jours.
- Tâches dans le nuage (`/schedule`) : intervalle minimal d'une heure, aperçu de recherche, clone frais du repo sans fichiers locaux, connecteurs claude.ai seulement.
- Tâches de session (`CronCreate`, `/loop`) : actives seulement pendant que Claude Code tourne.
- L'extension Chrome n'est documentée que pour les sessions interactives. Les exécutions planifiées ne doivent pas en dépendre, ce qui confirme la limite à la lecture d'offres publiques.

**Conséquences pour le design**
- Le skill de mise en place doit expliquer et aider à créer la tâche planifiée, puisque le plugin ne peut pas l'embarquer.
- La file d'attente de validation doit être dans le dossier de données de la personne, lisible aussi quand le cron a tourné sans session ouverte.
