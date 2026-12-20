# Staged move from the existing database to standard RDS MySQL

**This change has not been applied.** A branch or pull request does not migrate,
deploy, or delete resources. Do not use a normal full-stack apply to begin the migration.
The TLS Lambda talks directly to private RDS on 3306 and retrieves credentials through
a Secrets Manager endpoint. Reuse of a master credential by the API is a demo
constraint; provision a dedicated restricted database user before production use.

1. In a clean checkout at the currently deployed commit, back up the Terraform
   state securely and create a retained snapshot of the old Aurora cluster. Record the
   active Lambda version/configuration and archive any needed queue backlog before
   retirement; the new code has no queue consumers or notifications.
2. Copy **only** `terraform-aws-webpage/mysql_migration.tf` from this revision to
   that checkout and generate a saved plan. Confirm that the changes only create
   the parallel MySQL, security groups and endpoint. Review the charges and apply
   that saved plan. The old application must still work.
3. From an authorized private migration host (or a dedicated DMS task), grant
   temporary narrowly scoped MySQL access to both databases, including the legacy
   DB group. Require TLS. Validate source/target version compatibility before
   transferring the `personal_data.contact_requests` table; never copy the dump or
   credentials into Git. Validate row counts, primary keys, timestamps and a
   controlled sample. If the old table does not exist, verify no existing data.
4. Arrange a short intake freeze or CDC final sync. Only after the backup and
   migration are verified, set `mysql_api_cutover_approved = true` in private tfvars. Build this revision's artifact
   with `python scripts/build-mysql-lambda.py`; run a fresh plan against the same
   state. The two legacy database resources should show **no longer managed,
   not destroyed**, not deletion. Confirm expected removal of the old messaging
   and geographic controls, no unintended Cognito replacement or unrelated
   infrastructure changes, and no accidental bucket/host destruction. Apply the
   reviewed saved plan with the front-end release gate still closed. Smoke-test
   the API directly: anonymous submit, duplicate request ID, authorized read,
   unauthorized denial and logs. Only then open the explicit Terraform release
   gate and dispatch the manual deployment; see [deployment](deployment.md). Keep the old React artifact and old API version as
   rollback material; rolling back also requires handling any new writes and
   restoring the old DB state ownership and any removed dependencies.
5. After a verified observation window, remove the temporary migration access.
   Retire the retained cluster only with separate approval and a verified
   snapshot. Its subnet group/security group must not be destroyed while the
   retained cluster uses them. Standard RDS deletion protection intentionally
   blocks `terraform destroy` until explicitly disabled after backup.

No app-level email alerts or geolocation gates are configured in this revision.
The existing SSM State Manager release association remains; old hourly analytics
files remain readable in S3/Athena, but this migration does not create new rows in
the legacy event-derived analytics table.


## Contact validation in Bash

The existing contact Lambda still uses the managed Python 3.12 runtime. The
`handler.handle_bash` entry point decodes the API Gateway JSON and passes
the contact fields to `personal-api/contact.sh` over standard input. Bash
checks consent, request ID, phone format and interest before an insert is
allowed. The thin Python adapter keeps JSON responses and the existing
parameterized MySQL client with TLS; the admin read route is unchanged.
The release gate requires the new handler name. Build the ZIP with the
existing packaging script; no custom runtime, extra AWS service, or AWS
deployment is needed to run the local tests.
