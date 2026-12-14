#!/usr/bin/env bash
set -euo pipefail
# Usage: ./destroy.sh <nom-de-stack> [region]
STACK_NAME="${1:?Nom de stack manquant}"
REGION="${2:-us-east-1}"
MEDIA_BUCKET="$STACK_NAME-media"

echo "Suppression de la stack $STACK_NAME dans $REGION ..."
aws cloudformation delete-stack --stack-name "$STACK_NAME" --region "$REGION"
aws cloudformation wait stack-delete-complete --stack-name "$STACK_NAME" --region "$REGION"

# Le bucket média a DeletionPolicy: Retain : on le vide puis on le supprime explicitement.
if aws s3api head-bucket --bucket "$MEDIA_BUCKET" 2>/dev/null; then
  echo "Vidage du bucket $MEDIA_BUCKET ..."
  aws s3 rm "s3://$MEDIA_BUCKET" --recursive
  aws s3api delete-bucket --bucket "$MEDIA_BUCKET" --region "$REGION"
fi
echo "Ressources supprimées. Vérifier : aws cloudformation list-stacks --stack-status-filter DELETE_COMPLETE"
