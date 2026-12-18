# Apply infrastructure and publish React

Use the existing project folder and existing S3 backend/state.
Authenticate with AWS CLI credentials or AWS_PROFILE; Terraform no longer needs key inputs.
Terraform does not publish React automatically. Publishing requires Node/npm and AWS CLI.
The contact API tests use Python.

```powershell
cd C:\Users\abubakir\Project_terraform
python scripts/build-mysql-lambda.py
cd terraform-aws-webpage
terraform init
terraform plan -out=moto.tfplan
terraform apply moto.tfplan
terraform output -raw website
cd ..
# Only after the verified MySQL cutover gate is explicitly opened:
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

## Manual GitHub Actions release

1. Complete the staged MySQL migration and verify the API with a controlled smoke test.
2. Set `mysql_frontend_release_approved = true` in private tfvars and review/apply the plan.
3. On main, run **Deploy React with Systems Manager** and enter `MOTOHAUS-MYSQL-READY`.
4. The publisher verifies the live Lambda's runtime, handler and MySQL endpoint before upload.

Merging never publishes React automatically. Configure required reviewers on the GitHub
production environment where supported.

The workflow uses the Terraform-created moto-github-deploy role and GitHub OIDC.
Trust matches the observed OIDC subject, including immutable owner/repository IDs,
and is restricted to this repository and its production environment.
Terraform manages the provider in this account, where none existed at deployment time.
No SSH keys or stored AWS credentials are needed. The role can read the existing
state object, publish React releases and start the SSM deployment association.
It cannot apply Terraform or directly read the customer database.
Manual PowerShell deployment works with your authorized AWS profile too.
Check SSM association execution status; an upload alone is not a deployment check.
