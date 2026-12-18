# Prefer AWS_PROFILE / AWS CLI credentials. Never commit access keys.
variable "aws_access_key" {
  type      = string
  default   = ""
  sensitive = true
}
variable "aws_secret_key" {
  type      = string
  default   = ""
  sensitive = true
}
