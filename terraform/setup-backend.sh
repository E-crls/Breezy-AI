#!/bin/bash

# setup-backend.sh - Create S3 backend for Terraform state
set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Configuration
AWS_REGION="us-west-2"
BUCKET_NAME="airquality-api-terraform-state-$(aws sts get-caller-identity --query Account --output text)"
DYNAMODB_TABLE="airquality-api-terraform-locks"

echo -e "${BLUE}🚀 Setting up Terraform S3 Backend${NC}"
echo "=================================="

# 1. Create S3 bucket for state
echo -e "\n${YELLOW}📦 Creating S3 bucket: ${BUCKET_NAME}${NC}"

if aws s3 ls "s3://${BUCKET_NAME}" 2>/dev/null; then
    echo -e "${GREEN}✅ Bucket already exists${NC}"
else
    aws s3api create-bucket \
        --bucket "${BUCKET_NAME}" \
        --region "${AWS_REGION}" \
        --create-bucket-configuration LocationConstraint="${AWS_REGION}"

    # Enable versioning
    aws s3api put-bucket-versioning \
        --bucket "${BUCKET_NAME}" \
        --versioning-configuration Status=Enabled

    # Enable encryption
    aws s3api put-bucket-encryption \
        --bucket "${BUCKET_NAME}" \
        --server-side-encryption-configuration '{
            "Rules": [{
                "ApplyServerSideEncryptionByDefault": {
                    "SSEAlgorithm": "AES256"
                }
            }]
        }'

    # Block public access
    aws s3api put-public-access-block \
        --bucket "${BUCKET_NAME}" \
        --public-access-block-configuration \
            "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

    echo -e "${GREEN}✅ Bucket created and configured${NC}"
fi

# 2. Create DynamoDB table for state locking
echo -e "\n${YELLOW}🔒 Creating DynamoDB table: ${DYNAMODB_TABLE}${NC}"

if aws dynamodb describe-table --table-name "${DYNAMODB_TABLE}" --region "${AWS_REGION}" 2>/dev/null; then
    echo -e "${GREEN}✅ Table already exists${NC}"
else
    aws dynamodb create-table \
        --table-name "${DYNAMODB_TABLE}" \
        --attribute-definitions AttributeName=LockID,AttributeType=S \
        --key-schema AttributeName=LockID,KeyType=HASH \
        --billing-mode PAY_PER_REQUEST \
        --region "${AWS_REGION}"

    echo -e "${GREEN}✅ DynamoDB table created${NC}"
fi

# 3. Update backend configuration
echo -e "\n${YELLOW}📝 Updating backend configuration...${NC}"

cat > backend-config.hcl <<EOF
bucket         = "${BUCKET_NAME}"
key            = "airquality-api/terraform.tfstate"
region         = "${AWS_REGION}"
encrypt        = true
dynamodb_table = "${DYNAMODB_TABLE}"
EOF

echo -e "${GREEN}✅ Backend configuration saved to backend-config.hcl${NC}"

# 4. Show summary
echo -e "\n${GREEN}=================================="
echo -e "✅ S3 Backend Setup Complete!"
echo -e "==================================${NC}"
echo ""
echo -e "${BLUE}📦 S3 Bucket:${NC} ${BUCKET_NAME}"
echo -e "${BLUE}🔒 DynamoDB Table:${NC} ${DYNAMODB_TABLE}"
echo -e "${BLUE}🌍 Region:${NC} ${AWS_REGION}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "1. Run: terraform init -backend-config=backend-config.hcl"
echo "2. Run: terraform plan"
echo "3. Run: terraform apply"
echo ""
echo -e "${BLUE}Your Terraform state will be safely stored in S3!${NC}"
