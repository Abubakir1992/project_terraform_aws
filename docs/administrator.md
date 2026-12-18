# Administrator access

Public customers submit without login. There is no public login link.
Administrators visit /admin.html and authenticate through Cognito hosted sign-in.
OAuth uses authorization code, PKCE and state validation. Tokens stay in memory;
refresh requires sign-in again. Personal records are not stored in browser storage.

Keep the existing administrator username in private tfvars. Existing users can
continue to sign in. New Terraform-managed administrators use suppressed delivery;
an authorized operator must set a strong permanent password via an approved
credential handoff, not email, Git or Terraform variables. Recovery is admin-only.
Import an existing Cognito user before managing it; do not recreate the pool.

API Gateway verifies token signature, issuer and expiry. Lambda additionally requires
the expected app-client ID, ID-token type, and exact administrators group membership
before reading any customer records. A forged browser claim cannot authorize a read.
Anonymous and non-admin callers cannot list or retrieve customer records.
The private table shows name, phone, interest and received time, 50 per page.
React renders fields as text. Load more retrieves the next page.
Authorized AWS account operators retain administrative access under your IAM policies.
