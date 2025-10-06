# s3_upload.tf - S3 bucket for Lambda deployment (package > 50MB)

# Create S3 bucket for Lambda deployment packages
resource "aws_s3_bucket" "lambda_deployments" {
  bucket = "${var.project_name}-lambda-deploy-${data.aws_caller_identity.current.account_id}"

  tags = merge(
    var.common_tags,
    {
      Name = "${var.project_name}-lambda-deploy"
    }
  )
}

# Enable versioning for the bucket
resource "aws_s3_bucket_versioning" "lambda_deployments" {
  bucket = aws_s3_bucket.lambda_deployments.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Block public access
resource "aws_s3_bucket_public_access_block" "lambda_deployments" {
  bucket = aws_s3_bucket.lambda_deployments.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Upload Lambda deployment package to S3
resource "aws_s3_object" "lambda_package" {
  bucket = aws_s3_bucket.lambda_deployments.id
  key    = "lambda_function_${data.archive_file.lambda_function.output_base64sha256}.zip"
  source = data.archive_file.lambda_function.output_path

  etag = data.archive_file.lambda_function.output_md5

  depends_on = [
    data.archive_file.lambda_function,
    aws_s3_bucket.lambda_deployments
  ]
}
