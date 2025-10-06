# variables.tf - Terraform variables for Air Quality API

# ============================================================================
# AWS Configuration
# ============================================================================

variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-west-2"
}

variable "project_name" {
  description = "Name of the project (used for naming resources)"
  type        = string
  default     = "airquality-api"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

# ============================================================================
# Lambda Configuration
# ============================================================================

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 300  # 5 minutes
}

variable "lambda_memory" {
  description = "Lambda function memory in MB"
  type        = number
  default     = 1024  # 1 GB
}

variable "reserved_concurrent_executions" {
  description = "Reserved concurrent executions for Lambda function"
  type        = number
  default     = 100
}

variable "debug_mode" {
  description = "Enable debug mode for Lambda function"
  type        = string
  default     = "false"
}

# ============================================================================
# API Credentials (Sensitive - Use terraform.tfvars or environment variables)
# ============================================================================

variable "nasa_earthdata_username" {
  description = "NASA Earthdata username"
  type        = string
  sensitive   = true
}

variable "nasa_earthdata_password" {
  description = "NASA Earthdata password"
  type        = string
  sensitive   = true
}

variable "openaq_api_key" {
  description = "OpenAQ API key"
  type        = string
  sensitive   = true
  default     = ""
}

variable "nasa_firms_api_key" {
  description = "NASA FIRMS API key"
  type        = string
  sensitive   = true
  default     = ""
}

# ============================================================================
# API Gateway Configuration
# ============================================================================

variable "api_gateway_stage_name" {
  description = "API Gateway stage name"
  type        = string
  default     = "prod"
}

variable "api_throttle_burst_limit" {
  description = "API Gateway throttle burst limit"
  type        = number
  default     = 5000
}

variable "api_throttle_rate_limit" {
  description = "API Gateway throttle rate limit"
  type        = number
  default     = 10000
}

# ============================================================================
# CORS Configuration
# ============================================================================

variable "cors_allowed_origins" {
  description = "Allowed origins for CORS"
  type        = list(string)
  default     = ["*"]  # Change to specific domains in production
}

# ============================================================================
# Monitoring & Logging
# ============================================================================

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  type        = number
  default     = 30
}

variable "enable_xray_tracing" {
  description = "Enable AWS X-Ray tracing"
  type        = bool
  default     = true
}

variable "enable_warmup" {
  description = "Enable Lambda warm-up to reduce cold starts"
  type        = bool
  default     = true
}

# ============================================================================
# Auto Scaling Configuration
# ============================================================================

variable "enable_auto_scaling" {
  description = "Enable auto-scaling for Lambda"
  type        = bool
  default     = false
}

variable "auto_scaling_target_value" {
  description = "Target value for auto-scaling"
  type        = number
  default     = 70.0
}

# ============================================================================
# Tags
# ============================================================================

variable "common_tags" {
  description = "Common tags to apply to all resources"
  type        = map(string)
  default = {
    Project     = "AirQuality-API"
    ManagedBy   = "Terraform"
    Environment = "Production"
    Owner       = "DevOps"
  }
}

# ============================================================================
# Secrets Manager Configuration
# ============================================================================

variable "use_secrets_manager" {
  description = "Use AWS Secrets Manager for credentials (recommended)"
  type        = bool
  default     = true
}

variable "secrets_rotation_days" {
  description = "Number of days for automatic secrets rotation"
  type        = number
  default     = 90
}

# ============================================================================
# VPC Configuration (Optional - for private API)
# ============================================================================

variable "deploy_in_vpc" {
  description = "Deploy Lambda in VPC for additional security"
  type        = bool
  default     = false
}

variable "vpc_subnet_ids" {
  description = "VPC subnet IDs for Lambda (if deploy_in_vpc is true)"
  type        = list(string)
  default     = []
}

variable "vpc_security_group_ids" {
  description = "VPC security group IDs for Lambda (if deploy_in_vpc is true)"
  type        = list(string)
  default     = []
}

# ============================================================================
# Custom Domain Configuration (Optional)
# ============================================================================

variable "custom_domain_name" {
  description = "Custom domain name for the API (optional)"
  type        = string
  default     = ""
}

variable "certificate_arn" {
  description = "ACM certificate ARN for custom domain (required if custom_domain_name is set)"
  type        = string
  default     = ""
}

# ============================================================================
# Backup and Recovery
# ============================================================================

variable "enable_versioning" {
  description = "Enable Lambda function versioning"
  type        = bool
  default     = true
}

variable "enable_alias" {
  description = "Enable Lambda function alias for blue/green deployments"
  type        = bool
  default     = true
}

variable "alias_name" {
  description = "Lambda function alias name"
  type        = string
  default     = "live"
}