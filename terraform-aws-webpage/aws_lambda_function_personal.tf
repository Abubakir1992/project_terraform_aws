variable "mysql_api_cutover_approved" {
  type        = bool
  default     = false
  description = "Enable only after backup, verified data migration and approval, or for a deliberately isolated fresh test stack."
}
resource "aws_lambda_function" "personal" {
  function_name                  = "webpage-personal-api"
  role                           = aws_iam_role.personal.arn
  runtime                        = "python3.12"
  handler                        = "handler.handle_bash"
  memory_size                    = 512
  filename                       = data.archive_file.personal.output_path
  source_code_hash               = data.archive_file.personal.output_base64sha256
  timeout                        = 20
  reserved_concurrent_executions = 5
  vpc_config {
    subnet_ids         = local.mysql_db_subnets
    security_group_ids = [aws_security_group.mysql_api.id]
  }
  kms_key_arn = contains(local.moto_kms_scopes, "lambda_environment") ? local.moto_kms_arn : null
  environment {
    variables = {
      DB_HOST    = aws_db_instance.personal_mysql.address
      SECRET_ARN = aws_db_instance.personal_mysql.master_user_secret[0].secret_arn
      DATABASE   = aws_db_instance.personal_mysql.db_name
      CLIENT_ID  = aws_cognito_user_pool_client.personal.id
    }
  }
  lifecycle {
    precondition {
      condition     = var.mysql_api_cutover_approved
      error_message = "Full Motohaus cutover is blocked. Follow docs/mysql-cutover.md and explicitly approve the verified API switch."
    }
  }
  depends_on = [terraform_data.kms_preflight, aws_iam_role_policy.personal, aws_vpc_endpoint.mysql_secrets, aws_vpc_security_group_ingress_rule.mysql, aws_vpc_security_group_egress_rule.mysql]
}
