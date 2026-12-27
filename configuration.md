# AWS Project Configuration

## AWS Region
Mumbai (ap-south-1)

## AWS Lambda
- Function: ZombieResourceDetector
- Memory: 512 MB
- Timeout: 5 minutes 30 seconds

## IAM
- Execution Role: ZombieResourceDetectorRole
- Read-only Policy: ZombieResourceReadOnlyPolicy
- S3 Upload Policy: ZombieReportS3UploadPolicy

## Amazon S3
- Bucket: zombie-resource-scan-reports-2026-arpita
- Folder: reports/
- Format: JSON
- Block Public Access: Enabled

## Amazon EventBridge Scheduler
- Schedule: ZombieResourceDailyScan
- Expression: rate(1 day)
- Status: Enabled
- Target: ZombieResourceDetector

## Amazon CloudWatch
- Dashboard: ZombieResourceMonitoring
- Log Group: /aws/lambda/ZombieResourceDetector

## AWS Cost Explorer
- Client Region: us-east-1
- Metric: UnblendedCost
