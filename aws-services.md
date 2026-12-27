# AWS Services Used

| AWS Service | Purpose |
|---|---|
| AWS Lambda | Runs the resource scanning code |
| Amazon EventBridge | Schedules daily scans |
| Amazon EC2 | Identifies stopped and underutilized instances |
| Amazon EBS | Identifies unattached volumes and old snapshots |
| Amazon VPC / EC2 Networking | Checks Elastic IP addresses |
| Amazon CloudWatch | Monitors CPU metrics and execution logs |
| AWS Cost Explorer | Analyzes AWS costs |
| Amazon S3 | Stores generated JSON reports |
| AWS IAM | Controls permissions for Lambda |

## Region

Mumbai – ap-south-1

## Project Safety

The project uses read-only resource scanning. It does not automatically delete or modify AWS resources.
