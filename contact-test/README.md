# Synthetic contacts: Motohaus writer, Data Team reader

This directory is deliberately disconnected from the production site, Terraform, release workflow and live state. It sends no email and doesn't log raw contacts. Enter invented names only, fixture phones +1 202 555 0100–0199 (exact spacing), and @example.test or @example.com addresses. Never enter real personal data, including names.

## Windows local integration, no AWS or dependencies

From the personal Motohaus checkout in PowerShell:

```powershell
Set-Location contact-test
py -m unittest -v
py local.py
```

Keep that shell running. Open http://127.0.0.1:8765/ and submit the prefilled fixture.
Open the Data Team repo's separate local viewer on http://127.0.0.1:8766/ to confirm it sees the fixture. The service is loopback-only; restart clears its in-memory last 100 results. Local mock credentials are synthetic authorizations, not Cognito: bearer local-fixture-writer for POST and local-fixture-reader for GET. Never deploy this service or expose it over a tunnel. Do not substitute localhost for 127.0.0.1 because origins are exact.

- POST /api/test-contacts expects JSON with exactly name, phone and email. Returns 201 {"id":"…"}.
- GET /api/test-contacts returns 200 {"contacts":[{"id":"…","name":"…","phone":"…","email":"…","createdAt":"…"}]}. Limit 100 newest. Anonymous calls return 401; role mismatch returns 403. A successful POST does not send an email.

## AWS sandbox adapter, not provisioned or tested live

Use only a separate disposable AWS stack/state. Create a private, encrypted **standard RDS MySQL** instance, not Aurora and not either demo's existing database. Enable require_secure_transport. Initialize schema.sql with an administrative sandbox connection and separate least-privilege SQL credentials (SELECT/INSERT on the fixture table only); store credentials in the sandbox secret. The Lambda runtime needs access to that specific secret, cloud logs, and VPC networking; allow only its SG to reach MySQL TCP 3306 and supply a private Secrets Manager route. Avoid request bodies and header/token logging everywhere.

Create a dedicated Cognito user pool/app client for these fixtures; configure exact redirect/logout URLs (e.g. http://localhost:8766/ for an OAuth loopback viewer, not the mock 127.0.0.1 origin) and short-lived access tokens, writer and reader groups named test-contact-writer and test-contact-reader. Do not use an existing live pool or production account principal. Provision fictional users only if approved; suppress invitations and avoid delivery to real addresses. The local form is not an AWS login client; use an approved Cognito test client for remote POST.

Package only core.py, aws_handler.py, mysql_store.py, PyMySQL==1.1.2 and the official [RDS CA bundle](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html); omit local.py, form.html, all development credentials and tests. Set handler aws_handler.contacts; FIXTURE_DB_HOST, FIXTURE_SECRET_ARN, FIXTURE_RDS_CA_BUNDLE, FIXTURE_ISSUER (Cognito issuer), FIXTURE_CLIENT_ID and FIXTURE_ALLOWED_ORIGINS (comma-separated exact origins, e.g. http://localhost:8766 for the Cognito loopback viewer). The adapter verifies the database CA and hostname.

On a new API Gateway HTTP API use a JWT authorizer on both explicit routes, exact matching Cognito issuer/client audience, default Lambda proxy payload 2.0, and appropriate required access-token scopes if configured. The adapter trusts only API Gateway's verified claims and further checks token_use, issuer, client ID and group. Grant Lambda invoke to this exact API/routes; do not create a Function URL, unauthenticated routes, public direct invoke, or deploy a local server. Restrict CORS to exact approved origins plus Authorization/Content-Type and GET,POST,OPTIONS; API Gateway handles preflights. The AWS API itself uses its HTTPS endpoint. Use short-lived access tokens, not ID tokens.

Before claiming AWS readiness: reject unauthenticated, wrong-group, invalid/expired and wrong-issuer tokens; reject missing/out-of-domain fixtures; submit one fictional record using an authorized writer; verify the logged-in reader sees that record from this database and RDS TLS is verified; confirm no live routes/state changed; destroy only the disposable test stack. None of these live checks was run for this PR.
