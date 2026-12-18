resource "aws_cloudwatch_dashboard" "operations" {
  dashboard_name = "Motohaus-Operations"
  dashboard_body = jsonencode({ widgets = [
    { type = "metric", x = 0, y = 0, width = 12, height = 6, properties = {
      title = "Contact API traffic and server errors", region = "us-east-1", period = 300,
      stat = "Sum", metrics = [
        ["AWS/ApiGateway", "Count", "ApiName", aws_api_gateway_rest_api.contacts.name, "Stage", "prod"],
        ["AWS/ApiGateway", "5XXError", "ApiName", aws_api_gateway_rest_api.contacts.name, "Stage", "prod"]
      ]
    } },
    { type = "metric", x = 12, y = 0, width = 12, height = 6, properties = {
      title = "Lambda errors", region = "us-east-1", period = 300, stat = "Sum", metrics = [
        ["AWS/Lambda", "Errors", "FunctionName", aws_lambda_function.personal.function_name]
      ]
    } },
    { type = "metric", x = 0, y = 6, width = 12, height = 6, properties = {
      title = "RDS CPU and connections", region = "us-east-1", period = 300,
      stat = "Average", metrics = [
        ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", aws_db_instance.personal_mysql.identifier],
        ["AWS/RDS", "DatabaseConnections", "DBInstanceIdentifier", aws_db_instance.personal_mysql.identifier]
      ]
    } },
    { type = "metric", x = 12, y = 6, width = 12, height = 6, properties = {
      title = "ALB healthy instances", region = "us-east-1", period = 60,
      stat = "Minimum", metrics = [
        ["AWS/ApplicationELB", "HealthyHostCount", "LoadBalancer", aws_lb.web.arn_suffix,
        "TargetGroup", aws_lb_target_group.web.arn_suffix]
      ]
    } }
  ] })
}

resource "aws_cloudwatch_query_definition" "contact_operations" {
  name            = "Motohaus/contact-operations"
  log_group_names = [aws_cloudwatch_log_group.personal.name]
  query_string    = "fields operation, status | filter ispresent(operation) | stats count(*) as requests by operation, status, bin(5m)"
}
