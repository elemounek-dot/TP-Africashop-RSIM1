# TP Africashop RSIM1 - Dossier d'architecture AWS

**Groupe :** Groupe-AfricaShop  **Rôles :** architecte / sécurité / coûts / exploitation  
**Parcours :** L3 Cloud Foundations ou M1 Cloud Architecting  
**Version :** 1.0 — à exporter en PDF (15 pages maximum, hors annexes)

---

## Synthèse exécutive (1 page)

AfricaShop veut une boutique e-commerce accessible 24/7, capable d'absorber 100 000 visiteurs simultanés en pointe, avec des photos servies rapidement en Afrique de l'Ouest et des données clients protégées, pour un budget de 50 000 USD la première année.

Nous proposons une architecture **three-tier multi-AZ** :

- **Entrée** : CloudFront (HTTPS, cache, OAC) + AWS WAF en M1.
- **Applicatif** : ALB public dans deux sous-réseaux publics, Auto Scaling group de 2 à 12 instances **sans IP publique** dans deux sous-résseaux privés.
- **Données** : RDS PostgreSQL chiffré dans deux sous-réseaux privés, sauvegardes 7 jours + PITR, Multi-AZ en M1 ; photos dans un bucket S3 privé avec upload par URL pré-signée.
- **Exploitation** : Secrets Manager (mot de passe géré par RDS), IAM moindre privilège, CloudTrail, quatre alarmes CloudWatch et un tableau de bord.

Le coût estimé est d'environ **376 USD/mois au lancement** et **1 080 USD/mois en fin d'année**, soit environ **6 000 USD la première année** : le budget est largement respecté et la marge finance la croissance de l'année 2. Le point de départ naïf (une EC2, SQLite, photos sur disque) est remplacé intégralement par une infrastructure décrite en CloudFormation, redéployable en une commande.

---

## 1. Analyse du besoin : des souhaits aux exigences

### 1.1 Exigences retenues

Les dix exigences NF-01 à NF-10 du brief sont reprises sans assouplissement. Les cibles mesurables qui servent de critères de validation sont :

| ID | Cible | Mesure prévue |
|---|---|---|
| NF-01 | ≥ 99,9 % / mois, survie à la perte d'une AZ | Arrêt d'une instance + capture `/api/info` |
| NF-02 | ≈ 6 700 req/s CDN, ≈ 1 300 req/s origine, p95 < 500 ms | Test Locust + métriques ALB |
| NF-03 | TTFB < 200 ms EU/NA, < 400 ms AO, pages < 1,5 Mo | `curl -w` + Lighthouse mobile |
| NF-04 | Upload direct S3, URL 5 min, 5 Mo max, JPEG/PNG/WebP | `POST /api/uploads/presign` + PUT navigateur |
| NF-05 | KMS au repos, TLS 1.2+, base non publique, CloudTrail | `describe-db-instances`, `GetBucketEncryption` |
| NF-06 | Aucune carte traitée, PSP PCI DSS, SAQ A | Revue du flux de paiement |
| NF-07 | RPO ≤ 15 min / RTO ≤ 1 h (AZ) ; RPO ≤ 24 h / RTO ≤ 8 h (région) | Restauration PITR chronométrée |
| NF-08 | 2 → 12 instances automatiques, ×3/an sans refonte | Graphe ASG pendant le test |
| NF-09 | ≤ 50 000 USD/an, pilote < 300 USD/mois, alerte 80 % | Pricing Calculator + budget |
| NF-10 | IaC 100 %, 4 signaux supervisés | `delete-stack` + redéploiement, dashboard |

### 1.2 Du visiteur simultané à la requête par seconde

La loi de Little donne : λ = L / W = 100 000 / 15 s ≈ **6 700 requêtes/s** vues par CloudFront. Avec 80 % servis depuis le cache, l'origine reçoit ≈ **1 300 req/s**. À 250 req/s par instance `t4g.medium` à 70 % CPU, il faut théoriquement 6 instances, 8 avec une marge de 50 % ; nous fixons donc `MaxSize = 12` pour absorber la montée en charge pendant le démarrage des instances. Ces chiffres sont des **hypothèses** : la section 7 les confronte à la mesure.

### 1.3 Ambiguïtés soumises au client et hypothèses retenues

| Question au client | Hypothèse retenue faute de réponse |
|---|---|
| Les 100 000 visiteurs sont-ils anonymes ? Taux de conversion ? | Pointe majoritairement anonyme, ~2 % de commandes |
| « Croissance 200 % » = ×2 ou ×3 ? | ×3 (200 % d'augmentation), valeur la plus prudente |
| Données à conserver au Sénégal / sur le continent ? | Hébergement Paris, transferts encadrés ; Wavelength Dakar en option |
| Quel PSP / agrégateur Mobile Money est sous contrat ? | Aucun : intégration future via redirection + webhook signé |
| Qui exploite la nuit et le week-end ? | Astreinte légère, alertes SMS/email, pas d'intervention systématique |
| Le budget inclut-il support, outils tiers, recette ? | Oui, support Developer inclus ; recette arrêtée hors production |

### 1.4 Contexte réglementaire

- **PCI DSS v4.0.1** : AfricaShop ne voit jamais de numéro de carte. Paiement par redirection ou champs hébergés chez un PSP certifié ; webhook serveur-à-serveur signé avec un secret stocké dans Secrets Manager. Périmètre réduit au **SAQ A**. Le Mobile Money passe par un agrégateur selon le même principe.
- **Loi sénégalaise n° 2008-12** (CDP) : déclaration des traitements, sécurité des données, encadrement des transferts hors du Sénégal ; texte à vérifier à la remise. Clients européens : RGPD en sus.
- **Réseau mobile** : pages < 1,5 Mo, photos redimensionnées et servies par CloudFront, upload direct sans transit par l'API.

### 1.5 Choix de région (comparaison)

| Région | Avantage | Inconvénient | Décision |
|---|---|---|---|
| `eu-west-3` (Paris) | Meilleur compromis latence/prix pour l'Europe et l'Afrique de l'Ouest via CloudFront ; prix inférieur à af-south-1 | Données hors continent | **Retenue pour la production** |
| `af-south-1` (Le Cap) | Données sur le continent, réponse à la contrainte CDP | > 6 000 km de Dakar, coûts plus élevés, moins de services | Écartée, sauf exigence légale future |
| `us-east-1` | Seule région autorisée dans le Learner Lab, WAF CLOUDFRONT y est créé | Latence moyenne depuis l'Afrique | **Utilisée pour le lab uniquement** |

La zone AWS Wavelength de Dakar (Sonatel, avril 2025), filiale de `eu-west-3`, est une option si une exigence de traitement local apparaît : elle ajoute une facturation d'instance et de transfert, non justifiée au lancement.

---

## 2. Diagnostic du starter

Le tableau complet (12 lignes) est dans `00-diagnostic/diagnostic-starter.md`. Les quatre faiblesses structurantes sont :

1. **Tout repose sur une instance publique** : ni ALB, ni ASG, ni redondance (NF-01, NF-02).
2. **SQLite et photos sur le disque local** : une commande ou une photo disparaît avec l'instance (NF-04, NF-07).
3. **Réseau et secrets naïfs** : VPC par défaut, SG ouverts, secret dans le user data (NF-05).
4. **Paiement simulé côté navigateur** : signature connue du client, donc contournable ; exposition PCI mal cadrée (NF-06).

Chaque faiblesse est reliée à une exigence et à un risque métier, puis corrigée par une ressource nommée du template CloudFormation.

---

## 3. Architecture cible

Le schéma (`01-architecture/architecture.drawio`, `.svg`, `.png`) montre deux AZ et les flux numérotés suivants :

1. Utilisateur → **CloudFront** (HTTPS, domaine `*.cloudfront.net` en lab).
2. Pages/CSS/JS → **S3 frontend** via **OAC** (bucket non public, policy conditionnée au `aws:SourceArn` de la distribution).
3. Photos : navigateur → `POST /api/uploads/presign` → URL signée 5 min → **PUT direct S3**, puis affichage via `/media/*` et CloudFront.
4. `/api/*` → **ALB** sans cache (Origin Request Policy `AllViewer`) → **ASG** sur deux sous-résseaux privés.
5. API → **RDS PostgreSQL** sur le port 5432, groupe de sécurité chaîné, secret lu dans **Secrets Manager**.
6. Logs/métriques → **CloudWatch**, événements → **SNS** (bonus).

### 3.1 Justification des services (format imposé 5.2)

| Service | Rôle dans AfricaShop | Exigence | Alternative écartée et pourquoi | Coût mensuel (launch → fin d'année) |
|---|---|---|---|---|
| CloudFront | CDN, HTTPS, cache des pages et photos | NF-03, NF-05 | Servir depuis l'ALB seul : TTFB élevé en AO et coût de sortie | 141 → 393 USD |
| AWS WAF (M1) | Rules managées + limite 100 req/min/IP | NF-05, NF-02 | SG seuls : pas de protection applicative (SQLi, rate) | inclus / ~6 USD |
| ALB | Répartition `/api/*` vers l'ASG, health check `/api/health` | NF-01, NF-02 | NLB : pas de routage HTTP ni de health check applicatif | 22 → 30 USD |
| EC2 ASG (t4g.medium) | API FastAPI, 2 → 12 instances | NF-02, NF-08 | ECS Fargate : moins de contrôle sur le warm-up et plus cher à ce volume | 35 → 210 USD |
| Amazon RDS PostgreSQL | Commandes, vendeurs, produits, stock | NF-05, NF-07 | DynamoDB : modèle relationnel et transactions plus complexes en NoSQL | 35 → 75 USD |
| Secrets Manager | Mot de passe maître géré par RDS, secret PSP | NF-05, NF-06 | Mot de passe en user data : fuite et rotation impossible | inclus |
| S3 (privé) | Photos vendeurs + artifacts de code | NF-04, NF-07 | EBS sur instance : perte au remplacement, pas d'upload direct | 4 → 8 USD |
| NAT Gateway + endpoint S3 | Sortie contrôlée des instances privées | NF-05, NF-09 | IP publique sur chaque instance : surface d'attaque | 78 → 135 USD |
| CloudWatch + CloudTrail | 4 signaux, dashboard, audit | NF-10 | Logs uniquement sur l'instance : disparition avec elle | 17 → 30 USD |
| SNS (bonus M1) | Événements de commande, découplage | NF-08 | Appel synchrone : couplage fort et perte en cas d'erreur | ~0 → 2 USD |
| AWS Backup | Sauvegardes et test de restauration | NF-07 | Snapshot manuel : oubli humain, RPO non mesuré | 5 → 10 USD |

Tout service du schéma figure dans ce tableau, et réciproquement.

---

## 4. Sécurité et conformité

### 4.1 Moindre privilège

Le lab utilise `LabInstanceProfile` (contrainte imposée). La politique de production est fournie dans `02-iac/iam/instance-policy.json` :

- `secretsmanager:GetSecretValue` uniquement sur le secret RDS `rds!db-africashop-*` ;
- `s3:PutObject` / `s3:GetObject` uniquement sur `products/*` du bucket média ;
- `sns:Publish` uniquement sur le topic `africashop-orders-*` ;
- une instruction **Deny** explicite sur `s3:DeleteBucket` et `s3:DeleteObject` : même une instance compromise ne peut pas effacer toutes les photos (question type d'oral n°5).

### 4.2 Réseau et chiffrement

- Instances **sans IP publique** ; packages installés via le NAT Gateway (`yum/dnf`, `pip`). En production, des endpoints d'interface (EC2, Secrets Manager, SNS) réduiraient la dépendance au NAT.
- Groupes de sécurité chaînés : Internet → ALB (80/443) ; ALB → API (8080) ; API → RDS (5432). Aucun accès direct à la base.
- Chiffrement : RDS `StorageEncrypted: true`, volumes EBS gp3 chiffrés, S3 SSE-S3 (KMS à activer si la clé doit être gérée par AfricaShop), TLS CloudFront en bout côté client.
- IMDSv2 obligatoire (`HttpTokens: required`) et hop limit 1 contre le vol de credentials via SSRF.
- Tags `Project=africashop` et `Owner=<groupe>` sur toutes les ressources ; aucun secret dans Git (vérification `git log`).

### 4.3 Paiement et données personnelles

Le starter signe la notification de paiement dans le navigateur : un attaquant peut donc marquer une commande comme payée. En production :

1. le client est redirigé vers la page du PSP (ou champs hébergés) ;
2. AfricaShop ne reçoit **jamais** le numéro de carte ;
3. le webhook serveur-à-serveur est vérifié avec une signature HMAC dont le secret est dans Secrets Manager, avec **idempotence** par identifiant d'événement ;
4. le périmètre PCI est limité au questionnaire **SAQ A**.

Les données clients sont déclarées auprès de la CDP ; les transferts hors Sénégal sont documentés, et les clients UE relèvent du RGPD.

---

## 5. Sauvegarde et reprise (PRA)

| Scénario | Cible | Dispositif | Procédure de test |
|---|---|---|---|
| Perte d'une instance / AZ | RPO ≤ 15 min, RTO ≤ 1 h | ASG multi-AZ, health check ELB,AMI + user data reproductibles | Terminer une instance, chronométrer `/api/info` sur une nouvelle AZ |
| Perte logique de données | RPO ≤ 15 min | PITR RDS (retention 7 j) | Restaurer à `T-15 min` dans une nouvelle instance, comparer le nombre de commandes |
| Perte de région | RPO ≤ 24 h, RTO ≤ 8 h | Snapshot RDS copié + bucket S3 répliqué (bonus M1) | Restauration dans une deuxième région, chronométrage |

Résultat à renseigner après manipulation en Learner Lab : RPO mesuré = non mesuré (PITR à restaurer), RTO mesuré = non mesuré (chronométrage à faire). La restauration doit être **réalisée**, pas seulement supposée ; une capture de la nouvelle instance et l'horodatage font foi.

---

## 6. Charge et dimensionnement corrigé

Test fourni :

```bash
pip install locust
locust -f loadtest/locustfile.py --host https://<distribution>.cloudfront.net \
       --headless -u 300 -r 20 -t 10m --csv resultats
```

À compléter avec les mesures réelles :

| Mesure | Valeur théorique | Valeur mesurée | Écart / décision |
|---|---|---|---|
| Req/s par instance à 70 % CPU | 250 | Non mesuré en lab | Ajuster `MaxSize` et le seuil de target tracking après test Locust |
| p95 API | < 500 ms | Non mesuré en lab | Si > 500 ms : ajouter ElastiCache ou réduire les requêtes base |
| Instances au pic | 8 | Non mesuré en lab | Comparer au graphe ASG |
| Début de scale-out | ~2 min | Non mesuré en lab | Préchauffer avant les soldes (scheduled action) |

Le target tracking CPU à 60 % et une alarme `RequestCount > 60 000/min` ajoutant 2 instances couvrent le pic. Le préchauffage avant Black Friday est recommandé car le démarrage d'une instance + installation des dépendances prend plus que la fenêtre de pic.

---

## 7. Coûts

La grille complète est dans `03-dossier/couts.csv` ; le lien AWS Pricing Calculator reste à générer et coller avant la remise (estimation détaillée non partagée à ce stade).

| Poste | Lancement USD/mois | Fin d'année USD/mois |
|---|---:|---:|
| CDN et protection | 141 | 393 |
| Calcul | 35 | 210 |
| ALB | 22 | 30 |
| Réseau (NAT + transferts) | 78 | 135 |
| RDS | 35 | 75 |
| S3 | 4 | 8 |
| Identité / emails | 10 | 160 |
| Supervision et sécurité | 17 | 30 |
| Sauvegarde | 5 | 10 |
| Support | 29 | 29 |
| **Total** | **376** | **1 080** |

Ordre de grandeur annuel : ~6 000 USD, contre 50 000 USD de budget. Leviers discutés : forfaits CloudFront (Pro à 15 USD/mois, WAF inclus) contre le paiement à l'usage ; Graviton (-20 %) ; Savings Plans après mesure ; endpoint gateway S3 (gratuit) pour éviter le NAT ; rétention des logs limitée ; arrêt des environnements hors production. La marge est affectée à la croissance de l'année 2 et à une réserve pour aléas, pas consommée pour « remplir » le budget.

---

## 8. Plan de déploiement et exploitation

| Étape | Jours | Résultat vérifiable |
|---|---|---|
| 1. Diagnostic | J1–J2 | Site en HTTPS via CloudFront, bucket non public, starter accessible, tableau ≥ 6 lignes |
| 2. IaC cible | J3–J6 | `/api/info` alterne entre deux AZ ; remplacement automatique ; `delete-stack` puis redéploiement |
| 3. Sécurité / PRA | J7–J8 | IAM rédigée, restauration chronométrée, alarmes testées, WAF bloque un test de débit (M1) |
| 4. Charge / coûts | J9–J10 | Graphe ASG, capacité mesurée, lien Pricing Calculator, lab vidé |

Exploitation courante : dashboard CloudWatch (trafic, erreurs, latence, saturation), CloudTrail pour l'audit, alarmes testées au moins une fois. En fin de séance, `scripts/destroy.sh` supprime la stack et le bucket média, sinon le NAT et RDS continuent de facturer.

---

## 9. Décisions, risques et limites connues

- **Lab ≠ production** : us-east-1, `LabInstanceProfile`, pas de Route53 ni d'ACM, types restreints. La production recommandée est `eu-west-3` avec un rôle IAM dédié, un certificat ACM et un domaine Route 53.
- **WAF CLOUDFRONT** doit être créé en `us-east-1` : en production, sortir la WebACL dans une pile séparée ou déployer la distribution dans cette région.
- **Secret RDS** : `ManageMasterUserPassword` crée le secret automatiquement ; si le lab le refuse, le désactiver et documenter la création manuelle du secret.
- **Bucket `Retain`** : la suppression de stack conserve le bucket média ; le script `destroy.sh` le vide et le supprime explicitement.
- **Pas de PSP réel** : le webhook signé est décrit, pas intégré ; c'est une limite assumée du simulation starter.

---

## 10. Déclaration d'assistants IA

Assistants utilisés : OpenCode / Big Pickle.  
Parties concernées : rédaction du dossier, diagnostic, génération du template CloudFormation et du schéma.  
Chaque membre du groupe est capable d'expliquer en soutenance le rôle de chaque ressource et chaque ligne du template, conformément à la règle du brief.

---

## Annexe A — Liste de contrôle avant remise

- [ ] Le dépôt se déploie de zéro en suivant uniquement le README.
- [ ] `git log` ne contient aucun secret.
- [ ] Chaque service du schéma figure dans le tableau 3.1 et inversement.
- [ ] RPO/RTO mesurés, pas supposés.
- [ ] Lien Pricing Calculator ouvert sans compte et cohérent avec le schéma.
- [ ] Toutes les stacks du lab supprimées, capture jointe.
- [ ] Déclaration IA complétée.

## Annexe B — Réponses courtes aux questions types

1. **AZ de la base tombe** : le health check ALB écarte l'instance, l'ASG en relance une dans l'autre AZ ; en Multi-AZ, RDS bascule automatiquement (quelques minutes) ; l'API relit le secret et se reconnecte via l'endpoint.
2. **Pas d'IP publique** : sécurité ; les paquets passent par le NAT Gateway, les appels S3 par l'endpoint gateway.
3. **Délai de scale-out** : ~2 min mesurées ; le réduire par une scheduled action avant les soldes et un AMI pré-bakée.
4. **Upload direct** : évite de saturer l'API et le NAT ; l'URL de 5 min limite la fenêtre d'abus et force une nouvelle autorisation.
5. **Ligne IAM** : instruction `Deny` sur `s3:DeleteBucket` / `s3:DeleteObject` dans `instance-policy.json`.
6. **RPO réel** : distance entre le dernier commit de données et le PITR choisi, mesurée lors de la restauration.
7. **Pourquoi cette région** : compromis latence/prix ; Wavelength Dakar = traitement local mais coût supplémentaire.
8. **Poste qui augmente le plus** : CDN et identité (MAU) quand le trafic triple.
9. **Client payé mais commande en attente** : vérifier le webhook dans les logs, sa signature, l'idempotence, puis la file SQS et le statut dans RDS.
