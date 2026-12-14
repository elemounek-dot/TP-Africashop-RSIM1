# TP Africashop RSIM1 - livrables du projet (L3 / M1)

Ce dossier contient les quatre livrables demandés dans le brief :

| Dossier | Contenu |
|---|---|
| `00-diagnostic/` | Tableau « faiblesse → exigence → risque » du starter EC2 |
| `01-architecture/` | Schéma d'architecture (source `draw.io`, `SVG`, `PNG`) |
| `02-iac/` | Template CloudFormation cible, paramètres, politique IAM, scripts de déploiement |
| `03-dossier/` | Dossier d'architecture (`dossier.md`, `dossier.html`, `dossier.pdf`) et estimation des coûts (`couts.csv`) |

## Hypothèses de départ

- Région de production recommandée : **`eu-west-3` (Paris)**. Région de déploiement dans le Learner Lab : **`us-east-1`** (contrainte du lab).
- Deux AZ, trois étages : public (ALB + NAT), privé applicatif (ASG), privé base (RDS).
- Périmètre M1 complet ; pour le L3, mettre `DBMultiAZ=false`, `EnableWaf=false`, `EnableSns=false` et se limiter à deux alarmes.
- Tags appliqués : `Project=africashop`, `Owner=<Owner>` (paramètre du template).

## Déploiement rapide (Learner Lab)

```bash
export AWS_REGION=us-east-1
export ARTIFACTS_BUCKET=africashop-<groupe>-artifacts
aws s3 mb s3://$ARTIFACTS_BUCKET
./02-iac/scripts/package.sh
./02-iac/scripts/deploy.sh africashop-<groupe> $ARTIFACTS_BUCKET
```

Vérifications : `GET /api/info` doit alterner entre deux instances de deux AZ ; supprimer une instance doit déclencher son remplacement.

⚠️ **Toujours exécuter `./02-iac/scripts/destroy.sh` en fin de séance** : NAT Gateway et RDS facturent à l'heure.

## Avertissements

- Le paiement du starter est simulé côté navigateur : ne jamais reproduire ce mécanisme en production. Voir la section PCI DSS du dossier.
- Aucun secret dans le dépôt. La politique IAM fournie est un **document de conception** : le lab utilise `LabInstanceProfile`, la production doit créer un rôle dédié.
- Les assistants IA utilisés pour produire ces livrables doivent être déclarés dans le dossier (section 12).
