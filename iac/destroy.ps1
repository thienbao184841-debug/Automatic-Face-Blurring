param(
    [string]$StackName = "face-blurring-phase1",
    [string]$Region = "us-east-1",
    [string]$BucketSuffix = "24110162-2026"
)

$ErrorActionPreference = "Stop"

if ($Region -notin @("us-east-1", "us-west-2")) {
    Write-Error "Region bat buoc phai la us-east-1 hoac us-west-2 theo quy dinh AWS Learner Lab!"
    exit 1
}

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

$AccountId = (aws sts get-caller-identity --query "Account" --output text).Trim()
if ($LASTEXITCODE -ne 0 -or -not $AccountId) {
    Write-Error "Khong ket noi duoc AWS CLI. Vui long kiem tra lai ~/.aws/credentials."
    exit 1
}

Write-Host "Account=$AccountId | Region=$Region | Stack=$StackName" -ForegroundColor Cyan

# Step 1: Discover and empty S3 bucket before deleting CloudFormation stack
$BucketName = ""
$prevPref = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$StackBucket = (aws cloudformation describe-stacks `
    --region $Region `
    --stack-name $StackName `
    --query "Stacks[0].Outputs[?OutputKey=='MediaBucketName'].OutputValue" `
    --output text 2>$null)
if ($LASTEXITCODE -eq 0 -and $StackBucket -and $StackBucket.Trim() -ne "None") {
    $BucketName = $StackBucket.Trim()
} else {
    $BucketName = "face-blurring-media-$BucketSuffix"
}
$ErrorActionPreference = $prevPref

Write-Host "`n[1/3] Checking & emptying S3 bucket '$BucketName'..." -ForegroundColor Yellow
if (Test-AwsCliSuccess { aws s3api head-bucket --bucket $BucketName --region $Region }) {
    aws s3 rm "s3://$BucketName" --recursive --region $Region
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Xoa objects trong s3://$BucketName that bai!"
        exit $LASTEXITCODE
    }
    Write-Host "  Emptied s3://$BucketName/ successfully." -ForegroundColor Green
} else {
    Write-Host "  Bucket '$BucketName' khong ton tai hoac da duoc xoa." -ForegroundColor DarkGray
}

# Step 2: Delete CloudFormation stack and wait for stack-delete-complete
Write-Host "`n[2/3] Deleting CloudFormation stack '$StackName'..." -ForegroundColor Yellow
if (Test-AwsCliSuccess { aws cloudformation describe-stacks --region $Region --stack-name $StackName }) {
    aws cloudformation delete-stack --region $Region --stack-name $StackName
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Gui lenh delete-stack that bai!"
        exit $LASTEXITCODE
    }
    Write-Host "  Waiting for stack-delete-complete..." -ForegroundColor Yellow
    aws cloudformation wait stack-delete-complete --region $Region --stack-name $StackName
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Stack '$StackName' delete that bai! Hay kiem tra CloudFormation Events."
        exit $LASTEXITCODE
    }
    Write-Host "  Stack '$StackName' deleted cleanly (DELETE_COMPLETE)!" -ForegroundColor Green
} else {
    Write-Host "  Stack '$StackName' khong ton tai hoac da bi xoa." -ForegroundColor DarkGray
}

# Step 3: Post-destroy verification summary (0 leftover project resources)
Write-Host "`n[3/3] Post-Destroy Cleanup Verification:" -ForegroundColor Cyan

$StackExists = Test-AwsCliSuccess { aws cloudformation describe-stacks --region $Region --stack-name $StackName }
$BucketExists = Test-AwsCliSuccess { aws s3api head-bucket --bucket $BucketName --region $Region }

$RemainingLambdas = ((aws lambda list-functions --region $Region `
    --query "Functions[?starts_with(FunctionName, 'face-blurring-')].FunctionName" --output text) -join " ").Trim()
$RemainingSfn = ((aws stepfunctions list-state-machines --region $Region `
    --query "stateMachines[?name=='face-blurring-pipeline'].stateMachineArn" --output text) -join " ").Trim()
$RemainingAlarms = ((aws cloudwatch describe-alarms --region $Region `
    --alarm-name-prefix "face-blurring-" --query "MetricAlarms[].AlarmName" --output text) -join " ").Trim()
$RunningEc2 = ((aws ec2 describe-instances --region $Region `
    --filters "Name=instance-state-name,Values=running,pending" `
    --query "Reservations[].Instances[].InstanceId" --output text) -join " ").Trim()

Write-Host ("  CloudFormation Stack Active : {0}" -f ($(if ($StackExists) { "STILL EXISTS" } else { "DELETED (OK)" })))
Write-Host ("  S3 Media Bucket Exists      : {0}" -f ($(if ($BucketExists) { "STILL EXISTS" } else { "DELETED (OK)" })))
Write-Host ("  face-blurring-* Lambdas     : {0}" -f ($(if ($RemainingLambdas) { $RemainingLambdas } else { "0 (OK)" })))
Write-Host ("  Step Functions Pipeline     : {0}" -f ($(if ($RemainingSfn) { $RemainingSfn } else { "0 (OK)" })))
Write-Host ("  face-blurring-* CW Alarms   : {0}" -f ($(if ($RemainingAlarms) { $RemainingAlarms } else { "0 (OK)" })))
Write-Host ("  Running EC2 Instances       : {0}" -f ($(if ($RunningEc2) { $RunningEc2 } else { "0 (OK)" })))

if ($StackExists -or $BucketExists -or $RemainingLambdas -or $RemainingSfn -or $RemainingAlarms) {
    Write-Warning "Van con tai nguyen chua xoa het! Vui long kiem tra lai AWS Console."
    exit 1
}

Write-Host "`n[OK] All Phase 1 AWS resources have been completely destroyed!" -ForegroundColor Green
