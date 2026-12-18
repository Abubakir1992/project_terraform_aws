data "archive_file" "personal" {
  type        = "zip"
  source_dir  = "${path.module}/../build/mysql-lambda"
  output_path = "${path.module}/personal-api.zip"
}
