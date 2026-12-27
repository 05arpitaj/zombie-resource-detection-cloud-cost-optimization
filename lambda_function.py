
import json
import boto3
from datetime import datetime, timedelta, timezone


sts = boto3.client("sts")
s3 = boto3.client("s3")
ce = boto3.client("ce", region_name="us-east-1")

SCAN_REGION = "ap-south-1"
BUCKET_NAME = "zombie-resource-scan-reports-2026-arpita"

CPU_THRESHOLD = 5.0
ANALYSIS_DAYS = 7
SNAPSHOT_REVIEW_AGE_DAYS = 90

RISK_POINTS = {
    "Unassociated Elastic IP": 40,
    "Unattached EBS Volume": 30,
    "Stopped EC2 Instance": 20,
    "Old EBS Snapshot": 15,
    "Underutilized EC2 Instance": 10
}



def get_enabled_regions():
    return [SCAN_REGION]




def get_cost_analysis():
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=7)

    daily_costs = []
    service_totals = {}
    next_token = None

    while True:
        params = {
            "TimePeriod": {
                "Start": start_date.isoformat(),
                "End": end_date.isoformat()
            },
            "Granularity": "DAILY",
            "Metrics": ["UnblendedCost"],
            "GroupBy": [
                {
                    "Type": "DIMENSION",
                    "Key": "SERVICE"
                }
            ]
        }

        if next_token:
            params["NextPageToken"] = next_token

        result = ce.get_cost_and_usage(**params)

        for day in result.get("ResultsByTime", []):
            total_metric = day.get("Total", {}).get(
                "UnblendedCost", {}
            )

            services = []

            for group in day.get("Groups", []):
                metric = group.get("Metrics", {}).get(
                    "UnblendedCost", {}
                )

                service = group.get("Keys", ["Unknown"])[0]
                amount = float(metric.get("Amount", 0))

                services.append({
                    "Service": service,
                    "Cost": amount,
                    "Currency": metric.get("Unit", "USD")
                })

                service_totals[service] = (
                    service_totals.get(service, 0) + amount
                )

            daily_costs.append({
                "Date": day["TimePeriod"]["Start"],
                "TotalCost": float(
                    total_metric.get("Amount", 0)
                ),
                "Currency": total_metric.get("Unit", "USD"),
                "ServiceBreakdown": services
            })

        next_token = result.get("NextPageToken")

        if not next_token:
            break

    ranked_services = sorted(
        service_totals.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return {
        "Period": {
            "Start": start_date.isoformat(),
            "End": end_date.isoformat()
        },
        "Metric": "UnblendedCost",
        "DailyCosts": daily_costs,
        "TopCostServices": [
            {
                "Service": service,
                "TotalCost": round(amount, 8),
                "Currency": "USD"
            }
            for service, amount in ranked_services[:5]
            if amount > 0
        ]
    }



def get_cpu_analysis(ec2, cloudwatch, region_name):
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=ANALYSIS_DAYS)

    underutilized = []
    insufficient_data = []

    paginator = ec2.get_paginator("describe_instances")

    for page in paginator.paginate(
        Filters=[
            {
                "Name": "instance-state-name",
                "Values": ["running"]
            }
        ]
    ):
        for reservation in page["Reservations"]:
            for instance in reservation["Instances"]:
                instance_id = instance["InstanceId"]

                metrics = cloudwatch.get_metric_statistics(
                    Namespace="AWS/EC2",
                    MetricName="CPUUtilization",
                    Dimensions=[
                        {
                            "Name": "InstanceId",
                            "Value": instance_id
                        }
                    ],
                    StartTime=start_time,
                    EndTime=end_time,
                    Period=3600,
                    Statistics=["Average", "Maximum"]
                )

                datapoints = metrics.get("Datapoints", [])

                if len(datapoints) < 3:
                    insufficient_data.append({
                        "InstanceId": instance_id,
                        "Region": region_name,
                        "DatapointsFound": len(datapoints),
                        "Reason": "Insufficient CPU data"
                    })
                    continue

                average_cpu = sum(
                    point["Average"] for point in datapoints
                ) / len(datapoints)

                maximum_cpu = max(
                    point["Maximum"] for point in datapoints
                )

                if average_cpu < CPU_THRESHOLD:
                    underutilized.append({
                        "InstanceId": instance_id,
                        "Region": region_name,
                        "InstanceType": instance["InstanceType"],
                        "AverageCPUUtilization": round(
                            average_cpu, 2
                        ),
                        "MaximumCPUUtilization": round(
                            maximum_cpu, 2
                        ),
                        "DatapointsAnalyzed": len(datapoints),
                        "Recommendation": (
                            "Review workload and consider rightsizing. "
                            "Check memory and network utilization before "
                            "making changes."
                        )
                    })

    return {
        "ThresholdPercent": CPU_THRESHOLD,
        "AnalysisPeriodDays": ANALYSIS_DAYS,
        "UnderutilizedInstances": underutilized,
        "InsufficientDataInstances": insufficient_data
    }



def get_snapshot_analysis(ec2, region_name):
    paginator = ec2.get_paginator("describe_snapshots")

    cutoff_date = (
        datetime.now(timezone.utc)
        - timedelta(days=SNAPSHOT_REVIEW_AGE_DAYS)
    )

    snapshots = []
    old_snapshots = []

    for page in paginator.paginate(OwnerIds=["self"]):
        for snapshot in page.get("Snapshots", []):
            start_time = snapshot["StartTime"]

            age_days = (
                datetime.now(timezone.utc) - start_time
            ).days

            details = {
                "SnapshotId": snapshot["SnapshotId"],
                "Region": region_name,
                "VolumeId": snapshot.get("VolumeId"),
                "VolumeSizeGB": snapshot.get("VolumeSize"),
                "StartTime": start_time.isoformat(),
                "AgeDays": age_days,
                "Description": snapshot.get("Description", ""),
                "State": snapshot.get("State"),
                "StorageTier": snapshot.get(
                    "StorageTier", "standard"
                ),
                "Encrypted": snapshot.get("Encrypted", False),
                "ReviewRequired": start_time < cutoff_date
            }

            snapshots.append(details)

            if details["ReviewRequired"]:
                old_snapshots.append(details)

    return {
        "ReviewAgeThresholdDays": SNAPSHOT_REVIEW_AGE_DAYS,
        "TotalSnapshots": len(snapshots),
        "OldSnapshotsCount": len(old_snapshots),
        "Snapshots": snapshots,
        "OldSnapshotsForReview": old_snapshots
    }



def get_resource_inventory(ec2):
    running_instances = 0
    stopped_instances = 0

    paginator = ec2.get_paginator("describe_instances")

    for page in paginator.paginate():
        for reservation in page["Reservations"]:
            for instance in reservation["Instances"]:
                state = instance["State"]["Name"]

                if state == "running":
                    running_instances += 1
                elif state == "stopped":
                    stopped_instances += 1

    attached_volumes = 0
    unattached_volumes = 0

    volume_paginator = ec2.get_paginator("describe_volumes")

    for page in volume_paginator.paginate():
        for volume in page["Volumes"]:
            if volume["State"] == "in-use":
                attached_volumes += 1
            elif volume["State"] == "available":
                unattached_volumes += 1

   
    addresses_response = ec2.describe_addresses()

    associated_ips = 0
    unassociated_ips = 0

    for address in addresses_response.get("Addresses", []):
        if address.get("AssociationId"):
            associated_ips += 1
        else:
            unassociated_ips += 1

    return {
        "RunningEC2Instances": running_instances,
        "StoppedEC2Instances": stopped_instances,
        "AttachedEBSVolumes": attached_volumes,
        "UnattachedEBSVolumes": unattached_volumes,
        "AssociatedElasticIPs": associated_ips,
        "UnassociatedElasticIPs": unassociated_ips
    }


def scan_region(region_name):
    ec2 = boto3.client("ec2", region_name=region_name)

    cloudwatch = boto3.client(
        "cloudwatch",
        region_name=region_name
    )

    result = {
        "Region": region_name,
        "Status": "Success",
        "stopped_instances": [],
        "unattached_volumes": [],
        "unassociated_elastic_ips": [],
        "underutilized_instances": [],
        "snapshot_analysis": {},
        "cpu_analysis": {},
        "resource_inventory": {},
        "Errors": []
    }

    try:
        paginator = ec2.get_paginator("describe_instances")

        for page in paginator.paginate(
            Filters=[
                {
                    "Name": "instance-state-name",
                    "Values": ["stopped"]
                }
            ]
        ):
            for reservation in page["Reservations"]:
                for instance in reservation["Instances"]:
                    result["stopped_instances"].append({
                        "InstanceId": instance["InstanceId"],
                        "InstanceType": instance["InstanceType"],
                        "State": instance["State"]["Name"],
                        "LaunchTime": instance[
                            "LaunchTime"
                        ].isoformat(),
                        "AvailabilityZone": instance[
                            "Placement"
                        ]["AvailabilityZone"],
                        "Region": region_name
                    })

    except Exception as error:
        result["Errors"].append({
            "Check": "Stopped EC2 instances",
            "Error": str(error)
        })

    # Unattached EBS volumes
    try:
        paginator = ec2.get_paginator("describe_volumes")

        for page in paginator.paginate(
            Filters=[
                {
                    "Name": "status",
                    "Values": ["available"]
                }
            ]
        ):
            for volume in page["Volumes"]:
                result["unattached_volumes"].append({
                    "VolumeId": volume["VolumeId"],
                    "SizeGB": volume["Size"],
                    "VolumeType": volume["VolumeType"],
                    "AvailabilityZone": volume[
                        "AvailabilityZone"
                    ],
                    "Encrypted": volume["Encrypted"],
                    "Region": region_name
                })

    except Exception as error:
        result["Errors"].append({
            "Check": "Unattached EBS volumes",
            "Error": str(error)
        })

    try:
        addresses_response = ec2.describe_addresses()

        for address in addresses_response.get("Addresses", []):
            if not address.get("AssociationId"):
                result["unassociated_elastic_ips"].append({
                    "PublicIp": address["PublicIp"],
                    "AllocationId": address.get("AllocationId"),
                    "Region": region_name
                })

    except Exception as error:
        result["Errors"].append({
            "Check": "Elastic IP addresses",
            "Error": str(error)
        })

    try:
        result["snapshot_analysis"] = get_snapshot_analysis(
            ec2,
            region_name
        )

    except Exception as error:
        result["snapshot_analysis"] = {
            "error": str(error),
            "TotalSnapshots": 0,
            "OldSnapshotsCount": 0,
            "Snapshots": [],
            "OldSnapshotsForReview": []
        }

        result["Errors"].append({
            "Check": "Snapshot analysis",
            "Error": str(error)
        })

    try:
        cpu_result = get_cpu_analysis(
            ec2,
            cloudwatch,
            region_name
        )

        result["underutilized_instances"] = (
            cpu_result["UnderutilizedInstances"]
        )

        result["cpu_analysis"] = cpu_result

    except Exception as error:
        result["cpu_analysis"] = {"error": str(error)}

        result["Errors"].append({
            "Check": "CPU analysis",
            "Error": str(error)
        })

    try:
        result["resource_inventory"] = get_resource_inventory(ec2)

    except Exception as error:
        result["resource_inventory"] = {"error": str(error)}

        result["Errors"].append({
            "Check": "Resource inventory",
            "Error": str(error)
        })

    if result["Errors"]:
        result["Status"] = "Partial"

    return result



def calculate_risk(report):
    findings = []

    def add_findings(resource_type, resources, identifier):
        points = RISK_POINTS[resource_type]

        for resource in resources:
            findings.append({
                "ResourceType": resource_type,
                "ResourceId": resource.get(identifier, "Unknown"),
                "Region": resource.get("Region", "Unknown"),
                "RiskPoints": points,
                "Priority": (
                    "High" if points >= 30
                    else "Medium" if points >= 15
                    else "Low"
                )
            })

    add_findings(
        "Unassociated Elastic IP",
        report["unassociated_elastic_ips"],
        "PublicIp"
    )

    add_findings(
        "Unattached EBS Volume",
        report["unattached_volumes"],
        "VolumeId"
    )

    add_findings(
        "Stopped EC2 Instance",
        report["stopped_instances"],
        "InstanceId"
    )

    old_snapshots = []

    for region_result in report["regional_scan_results"]:
        old_snapshots.extend(
            region_result.get(
                "snapshot_analysis", {}
            ).get("OldSnapshotsForReview", [])
        )

    add_findings(
        "Old EBS Snapshot",
        old_snapshots,
        "SnapshotId"
    )

    add_findings(
        "Underutilized EC2 Instance",
        report["underutilized_instances"],
        "InstanceId"
    )

    raw_score = sum(
        item["RiskPoints"] for item in findings
    )

    score = min(raw_score, 100)

    if score == 0:
        level = "No flagged resources"
    elif score < 30:
        level = "Low"
    elif score < 60:
        level = "Medium"
    else:
        level = "High"

    return {
        "ScoringMethod": "Project-defined review priority points",
        "MaximumScore": 100,
        "RawScore": raw_score,
        "OverallScore": score,
        "RiskLevel": level,
        "FindingsCount": len(findings),
        "Findings": findings
    }



def lambda_handler(event, context):
    account_id = sts.get_caller_identity()["Account"]

    regions = get_enabled_regions()

    report = {
        "account_id": account_id,
        "scan_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "scan_scope": "Mumbai region (ap-south-1)",
        "regions_discovered": regions,
        "regions_scanned": [],
        "regions_with_errors": [],
        "regional_scan_results": [],
        "stopped_instances": [],
        "unattached_volumes": [],
        "unassociated_elastic_ips": [],
        "underutilized_instances": [],
        "snapshot_analysis": {},
        "cpu_analysis": {},
        "cost_analysis": {},
        "resource_inventory": {},
        "risk_assessment": {},
        "recommendations": []
    }

    inventory_totals = {
        "RunningEC2Instances": 0,
        "StoppedEC2Instances": 0,
        "AttachedEBSVolumes": 0,
        "UnattachedEBSVolumes": 0,
        "AssociatedElasticIPs": 0,
        "UnassociatedElasticIPs": 0
    }

    snapshot_total = 0
    old_snapshot_total = 0
    all_snapshots = []
    all_old_snapshots = []
    all_insufficient_cpu = []

    for region_name in regions:
        try:
            regional_result = scan_region(region_name)

            report["regional_scan_results"].append(
                regional_result
            )

            report["regions_scanned"].append(region_name)

            report["stopped_instances"].extend(
                regional_result["stopped_instances"]
            )

            report["unattached_volumes"].extend(
                regional_result["unattached_volumes"]
            )

            report["unassociated_elastic_ips"].extend(
                regional_result["unassociated_elastic_ips"]
            )

            report["underutilized_instances"].extend(
                regional_result["underutilized_instances"]
            )

            snapshot_data = regional_result.get(
                "snapshot_analysis", {}
            )

            snapshot_total += snapshot_data.get(
                "TotalSnapshots", 0
            )

            old_snapshot_total += snapshot_data.get(
                "OldSnapshotsCount", 0
            )

            all_snapshots.extend(
                snapshot_data.get("Snapshots", [])
            )

            all_old_snapshots.extend(
                snapshot_data.get("OldSnapshotsForReview", [])
            )

            cpu_data = regional_result.get(
                "cpu_analysis", {}
            )

            all_insufficient_cpu.extend(
                cpu_data.get("InsufficientDataInstances", [])
            )

            inventory = regional_result.get(
                "resource_inventory", {}
            )

            for key in inventory_totals:
                if key in inventory:
                    inventory_totals[key] += inventory[key]

            if regional_result["Errors"]:
                report["regions_with_errors"].append({
                    "Region": region_name,
                    "Errors": regional_result["Errors"]
                })

        except Exception as error:
            report["regions_with_errors"].append({
                "Region": region_name,
                "Errors": [
                    {
                        "Check": "Regional scan",
                        "Error": str(error)
                    }
                ]
            })

    report["snapshot_analysis"] = {
        "ReviewAgeThresholdDays": SNAPSHOT_REVIEW_AGE_DAYS,
        "TotalSnapshots": snapshot_total,
        "OldSnapshotsCount": old_snapshot_total,
        "Snapshots": all_snapshots,
        "OldSnapshotsForReview": all_old_snapshots
    }

    report["cpu_analysis"] = {
        "ThresholdPercent": CPU_THRESHOLD,
        "AnalysisPeriodDays": ANALYSIS_DAYS,
        "InsufficientDataInstances": all_insufficient_cpu
    }

    report["resource_inventory"] = inventory_totals

    try:
        report["cost_analysis"] = get_cost_analysis()

    except Exception as error:
        report["cost_analysis"] = {
            "error": str(error)
        }

    recommendations = []

    if report["stopped_instances"]:
        recommendations.append({
            "Category": "EC2",
            "Finding": "Stopped EC2 instances detected",
            "Count": len(report["stopped_instances"]),
            "Action": (
                "Review whether these instances and their "
                "attached storage are still required."
            )
        })

    if report["unattached_volumes"]:
        recommendations.append({
            "Category": "EBS",
            "Finding": "Unattached EBS volumes detected",
            "Count": len(report["unattached_volumes"]),
            "Action": (
                "Review volume data, backup requirements "
                "and storage costs."
            )
        })

    if report["unassociated_elastic_ips"]:
        recommendations.append({
            "Category": "Networking",
            "Finding": "Unassociated Elastic IP addresses detected",
            "Count": len(report["unassociated_elastic_ips"]),
            "Action": "Review whether these addresses are needed."
        })

    if old_snapshot_total:
        recommendations.append({
            "Category": "EBS Snapshots",
            "Finding": "Older EBS snapshots detected",
            "Count": old_snapshot_total,
            "Action": (
                "Review snapshot retention and backup "
                "requirements before any manual cleanup."
            )
        })

    if report["underutilized_instances"]:
        recommendations.append({
            "Category": "EC2 Cost Optimization",
            "Finding": "Low CPU utilization detected",
            "Count": len(report["underutilized_instances"]),
            "Action": (
                "Review instance sizing and workload "
                "requirements before considering rightsizing."
            )
        })

    if report["cost_analysis"].get("TopCostServices"):
        recommendations.append({
            "Category": "Cost Analysis",
            "Finding": "Highest-cost AWS services identified",
            "TopServices": report["cost_analysis"][
                "TopCostServices"
            ],
            "Action": (
                "Investigate the highest-cost services and "
                "review their usage and pricing."
            )
        })

    if report["cost_analysis"].get("error"):
        recommendations.append({
            "Category": "Cost Analysis",
            "Finding": "Cost analysis unavailable",
            "Action": (
                "Check Cost Explorer permissions and availability."
            )
        })

    if report["regions_with_errors"]:
        recommendations.append({
            "Category": "Regional Scan",
            "Finding": "Some regional checks had errors",
            "Count": len(report["regions_with_errors"]),
            "Action": (
                "Review regional errors and verify IAM permissions "
                "and service availability."
            )
        })

    if not recommendations:
        recommendations.append({
            "Category": "General",
            "Finding": (
                "No matching optimization opportunities detected"
            ),
            "Action": (
                "Continue monitoring resources and reviewing "
                "cost trends."
            )
        })

    report["recommendations"] = recommendations

    report["summary"] = {
        "RegionsDiscovered": len(regions),
        "RegionsScanned": len(report["regions_scanned"]),
        "RegionsWithErrors": len(report["regions_with_errors"]),
        "StoppedEC2Instances": len(
            report["stopped_instances"]
        ),
        "UnattachedEBSVolumes": len(
            report["unattached_volumes"]
        ),
        "UnassociatedElasticIPs": len(
            report["unassociated_elastic_ips"]
        ),
        "UnderutilizedEC2Instances": len(
            report["underutilized_instances"]
        ),
        "TotalEBSSnapshots": snapshot_total,
        "OldEBSSnapshotsForReview": old_snapshot_total,
        "TotalFlaggedResources": (
            len(report["stopped_instances"])
            + len(report["unattached_volumes"])
            + len(report["unassociated_elastic_ips"])
            + len(report["underutilized_instances"])
            + old_snapshot_total
        )
    }

    report["risk_assessment"] = calculate_risk(report)

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d-%H-%M-%S")

    report_key = f"reports/zombie-report-{timestamp}.json"

    report["s3_report_location"] = (
        f"s3://{BUCKET_NAME}/{report_key}"
    )

    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=report_key,
        Body=json.dumps(report, indent=2, default=str),
        ContentType="application/json"
    )

    print(json.dumps(report, indent=2, default=str))

    return {
        "statusCode": 200,
        "body": json.dumps(report, default=str)
    }

