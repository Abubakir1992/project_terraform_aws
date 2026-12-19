variable "enable_moto_workload_archive" {
  description = "Opt in after verifying CloudWatch subscription quota, privacy controls and expected cost."
  type        = bool
  default     = false
  validation {
    condition     = !var.enable_moto_workload_archive || var.enable_moto_workload_collection
    error_message = "Approve Motohaus workload collection before enabling its archive."
  }
}
resource "aws_s3_bucket" "workload_logs" {
  count  = var.enable_moto_workload_archive ? 1 : 0
  bucket = "moto-workload-logs-${local.suffix}"
}
resource "aws_s3_bucket_public_access_block" "workload_logs" {
  count                   = var.enable_moto_workload_archive ? 1 : 0
  bucket                  = aws_s3_bucket.workload_logs[0].id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "workload_logs" {
  count  = var.enable_moto_workload_archive ? 1 : 0
  bucket = aws_s3_bucket.workload_logs[0].id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
resource "aws_s3_bucket_lifecycle_configuration" "workload_logs" {
  count  = var.enable_moto_workload_archive ? 1 : 0
  bucket = aws_s3_bucket.workload_logs[0].id
  rule {
    id     = "expire-workload-logs"
    status = "Enabled"
    filter {}
    expiration { days = 90 }
  }
}
resource "aws_s3_bucket_policy" "workload_logs_tls" {
  count  = var.enable_moto_workload_archive ? 1 : 0
  bucket = aws_s3_bucket.workload_logs[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Deny", Principal = "*", Action = "s3:*",
    Resource  = [aws_s3_bucket.workload_logs[0].arn, "${aws_s3_bucket.workload_logs[0].arn}/*"],
    Condition = { Bool = { "aws:SecureTransport" = "false" } }
  }] })
  depends_on = [aws_s3_bucket_public_access_block.workload_logs]
}
output "workload_log_bucket" {
  value = var.enable_moto_workload_archive ? aws_s3_bucket.workload_logs[0].id : null
}
