param(
    [string]$StackName = "face-blurring-phase1",
    [string]$Region = "us-east-1",
    [string]$ProjectName = "Automatic-Face-Blurring",
    [string]$Owner = "ThienBao-24110162",
    [string]$BucketSuffix = "24110162-2026",
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

if ($Region -notin @("us-east-1", "us-west-2")) {
    Write-Error "Region bat buoc phai la us-east-1 hoac us-west-2 theo quy dinh AWS Learner Lab!"
    exit 1
}

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BuildDir = Join-Path $RepoRoot "build"
$BucketName = "face-blurring-media-$BucketSuffix"

$AccountId = (aws sts get-caller-identity --query "Account" --output text).Trim()
if ($LASTEXITCODE -ne 0 -or -not $AccountId) {
    Write-Error "Khong ket noi duoc AWS CLI. Vui long kiem tra lai ~/.aws/credentials."
    exit 1
}

$LabRoleArn = "arn:aws:iam::${AccountId}:role/LabRole"
Write-Host "Account=$AccountId | Region=$Region | Stack=$StackName | Bucket=$BucketName" -ForegroundColor Cyan

# Step 1: Build Lambda Layer (Pillow) and Lambda code zip
if (-not $SkipBuild) {
    Write-Host "`n[1/4] Building Week 2 Lambda artifacts..." -ForegroundColor Cyan
    python (Join-Path $RepoRoot "scripts\build_week2_artifacts.py")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Build artifacts that bai!"
        exit $LASTEXITCODE
    }
}

$LayerZip = Join-Path $BuildDir "pillow-layer.zip"
$CodeZip = Join-Path $BuildDir "image-processor.zip"
if (-not (Test-Path $LayerZip) -or -not (Test-Path $CodeZip)) {
    Write-Error "Khong tim thay build/pillow-layer.zip hoac build/image-processor.zip. Hay chay khong co -SkipBuild."
    exit 1
}

$LayerHash = (Get-FileHash -Path $LayerZip -Algorithm SHA256).Hash.Substring(0, 12).ToLower()
$CodeHash = (Get-FileHash -Path $CodeZip -Algorithm SHA256).Hash.Substring(0, 12).ToLower()
$Timestamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddHHmmss")

$LayerS3Key = "artifacts/pillow-layer-$LayerHash.zip"
$CodeS3Key = "artifacts/image-processor-$CodeHash-$Timestamp.zip"

# Step 2: Bootstrap S3 bucket first if deploying into a brand-new environment
Write-Host "`n[2/4] Checking S3 bucket '$BucketName'..." -ForegroundColor Cyan
aws s3api head-bucket --bucket $BucketName --region $Region 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Bucket chua ton tai -> trien khai S3 foundation truoc..." -ForegroundColor Yellow
    aws cloudformation deploy `
        --region $Region `
        --stack-name $StackName `
        --template-file "$PSScriptRoot\template.yaml" `
        --no-fail-on-empty-changeset `
        --parameter-overrides `
            ProjectName=$ProjectName `
            Owner=$Owner `
            BucketSuffix=$BucketSuffix `
            LabRoleArn=$LabRoleArn `
            LayerS3Key="" `
            CodeS3Key="" `
        --tags `
            Project=$ProjectName `
            Owner=$Owner `
            ManagedBy=CloudFormation `
            Phase=Phase1

    if ($LASTEXITCODE -ne 0) {
        Write-Error "Khoi tao S3 bucket qua CloudFormation that bai!"
        exit $LASTEXITCODE
    }
}

# Step 3: Upload artifacts to s3://<bucket>/artifacts/
Write-Host "`n[3/4] Uploading Lambda artifacts to s3://$BucketName/artifacts/ ..." -ForegroundColor Cyan
Write-Host "  Layer -> s3://$BucketName/$LayerS3Key"
aws s3 cp $LayerZip "s3://$BucketName/$LayerS3Key" --region $Region --sse AES256
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "  Code  -> s3://$BucketName/$CodeS3Key"
aws s3 cp $CodeZip "s3://$BucketName/$CodeS3Key" --region $Region --sse AES256
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Step 4: Deploy full CloudFormation stack (S3 + PillowLayer + LogGroup + ImageProcessorFunction)
Write-Host "`n[4/4] Deploying CloudFormation stack '$StackName'..." -ForegroundColor Cyan
aws cloudformation deploy `
    --region $Region `
    --stack-name $StackName `
    --template-file "$PSScriptRoot\template.yaml" `
    --no-fail-on-empty-changeset `
    --parameter-overrides `
        ProjectName=$ProjectName `
        Owner=$Owner `
        BucketSuffix=$BucketSuffix `
        LabRoleArn=$LabRoleArn `
        LayerS3Key=$LayerS3Key `
        CodeS3Key=$CodeS3Key `
    --tags `
        Project=$ProjectName `
        Owner=$Owner `
        ManagedBy=CloudFormation `
        Phase=Phase1

if ($LASTEXITCODE -ne 0) {
    Write-Error "CloudFormation deploy that bai!"
    exit $LASTEXITCODE
}

Write-Host "`nEnsuring logical prefixes in s3://$BucketName/ ..." -ForegroundColor Cyan
foreach ($prefix in @("input/", "output/", "metadata/", "temp/", "artifacts/")) {
    aws s3api put-object --region $Region --bucket $BucketName --key $prefix | Out-Null
}

Write-Host "`nStack Outputs:" -ForegroundColor Green
aws cloudformation describe-stacks --region $Region --stack-name $StackName --query "Stacks[0].Outputs" --output table
