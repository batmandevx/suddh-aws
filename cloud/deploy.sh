#!/usr/bin/env bash
# Deploy the Shuddh cloud core with the plain AWS CLI (SAM CLI not required).
# Usage: cloud/deploy.sh [stage] [alert-email] [budget-email]
# Optional env: SENDER_EMAIL, OFFICER_DEFAULT, OFFICER_DIRECTORY (JSON) for cloud complaints.
set -euo pipefail
cd "$(dirname "$0")"

STAGE="${1:-dev}"
STACK="shuddh-${STAGE}"
REGION="${AWS_REGION:-ap-south-1}"
ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
ARTIFACTS="shuddh-artifacts-${ACCOUNT}-${REGION}"

python3 -m unittest discover -s tests -q
(cd functions/vote && python3 -m unittest test_handler -q)
(cd functions/agent && python3 -m unittest test_app -q)

# Strands Agents layer for the Ask Shuddh agent: Linux arm64 wheels for the Lambda runtime.
if [ ! -d .build/strands/python ]; then
  python3 -m pip install -q --target .build/strands/python -r functions/agent/requirements.txt \
    --platform manylinux2014_aarch64 --implementation cp --python-version 3.13 --only-binary=:all: || {
    # PyPI unreachable: reuse the layer this stack already published.
    rm -rf .build/strands
    LAYER_ARN="$(aws lambda list-layer-versions --region "$REGION" --layer-name "shuddh-strands-${STAGE}" \
      --query 'LayerVersions[0].LayerVersionArn' --output text)"
    curl -sf -o .build/strands.zip "$(aws lambda get-layer-version-by-arn --region "$REGION" --arn "$LAYER_ARN" --query Content.Location --output text)"
    mkdir -p .build/strands && unzip -q .build/strands.zip -d .build/strands
  }
fi

# One app API key per checkout, generated once and git-ignored.
[ -s .api-key ] || (umask 077; openssl rand -hex 24 > .api-key)
API_KEY="$(cat .api-key)"
OFFICER_DIR="${OFFICER_DIRECTORY:-}"
[ -n "$OFFICER_DIR" ] || OFFICER_DIR="{}"

aws s3api head-bucket --bucket "$ARTIFACTS" 2>/dev/null || \
  aws s3 mb "s3://${ARTIFACTS}" --region "$REGION"

aws cloudformation package --region "$REGION" \
  --template-file infra/template.yaml --s3-bucket "$ARTIFACTS" --output-template-file infra/packaged.yaml

aws cloudformation deploy --region "$REGION" --stack-name "$STACK" \
  --template-file infra/packaged.yaml \
  --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
  --parameter-overrides Stage="$STAGE" AlertEmail="${2:-}" BudgetEmail="${3:-}" ClientApiKey="$API_KEY" \
    SenderEmail="${SENDER_EMAIL:-}" OfficerDefault="${OFFICER_DEFAULT:-}" OfficerDirectory="$OFFICER_DIR"

aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[].[OutputKey,OutputValue]" --output table
