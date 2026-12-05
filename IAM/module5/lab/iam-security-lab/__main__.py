"""An AWS Python Pulumi program"""

import json

import pulumi
import pulumi_aws as aws


logs_read_only = aws.iam.Policy(
    "developer-logs-read-only",
    description=(
        "Read-only access to CloudWatch Logs "
        "for application troubleshooting"
    ),
    policy=pulumi.Output.json_dumps({
        "Version": "2012-10-17",
        "Statementy": [
            {
                "Sid": "ReadCloudWatchLogs",
                "Effect": "Allow",
                "Actions": [
                    "logs:DescribeLogGroups",
                    "logs:DescribeLogStreams",
                    "logs:GetLogEvents",
                    "logs:FilterLogEvents",
                ],
                "Resource": "*",
            }
        ],
    }),
)


operator_monitoring = aws.iam.Policy(
    "operator-monitoring-read-only",
    description="Read monitoring data for operations",
    policy=pulumi.Output.json_dumps({
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "cloudwatch:ListMetrics",
                    "cloudwatch:GetMetricData",
                    "cloudwatch:DescribeAlarms",
                ],
                "Resource": "*",
            }
        ],
    }),
)

pulumi.export(
    "operator_monitoring_policy_arn",
    operator_monitoring.arn,
)

pulumi.export(
    "logs_read_only_policy_arn",
    logs_read_only.arn,
)