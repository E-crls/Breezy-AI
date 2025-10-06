# main.tf - Air Quality API Lambda Infrastructure

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }

  # S3 Backend for remote state storage (recommended for production)
  # Run ./setup-backend.sh first to create the S3 bucket and DynamoDB table
  # Then uncomment the backend block below and run: terraform init -backend-config=backend-config.hcl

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
# Lambda Dependencies (included in function package, not as layer due to size)
# ============================================================================

resource "null_resource" "lambda_dependencies" {
  triggers = {
    requirements_hash = filemd5("${path.module}/../requirements.txt")
  }

  provisioner "local-exec" {
    command     = "rm -rf ${path.module}/../lambda_package && mkdir -p ${path.module}/../lambda_package && pip3 install -r ${path.module}/../requirements.txt -t ${path.module}/../lambda_package/ --python-version 3.11 --platform manylinux2014_x86_64 --only-binary=:all:"
    working_dir = path.module
  }

  # Copy application code to lambda_package
  provisioner "local-exec" {
    command     = "cp -r ${path.module}/../*.py ${path.module}/../lambda_package/ || true && cp -r ${path.module}/../*/ ${path.module}/../lambda_package/ 2>/dev/null || true"
    working_dir = path.module
  }
}

# ============================================================================
# Lambda Function Package
# ============================================================================

data "archive_file" "lambda_function" {
  type        = "zip"
  output_path = "${path.module}/../lambda_function.zip"
  source_dir  = "${path.module}/../lambda_package"

  depends_on = [null_resource.lambda_dependencies]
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
          "secretsmanager:GetSecretValue",
          "secretsmanager:DescribeSecret"
        ]
        Resource = aws_secretsmanager_secret.api_credentials.arn
      },
      {
        Effect = "Allow"
        Action = [
          "xray:PutTraceSegments",
          "xray:PutTelemetryRecords"
        ]
        Resource = "*"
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
# Lambda Function
# ============================================================================

resource "aws_lambda_function" "api" {
  # Using S3 for deployment due to package size > 50MB
  s3_bucket        = aws_s3_bucket.lambda_deployments.id
  s3_key           = aws_s3_object.lambda_package.key
  source_code_hash = data.archive_file.lambda_function.output_base64sha256

  function_name    = var.project_name
  role            = aws_iam_role.lambda_role.arn
  handler         = "lambda_handler.lambda_handler"
  runtime         = "python3.11"
  timeout         = var.lambda_timeout
  memory_size     = var.lambda_memory

  # Dependencies included in function package (not layer) due to size constraints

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

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic,
    aws_cloudwatch_log_group.lambda_logs
  ]
}

# ============================================================================
# CloudWatch Logs
# ============================================================================

resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}"
  retention_in_days = var.log_retention_days
}

# ============================================================================
# Lambda Function URL (Alternative to API Gateway)
# ============================================================================

resource "aws_lambda_function_url" "api_url" {
  function_name      = aws_lambda_function.api.function_name
  authorization_type = "NONE"  # Public access

  cors {
    allow_credentials = true
    allow_origins     = var.cors_allowed_origins
    allow_methods     = ["*"]
    allow_headers     = ["*"]
    expose_headers    = ["*"]
    max_age          = 3600
  }
}

# ============================================================================
# Lambda Warm-up (Optional - Reduces cold starts)
# ============================================================================

resource "aws_cloudwatch_event_rule" "warmup" {
  count               = var.enable_warmup ? 1 : 0
  name                = "${var.project_name}-warmup"
  description         = "Warm up Lambda function"
  schedule_expression = "rate(5 minutes)"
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
  period             = "60"
  statistic          = "Sum"
  threshold          = "10"
  alarm_description  = "This metric monitors lambda errors"

  dimensions = {
    FunctionName = aws_lambda_function.api.function_name
  }
}

resource "aws_cloudwatch_metric_alarm" "lambda_throttles" {
  alarm_name          = "${var.project_name}-throttles"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name        = "Throttles"
  namespace          = "AWS/Lambda"
  period             = "60"
  statistic          = "Sum"
  threshold          = "5"
  alarm_description  = "This metric monitors lambda throttles"

  dimensions = {
    FunctionName = aws_lambda_function.api.function_name
  }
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

output "api_base_url" {
  description = "Base URL for the API"
  value       = aws_lambda_function_url.api_url.function_url
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group for Lambda function"
  value       = aws_cloudwatch_log_group.lambda_logs.name
}