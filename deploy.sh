#!/bin/bash

# deploy.sh - Automated deployment script for Air Quality API to AWS Lambda
# Usage: ./deploy.sh [plan|apply|destroy]

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="airquality-api"
AWS_REGION="us-west-2"
TERRAFORM_DIR="terraform"

# Function to print colored messages
print_message() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# Function to check prerequisites
check_prerequisites() {
    print_message "$BLUE" "🔍 Checking prerequisites..."

    # Check if AWS CLI is installed
    if ! command -v aws &> /dev/null; then
        print_message "$RED" "❌ AWS CLI is not installed. Please install it first."
        echo "Visit: https://aws.amazon.com/cli/"
        exit 1
    fi

    # Check if Terraform is installed
    if ! command -v terraform &> /dev/null; then
        print_message "$RED" "❌ Terraform is not installed. Please install it first."
        echo "Visit: https://www.terraform.io/downloads"
        exit 1
    fi

    # Check if Python is installed
    if ! command -v python3 &> /dev/null; then
        print_message "$RED" "❌ Python 3 is not installed. Please install it first."
        exit 1
    fi

    # Check if pip is installed
    if ! command -v pip3 &> /dev/null; then
        print_message "$RED" "❌ pip3 is not installed. Please install it first."
        exit 1
    fi

    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        print_message "$RED" "❌ AWS credentials are not configured. Please run 'aws configure'"
        exit 1
    fi

    print_message "$GREEN" "✅ All prerequisites met!"
}

# Function to setup environment
setup_environment() {
    print_message "$BLUE" "🔧 Setting up environment..."

    # Check if terraform.tfvars exists
    if [ ! -f "$TERRAFORM_DIR/terraform.tfvars" ]; then
        print_message "$YELLOW" "⚠️  terraform.tfvars not found. Creating from template..."

        if [ -f "$TERRAFORM_DIR/terraform.tfvars.example" ]; then
            cp "$TERRAFORM_DIR/terraform.tfvars.example" "$TERRAFORM_DIR/terraform.tfvars"
            print_message "$YELLOW" "📝 Please edit terraform/terraform.tfvars with your actual credentials:"
            echo ""
            echo "  nasa_earthdata_username = \"YOUR_NASA_USERNAME\""
            echo "  nasa_earthdata_password = \"YOUR_NASA_PASSWORD\""
            echo "  openaq_api_key         = \"YOUR_OPENAQ_API_KEY\""
            echo "  nasa_firms_api_key     = \"YOUR_NASA_FIRMS_API_KEY\""
            echo ""
            print_message "$RED" "❌ Deployment cancelled. Please configure credentials first."
            exit 1
        else
            print_message "$RED" "❌ terraform.tfvars.example not found!"
            exit 1
        fi
    fi

    # Initialize Terraform
    print_message "$BLUE" "📦 Initializing Terraform..."
    cd "$TERRAFORM_DIR"
    terraform init

    # Return to project root
    cd ..
}

# Function to build Lambda package
build_lambda_package() {
    print_message "$BLUE" "📦 Building Lambda deployment package..."

    # Create lambda layer with dependencies
    print_message "$YELLOW" "📚 Installing Python dependencies..."
    rm -rf lambda_layer
    mkdir -p lambda_layer/python

    # Install dependencies for Lambda runtime
    pip3 install -r requirements.txt -t lambda_layer/python/ \
        --platform manylinux2014_x86_64 \
        --only-binary=:all: \
        --upgrade \
        --no-cache-dir

    print_message "$GREEN" "✅ Lambda package built successfully!"
}

# Function to validate Terraform configuration
validate_terraform() {
    print_message "$BLUE" "✔️  Validating Terraform configuration..."
    cd "$TERRAFORM_DIR"
    terraform validate
    cd ..
    print_message "$GREEN" "✅ Terraform configuration is valid!"
}

# Function to plan deployment
plan_deployment() {
    print_message "$BLUE" "📋 Planning deployment..."
    cd "$TERRAFORM_DIR"
    terraform plan -out=tfplan
    cd ..
    print_message "$GREEN" "✅ Deployment plan created!"
}

# Function to apply deployment
apply_deployment() {
    print_message "$BLUE" "🚀 Applying deployment..."
    cd "$TERRAFORM_DIR"

    if [ -f "tfplan" ]; then
        terraform apply tfplan
    else
        terraform apply -auto-approve
    fi

    # Get outputs
    print_message "$GREEN" "✅ Deployment successful!"
    print_message "$BLUE" "📊 Deployment outputs:"
    terraform output

    # Get the API URL
    API_URL=$(terraform output -raw api_gateway_url 2>/dev/null || terraform output -raw lambda_function_url 2>/dev/null)

    if [ ! -z "$API_URL" ]; then
        print_message "$GREEN" "\n🌐 Your API is available at:"
        echo "$API_URL"
        print_message "$YELLOW" "\n📚 API Documentation:"
        echo "${API_URL}docs"
        print_message "$BLUE" "\n🧪 Test your API:"
        echo "curl -X GET \"${API_URL}\""
    fi

    cd ..
}

# Function to destroy infrastructure
destroy_infrastructure() {
    print_message "$YELLOW" "⚠️  WARNING: This will destroy all infrastructure!"
    read -p "Are you sure? (yes/no): " confirm

    if [ "$confirm" == "yes" ]; then
        print_message "$RED" "🗑️  Destroying infrastructure..."
        cd "$TERRAFORM_DIR"
        terraform destroy -auto-approve
        cd ..
        print_message "$GREEN" "✅ Infrastructure destroyed!"
    else
        print_message "$BLUE" "Destruction cancelled."
    fi
}

# Function to update Lambda function code
update_lambda_code() {
    print_message "$BLUE" "🔄 Updating Lambda function code..."
    cd "$TERRAFORM_DIR"
    terraform apply -target=aws_lambda_function.api -auto-approve
    cd ..
    print_message "$GREEN" "✅ Lambda function updated!"
}

# Function to view logs
view_logs() {
    print_message "$BLUE" "📜 Fetching recent logs..."
    FUNCTION_NAME="${PROJECT_NAME}"
    aws logs tail "/aws/lambda/${FUNCTION_NAME}" --follow --region "$AWS_REGION"
}

# Function to test the API
test_api() {
    print_message "$BLUE" "🧪 Testing API endpoints..."

    cd "$TERRAFORM_DIR"
    API_URL=$(terraform output -raw api_gateway_url 2>/dev/null || terraform output -raw lambda_function_url 2>/dev/null)
    cd ..

    if [ -z "$API_URL" ]; then
        print_message "$RED" "❌ Could not find API URL. Is the infrastructure deployed?"
        exit 1
    fi

    print_message "$YELLOW" "Testing: ${API_URL}"

    # Test root endpoint
    print_message "$BLUE" "Testing root endpoint..."
    curl -s "${API_URL}" | python3 -m json.tool

    # Test health endpoint
    print_message "$BLUE" "Testing health endpoint..."
    curl -s "${API_URL}health" | python3 -m json.tool
}

# Main script
main() {
    print_message "$GREEN" "🌟 Air Quality API Deployment Script"
    print_message "$GREEN" "===================================="

    # Check prerequisites
    check_prerequisites

    # Parse command
    case "$1" in
        plan)
            setup_environment
            build_lambda_package
            validate_terraform
            plan_deployment
            ;;
        apply)
            setup_environment
            build_lambda_package
            validate_terraform
            apply_deployment
            ;;
        destroy)
            destroy_infrastructure
            ;;
        update)
            build_lambda_package
            update_lambda_code
            ;;
        logs)
            view_logs
            ;;
        test)
            test_api
            ;;
        *)
            print_message "$YELLOW" "Usage: $0 [plan|apply|destroy|update|logs|test]"
            echo ""
            echo "Commands:"
            echo "  plan    - Plan the infrastructure changes"
            echo "  apply   - Deploy the infrastructure"
            echo "  destroy - Destroy all infrastructure"
            echo "  update  - Update Lambda function code only"
            echo "  logs    - View Lambda function logs"
            echo "  test    - Test API endpoints"
            echo ""
            echo "Examples:"
            echo "  $0 plan   # Preview changes"
            echo "  $0 apply  # Deploy to AWS"
            echo "  $0 update # Quick code update"
            echo "  $0 logs   # View logs"
            ;;
    esac
}

# Run main function
main "$@"