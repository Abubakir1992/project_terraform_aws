locals {
  moto_archive_enabled = var.enable_moto_workload_archive ? 1 : 0
  moto_workload_groups = var.enable_moto_workload_collection ? merge({
    apache   = aws_cloudwatch_log_group.apache_metadata[0].name
    error    = aws_cloudwatch_log_group.web["/terraform-webpage/apache-error"].name
    startup  = aws_cloudwatch_log_group.web["/terraform-webpage/startup"].name
    os       = aws_cloudwatch_log_group.web_os[0].name
    lambda   = aws_cloudwatch_log_group.personal.name
    database = aws_cloudwatch_log_group.mysql_error[0].name
  }, var.enable_moto_api_access_logs ? { api = aws_cloudwatch_log_group.api_metadata[0].name } : {}) : {}
}
resource "aws_iam_role" "moto_workload_firehose" {
  count = local.moto_archive_enabled
  name  = "moto-workload-firehose"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Principal = { Service = "firehose.amazonaws.com" }, Action = "sts:AssumeRole"
  }] })
}
resource "aws_iam_role_policy" "moto_workload_firehose" {
  count = local.moto_archive_enabled
  role  = aws_iam_role.moto_workload_firehose[0].name
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"], Resource = aws_s3_bucket.workload_logs[0].arn },
    { Effect = "Allow", Action = ["s3:AbortMultipartUpload", "s3:GetObject", "s3:PutObject"], Resource = "${aws_s3_bucket.workload_logs[0].arn}/*" }
  ] })
}
resource "aws_kinesis_firehose_delivery_stream" "moto_workload" {
  count       = local.moto_archive_enabled
  name        = "moto-workload-logs"
  destination = "extended_s3"
  server_side_encryption { enabled = true }
  extended_s3_configuration {
    role_arn            = aws_iam_role.moto_workload_firehose[0].arn
    bucket_arn          = aws_s3_bucket.workload_logs[0].arn
    buffering_interval  = 60
    buffering_size      = 1
    compression_format  = "UNCOMPRESSED"
    prefix              = "cloudwatch/!{timestamp:yyyy/MM/dd/HH}/"
    error_output_prefix = "delivery-errors/!{firehose:error-output-type}/!{timestamp:yyyy/MM/dd}/"
  }
  depends_on = [aws_iam_role_policy.moto_workload_firehose, aws_s3_bucket_policy.workload_logs_tls, aws_s3_bucket_server_side_encryption_configuration.workload_logs]
}
resource "aws_iam_role" "moto_workload_subscription" {
  count = local.moto_archive_enabled
  name  = "moto-workload-subscription"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow", Principal = { Service = "logs.amazonaws.com" }, Action = "sts:AssumeRole",
    Condition = { StringLike = { "aws:SourceArn" = "arn:aws:logs:us-east-1:${local.suffix}:*" } }
  }] })
}
resource "aws_iam_role_policy" "moto_workload_subscription" {
  count = local.moto_archive_enabled
  role  = aws_iam_role.moto_workload_subscription[0].name
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect   = "Allow", Action = ["firehose:PutRecord", "firehose:PutRecordBatch"],
    Resource = aws_kinesis_firehose_delivery_stream.moto_workload[0].arn
  }] })
}
resource "aws_cloudwatch_log_subscription_filter" "moto_workload" {
  for_each        = var.enable_moto_workload_archive ? local.moto_workload_groups : {}
  name            = "archive-moto-${each.key}"
  log_group_name  = each.value
  filter_pattern  = ""
  destination_arn = aws_kinesis_firehose_delivery_stream.moto_workload[0].arn
  role_arn        = aws_iam_role.moto_workload_subscription[0].arn
  depends_on      = [aws_iam_role_policy.moto_workload_subscription]
}
