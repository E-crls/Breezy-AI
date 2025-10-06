#!/bin/bash

# deploy-docker.sh - Deploy Air Quality API as Lambda Container Image

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Configuration
AWS_REGION="us-west-2"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REPOSITORY="airquality-api"
IMAGE_TAG="latest"
FUNCTION_NAME="airquality-api"

echo -e "${BLUE}🐳 Deploying Air Quality API as Lambda Container Image${NC}"
echo "================================================================"

# 1. Create ECR repository if it doesn't exist
echo -e "\n${YELLOW}📦 Creating ECR repository...${NC}"
aws ecr describe-repositories --repository-names "$ECR_REPOSITORY" --region "$AWS_REGION" 2>/dev/null || \
aws ecr create-repository \
    --repository-name "$ECR_REPOSITORY" \
    --region "$AWS_REGION" \
    --image-scanning-configuration scanOnPush=true

# 2. Login to ECR
echo -e "\n${YELLOW}🔐 Logging into ECR...${NC}"
aws ecr get-login-password --region "$AWS_REGION" | \
    docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# 3. Build Docker image
echo -e "\n${YELLOW}🔨 Building Docker image...${NC}"
docker build -t "$ECR_REPOSITORY:$IMAGE_TAG" .

# 4. Tag image for ECR
echo -e "\n${YELLOW}🏷️  Tagging image for ECR...${NC}"
docker tag "$ECR_REPOSITORY:$IMAGE_TAG" \
    "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG"

# 5. Push image to ECR
echo -e "\n${YELLOW}⬆️  Pushing image to ECR...${NC}"
docker push "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG"

# 6. Update Lambda function to use container image
echo -e "\n${YELLOW}🔄 Updating Lambda function...${NC}"
aws lambda update-function-code \
    --function-name "$FUNCTION_NAME" \
    --image-uri "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG" \
    --region "$AWS_REGION" || {
        echo -e "${YELLOW}Function doesn't exist, creating new one...${NC}"

        # Get role ARN
        ROLE_ARN=$(aws iam get-role --role-name airquality-api-lambda-role --query 'Role.Arn' --output text 2>/dev/null || echo "")

        if [ -z "$ROLE_ARN" ]; then
            echo -e "${YELLOW}Creating IAM role...${NC}"
            # Create role
            aws iam create-role \
                --role-name airquality-api-lambda-role \
                --assume-role-policy-document '{
                    "Version": "2012-10-17",
                    "Statement": [{
                        "Effect": "Allow",
                        "Principal": {"Service": "lambda.amazonaws.com"},
                        "Action": "sts:AssumeRole"
                    }]
                }'

            # Attach basic execution role
            aws iam attach-role-policy \
                --role-name airquality-api-lambda-role \
                --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

            # Wait for role to propagate
            echo "Waiting for role to propagate..."
            sleep 10

            ROLE_ARN=$(aws iam get-role --role-name airquality-api-lambda-role --query 'Role.Arn' --output text)
        fi

        # Create Lambda function
        aws lambda create-function \
            --function-name "$FUNCTION_NAME" \
            --package-type Image \
            --code ImageUri="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG" \
            --role "$ROLE_ARN" \
            --timeout 300 \
            --memory-size 1024 \
            --environment "Variables={
                NASA_EARTHDATA_USERNAME=RSON,
                NASA_EARTHDATA_PASSWORD=aHag7EbfcN4rpng.,
                OPENAQ_API_KEY=17c2e047f74a2364d2c1e0b7a77af08d21318b84fd1a5ab4f6e16bf14fdab3d5,
                NASA_FIRMS_API_KEY=6ad800a0f84270bdcf02c84efc0e542d
            }" \
            --region "$AWS_REGION"
    }

# 7. Wait for function to be updated
echo -e "\n${YELLOW}⏳ Waiting for function update...${NC}"
aws lambda wait function-updated --function-name "$FUNCTION_NAME" --region "$AWS_REGION"

echo -e "\n${GREEN}================================================================${NC}"
echo -e "${GREEN}✅ Deployment Complete!${NC}"
echo -e "${GREEN}================================================================${NC}"

# Get function URL if it exists
FUNCTION_URL=$(aws lambda get-function-url-config --function-name "$FUNCTION_NAME" --region "$AWS_REGION" --query 'FunctionUrl' --output text 2>/dev/null || echo "")

if [ -z "$FUNCTION_URL" ]; then
    echo -e "\n${YELLOW}Creating Function URL...${NC}"
    FUNCTION_URL=$(aws lambda create-function-url-config \
        --function-name "$FUNCTION_NAME" \
        --auth-type NONE \
        --cors "AllowOrigins=*,AllowMethods=*,AllowHeaders=*" \
        --region "$AWS_REGION" \
        --query 'FunctionUrl' \
        --output text)

    # Add permission
    aws lambda add-permission \
        --function-name "$FUNCTION_NAME" \
        --statement-id FunctionURLAllowPublicAccess \
        --action lambda:InvokeFunctionUrl \
        --principal "*" \
        --function-url-auth-type NONE \
        --region "$AWS_REGION" 2>/dev/null || true
fi

echo -e "\n${BLUE}🌐 Your API is available at:${NC}"
echo "$FUNCTION_URL"
echo -e "\n${BLUE}📚 API Documentation:${NC}"
echo "${FUNCTION_URL}docs"
echo -e "\n${BLUE}🧪 Test your API:${NC}"
echo "curl ${FUNCTION_URL}"
