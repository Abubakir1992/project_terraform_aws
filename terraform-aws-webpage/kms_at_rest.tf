variable "kms_at_rest" {
  description = "Opt in per workload only after separately verifying the regional key and its grants. Do not commit live ARNs."
  type = object({
    regional_key_arns         = map(string)
    scopes                    = set(string)
    access_preflight_approved = bool
  })
  default = null
  validation {
    condition = var.kms_at_rest == null ? true : (
      var.kms_at_rest.access_preflight_approved &&
      length(var.kms_at_rest.scopes) > 0 &&
      length(setsubtract(var.kms_at_rest.scopes, toset(["releases", "analytics", "results", "logs", "lambda_environment"]))) == 0 &&
      can(regex("^arn:aws:kms:us-east-1:[0-9]{12}:key/mrk-[0-9a-f]{32}$", var.kms_at_rest.regional_key_arns["us-east-1"]))
    )
    error_message = "Provide the us-east-1 multi-Region key ARN, supported nonempty scopes, and acknowledge access preflight."
  }
}

locals {
  moto_kms_scopes = var.kms_at_rest == null ? toset([]) : var.kms_at_rest.scopes
  moto_kms_arn    = var.kms_at_rest == null ? null : lookup(var.kms_at_rest.regional_key_arns, "us-east-1", null)
}

resource "terraform_data" "kms_preflight" {
  count = var.kms_at_rest == null ? 0 : 1
  lifecycle {
    precondition {
      condition     = try(split(":", local.moto_kms_arn)[4] == data.aws_caller_identity.current.account_id, false)
      error_message = "The regional KMS key must be owned by the current Motohaus AWS account."
    }
  }
}
