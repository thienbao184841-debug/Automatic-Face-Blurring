param(
    [string]$StackName = "face-blurring-phase1",
    [string]$Region = "us-east-1"
)

$BucketName = (aws cloudformation describe-stacks `
    --region $Region `
    --stack-name $StackName `
    --query "Stacks[0].Outputs[?OutputKey=='MediaBucketName'].OutputValue" `
    --output text 2>$null)

if ($BucketName) {
    $BucketName = $BucketName.Trim()
    Write-Host "Emptying s3://$BucketName/ before deleting stack..." -ForegroundColor Yellow
    aws s3 rm "s3://$BucketName" --recursive --region $Region
}

Write-Host "Deleting CloudFormation stack '$StackName'..." -ForegroundColor Yellow
aws cloudformation delete-stack --region $Region --stack-name $StackName
aws cloudformation wait stack-delete-complete --region $Region --stack-name $StackName
Write-Host "Stack '$StackName' deleted cleanly!" -ForegroundColor Green
