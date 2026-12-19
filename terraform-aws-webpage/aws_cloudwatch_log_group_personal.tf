resource "aws_cloudwatch_log_group" "personal" {
  kms_key_id        = contains(local.moto_kms_scopes, "logs") ? local.moto_kms_arn : null
  depends_on        = [terraform_data.kms_preflight]
  name              = "/aws/lambda/webpage-personal-api"
  retention_in_days = 14
}
