# S3 Bucket chính lưu trữ ảnh/video đầu vào, đầu ra và metadata
resource "aws_s3_bucket" "media" {
  bucket        = "face-blurring-media-${var.bucket_suffix}"
  force_destroy = true # Cho phép terraform destroy xóa sạch bucket khi dọn dẹp tài nguyên
}

# Chặn hoàn toàn truy cập công khai (chỉ xem ảnh/video thông qua Presigned URL)
resource "aws_s3_bucket_public_access_block" "media" {
  bucket = aws_s3_bucket.media.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Bật mã hóa dữ liệu phía máy chủ (SSE-S3)
resource "aws_s3_bucket_server_side_encryption_configuration" "media" {
  bucket = aws_s3_bucket.media.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Tối ưu chi phí: tự động xóa file tạm sau 1 ngày và hủy upload dở dang
resource "aws_s3_bucket_lifecycle_configuration" "media" {
  bucket = aws_s3_bucket.media.id

  rule {
    id     = "cleanup-temp-and-incomplete-uploads"
    status = "Enabled"

    filter {
      prefix = "temp/"
    }

    expiration {
      days = 1
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

# Tạo sẵn cấu trúc thư mục hiển thị rõ trên AWS S3 Console
resource "aws_s3_object" "folders" {
  for_each = toset(["input/", "output/", "metadata/", "temp/"])

  bucket  = aws_s3_bucket.media.id
  key     = each.value
  content = ""
}
