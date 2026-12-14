#!/usr/bin/env bash
set -euo pipefail
# Usage: STARTER_DIR=/chemin/vers/africashop-starter ARTIFACTS_BUCKET=... ./package.sh
STARTER_DIR="${STARTER_DIR:?Définir STARTER_DIR (dépôt AfricaShop Starter)}"
ARTIFACTS_BUCKET="${ARTIFACTS_BUCKET:?Définir ARTIFACTS_BUCKET}"
APP_S3_KEY="${APP_S3_KEY:-africashop-app.zip}"
TMP="$(mktemp -d)"
cp -R "$STARTER_DIR/backend" "$TMP/backend"
cp -R "$STARTER_DIR/frontend" "$TMP/frontend"
(cd "$TMP" && zip -qr "$APP_S3_KEY" backend frontend)
aws s3 cp "$TMP/$APP_S3_KEY" "s3://$ARTIFACTS_BUCKET/$APP_S3_KEY"
rm -rf "$TMP"
echo "Code publié : s3://$ARTIFACTS_BUCKET/$APP_S3_KEY"
