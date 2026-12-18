# Remove the old local-exec publisher without destroying anything.
removed {
  from = terraform_data.react_publish
  lifecycle {
    destroy = false
  }
}
variable "mysql_frontend_release_approved" {
  type        = bool
  default     = false
  description = "Set true only after verified MySQL cutover and a controlled API smoke test."
}
output "mysql_frontend_release_host" {
  description = "Release gate: absent unless an operator approves the verified MySQL cutover."
  value       = var.mysql_frontend_release_approved ? aws_db_instance.personal_mysql.address : null
}
