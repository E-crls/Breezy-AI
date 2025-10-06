# secrets.tf - AWS Secrets Manager configuration for secure credential storage

# ============================================================================
# Secrets Manager Secret for API Credentials
# ============================================================================

resource "aws_secretsmanager_secret" "api_credentials" {
  name                    = "${var.project_name}-credentials"
  description            = "API credentials for Air Quality services"
  recovery_window_in_days = 7  # Days to retain deleted secret

  # Note: Automatic rotation requires a Lambda function
  # To enable rotation, create a rotation Lambda and use:
  # aws secretsmanager rotate-secret --secret-id <secret-arn> --rotation-lambda-arn <lambda-arn>

  tags = merge(
    var.common_tags,
    {
      Name = "${var.project_name}-secrets"
      Type = "API-Credentials"
    }
  )
}

# ============================================================================
# Secret Version with Actual Credentials
# ============================================================================

resource "aws_secretsmanager_secret_version" "api_credentials" {
  secret_id = aws_secretsmanager_secret.api_credentials.id

  secret_string = jsonencode({
    NASA_EARTHDATA_USERNAME = var.nasa_earthdata_username
    NASA_EARTHDATA_PASSWORD = var.nasa_earthdata_password
    OPENAQ_API_KEY         = var.openaq_api_key
    NASA_FIRMS_API_KEY     = var.nasa_firms_api_key
  })

  lifecycle {
    ignore_changes = [secret_string]  # Prevent accidental overwrites
  }
}

# ============================================================================
# IAM Policy for Secrets Access
# ============================================================================

resource "aws_iam_policy" "secrets_read_policy" {
  name        = "${var.project_name}-secrets-read"
  description = "Policy to read API credentials from Secrets Manager"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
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
          "kms:Decrypt"
        ]
        Resource = "*"
        Condition = {
          StringEquals = {
            "kms:ViaService" = "secretsmanager.${var.aws_region}.amazonaws.com"
          }
        }
      }
    ]
  })
}

# ============================================================================
# Lambda Extension Layer for Secrets Manager (Optional - Improves performance)
# ============================================================================

# Note: Lambda extension is optional and not required for basic secrets access
# Commented out as it's not needed for the current implementation
# data "aws_secretsmanager_secret" "lambda_extension" {
#   name = "aws-secretsmanager-cache-python"
# }

# ============================================================================
# Systems Manager Parameter Store (Alternative to Secrets Manager)
# ============================================================================

# Alternative: Use Parameter Store for non-rotating secrets (cheaper)
resource "aws_ssm_parameter" "nasa_username" {
  count = var.use_secrets_manager ? 0 : 1

  name        = "/${var.project_name}/credentials/nasa_username"
  description = "NASA Earthdata username"
  type        = "SecureString"
  value       = var.nasa_earthdata_username

  tags = var.common_tags
}

resource "aws_ssm_parameter" "nasa_password" {
  count = var.use_secrets_manager ? 0 : 1

  name        = "/${var.project_name}/credentials/nasa_password"
  description = "NASA Earthdata password"
  type        = "SecureString"
  value       = var.nasa_earthdata_password

  tags = var.common_tags
}

resource "aws_ssm_parameter" "openaq_key" {
  count = var.use_secrets_manager ? 0 : 1

  name        = "/${var.project_name}/credentials/openaq_key"
  description = "OpenAQ API key"
  type        = "SecureString"
  value       = var.openaq_api_key

  tags = var.common_tags
}

resource "aws_ssm_parameter" "firms_key" {
  count = var.use_secrets_manager ? 0 : 1

  name        = "/${var.project_name}/credentials/firms_key"
  description = "NASA FIRMS API key"
  type        = "SecureString"
  value       = var.nasa_firms_api_key

  tags = var.common_tags
}

# ============================================================================
# Lambda Environment Variables Extension
# ============================================================================

# Create a Lambda Extension that retrieves secrets at startup
resource "null_resource" "secrets_lambda_config" {
  triggers = {
    secret_arn = aws_secretsmanager_secret.api_credentials.arn
  }

  provisioner "local-exec" {
    command = <<-EOT
      echo "Secrets configured for Lambda function"
      echo "Secret ARN: ${aws_secretsmanager_secret.api_credentials.arn}"
      echo "To retrieve in Lambda, use AWS SDK or environment variables"
    EOT
  }
}

# ============================================================================
# Outputs for Secrets
# ============================================================================

output "secrets_manager_secret_arn" {
  description = "ARN of the Secrets Manager secret"
  value       = aws_secretsmanager_secret.api_credentials.arn
  sensitive   = true
}

output "secrets_manager_secret_name" {
  description = "Name of the Secrets Manager secret"
  value       = aws_secretsmanager_secret.api_credentials.name
}

# ============================================================================
# Rotation Lambda (Optional - for automatic credential rotation)
# ============================================================================

# Uncomment this section if you want automatic rotation
# resource "aws_lambda_function" "rotate_secret" {
#   count = var.use_secrets_manager && var.secrets_rotation_days > 0 ? 1 : 0
#
#   filename      = "rotation_lambda.zip"
#   function_name = "${var.project_name}-secret-rotation"
#   role         = aws_iam_role.rotation_lambda_role[0].arn
#   handler      = "lambda_function.lambda_handler"
#   runtime      = "python3.11"
#   timeout      = 60
#
#   environment {
#     variables = {
#       SECRETS_MANAGER_ENDPOINT = "https://secretsmanager.${var.aws_region}.amazonaws.com"
#     }
#   }
# }