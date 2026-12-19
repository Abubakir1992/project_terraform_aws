data "aws_cloudfront_cache_policy" "disabled" {
  name = "Managed-CachingDisabled"
}
resource "aws_cloudfront_origin_access_control" "images" {
  name                              = "motohaus-release-images"
  description                       = "Sign private release-image requests over HTTPS"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}
data "aws_cloudfront_cache_policy" "images" {
  name = "Managed-CachingOptimized"
}
output "cloudfront_distribution_id" {
  value = aws_cloudfront_distribution.web.id
}
