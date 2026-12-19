variable "enable_moto_workload_collection" {
  description = "Explicitly approve updating the existing SSM agent configuration and enabling MySQL error logs."
  type        = bool
  default     = false
}
resource "aws_cloudwatch_log_group" "web_os" {
  count             = var.enable_moto_workload_collection ? 1 : 0
  name              = "/terraform-webpage/os"
  retention_in_days = 14
}
resource "aws_cloudwatch_log_group" "mysql_error" {
  count             = var.enable_moto_workload_collection ? 1 : 0
  name              = "/aws/rds/instance/webpage-personal-mysql/error"
  retention_in_days = 14
}
variable "enable_moto_api_access_logs" {
  description = "Enable only after verifying the existing regional API Gateway CloudWatch logging role."
  type        = bool
  default     = false
}
resource "aws_cloudwatch_log_group" "api_metadata" {
  count             = var.enable_moto_api_access_logs ? 1 : 0
  name              = "/terraform-webpage/api-metadata"
  retention_in_days = 14
}
resource "aws_cloudwatch_log_group" "apache_metadata" {
  count             = var.enable_moto_workload_collection ? 1 : 0
  name              = "/terraform-webpage/apache-metadata"
  retention_in_days = 14
}
