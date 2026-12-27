# AWS Project Architecture

```mermaid
flowchart TD
    A[EventBridge Scheduler] --> B[AWS Lambda]
    B --> C[EC2 Scanning]
    B --> D[EBS Scanning]
    B --> E[Elastic IP Scanning]
    B --> F[CloudWatch Metrics]
    B --> G[Cost Explorer]
    B --> H[Risk Assessment]
    H --> I[Recommendations]
    I --> J[JSON Report]
    J --> K[Amazon S3]
    B --> L[CloudWatch Logs] 
