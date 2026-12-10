# Conception : `profile-interview` (découverte de la personne)

Statut : brouillon v1, questions de la v0 tranchées. Branche : `needs-evaluation`. Priorité 1 du projet. Dépend de `needs.md` (D7, D8, D12) et de `setup-design.md`.

## 1. Rôle

Apprendre à connaître la personne par une conversation, et en tirer une **base factuelle** : la seule source dont `cv-tailor` et tous les autres skills ont le droit de tirer des affirmations. Relançable à tout moment pour compléter ou corriger. Lancé par l'utilisateur (`disable-model-invocation: true`) ; d'autres skills peuvent suggérer de le relancer quand ils découvrent un trou.

## 2. Principes

1. **Lire avant de demander.** Si la personne a un CV, un export LinkedIn, un portfolio, l'agent les lit d'abord et pose des questions de confirmation et de précision, pas de collecte à froid.
2. **Pas de « réponse recommandée » sur les faits.** Pour la structure de l'entrevue, oui. Pour les faits sur la personne, l'agent ne propose jamais une réponse inventée : il présente ce qu'il a *lu* (« D'après ton CV, tu as dirigé une équipe de 4 personnes : c'est exact ? ») et la personne confirme, corrige ou nie.
3. **Rondes courtes** : au plus 5 questions par ronde, posées ensemble, sur un seul sujet.
4. **Jamais de chiffre inventé.** Si la personne n'en a pas, la réalisation reste qualitative. Une estimation n'entre que si la personne la donne elle-même, et elle est étiquetée « estimation ».
5. **Sauvegarde progressive** : après chaque expérience complétée. L'entrevue peut s'arrêter et reprendre sans perte.
6. **Tout ce qui n'est pas confirmé est marqué comme tel** et n'est jamais utilisé dans un document.

## 3. Ce que « expérience » veut dire

Emploi, stage, projet scolaire, bénévolat, projet personnel, formation. Une étudiante (CU2) a surtout des projets et des cours : le skill ne doit pas supposer un parcours d'emploi linéaire.

## 4. Déroulement

| Phase | Contenu |
|---|---|
| 1. Matériel existant | Demander les documents disponibles ; les lire ; résumer ce qui a été compris |
| 2. Ligne du temps | Liste des expériences (quoi, où, quand) ; confirmation et ajouts |
| 3. Par expérience | Rondes de questions pour extraire les réalisations (voir 5) |
| 4. Compétences | Chaque compétence déclarée doit être reliée à des réalisations ; sinon : « déclarée, sans preuve » |
| 5. Voix et préférences | Ton souhaité, formulations propres à la personne, ce qu'elle veut mettre en avant, ce qu'elle refuse de mentionner |
| 6. Relecture | L'agent restitue la base ; la personne corrige ; rien n'est écrit avant confirmation |

## 5. Extraire une réalisation (phase 3)

Pour chaque expérience, des rondes de questions ouvertes, adaptées aux réponses :
- Qu'est-ce qui était à ta charge, et qu'est-ce qui a changé grâce à toi ?
- Avec quels outils, quelle équipe, quel budget, quelle échelle ?
- Quel résultat, comment le sais-tu (mesure, retour, décision) ?
- Qu'as-tu fait que personne ne t'avait demandé ?
- Qu'est-ce qui n'a pas marché, et qu'en as-tu appris ?

Si une réponse est vague, une seule relance précise, puis on passe. Pas d'interrogatoire.

## 6. Structure de la mémoire (`memory/profile/`)

| Fichier | Contenu |
|---|---|
| `identity.md` | Coordonnées, liens, statut de travail : seulement ce que la personne accepte d'enregistrer |
| `experiences.md` | Une entrée par expérience (identifiant E1, E2…) : nom, type, dates, contexte, responsabilités |
| `achievements.md` | Banque de réalisations (R1, R2…) |
| `skills.md` | Compétences, niveau déclaré, preuves (identifiants R) |
| `education.md` | Formation et certifications |
| `voice.md` | Ton, formulations préférées, exemples de textes de la personne |
| `open-questions.md` | Ce qui reste à confirmer ou compléter |

### Entrée d'une réalisation

```
R12
experience: E3
résumé: <une phrase>
contexte / action / résultat: <texte>
chiffre: <valeur> | aucun
nature du chiffre: confirmé | estimation de la personne | absent
outils: <liste>
compétences: <liste>
statut: confirmé | à confirmer
source: <document lu ou « dit par la personne » + date>
```

Règle pour les autres skills : **seules les entrées au statut « confirmé » peuvent apparaître dans un CV, une lettre ou un message**, et chaque affirmation cite son identifiant R. Ce lien rend la règle « ne rien inventer » vérifiable, pas seulement déclarée.

## 7. Relance et mises à jour

- Au démarrage : lire la base existante, dire ce qui est complet et ce qui manque, demander quoi faire.
- Les changements sont montrés en différences avant écriture (ajout, modification, suppression).
- Aucune duplication : une réalisation déjà connue est mise à jour, pas recréée.
- Fichiers lisibles et modifiables à la main par la personne ; l'agent les relit à chaque lancement.

## 8. Vie privée

- Ne rien enregistrer de ce que la personne a exclu dans `job-setup`.
- Ne pas demander d'informations sensibles (santé, statut d'immigration, situation familiale) sauf si un besoin précis l'exige, et le dire.
- Les noms de tiers (gestionnaires, références) : minimum nécessaire.

## 9. Cas limites à tester

- Personne sans CV : entrevue à froid.
- Étudiante sans emploi : projets et cours comme expériences.
- Chiffres inconnus : réalisations qualitatives, rien d'inventé.
- Réponses contradictoires entre le CV et la conversation : signalées et résolues par la personne.
- Interruption au milieu : reprise sans perte.
- Relance après six mois : mise à jour sans doublons.
- La personne veut mettre en avant quelque chose que rien ne soutient : l'agent le consigne comme « déclaré, sans preuve » et demande des preuves.

## 10. Critères de succès

- À partir d'un profil fictif avec un CV de départ, l'entrevue produit des réalisations avec identifiants, sans aucun chiffre qui ne vienne pas de la personne.
- Une relance n'écrase ni ne duplique rien.
- `cv-tailor` peut citer l'identifiant source de chaque phrase qu'il écrit.

## 11. Décisions

1. **Un fichier par catégorie** (tableau de la section 6). À revoir seulement si un parcours devient trop long.
2. **Une entrée non confirmée n'est jamais utilisable.** Lue dans un document ou déduite, elle reste « à confirmer » tant que la personne ne l'a pas validée.
3. **La voix est captée dès l'entrevue** (`voice.md`, phase 5).
