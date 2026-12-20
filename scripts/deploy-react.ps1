$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
function Invoke-Checked { param([scriptblock]$Command)
  & $Command
  if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code $LASTEXITCODE" }
}
Push-Location "$projectRoot/terraform-aws-webpage"
try {
  $expected = terraform output -raw mysql_frontend_release_host 2>$null
  if ($LASTEXITCODE -ne 0 -or !$expected) {
    throw 'Release blocked: approve the verified MySQL cutover in Terraform state.'
  }
  $raw = aws lambda get-function-configuration --region us-east-1 --function-name webpage-personal-api --output json
  if ($LASTEXITCODE -ne 0) { throw 'Release blocked: could not check the live Lambda.' }
  $lambda = $raw | ConvertFrom-Json
  if ($lambda.State -ne 'Active' -or $lambda.LastUpdateStatus -ne 'Successful' -or
      $lambda.Runtime -ne 'python3.12' -or $lambda.Handler -ne 'handler.handle_bash' -or
      $lambda.Environment.Variables.DB_HOST -ne $expected) {
    throw 'Release blocked: the live Lambda does not match the approved MySQL endpoint and handler.'
  }
  $config = terraform output -json app_config
  if ($LASTEXITCODE -ne 0) { throw 'Unable to read app settings.' }
  $bucket = terraform output -raw release_bucket
  if ($LASTEXITCODE -ne 0) { throw 'Unable to read release bucket.' }
  $association = terraform output -raw release_association
  if ($LASTEXITCODE -ne 0) { throw 'Unable to read release association.' }
} finally { Pop-Location }
Push-Location "$projectRoot/react-app"
try {
  Invoke-Checked { npm.cmd ci --no-audit --no-fund }
  Invoke-Checked { npm.cmd run build }
  [IO.File]::WriteAllText((Join-Path $PWD 'dist/app-config.json'), ($config -join "`n"))
  # Assets first. Publish entry pages only after their dependencies are uploaded.
  Invoke-Checked { aws s3 sync dist "s3://$bucket/site/" --exclude '*.html' --region us-east-1 }
  Invoke-Checked { aws s3 sync dist "s3://$bucket/site/" --exclude '*' --include '*.html' --region us-east-1 }
  Invoke-Checked { aws ssm start-associations-once --association-ids $association --region us-east-1 }
  Write-Host 'Release uploaded. SSM installs it now and on new instances within five minutes.'
  Write-Host 'Check the moto-react-release association execution status in Systems Manager.'
} finally { Pop-Location }
