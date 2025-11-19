#!/bin/bash

# Exit immediately if a command exits with a non-zero status.
set -e

# --- Configuration ---
# The name for your ECR repository and CloudFormation stack
APP_NAME="paycaminoza-chain"

# --- User Input ---
echo "--- AWS Configuration ---"
read -p "Enter your AWS Account ID: " AWS_ACCOUNT_ID
read -p "Enter your AWS Region (e.g., us-east-1): " AWS_REGION

echo "
--- Application Secrets (for CloudFormation) ---"
read -sp "Enter your Flask SECRET_KEY: " SECRET_KEY
echo
read -p "Enter your Google OAuth Client ID: " GOOGLE_CLIENT_ID
read -sp "Enter your Google OAuth Client Secret: " GOOGLE_CLIENT_SECRET
echo
read -p "Enter your PayFast Merchant ID: " PAYFAST_MERCHANT_ID
read -p "Enter your PayFast Merchant Key: " PAYFAST_MERCHANT_KEY
read -sp "Enter your PayFast Passphrase: " PAYFAST_PASSPHRASE
echo

# --- ECR and Docker ---
ECR_REPO_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${APP_NAME}"
IMAGE_TAG="latest"

echo "
[1/5] Authenticating Docker to AWS ECR..."
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com

echo "
[2/5] Creating ECR repository (if it doesn't exist)..."
aws ecr describe-repositories --repository-names ${APP_NAME} --region ${AWS_REGION} > /dev/null 2>&1 || \
  aws ecr create-repository --repository-name ${APP_NAME} --region ${AWS_REGION} --image-scanning-configuration scanOnPush=true --image-tag-mutability MUTABLE > /dev/null

echo "
[3/5] Building the Docker image..."
docker build -t ${APP_NAME}:${IMAGE_TAG} .

echo "
[4/5] Tagging and pushing the image to ECR..."
docker tag ${APP_NAME}:${IMAGE_TAG} ${ECR_REPO_URI}:${IMAGE_TAG}
docker push ${ECR_REPO_URI}:${IMAGE_TAG}

echo "
[5/5] Deploying the CloudFormation stack..."
aws cloudformation deploy \
  --template-file cloudformation.yml \
  --stack-name ${APP_NAME}-stack \
  --region ${AWS_REGION} \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
    ECRImageURI=${ECR_REPO_URI}:${IMAGE_TAG} \
    SECRETKEY="${SECRET_KEY}" \
    GOOGLECLIENTID="${GOOGLE_CLIENT_ID}" \
    GOOGLECLIENTSECRET="${GOOGLE_CLIENT_SECRET}" \
    PAYFASTMERCHANTID="${PAYFAST_MERCHANT_ID}" \
    PAYFASTMERCHANTKEY="${PAYFAST_MERCHANT_KEY}" \
    PAYFASTPASSPHRASE="${PAYFAST_PASSPHRASE}"

# --- Done ---
ALB_DNS=$(aws cloudformation describe-stacks --stack-name ${APP_NAME}-stack --query "Stacks[0].Outputs[?OutputKey=='LoadBalancerDNS'].OutputValue" --output text --region ${AWS_REGION})

echo "
✅ Deployment complete!"
echo "Your application will be available shortly at:"
echo "http://${ALB_DNS}"
