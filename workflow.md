# Project Workflow

1. Amazon EventBridge triggers the Lambda function daily.
2. AWS Lambda starts the resource scanning process.
3. EC2 instances are checked for stopped and underutilized resources.
4. EBS volumes are checked for unattached volumes.
5. Elastic IP addresses are checked for unassociated IPs.
6. EBS snapshots are checked for older snapshots.
7. CloudWatch metrics are used to assess EC2 CPU utilization.
8. AWS Cost Explorer provides cost information.
9. The system evaluates risks and generates optimization recommendations.
10. A JSON report is generated and uploaded to Amazon S3.
11. CloudWatch Logs stores execution logs for monitoring.

## Safety

This project is read-only. It identifies potential waste and provides recommendations. It does not automatically stop, modify, or delete AWS resources.
