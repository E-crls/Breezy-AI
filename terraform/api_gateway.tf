# api_gateway.tf - API Gateway configuration (Alternative to Lambda Function URL)
# This provides more control over API features like rate limiting, API keys, etc.

# ============================================================================
# API Gateway HTTP API (Recommended for REST APIs with Lambda)
# ============================================================================

resource "aws_apigatewayv2_api" "api" {
  name          = "${var.project_name}-api"
  protocol_type = "HTTP"
  description   = "Air Quality and Weather API Gateway"

  cors_configuration {
    allow_origins     = var.cors_allowed_origins
    allow_methods     = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    allow_headers     = ["*"]
    expose_headers    = ["*"]
    max_age          = 3600
    # Note: allow_credentials cannot be true when allow_origins contains "*"
    # Set to false for public APIs, or use specific origins in production
    allow_credentials = false
  }

  tags = merge(
    var.common_tags,
    {
      Name = "${var.project_name}-api-gateway"
    }
  )
}

# ============================================================================
# API Gateway Integration with Lambda
# ============================================================================

resource "aws_apigatewayv2_integration" "lambda" {
  api_id = aws_apigatewayv2_api.api.id

  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  integration_method     = "POST"
  payload_format_version = "2.0"

  # Timeout must be between 50ms and 30000ms
  timeout_milliseconds = 30000  # Maximum timeout (30 seconds)

  connection_type = "INTERNET"
}

# ============================================================================
# API Gateway Route (Catch-all)
# ============================================================================

resource "aws_apigatewayv2_route" "catch_all" {
  api_id = aws_apigatewayv2_api.api.id

  route_key = "ANY /{proxy+}"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

# Root path route
resource "aws_apigatewayv2_route" "root" {
  api_id = aws_apigatewayv2_api.api.id

  route_key = "ANY /"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

# ============================================================================
# API Gateway Stage with Auto-Deploy
# ============================================================================

resource "aws_apigatewayv2_stage" "api" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = var.api_gateway_stage_name
  auto_deploy = true

  # Detailed access logging
  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api_gateway_logs.arn
    format = jsonencode({
      requestId      = "$context.requestId"
      ip             = "$context.identity.sourceIp"
      caller         = "$context.identity.caller"
      user           = "$context.identity.user"
      requestTime    = "$context.requestTime"
      httpMethod     = "$context.httpMethod"
      resourcePath   = "$context.resourcePath"
      status         = "$context.status"
      protocol       = "$context.protocol"
      responseLength = "$context.responseLength"
      error          = "$context.error.message"
      integrationError = "$context.integration.error"
    })
  }

  # Default route settings
  default_route_settings {
    # Enable detailed metrics
    detailed_metrics_enabled = true

    # Logging
    logging_level       = "INFO"
    data_trace_enabled  = false  # Set to true for debugging (logs request/response)

    # Note: Throttle settings for HTTP API are managed via usage plans or WAF
    # For rate limiting, use WAF (configured below)
  }

  tags = merge(
    var.common_tags,
    {
      Name = "${var.project_name}-api-stage-${var.api_gateway_stage_name}"
    }
  )
}

# ============================================================================
# CloudWatch Log Group for API Gateway
# ============================================================================

resource "aws_cloudwatch_log_group" "api_gateway_logs" {
  name              = "/aws/apigateway/${var.project_name}"
  retention_in_days = var.log_retention_days
}

# ============================================================================
# Lambda Permission for API Gateway
# ============================================================================

resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*/*"
}

# ============================================================================
# API Gateway Domain Name (Optional - for custom domain)
# ============================================================================

resource "aws_apigatewayv2_domain_name" "api" {
  count = var.custom_domain_name != "" ? 1 : 0

  domain_name = var.custom_domain_name

  domain_name_configuration {
    certificate_arn = var.certificate_arn
    endpoint_type   = "REGIONAL"
    security_policy = "TLS_1_2"
  }

  tags = merge(
    var.common_tags,
    {
      Name = "${var.project_name}-api-domain"
    }
  )
}

# API Gateway Mapping for custom domain
resource "aws_apigatewayv2_api_mapping" "api" {
  count = var.custom_domain_name != "" ? 1 : 0

  api_id      = aws_apigatewayv2_api.api.id
  domain_name = aws_apigatewayv2_domain_name.api[0].id
  stage       = aws_apigatewayv2_stage.api.id
}

# ============================================================================
# WAF Web ACL for API Protection (Optional but recommended)
# ============================================================================

resource "aws_wafv2_web_acl" "api_protection" {
  count = var.environment == "prod" ? 1 : 0

  name  = "${var.project_name}-waf"
  scope = "REGIONAL"

  default_action {
    allow {}
  }

  # Rate limiting rule
  rule {
    name     = "RateLimitRule"
    priority = 1

    action {
      block {}
    }

    statement {
      rate_based_statement {
        limit              = 2000
        aggregate_key_type = "IP"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name               = "RateLimitRule"
      sampled_requests_enabled  = true
    }
  }

  # AWS Managed Core Rule Set
  rule {
    name     = "AWSManagedRulesCommonRuleSet"
    priority = 2

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        name        = "AWSManagedRulesCommonRuleSet"
        vendor_name = "AWS"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name               = "AWSManagedRulesCommonRuleSetMetric"
      sampled_requests_enabled  = true
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name               = "WAFMetric"
    sampled_requests_enabled  = true
  }

  tags = var.common_tags
}

# Associate WAF with API Gateway
# Note: WAF association with HTTP API (v2) requires CloudFront in front
# Commenting out for now - WAF is created but not associated
# resource "aws_wafv2_web_acl_association" "api" {
#   count = var.environment == "prod" ? 1 : 0
#
#   resource_arn = aws_apigatewayv2_stage.api.arn
#   web_acl_arn  = aws_wafv2_web_acl.api_protection[0].arn
# }

# ============================================================================
# API Gateway Outputs
# ============================================================================

output "api_gateway_url" {
  description = "API Gateway URL"
  value       = aws_apigatewayv2_stage.api.invoke_url
}

output "api_gateway_id" {
  description = "API Gateway ID"
  value       = aws_apigatewayv2_api.api.id
}

output "api_gateway_stage_id" {
  description = "API Gateway Stage ID"
  value       = aws_apigatewayv2_stage.api.id
}

output "custom_domain_url" {
  description = "Custom domain URL (if configured)"
  value       = var.custom_domain_name != "" ? "https://${var.custom_domain_name}" : "Not configured"
}