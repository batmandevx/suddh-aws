#!/usr/bin/env bash
# Publish the public map to the Amplify app created by cloud/deploy.sh (manual deploy, no repo link).
# Usage: web/deploy.sh [stage]
set -euo pipefail
cd "$(dirname "$0")"
STAGE="${1:-dev}"
REGION="${AWS_REGION:-ap-south-1}"
STACK="shuddh-${STAGE}"

node app.test.js

out() { aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
API_URL="$(out ApiUrl)"; APP_ID="$(out WebAppId)"; WEB_URL="$(out WebUrl)"
MAP_KEY="$(aws location describe-key --region "$REGION" --key-name "$(out MapsKeyName)" --query Key --output text)"

DEMO_HASH=""
[ -s ../cloud/.demo-record-hash ] && DEMO_HASH="$(tr -d '[:space:]' < ../cloud/.demo-record-hash)"

BUILD="$(mktemp -d)"
trap 'rm -r -- "$BUILD"' EXIT
cp -R index.html style.css app.js img "$BUILD/"
printf 'window.SHUDDH = %s;\n' "$(python3 -c 'import json,sys; print(json.dumps({"apiUrl": sys.argv[1], "mapKey": sys.argv[2], "region": sys.argv[3], "demoRecordHash": sys.argv[4]}))' "$API_URL" "$MAP_KEY" "$REGION" "$DEMO_HASH")" > "$BUILD/config.js"
(cd "$BUILD" && zip -qr site.zip index.html style.css app.js config.js img)

DEP="$(aws amplify create-deployment --region "$REGION" --app-id "$APP_ID" --branch-name main --output json)"
JOB="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["jobId"])' <<<"$DEP")"
URL="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["zipUploadUrl"])' <<<"$DEP")"
curl -sSf -X PUT -H "Content-Type: application/zip" --data-binary "@$BUILD/site.zip" "$URL" >/dev/null
aws amplify start-deployment --region "$REGION" --app-id "$APP_ID" --branch-name main --job-id "$JOB" >/dev/null
echo "Published: $WEB_URL"
