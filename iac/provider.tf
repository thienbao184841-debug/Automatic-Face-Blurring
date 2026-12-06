provider "aws" {
  region = var.aws_region

  # Tự động gắn tag bắt buộc cho MỌI tài nguyên AWS tạo bởi Terraform
  default_tags {
    tags = {
      Project   = var.project_name
      Owner     = var.owner
      ManagedBy = "Terraform"
      Phase     = "Phase1"
    }
  }
}

data "aws_caller_identity" "current" {}
