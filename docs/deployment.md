# Apply infrastructure and publish React

Use the existing project folder and existing S3 backend/state.
Authenticate with AWS CLI credentials or AWS_PROFILE; Terraform no longer needs key inputs.
Terraform publishes React after initial creation, recreation, or frontend/config changes.
Automatic publication uses Windows' built-in PowerShell directly, without `pwsh` on PATH.
The Terraform machine needs Node/npm and AWS CLI on PATH. The contact API tests use Python.

```powershell
cd C:\Users\abubakir\Project_terraform
python scripts/build-mysql-lambda.py
cd terraform-aws-webpage
terraform init
terraform plan -out=moto.tfplan
terraform apply moto.tfplan
terraform output -raw website
cd ..
# Optional: publish React edits without running Terraform:
.\scripts\deploy-react.ps1
```

The owned domain remains abubakir-dev.com in your existing Route 53 zone.
Set website_domain = "" in private tfvars to use only the CloudFront hostname.
Certificate validation requires the owned domain to delegate to that hosted zone.

## Existing-state migration

For an existing deployment, follow [the staged MySQL cutover](mysql-cutover.md)
instead of starting with a full apply. Keep the existing state. Check the plan and
confirm the old database is retained; the new app reads only the new MySQL writer.
Do not use workflow dispatch or merge the migration branch before planning the cutover.

## Optional GitHub Actions

The workflow uses the Terraform-created moto-github-deploy role and GitHub OIDC.
Trust matches the observed OIDC subject, including immutable owner/repository IDs,
and is restricted to this repository and its production environment.
Terraform manages the provider in this account, where none existed at deployment time.
No SSH keys or stored AWS credentials are needed. The role can read the existing
state object, publish React releases and start the SSM deployment association.
It cannot apply Terraform or directly read the customer database.
Manual PowerShell deployment works with your authorized AWS profile too.
Check SSM association execution status; an upload alone is not a deployment check.
