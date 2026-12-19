locals {
  moto_telemetry_original = jsonencode({ schemaVersion = "2.2", mainSteps = [{
    action = "aws:runShellScript", name = "cloudwatch", inputs = { runCommand = [
      "set -eu",
      "cat > /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json <<'JSON'\n${file("${path.module}/scripts/cloudwatch.json")}\nJSON",
      "/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json"
    ] }
  }] })
  moto_telemetry_extended = jsonencode({ schemaVersion = "2.2", mainSteps = [{
    action = "aws:runShellScript", name = "cloudwatch", inputs = { runCommand = [
      "set -eu",
      "rpm -q rsyslog >/dev/null 2>&1 || dnf install -y rsyslog",
      "systemctl enable --now rsyslog",
      "if [ ! -f /etc/httpd/conf.d/moto-metadata.conf ]; then printf '%s\\n' 'LogFormat \"%m %>s %D\" moto_metadata' 'CustomLog logs/moto_access_metadata moto_metadata' > /etc/httpd/conf.d/moto-metadata.conf; httpd -t; systemctl reload httpd; fi",
      "cat > /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json <<'JSON'\n${file("${path.module}/scripts/cloudwatch-workload.json")}\nJSON",
      "/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json"
    ] }
  }] })
}
resource "aws_ssm_document" "telemetry" {
  name          = "moto-configure-logs"
  document_type = "Command"
  content       = var.enable_moto_workload_collection ? local.moto_telemetry_extended : local.moto_telemetry_original
}

resource "aws_ssm_association" "telemetry" {
  name                = aws_ssm_document.telemetry.name
  document_version    = "$LATEST"
  schedule_expression = "rate(30 minutes)"
  targets {
    key    = "tag:Application"
    values = ["moto"]
  }
  depends_on = [aws_iam_role_policy_attachment.ssm, aws_cloudwatch_log_group.web, aws_cloudwatch_log_group.web_os, aws_cloudwatch_log_group.apache_metadata]
}
