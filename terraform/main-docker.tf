# main-docker.tf - Air Quality API Lambda Infrastructure (Docker Container Deployment)
# This version deploys Lambda using ECR Container Images instead of ZIP packages

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }

  # S3 Backend for remote state storage (recommended for production)
  # backend "s3" {
  #   # Configuration will be loaded from backend-config.hcl
  #   # Run: terraform init -backend-config=backend-config.hcl
  # }
}

# Provider Configuration
provider "aws" {
  region = var.aws_region

  default_tags {
    tags = var.common_tags
  }
}

# Data source for current AWS account
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# ============================================================================
# ECR Repository for Lambda Container Image
# ============================================================================

resource "aws_ecr_repository" "lambda" {
  name                 = var.ecr_repository_name
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }

  tags = merge(
    var.common_tags,
    {
      Name = "${var.project_name}-ecr"
    }
  )
}

# ECR Lifecycle Policy (keep last 5 images)
resource "aws_ecr_lifecycle_policy" "lambda" {
  repository = aws_ecr_repository.lambda.name

  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep last 5 images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 5
      }
      action = {
        type = "expire"
      }
    }]
  })
}

# ============================================================================
# Docker Image Build and Push (Local Execution)
# ============================================================================

resource "null_resource" "docker_build_push" {
  triggers = {
    # Rebuild when Dockerfile or requirements change
    dockerfile_hash    = filemd5("${path.module}/../Dockerfile")
    requirements_hash  = filemd5("${path.module}/../requirements.txt")
    lambda_handler_hash = filemd5("${path.module}/../lambda_handler.py")
    # Force rebuild on every apply (optional - comment out for production)
    # timestamp = timestamp()
  }

  provisioner "local-exec" {
    command = <<-EOT
      # Login to ECR
      aws ecr get-login-password --region ${var.aws_region} | \
        docker login --username AWS --password-stdin ${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com

      # Build image
      cd ${path.module}/..
      docker build -t ${var.ecr_repository_name}:latest .

      # Tag for ECR
      docker tag ${var.ecr_repository_name}:latest \
        ${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com/${var.ecr_repository_name}:latest

      # Push to ECR
      docker push ${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com/${var.ecr_repository_name}:latest
    EOT
  }

  depends_on = [aws_ecr_repository.lambda]
}

# ============================================================================
# IAM Role for Lambda
# ============================================================================

resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = var.common_tags
}

# IAM Policy for Lambda execution
resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_name}-lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:*"
      },
      {
        Effect = "Allow"
        Action = [
          "xray:PutTraceSegments",
          "xray:PutTelemetryRecords"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage"
        ]
        Resource = aws_ecr_repository.lambda.arn
      }
    ]
  })
}

# Attach basic execution role
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
  role       = aws_iam_role.lambda_role.name
}

# ============================================================================
# CloudWatch Logs
# ============================================================================

resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}"
  retention_in_days = var.log_retention_days

  tags = var.common_tags
}

# ============================================================================
# Lambda Function (Container Image)
# ============================================================================

resource "aws_lambda_function" "api" {
  function_name = var.project_name
  role          = aws_iam_role.lambda_role.arn

  # Container Image Configuration
  package_type = "Image"
  image_uri    = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com/${var.ecr_repository_name}:latest"

  # Function Configuration
  timeout     = var.lambda_timeout
  memory_size = var.lambda_memory

  # Environment Variables (Credentials)
  environment {
    variables = {
      DEBUG                    = var.debug_mode
      NASA_EARTHDATA_USERNAME = var.nasa_earthdata_username
      NASA_EARTHDATA_PASSWORD = var.nasa_earthdata_password
      OPENAQ_API_KEY          = var.openaq_api_key
      NASA_FIRMS_API_KEY      = var.nasa_firms_api_key
    }
  }

  # Reserved concurrent executions
  # Note: Disabled to avoid account limits. AWS will use default account concurrency.
  # reserved_concurrent_executions = var.reserved_concurrent_executions

  # Enable X-Ray tracing
  tracing_config {
    mode = "Active"
  }

  # Ensure image is pushed before creating function
  depends_on = [
    null_resource.docker_build_push,
    aws_iam_role_policy_attachment.lambda_basic,
    aws_cloudwatch_log_group.lambda_logs
  ]

  tags = var.common_tags
}

# ============================================================================
# Lambda Function URL (Public HTTPS Endpoint)
# ============================================================================

resource "aws_lambda_function_url" "api_url" {
  function_name      = aws_lambda_function.api.function_name
  authorization_type = "NONE"  # Public access

  cors {
    # IMPORTANT: allow_credentials must be false when allow_origins contains "*"
    allow_credentials = false
    allow_origins     = var.cors_allowed_origins
    allow_methods     = ["*"]
    allow_headers     = ["*"]
    expose_headers    = ["*"]
    max_age          = 3600
  }
}

# Lambda Permission for Function URL
resource "aws_lambda_permission" "function_url" {
  statement_id           = "FunctionURLAllowPublicAccess"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.api.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}

# ============================================================================
# Lambda Warm-up (Optional - Reduces cold starts)
# ============================================================================

resource "aws_cloudwatch_event_rule" "warmup" {
  count               = var.enable_warmup ? 1 : 0
  name                = "${var.project_name}-warmup"
  description         = "Warm up Lambda function every 5 minutes"
  schedule_expression = "rate(5 minutes)"

  tags = var.common_tags
}

resource "aws_cloudwatch_event_target" "warmup" {
  count = var.enable_warmup ? 1 : 0
  rule  = aws_cloudwatch_event_rule.warmup[0].name
  arn   = aws_lambda_function.api.arn

  input = jsonencode({
    source = "serverless-plugin-warmup"
  })
}

resource "aws_lambda_permission" "warmup" {
  count         = var.enable_warmup ? 1 : 0
  statement_id  = "AllowWarmup"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.warmup[0].arn
}

# ============================================================================
# CloudWatch Alarms
# ============================================================================

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name        = "Errors"
  namespace          = "AWS/Lambda"
  period             = "300"
  statistic          = "Sum"
  threshold          = "10"
  alarm_description  = "Lambda function error rate is too high"
  treat_missing_data = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.api.function_name
  }

  tags = var.common_tags
}

resource "aws_cloudwatch_metric_alarm" "lambda_throttles" {
  alarm_name          = "${var.project_name}-throttles"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name        = "Throttles"
  namespace          = "AWS/Lambda"
  period             = "300"
  statistic          = "Sum"
  threshold          = "5"
  alarm_description  = "Lambda function is being throttled"
  treat_missing_data = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.api.function_name
  }

  tags = var.common_tags
}

resource "aws_cloudwatch_metric_alarm" "lambda_duration" {
  alarm_name          = "${var.project_name}-duration"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name        = "Duration"
  namespace          = "AWS/Lambda"
  period             = "300"
  statistic          = "Average"
  threshold          = "5000"  # 5 seconds
  alarm_description  = "Lambda function duration is too high"
  treat_missing_data = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.api.function_name
  }

  tags = var.common_tags
}

# ============================================================================
# Outputs
# ============================================================================

output "lambda_function_url" {
  description = "URL for the Lambda function"
  value       = aws_lambda_function_url.api_url.function_url
}

output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.api.arn
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.api.function_name
}

output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = aws_ecr_repository.lambda.repository_url
}

output "api_base_url" {
  description = "Base URL for the API"
  value       = aws_lambda_function_url.api_url.function_url
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group for Lambda function"
  value       = aws_cloudwatch_log_group.lambda_logs.name
}

output "container_image_uri" {
  description = "Full URI of the container image"
  value       = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com/${var.ecr_repository_name}:latest"
}
