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

# Step 1: Build Lambda Layers (Pillow + FFmpeg) and Lambda code zips (Image + Video)
if (-not $SkipBuild) {
    Write-Host "`n[1/4] Building Week 2 Lambda artifacts (Image + Video)..." -ForegroundColor Cyan
    python (Join-Path $RepoRoot "scripts\build_week2_artifacts.py")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Build artifacts that bai!"
        exit $LASTEXITCODE
    }
}

$PillowLayerZip = Join-Path $BuildDir "pillow-layer.zip"
$FfmpegLayerZip = Join-Path $BuildDir "ffmpeg-layer.zip"
$ImageCodeZip   = Join-Path $BuildDir "image-processor.zip"
$VideoCodeZip   = Join-Path $BuildDir "video-processor.zip"

foreach ($f in @($PillowLayerZip, $FfmpegLayerZip, $ImageCodeZip, $VideoCodeZip)) {
    if (-not (Test-Path $f)) {
        Write-Error "Khong tim thay artifact '$f'. Hay chay khong co -SkipBuild."
        exit 1
    }
}

$PillowHash = (Get-FileHash -Path $PillowLayerZip -Algorithm SHA256).Hash.Substring(0, 12).ToLower()
$FfmpegHash = (Get-FileHash -Path $FfmpegLayerZip -Algorithm SHA256).Hash.Substring(0, 12).ToLower()
$ImageHash  = (Get-FileHash -Path $ImageCodeZip   -Algorithm SHA256).Hash.Substring(0, 12).ToLower()
$VideoHash  = (Get-FileHash -Path $VideoCodeZip   -Algorithm SHA256).Hash.Substring(0, 12).ToLower()
$Timestamp  = (Get-Date).ToUniversalTime().ToString("yyyyMMddHHmmss")

$LayerS3Key       = "artifacts/pillow-layer-$PillowHash.zip"
$FfmpegLayerS3Key = "artifacts/ffmpeg-layer-$FfmpegHash.zip"
$CodeS3Key        = "artifacts/image-processor-$ImageHash-$Timestamp.zip"
$VideoCodeS3Key   = "artifacts/video-processor-$VideoHash-$Timestamp.zip"

# Helper: check S3 bucket/object existence safely under PowerShell 5.1 with ErrorActionPreference=Stop
function Test-AwsCliSuccess {
    param([scriptblock]$Command)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Command 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } finally {
        $ErrorActionPreference = $prev
    }
}

# Step 2: Bootstrap S3 bucket first if deploying into a brand-new environment
Write-Host "`n[2/4] Checking S3 bucket '$BucketName'..." -ForegroundColor Cyan
if (-not (Test-AwsCliSuccess { aws s3api head-bucket --bucket $BucketName --region $Region })) {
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
            FfmpegLayerS3Key="" `
            VideoCodeS3Key="" `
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

# Step 3: Upload artifacts to s3://<bucket>/artifacts/ (skip unchanged hashed layers)
Write-Host "`n[3/4] Uploading Lambda artifacts to s3://$BucketName/artifacts/ ..." -ForegroundColor Cyan

if (Test-AwsCliSuccess { aws s3api head-object --bucket $BucketName --key $LayerS3Key --region $Region }) {
    Write-Host "  Pillow Layer unchanged -> reusing s3://$BucketName/$LayerS3Key"
} else {
    Write-Host "  Pillow Layer -> s3://$BucketName/$LayerS3Key"
    aws s3 cp $PillowLayerZip "s3://$BucketName/$LayerS3Key" --region $Region --sse AES256
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if (Test-AwsCliSuccess { aws s3api head-object --bucket $BucketName --key $FfmpegLayerS3Key --region $Region }) {
    Write-Host "  FFmpeg Layer unchanged -> reusing s3://$BucketName/$FfmpegLayerS3Key"
} else {
    Write-Host "  FFmpeg Layer -> s3://$BucketName/$FfmpegLayerS3Key"
    aws s3 cp $FfmpegLayerZip "s3://$BucketName/$FfmpegLayerS3Key" --region $Region --sse AES256
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "  Image Code   -> s3://$BucketName/$CodeS3Key"
aws s3 cp $ImageCodeZip "s3://$BucketName/$CodeS3Key" --region $Region --sse AES256
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "  Video Code   -> s3://$BucketName/$VideoCodeS3Key"
aws s3 cp $VideoCodeZip "s3://$BucketName/$VideoCodeS3Key" --region $Region --sse AES256
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Step 4: Deploy full CloudFormation stack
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
        FfmpegLayerS3Key=$FfmpegLayerS3Key `
        VideoCodeS3Key=$VideoCodeS3Key `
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
