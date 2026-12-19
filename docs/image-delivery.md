# Motohaus image delivery

The licensed photos are checked into `react-app/public/images`. The esbuild script copies them to `dist/images`. The existing guarded GitHub Actions workflow uploads the build to the private release bucket, under `site/images/`, before publishing HTML. The build needs no connection to the image providers. See the site credits for each photo.

With this infrastructure deployed and a release present, same-origin `/images/*` requests use HTTPS CloudFront. CloudFront uses an always-sign S3 origin access control, which sends its origin requests over HTTPS. The bucket denies insecure transport, blocks public access, and permits only this distribution to read the image prefix. Assets are encrypted at rest by the bucket.

EC2 separately pulls the site's release using Systems Manager and its instance role, not AWS keys or anonymous access. The role can list only the `site/` prefix and fetch only objects beneath it. No S3 VPC endpoint is required by Motohaus.

**Scope:** This proposal does not alter the pre-existing CloudFront → ALB → EC2 HTTP origin for non-image static pages. The API origin already uses HTTPS. Treat the legacy origin's migration to end-to-end TLS as a separate deployment, including ALB ACM/DNS, HTTPS targets, rolling EC2 replacement, health checks, and rollback. Do not claim the entire live stack is encrypted in transit based on this change.

After an approved deployment, verify the image returns 200 and `image/svg+xml` on the HTTPS site, HTTP image access fails, direct anonymous S3 is forbidden, and the EC2 release still syncs. Verify the guarded MySQL cutover prerequisites before publishing.
