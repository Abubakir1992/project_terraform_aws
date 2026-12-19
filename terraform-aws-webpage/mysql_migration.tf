# This file can be applied alone alongside the original configuration for staging.
resource "aws_security_group" "mysql_api" {
  name_prefix = "webpage-mysql-api-"
  vpc_id      = aws_vpc.web_vpc.id
}
resource "aws_security_group" "mysql_database" {
  name_prefix = "webpage-mysql-database-"
  vpc_id      = aws_vpc.web_vpc.id
}
resource "aws_security_group" "mysql_secrets" {
  name_prefix = "webpage-mysql-secrets-"
  vpc_id      = aws_vpc.web_vpc.id
}
locals {
  mysql_db_subnets = [for subnet in aws_subnet.database : subnet.id]
  mysql_ports = {
    database = { group = aws_security_group.mysql_database.id, port = 3306 }
    secrets  = { group = aws_security_group.mysql_secrets.id, port = 443 }
  }
}
resource "aws_vpc_security_group_ingress_rule" "mysql" {
  for_each                     = local.mysql_ports
  security_group_id            = each.value.group
  referenced_security_group_id = aws_security_group.mysql_api.id
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
}
resource "aws_vpc_security_group_egress_rule" "mysql" {
  for_each                     = local.mysql_ports
  security_group_id            = aws_security_group.mysql_api.id
  referenced_security_group_id = each.value.group
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
}
resource "aws_vpc_endpoint" "mysql_secrets" {
  vpc_id              = aws_vpc.web_vpc.id
  service_name        = "com.amazonaws.us-east-1.secretsmanager"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = true
  subnet_ids          = local.mysql_db_subnets
  security_group_ids  = [aws_security_group.mysql_secrets.id]
}
resource "aws_db_instance" "personal_mysql" {
  identifier                      = "webpage-personal-mysql"
  engine                          = "mysql"
  engine_version                  = "8.4"
  instance_class                  = "db.t4g.micro"
  allocated_storage               = 20
  storage_type                    = "gp3"
  db_name                         = "personal_data"
  username                        = "app_admin"
  manage_master_user_password     = true
  storage_encrypted               = true
  publicly_accessible             = false
  db_subnet_group_name            = aws_db_subnet_group.personal.name
  vpc_security_group_ids          = [aws_security_group.mysql_database.id]
  backup_retention_period         = 7
  deletion_protection             = true
  skip_final_snapshot             = false
  final_snapshot_identifier       = "webpage-personal-mysql-final"
  copy_tags_to_snapshot           = true
  enabled_cloudwatch_logs_exports = var.enable_moto_workload_collection ? ["error"] : []
  depends_on                      = [aws_cloudwatch_log_group.mysql_error]
}
output "mysql_instance_id" { value = aws_db_instance.personal_mysql.identifier }
