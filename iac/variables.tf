variable "aws_region" {
  description = "AWS Region (AWS Learner Lab chỉ cho phép us-east-1 hoặc us-west-2)"
  type        = string
  default     = "us-east-1"

  validation {
    condition     = contains(["us-east-1", "us-west-2"], var.aws_region)
    error_message = "Region bắt buộc phải là us-east-1 hoặc us-west-2 theo quy định AWS Learner Lab."
  }
}

variable "project_name" {
  description = "Tên dự án dùng để gắn tag Project"
  type        = string
  default     = "Automatic-Face-Blurring"
}

variable "owner" {
  description = "Tên sinh viên / MSSV dùng để gắn tag Owner"
  type        = string
}

variable "bucket_suffix" {
  description = "Hậu tố chữ thường/số để tên S3 bucket là duy nhất toàn cầu (ví dụ: mssv của bạn)"
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.bucket_suffix))
    error_message = "bucket_suffix chỉ được chứa chữ thường (a-z), số (0-9) và dấu gạch ngang (-)."
  }
}

variable "lab_role_arn" {
  description = "ARN của LabRole có sẵn trong AWS Learner Lab (không tự tạo IAM Role mới)"
  type        = string

  validation {
    condition     = can(regex("^arn:aws:iam::[0-9]{12}:role/LabRole$", var.lab_role_arn))
    error_message = "lab_role_arn phải có định dạng arn:aws:iam::<12-so-account-id>:role/LabRole."
  }
}
