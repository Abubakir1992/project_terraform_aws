# Motohaus workload logs

The default leaves the existing SSM document/config unchanged. Set
`enable_moto_workload_collection = true` only after approving the node change.
The existing SSM association applies the configuration to managed instances on
its next run; no instance refresh is required. The step installs rsyslog if
absent and reloads Apache after testing the new config. CloudWatch retains logs
for 14 days. The opt-in SSM agent configuration reads
Apache request metadata (HTTP method, status, duration), Apache errors, bootstrap,
and host syslog/auth/audit files where present. It preserves the historical raw
Apache access log group, but deliberately does not stream that group to S3.
RDS exports the MySQL error log only. Slow/general SQL and API request-body tracing
are not enabled. Use RDS CloudWatch CPU/connection metrics for routine health.

Set `enable_moto_api_access_logs` only after verifying the existing regional
API Gateway CloudWatch Logs role. This optional REST API stage configuration
records request ID, static route template, method, status and latency, not bodies,
query strings, identity or phone fields. No account-level role is created.

Set `enable_moto_workload_archive = true` to create the separate private,
TLS-only/server-side-encrypted `moto-workload-logs-<account>` bucket and
CloudWatch subscriptions to Firehose. Included: new Apache metadata, Apache
error, EC2 startup, OS/auth/audit if present, contact Lambda, MySQL error and
optional API metadata. There is no retroactive backfill; the archive stores
CloudWatch gzip payloads. Retention is 90 days. Normal CloudWatch, Firehose,
S3 and query charges apply. Check subscription quota before enabling. Do not
pass credentials to processes on command lines or log them; OS and error logs
and Apache error logs can contain operational/user identifiers or request URIs.
Restrict log readership to approved operators and do not claim raw error or audit
streams are free of personal information. The archive uses SSE-S3 by default;
any customer-managed key integration is a separate approval and compatibility check.

## Live rollout and verification

A code merge does not enable AWS logging. Do not full-apply this PR onto live
Motohaus solely for logging; the state may still have a staged database or
other unrelated resources. For Phase A use the already-reviewed pre-observability
`mysql_migration.tf` copy alone. Keep the API cutover and frontend-release flags
closed until explicitly approved. Use a staged, reviewed plan and reject any
unintended AWS account trail creation/update, database or Lambda replacement,
instance rollout, or deletion. Provision the existing missing log groups first
and import any existing identical names to avoid registration collisions.
Inspect State Manager association execution, generate only synthetic requests,
check CloudWatch streams and Firehose delivery failures, and confirm fresh S3 objects.

Account-level CloudTrail is separate. Reuse an existing active account management
trail; do not create a second trail just to capture these workload logs. This PR
does not add or alter any CloudTrail configuration, audit policy, or image bucket.
