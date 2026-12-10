# Conception : `job-setup` (skill de mise en place, D6)

Statut : brouillon v1, questions de la v0 tranchées. Branche : `needs-evaluation`. Dépend de `docs/needs.md` (décisions D1 à D20) et de `GLOSSARY.md`.

## 1. Rôle

Lancé **une fois** par l'utilisateur (`disable-model-invocation: true`), puis relancé au besoin. Il fixe les balises du projet : qui est la personne, ce qu'elle cherche, où vivent ses données, quel gabarit utiliser. Il n'apprend pas le parcours détaillé de la personne : c'est le rôle d'un skill séparé (section 6).

Principes :
- **Explorer avant de demander.** Tout ce que l'agent peut constater seul n'est pas demandé.
- **Une section à la fois**, avec une **réponse recommandée** à chaque question, formulée pour qu'un « oui » l'accepte.
- **Brouillon avant écriture** : la configuration est montrée et confirmée avant d'être enregistrée.
- **Relançable sans rien écraser** : si une configuration existe, la montrer et ne changer que ce que la personne demande.
- **Court.** Seules cinq questions sont obligatoires ; le reste a une valeur par défaut.

## 2. Phase 0 : exploration (aucune question)

| À constater | Comment | Sert à |
|---|---|---|
| Mode A (dev, tout dans le repo) ou B (plugin + dossier de travail) | présence de `skills/` dans le dossier courant, valeur de `userConfig` | Choisir où écrire |
| Configuration existante | lecture de `memory/config.md` | Passer en mode « mise à jour » |
| Connecteurs disponibles | outils présents (Gmail, Drive, Docs, Sheets, Calendar) | Proposer le suivi et les brouillons |
| Rendu de documents | outil de conversion Word → PDF disponible ? | Validation visuelle (D12) |
| Connecteur Indeed | présent parmi les outils ? | Activer la source d'offres de `job-discovery` (D17) ; sinon guider la personne pour l'ajouter ou se limiter aux liens collés |
| Langue de l'utilisateur | langue de ses messages | Langue par défaut |
| `.gitignore` | `memory/` et `out/` ignorés ? | Garde-fou données personnelles |

Si `.gitignore` n'ignore pas `memory/` et `out/` en mode A, l'agent le signale et propose de corriger **avant** d'écrire quoi que ce soit.

## 3. Phase 1 : questions

### Obligatoires

**Q1. Langue.** « Je travaille en <langue détectée>. Les CV et messages suivent la langue de l'offre ou du destinataire. Ça te convient ? »
Recommandé : oui. Enregistre : langue de travail, règle de langue des documents.

**Q2. Objectif.** « Qu'est-ce que tu veux accomplir ? » Choix multiples, tous liés à l'emploi (D13) : postuler à des offres, contacter des personnes (réseautage), candidature spontanée.
Effet : active les modules correspondants. Un objectif hors emploi est signalé comme hors portée.

**Q3. Domaine et ciblage.** Trois questions groupées, une réponse recommandée à chacune quand elle se déduit du gabarit ou du contexte :
- champ d'expertise ou domaine visé ;
- niveau (étudiant, début de carrière, intermédiaire, senior) ;
- contraintes : lieu, télétravail, exclusions (employeurs, secteurs).
Enregistre : critères de cotation (réutilisés par le tri des cibles).

**Q4. Gabarit.** « Donne-moi ton gabarit de CV (fichier Word ou lien Google Docs). » Si le gabarit n'existe pas encore, proposer d'en construire un simple après l'entrevue de profil.
Effet : analyse du gabarit (D12), production de la **carte du gabarit** montrée pour confirmation. Un format non supporté est signalé ici.

**Q5. Dossier de travail.** Mode B seulement : « Où veux-tu que je range ta mémoire et tes fichiers générés ? » Recommandé : un dossier dédié dans les documents de la personne. Mode A : confirmer `memory/` et `out/` du repo.

### Optionnelles (valeur par défaut, posées seulement si la personne veut les changer)

| Sujet | Défaut |
|---|---|
| Suivi des candidatures | Fichier local (Markdown ou tableur) ; Google Sheets si le connecteur est présent |
| Garde-fous | Rien n'est envoyé sans validation ; messages préparés à coller (D1, D2) |
| Informations à ne **jamais** enregistrer | Aucune ; la question est posée une fois, explicitement |
| Planification | Désactivée ; voir section 4 |
| Source d'offres | Connecteur Indeed si présent ; liens collés sinon |

## 4. Planification (D9)

Un plugin ne peut pas livrer de tâche planifiée (voir `needs.md`, section 9). Le skill de mise en place :
1. demande si la personne veut une recherche récurrente (défaut : non) ;
2. si oui, vérifie que le connecteur Indeed est configuré (D17) et demande la fréquence (recommandé : quotidienne) ;
3. rédige le texte de la tâche et **guide** l'utilisateur pour la créer dans Claude Desktop, avec le dossier de travail comme dossier de la tâche ;
4. rappelle les limites : l'application doit être ouverte et l'ordinateur éveillé ; la tâche lance `job-discovery` puis `cv-tailor` pour les cotes 1 et 2, prépare des brouillons et n'envoie jamais rien (ADR 0001). Aucune question n'est posée en mode planifié.

## 5. Ce qui est enregistré, et où

| Fichier (dans `memory/`) | Contenu |
|---|---|
| `config.md` | Langue, objectif, playbooks actifs, domaine, niveau, contraintes, critères de cotation, garde-fous, suivi, planification |
| `template-map.md` | Carte du gabarit confirmée (sections, styles, zones, limite de pages, langue) |
| `templates/` | Copie de référence du gabarit (Word) ou lien (Google Docs) |

Choix : tout sauf le chemin du dossier de travail vit dans `memory/config.md` et non dans `userConfig`. Raisons : `userConfig` ne prend que des valeurs simples, un fichier Markdown reste lisible et modifiable par la personne, et le fonctionnement est identique en mode A et en mode B. Le chemin du dossier de travail est la seule valeur dans `userConfig`.

Tout est écrit après confirmation d'un brouillon.

## 6. Séparation avec l'entrevue de profil

La mise en place doit rester courte. L'apprentissage du parcours (emplois, formation, réalisations, compétences, ce qui vaut la peine d'aller dans un CV) est un **second skill**, `profile-interview` :
- il pose des rondes de questions avec réponse recommandée (D7) ;
- il alimente `memory/profile/` et la base de réalisations avec des identifiants (R1, R2…) pour la traçabilité (3.4) ;
- il peut être relancé à tout moment pour compléter ou corriger ;
- la mise en place se termine en le proposant, sans l'imposer.

## 7. Cas limites à tester

- Relance avec configuration existante : rien n'est écrasé.
- Gabarit inutilisable : signalé, alternative proposée.
- Aucun connecteur : tout fonctionne en local.
- Mode A sans `.gitignore` : bloquant tant que non corrigé.
- Objectif hors emploi : signalé comme hors portée, sans improviser.
- Connecteur Indeed absent : la personne est guidée, ou la découverte se limite aux liens collés.
- La personne refuse de répondre à une question optionnelle : la valeur par défaut est utilisée.

## 8. Décisions

- Deux skills séparés : `job-setup` et `profile-interview`.
- Configuration dans `memory/config.md`, sauf le chemin du dossier de travail (dans `userConfig`).
- Nom : `job-setup`.
- Priorités du projet : (1) découverte de la personne (`profile-interview`), (2) adaptation du CV à une offre (`cv-tailor`). Le réseautage n'est qu'un exemple de tâche pour tester la généricité : aucun plafond ni réglage particulier n'est prévu pour lui.
