param(
    [string]$StackName = "face-blurring-phase1",
    [string]$Region = "us-east-1",
    [string]$ProjectName = "Automatic-Face-Blurring",
    [string]$Owner = "ThienBao-24110162",
    [string]$BucketSuffix = "24110162-2026"
)

if ($Region -notin @("us-east-1", "us-west-2")) {
    Write-Error "Region bat buoc phai la us-east-1 hoac us-west-2 theo quy dinh AWS Learner Lab!"
    exit 1
}

$AccountId = (aws sts get-caller-identity --query "Account" --output text).Trim()
if (-not $AccountId) {
    Write-Error "Khong ket noi duoc AWS CLI. Vui long kiem tra lai ~/.aws/credentials."
    exit 1
}

$LabRoleArn = "arn:aws:iam::${AccountId}:role/LabRole"
Write-Host "Deploying stack '$StackName' in Account=$AccountId Region=$Region ..." -ForegroundColor Cyan

aws cloudformation deploy `
    --region $Region `
    --stack-name $StackName `
    --template-file "$PSScriptRoot\template.yaml" `
    --parameter-overrides `
        ProjectName=$ProjectName `
        Owner=$Owner `
        BucketSuffix=$BucketSuffix `
        LabRoleArn=$LabRoleArn `
    --tags `
        Project=$ProjectName `
        Owner=$Owner `
        ManagedBy=CloudFormation `
        Phase=Phase1

if ($LASTEXITCODE -ne 0) {
    Write-Error "CloudFormation deploy that bai!"
    exit $LASTEXITCODE
}

$BucketName = (aws cloudformation describe-stacks `
    --region $Region `
    --stack-name $StackName `
    --query "Stacks[0].Outputs[?OutputKey=='MediaBucketName'].OutputValue" `
    --output text).Trim()

Write-Host "Creating logical prefixes in s3://$BucketName/ ..." -ForegroundColor Cyan
foreach ($prefix in @("input/", "output/", "metadata/", "temp/")) {
    aws s3api put-object --region $Region --bucket $BucketName --key $prefix | Out-Null
}

Write-Host "`nStack Outputs:" -ForegroundColor Green
aws cloudformation describe-stacks --region $Region --stack-name $StackName --query "Stacks[0].Outputs" --output table
