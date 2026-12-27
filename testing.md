# Project Testing and Results

## Test Environment
- AWS Region: Mumbai (ap-south-1)
- Lambda Function: ZombieResourceDetector
- Test Event: ZombieResourceTest

## Test Results

- Lambda execution: Successful
- Status Code: 200
- Regional scan: Successful
- EC2 scanning: Successful
- EBS scanning: Successful
- Elastic IP scanning: Successful
- EBS snapshot scanning: Successful
- CloudWatch metrics: Successful
- Cost Explorer: Successful
- Resource inventory: Successful
- S3 report upload: Successful

## Resource Inventory

The test found zero resources in the six inventory categories checked:
- Running EC2 instances
- Stopped EC2 instances
- Attached EBS volumes
- Unattached EBS volumes
- Associated Elastic IPs
- Unassociated Elastic IPs

No resources were flagged during this test.

## Conclusion

The test completed successfully. The system generated a JSON report and uploaded it to the configured S3 bucket.
