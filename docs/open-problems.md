# Problèmes ouverts

À régler au moment de l'implémentation. Chaque problème indique ce qui est établi, ce qui ne l'est pas, et les options.

## P1. Accès aux offres pour `job-discovery`

**Besoin.** `job-discovery` doit trouver de nouvelles offres (Indeed en particulier) pour les mettre dans la file d'attente, y compris en mode planifié, sans personne devant l'écran.

**Établi** (recherche du 2026-12-10, sources officielles quand elles étaient lisibles) :
- **LinkedIn** : pas d'API publique de recherche d'offres pour un individu ; les API d'offres sont réservées aux partenaires. Les conditions d'utilisation (§8.2) interdisent les robots, les extensions de navigateur et les méthodes automatisées pour accéder au service.
- **Indeed** : l'ancienne API publique de recherche est, selon des sources tierces, abandonnée (non confirmé par Indeed). Les conditions interdisent l'automatisation dans le processus de candidature ; `robots.txt` restreint les robots génériques et plusieurs agents d'IA sur les pages d'offres. Je n'ai pas lu de clause générale interdisant la lecture d'offres dans les conditions complètes.
- **Connecteur Indeed pour Claude (MCP, version bêta)** : existe, selon la page de documentation d'Indeed mise à jour le 2026-12-01. Connexion par compte Indeed gratuit. Outils : recherche d'offres, détail d'une offre, lecture du CV du profil Indeed, données d'entreprise. Voie sanctionnée par Indeed. Non confirmés : pays couverts, limites, prix.
- **Alertes par courriel** (Indeed, LinkedIn, Guichet-Emplois) : fonction normale pour un chercheur d'emploi ; lire sa propre boîte n'est pas du balayage.
- **Adzuna** : API gratuite sur clé ; l'usage pour une recherche d'emploi personnelle est permis ; attribution obligatoire. Couverture Canada et France non confirmée officiellement.
- **Guichet-Emplois (Canada)** : jeu de données ouvert mensuel (CSV), donc historique plutôt que « nouvelles offres ». Pas d'API en direct pour les offres.
- **France Travail** : API d'offres à accès restreint, les particuliers seraient exclus ; sources contradictoires, état actuel non vérifié.
- **Québec emploi / Données Québec** : aucune API d'offres trouvée.

**Option proposée par le propriétaire du projet : H Company** (agents de navigation, API et extension Chrome). Constats :
- Leurs propres conditions (§5.3) exigent le respect des conditions des sites visités ; l'utilisateur indemnise H en cas de violation. Un agent de navigation **déplace** le problème des conditions d'utilisation d'Indeed et de LinkedIn, il ne le supprime pas.
- Le contenu des pages et des captures d'écran passe par un tiers. Ne jamais y envoyer le profil ou les données personnelles ; limiter à des pages d'offres publiques.
- Les conditions de H interdisent de contourner les protections anti-robot et les CAPTCHA.
- Sources de H elles-mêmes, vérification indépendante de la conformité (SOC 2, ISO 27001, RGPD) et du lieu de traitement non faite.
- Production : l'extension Chrome n'est pas documentée pour les exécutions planifiées ; l'API des agents est la seule voie plausible pour le mode planifié.

**Pistes envisagées, de la moins risquée à la plus risquée** :
1. Alertes courriel lues par le connecteur Gmail, pages carrières publiques des employeurs, liens collés par la personne.
2. Connecteur Indeed de Claude, si disponible dans le pays et sans limite bloquante.
3. API Adzuna, si le Canada et la France sont couverts.
4. Agent de navigation (H Company) : seulement après lecture complète de leurs conditions et avec une décision explicite de la personne sur le risque de compte restreint.

**Note du 2026-12-10 :** le propriétaire du projet a connecté le connecteur Indeed à son compte et indique qu'il fonctionne, d'après lui. Non vérifié depuis cette session (le connecteur n'y était pas visible).

**À vérifier au moment de l'implémentation :**
- [ ] Disponibilité du connecteur Indeed pour ce compte et ce pays ; ce qu'il envoie et reçoit ; effet de l'outil « lecture du CV du profil » sur la vie privée.
- [ ] Adzuna : le Canada et la France sont-ils couverts avec une clé gratuite ?
- [ ] Clause d'Indeed sur la lecture automatisée d'offres (lecture complète des conditions).
- [ ] H Company : page de prix, lieu de traitement des données par région, durée de conservation (les conditions du produit sont incohérentes sur ce point).
- [ ] Fonctionnement en mode planifié (sans session authentifiée) de chaque piste.

**Décision actuelle (D17).** Le propriétaire du projet retient le **connecteur Indeed (MCP)** comme source d'offres de `job-discovery` : le skill donne seulement à l'agent l'instruction de l'utiliser, et sa configuration est une condition d'utilisation de la source. Les liens collés par la personne restent disponibles sans connecteur. Le problème reste ouvert tant que les points de la liste de vérification ci-dessus ne sont pas confirmés, en particulier la disponibilité du connecteur pour ce compte, sa couverture par pays, et son fonctionnement dans une tâche planifiée. L'agent de navigation (H Company) n'est pas retenu.

**Mise à jour (construction de `job-discovery`).** Le skill désigne les outils du connecteur par ce qu'ils font (chercher, lire une offre, lire les données d'une entreprise) et non par leur nom, parce que les noms réels des outils du connecteur Indeed ne sont pas connus ; il interdit tout outil qui lit le profil ou le CV de la personne. Les tests passent contre un faux connecteur (`tests/fake_indeed`). Le connecteur Indeed ne figure toujours pas dans `claude mcp list` sur la machine de développement (seuls les connecteurs Google y sont listés) : sa disponibilité, ses noms d'outils, sa couverture par pays et son fonctionnement en tâche planifiée restent à vérifier avec le vrai connecteur.
