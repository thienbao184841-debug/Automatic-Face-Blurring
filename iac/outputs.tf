output "aws_account_id" {
  description = "AWS Account ID hiện tại (dùng kiểm chứng minh chứng)"
  value       = data.aws_caller_identity.current.account_id
}

output "aws_region" {
  description = "AWS Region đang triển khai"
  value       = var.aws_region
}

output "media_bucket_name" {
  description = "Tên S3 bucket lưu trữ ảnh/video"
  value       = aws_s3_bucket.media.bucket
}

output "media_bucket_arn" {
  description = "ARN của S3 bucket"
  value       = aws_s3_bucket.media.arn
}

output "lab_role_arn" {
  description = "ARN của LabRole dùng cho Lambda và Step Functions"
  value       = var.lab_role_arn
}
