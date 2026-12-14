#!/usr/bin/env bash
set -euo pipefail
# Usage: ./deploy.sh <nom-de-stack> [params.json]
# Le bucket ArtifactsBucket doit être renseigné dans le fichier de paramètres.
STACK_NAME="${1:?Nom de stack manquant}"
PARAMS="${2:-$(dirname "$0")/../cloudformation/params-lab-l3.json}"
REGION="${AWS_REGION:-us-east-1}"
TEMPLATE="$(dirname "$0")/../cloudformation/africashop-target.yaml"

if ! grep -q '"ParameterKey": "ArtifactsBucket"' "$PARAMS"; then
  echo "ERREUR: ArtifactsBucket absent de $PARAMS" >&2
  exit 1
fi

aws cloudformation validate-template --template-body "file://$TEMPLATE" --region "$REGION" >/dev/null

if aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" >/dev/null 2>&1; then
  aws cloudformation update-stack \
    --stack-name "$STACK_NAME" \
    --template-body "file://$TEMPLATE" \
    --parameters "file://$PARAMS" \
    --capabilities CAPABILITY_NAMED_IAM \
    --region "$REGION" || echo "Aucune mise à jour nécessaire."
  aws cloudformation wait stack-update-complete --stack-name "$STACK_NAME" --region "$REGION" 2>/dev/null || true
else
  aws cloudformation create-stack \
    --stack-name "$STACK_NAME" \
    --template-body "file://$TEMPLATE" \
    --parameters "file://$PARAMS" \
    --capabilities CAPABILITY_NAMED_IAM \
    --tags Project=africashop Owner="$STACK_NAME" \
    --region "$REGION"
  aws cloudformation wait stack-create-complete --stack-name "$STACK_NAME" --region "$REGION"
fi

echo "Stack $STACK_NAME déployée dans $REGION"
aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" \
  --query 'Stacks[0].Outputs' --output table
