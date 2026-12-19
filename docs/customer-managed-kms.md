# Opt in to a customer-managed regional KMS key (Motohaus)

No key, key policy, grant or AWS credential is created by these settings. Defaults keep the existing service-managed encryption. Do not commit live key ARNs or Terraform state. KMS here addresses **encryption at rest**, not the separate legacy ALB/EC2 HTTP path.

## Supported scopes
- `releases`, `analytics`, and `results` set SSE-KMS defaults on each selected S3 bucket. On the release bucket this covers **new** build files/images and CI ZIP archives. It doesn't rewrite existing objects or previous versions; sync can skip unchanged objects. Verify a new canary or deliberately migrate old objects separately.
- `logs` attaches the key to the declared Motohaus CloudWatch log groups for new ingestion. Previously ingested entries are not re-encrypted. Any new log groups introduced later need their own attachment assessment.
- `lambda_environment` applies only to Lambda's environment settings, and does not bypass the existing MySQL cutover gate. It does not select a KMS key for database storage, deployment ZIP encryption, or Secrets Manager.
- Excluded intentionally: CloudTrail audit bucket/trail (do not activate a duplicate account trail), state backend, live database and snapshots, EBS volumes, service-managed caches and any EFS not in this stack. Existing RDS/EBS storage key changes require tested snapshot/copy/restore or deliberate replacement and rollback; include those in separate plans. A managed secret's key also needs a supported service migration and verified consumer access.

## Read-only policy review before an opt-in
Verify an enabled symmetric encrypt/decrypt customer-managed multi-Region key in the current account's **us-east-1**, where these resources live. The same key ID in another Region does not make that Region's ARN usable here. Each replica has independent policy/grants. Supply the primary or replica ARN matching this Region, not an alias. Validate each selected service with scoped policies and non-production canaries before enabling the real workload. Do not paste broad permissions or overwrite existing key policy.

- Releases: permit CloudFront service principal for this exact distribution using `AWS:SourceArn` (read-only OAC needs `kms:Decrypt`). Also cover the GitHub deployment publisher's S3 write/multipart operations and EC2 release reader's decrypt, and keep artifact uploads on bucket-default encryption. Preserve image-only S3 permission and TLS denial. Validate signed CloudFront image 200, anonymous S3 denial, encrypted upload and EC2 release sync.
- Analytics/results: verify the actual log publishers, Athena writers and result/log readers before enabling; S3 encrypted PUT needs GenerateDataKey, GET needs Decrypt, and multipart upload needs both. Derive the effective permissions from IAM and the key policy. For IAM roles, use S3 via-service and bucket/object encryption context restrictions where applicable; do not copy the S3 role pattern blindly to CloudFront.
- Logs: allow the regional CloudWatch Logs service principal for the intended log-group encryption contexts. Verify new records arrive and can be queried. Lambda: consult its specific key/grant permissions; verify an isolated cold start and service permissions, not just a successful plan. Retain old keys/grants while existing encrypted data remains in use.

Pass options from a private ignored var-file, for example:
```hcl
kms_at_rest = {
  regional_key_arns         = { "us-east-1" = "REPLACE_WITH_YOUR_REGIONAL_KEY_ARN" }
  scopes                    = ["releases"]
  access_preflight_approved = true
}
```

The boolean is an explicit operator acknowledgment, not a certificate of successful policy testing. Review a fresh plan against the correct state; choose only the intended scope and stop for unrelated DB/volume drift. Keep all non-opted scopes unchanged. To revert, set a previous default only after verifying it; do not assume a reverted default removes the need to decrypt prior objects or log entries.

[AWS KMS pricing](https://aws.amazon.com/kms/pricing/) tracks customer-managed keys and regional replicas separately, plus eligible requests; verify current Region and actual usage rather than assuming no incremental cost. See [S3 SSE-KMS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html), [CloudFront OAC and KMS](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html), [CloudWatch Logs KMS](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html) and [Lambda environment encryption](https://docs.aws.amazon.com/lambda/latest/dg/configuration-envvars-encryption.html).
