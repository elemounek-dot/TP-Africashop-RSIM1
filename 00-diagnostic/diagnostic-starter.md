# Diagnostic du starter — AfricaShop

Objet : transformer les faiblesses volontaires de `infra/starter-ec2.yaml` en risques métier explicites. Chaque ligne est reliée à une exigence de la section 3.1 du brief.

| # | Faiblesse observée dans le starter | Exigence violée | Risque métier | Correction apportée par l'architecture cible |
|---|---|---|---|---|
| 1 | Une seule EC2 publique, sans ALB ni ASG, dans le VPC par défaut | NF-01, NF-02 | Un arrêt d'instance, un redémarrage ou un pic de trafic rend le site totalement indisponible ; aucune maintenance sans coupure | VPC dédié 2 AZ, ALB public, ASG 2→12 instances sur 2 AZ, health check `/api/health` |
| 2 | Aucune répartition de charge ; `GET /api/info` montre toujours la même instance / AZ | NF-01, NF-08 | Aucune preuve de résilience à la perte d'une AZ ; croissance ×3 impossible sans refonte | ALB + cible multiple + ASG ; la perte d'une instance est absorbée automatiquement |
| 3 | Base **SQLite sur le disque de l'instance** | NF-05, NF-07 | Commandes et stocks perdus si l'instance est remplacée ; aucune sauvegarde restaurable ; RPO/RTO inconnus | RDS PostgreSQL chiffré dans sous-réseaux privés, sauvegardes 7 j, PITR, Multi-AZ en M1 |
| 4 | Photos des vendeurs stockées sur le disque local et servies par l'instance | NF-04, NF-07 | Perte des photos au remplacement ; upload consomme CPU/bande passante de l'API ; pas de CDN | Bucket S3 privé, URL pré-signée 5 min, upload direct navigateur → S3, diffusion via CloudFront + OAC |
| 5 | Instance avec IP publique, exposée directement à Internet | NF-05 | Surface d'attaque brute (SSH/API), aucun filtrage ni defense in depth | Instances sans IP publique dans des sous-réseaux privés ; seul l'ALB est public |
| 6 | Groupes de sécurité permissifs (ports ouverts à `0.0.0.0/0`) | NF-05 | Mouvement latéral, scan, exploitation de services non nécessaires | SG chaînés : Internet → ALB (80/443), ALB → API (8080), API → RDS (5432) uniquement |
| 7 | Identifiants / secret de base intégrés au user data ou au code | NF-05 | Fuite de secret via `DescribeLaunchTemplateUserData`, logs ou commit Git | Secrets Manager géré par RDS ; politique IAM d'accès en lecture seule au secret |
| 8 | Pas de TLS de bout en bout ; trafic HTTP interne en clair | NF-05 | Interception possible sur réseaux mobiles ; conformité PCI affaiblie | CloudFront HTTPS (domaine par défaut en lab, ACM en production), chiffrement RDS/S3/EBS |
| 9 | Aucun CDN ; contenus statiques servis depuis une seule région | NF-03 | TTFB élevé en Afrique de l'Ouest, pages lourdes sur 3G/4G, coût de sortie élevé | CloudFront avec OAC, cache des pages/CSS/JS/photos, `/api/*` sans cache |
| 10 | Paiement simulé dont le secret de signature est connu du navigateur | NF-06 | N'importe qui peut marquer une commande comme payée ; périmètre PCI mal défini | PSP certifié PCI DSS, redirection / champs hébergés, webhook signé avec secret dans Secrets Manager, SAQ A |
| 11 | Aucune sauvegarde ni restauration testée | NF-07 | RPO/RTO non mesurés ; incident = perte définitive des données | Sauvegardes automatiques + PITR, restauration chronométrée, procédure documentée |
| 12 | Aucune alarme ni journalisation exploitable | NF-10 | Incident détecté par le client, pas par l'équipe ; impossible d'expliquer une panne | CloudTrail, 4 signaux (trafic, erreurs, latence, saturation), tableau de bord et alarmes CloudWatch |

## Ce que le jury attend en soutenance

- Savoir montrer, pour chaque ligne, **la commande ou la capture** qui prouve la correction (ex. `/api/info` qui change d'AZ).
- Ne pas présenter le starter comme « cassé par bug » mais comme **un choix de démonstration** volontairement naïf.
- Relier la ligne 10 à la question du client : « pourquoi AfricaShop ne voit jamais de numéro de carte ? » → réponse SAQ A.
