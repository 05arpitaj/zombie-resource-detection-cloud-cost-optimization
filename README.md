
# Zombie Resource Detection & Cloud Cost Optimization

## 1. Project Overview
An AWS-based serverless project that identifies potentially unused, idle, and underutilized cloud resources and analyzes AWS costs.

The project generates automated reports with resource inventory, risk assessments, and cost optimization recommendations.

## 2. Problem Statement
Unused and underutilized AWS resources can increase cloud expenditure. Manually monitoring these resources can be time-consuming.

This project automates resource scanning and cost analysis to help identify potential cloud waste.

## 3. Project Objectives
- Identify stopped EC2 instances.
- Detect unattached EBS volumes.
- Identify unassociated Elastic IP addresses.
- Review old EBS snapshots.
- Analyze EC2 CPU utilization.
- Monitor AWS service costs.
- Generate risk assessments and recommendations.
- Store automated scan reports securely.

## 4. AWS Services Used
- AWS Lambda
- Amazon EC2
- Amazon EBS
- Amazon S3
- Amazon CloudWatch
- AWS Cost Explorer
- Amazon EventBridge Scheduler
- AWS IAM

## 5. AWS Architecture
The project uses a serverless architecture.

EventBridge Scheduler triggers AWS Lambda daily. Lambda scans AWS resources, retrieves cost and monitoring data, evaluates findings, and generates a JSON report. The report is stored in Amazon S3, while CloudWatch provides execution monitoring and logs.

## 6. Project Workflow
1. EventBridge triggers the Lambda function daily.
2. Lambda scans AWS resources in the Mumbai region.
3. EC2, EBS, Elastic IP and snapshot information is collected.
4. CloudWatch metrics are used for CPU utilization analysis.
5. Cost Explorer retrieves daily cost information.
6. Risk assessment is performed.
7. Recommendations are generated.
8. A JSON report is created and uploaded to S3.
9. CloudWatch records execution details.

## 7. Security and Safety
- Dedicated IAM execution role.
- Separate read-only scanning and S3 upload permissions.
- Private S3 bucket.
- S3 Block Public Access enabled.
- No automatic deletion or modification of AWS resources.
- Monitoring and recommendations only.

## 8. Testing and Results
The Lambda function was successfully tested.

Verified results:
- Lambda execution: Successful.
- Region scanned: Mumbai (`ap-south-1`).
- Regional scan errors: 0.
- Resource inventory: Successful.
- Cost Explorer integration: Successful.
- Risk assessment: Successful.
- JSON report generation: Successful.
- S3 report upload: Successful.
- EventBridge schedule: Enabled.
- CloudWatch monitoring: Verified.

## 9. Sample Report
Reports are stored in the private S3 bucket:

`zombie-resource-scan-reports-2026-arpita`

Folder: `reports/`

Format: JSON

## 10. Key Benefits
- Automated daily resource monitoring.
- Improved cloud cost visibility.
- Identification of potentially wasteful resources.
- Centralized JSON reporting.
- Serverless architecture.
- Safe, read-only resource analysis.

## 11. Limitations
- Current scanning scope is limited to the Mumbai AWS region (`ap-south-1`).
- CPU analysis depends on available CloudWatch metrics.
- Cost Explorer data may have reporting delays.
- Recommendations require manual review and action.

## 12. Future Enhancements
- Multi-region resource monitoring.
- Cost trend visualization.
- Email notifications for detected findings.
- Historical report comparison.
- Advanced cost optimization recommendations.

## 13. Project Status
Core implementation and testing completed.

**Project:** Zombie Resource Detection & Cloud Cost Optimization  
**Cloud Platform:** Amazon Web Services (AWS)  
**Architecture:** Serverless  
**Programming Language:** Python  
**Scan Region:** Mumbai (`ap-south-1`)
