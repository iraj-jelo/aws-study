### Module 7 — VPC Monitoring and Troubleshooting

AWS Networking · Beginner–Intermediate · AWS CLI, CloudWatch, VPC Flow Logs, Reachability Analyzer, Network Access Analyzer and Pulumi Python

![Network observability for modern applications | Networking & Content Delivery](https://images.openai.com/static-rsc-4/tO-HfdLKVoNM31lD9X5lvGcz3pYBxWU4_kvwhmEK3VfHvPyijVdqogj1B2RN9rMe5NuyuiKIg77G-2iA3TzYIWiKpRgnzxhYQmROZrRpofBjg9f6v4GVhk6Cqoa38YfysgTstsACU1-IJQFbSD9X92X-EBK8ftSr8YlcVzAg928Bwa2JdBwJj4xxvnIZnQp_?purpose=fullsize)

### 1\. Introduction

Building a VPC is only the beginning of managing AWS networking.

In production environments, you need to understand:

* Which resources are communicating with each other.

* Where network traffic is coming from and going.

* Why a connection is being rejected.

* Whether routing tables are configured correctly.

* Whether Security Groups or Network ACLs are blocking traffic.

* Whether an application is experiencing network latency.

* Whether your network architecture violates security requirements.

AWS provides several services and tools to help you monitor, analyze, and troubleshoot network connectivity.

In this module, we will focus on five important capabilities:

| Service / Tool              | Main responsibility                                       |
| --------------------------- | --------------------------------------------------------- |
| VPC Flow Logs               | Record IP traffic metadata                                |
| Amazon CloudWatch           | Store, visualize, and alert on monitoring data            |
| VPC Reachability Analyzer   | Analyze whether a network path is possible                |
| VPC Network Access Analyzer | Identify network paths that violate security requirements |
| AWS CLI / Pulumi            | Automate monitoring and analysis infrastructure           |

### 1.1 Understanding the monitoring architecture

Consider a typical production VPC:

![Logging strategies for security incident response | AWS Security Blog](https://images.openai.com/static-rsc-4/aQH6EPo8mZSXUx48vjVJK7cESDlgUdzw3nbdYBbloTVjIPG8C_2wrskIJvKXTaHV7XyKxS_3NR6pYN37Hvtj4b3q_Jg0snppLEtYwy2o096apY6yrmDWGsn3zQL4AzvmpM6mbe41odZwkgYu34MsbNpyMQN19luqPaGj2E7mcCnk1SsP_PCKlT7WAB6QxCbn?purpose=fullsize)

A simplified monitoring pipeline looks like this:

```text
                    AWS VPC
                       |
              Network Interfaces
                       |
                 VPC Flow Logs
                       |
              Delivery Destination
                 /          \
                /            \
       CloudWatch Logs     Amazon S3
                |
         CloudWatch Metrics
                |
          CloudWatch Alarms
                |
          SNS Notifications
```

Flow Logs provide traffic metadata. CloudWatch provides monitoring, dashboards, metrics, and alerting.

Reachability Analyzer and Network Access Analyzer provide a different capability: analyzing network configuration rather than simply observing traffic.

### 2\. VPC Flow Logs

### 2.1 What are VPC Flow Logs?

VPC Flow Logs capture information about IP traffic going to and from network interfaces in your VPC.

They help you understand network traffic without capturing the actual application payload.

For example, Flow Logs can tell you:

* Source IP address.

* Destination IP address.

* Source port.

* Destination port.

* Protocol.

* Number of packets.

* Number of bytes.

* Whether traffic was accepted or rejected.

Flow Logs can be created at three levels:

| Level             | Coverage                           |
| ----------------- | ---------------------------------- |
| VPC               | Network interfaces within the VPC  |
| Subnet            | Network interfaces within a subnet |
| Network interface | A specific ENI                     |

ENI = Elastic Network Interface.

![VPC Flow Logs - AWS SA Professional](https://images.openai.com/static-rsc-4/iXQa2uqVSTdKqY7IHg-jOrPlrbYTFk58U4jVOMJOYeAaj0Yt8viP_3-aMEgZMqXP7HBo3VMAxjQ7sclvz9XUpwaU0qdqD5V8yXq0rQ97ufK-3zPnRUH1_eMNNJxhFfoYL7onug2jM0pkfZw9DIbb0Ncg1JtbRYKgrc6Ln0E5_5yMZYHVrctdcHEsa9PO99hP?purpose=fullsize)

Important: Flow Logs are not packet captures. They do not provide HTTP request bodies, TLS contents, or complete application-level conversations.

They are useful for network visibility, not deep packet inspection.

### 2.2 Understanding Flow Log records

A default Flow Log record looks similar to this:

```text
2 123456789012 eni-0123456789abcdef0 \
10.0.1.15 10.0.2.20 \
49152 5432 6 25 3000 \
1734500000 1734500060 ACCEPT OK
```

The fields represent:

| Field        | Example      | Meaning                           |
| ------------ | ------------ | --------------------------------- |
| version      | 2            | Flow Log format version           |
| account-id   | 123456789012 | AWS account                       |
| interface-id | eni-...      | Network interface                 |
| srcaddr      | 10.0.1.15    | Source IP                         |
| dstaddr      | 10.0.2.20    | Destination IP                    |
| srcport      | 49152        | Source port                       |
| dstport      | 5432         | Destination port                  |
| protocol     | 6            | TCP                               |
| packets      | 25           | Number of packets                 |
| bytes        | 3000         | Number of bytes                   |
| start        | timestamp    | Beginning of aggregation interval |
| end          | timestamp    | End of aggregation interval       |
| action       | ACCEPT       | Traffic accepted                  |
| log-status   | OK           | Logging status                    |

The protocol field uses IP protocol numbers.

Some common values:

| Protocol | Number |
| -------- | ------ |
| ICMP     | 1      |
| TCP      | 6      |
| UDP      | 17     |
| ICMPv6   | 58     |

### 2.3 ACCEPT, REJECT and log-status

The `action` field is particularly useful.

ACCEPT

Traffic was permitted by the relevant network controls.

REJECT

Traffic was rejected by a network control, such as a Security Group or Network ACL.

However, don't assume every rejected connection is caused by a Security Group. You must investigate the complete network path.

The `log-status` field has three important values:

* `OK`: Records are being captured normally.

* `NODATA`: No network traffic was recorded during the aggregation interval.

* `SKIPDATA`: Some records were skipped, potentially because of internal capacity constraints or an internal error.

`SKIPDATA` deserves attention because your traffic visibility may be incomplete.

### 2.4 Creating VPC Flow Logs using AWS CLI

First, create a CloudWatch Log Group:

```bash
aws logs create-log-group \
  --log-group-name /aws/vpc/flow-logs \
  --region eu-central-1
```

Create an IAM role that allows the Flow Logs service to publish records to CloudWatch Logs.

Trust policy (`trust-policy.json`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "vpc-flow-logs.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Create the role:

```bash
aws iam create-role \
  --role-name VPCFlowLogsRole \
  --assume-role-policy-document file://trust-policy.json
```

Attach a permissions policy allowing the role to create log streams and publish log events to the designated log group.

For example, `flow-logs-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "logs:DescribeLogGroups",
        "logs:DescribeLogStreams"
      ],
      "Resource": "*"
    }
  ]
}
```

Attach it:

```bash
aws iam put-role-policy \
  --role-name VPCFlowLogsRole \
  --policy-name FlowLogsCloudWatchPolicy \
  --policy-document file://flow-logs-policy.json
```

Now create the Flow Log:

```bash
aws ec2 create-flow-logs \
  --resource-type VPC \
  --resource-ids vpc-0123456789abcdef0 \
  --traffic-type ALL \
  --log-destination-type cloud-watch-logs \
  --log-group-name /aws/vpc/flow-logs \
  --deliver-logs-permission-arn arn:aws:iam::123456789012:role/VPCFlowLogsRole \
  --max-aggregation-interval 60 \
  --region eu-central-1
```

The `ALL` traffic type captures both accepted and rejected traffic.

Other available values:

* `ACCEPT`

* `REJECT`

* `ALL`

For troubleshooting and security monitoring, `ALL` is generally the most useful choice.

Note: Use your actual account ID, VPC ID, and role ARN. The IAM role and log group must be configured before creating the Flow Log. Delivery is not instantaneous.

### 2.5 Querying Flow Logs with CloudWatch Logs Insights

Once records arrive, you can analyze them using CloudWatch Logs Insights.

For example, find rejected traffic:

```sql
fields @timestamp,
       srcAddr,
       dstAddr,
       srcPort,
       dstPort,
       protocol,
       action
| filter action = "REJECT"
| sort @timestamp desc
| limit 100
```

Find the most frequently rejected destinations:

```sql
fields dstAddr, dstPort
| filter action = "REJECT"
| stats count(*) as rejected_requests
    by dstAddr, dstPort
| sort rejected_requests desc
| limit 20
```

Find the most active source addresses:

```sql
fields srcAddr, bytes
| filter action = "ACCEPT"
| stats sum(bytes) as total_bytes,
        count(*) as flow_records
    by srcAddr
| sort total_bytes desc
| limit 20
```

Identify traffic to PostgreSQL:

```sql
fields @timestamp, srcAddr, dstAddr, action
| filter dstPort = 5432
| sort @timestamp desc
```

These queries are particularly useful when debugging connectivity between ECS services and RDS databases.

Important: Flow Log queries operate on aggregated flow records, not individual TCP connection events. The default format must contain the fields referenced in the query.

### 2.6 Improving Flow Logs for production

For production environments, you can use a custom record format.

For example:

```bash
aws ec2 create-flow-logs \
  --resource-type VPC \
  --resource-ids vpc-0123456789abcdef0 \
  --traffic-type ALL \
  --log-destination-type cloud-watch-logs \
  --log-group-name /aws/vpc/flow-logs \
  --deliver-logs-permission-arn arn:aws:iam::123456789012:role/VPCFlowLogsRole \
  --log-format '${version} ${account-id} ${interface-id} ${srcaddr} ${dstaddr} ${srcport} ${dstport} ${protocol} ${packets} ${bytes} ${start} ${end} ${action} ${log-status} ${tcp-flags} ${flow-direction} ${traffic-path}' \
  --max-aggregation-interval 60
```

Additional useful fields:

| Field          | Purpose                                            |
| -------------- | -------------------------------------------------- |
| tcp-flags      | TCP flags observed during the aggregation interval |
| flow-direction | Inbound or outbound direction                      |
| traffic-path   | Traffic path classification                        |
| pkt-srcaddr    | Packet-level source address                        |
| pkt-dstaddr    | Packet-level destination address                   |
| instance-id    | Associated EC2 instance, when available            |

The aggregation interval can be 1 or 10 minutes. A shorter interval gives you more timely and granular records, but increases log volume.

CloudWatch delivery typically takes several minutes and is best effort, so Flow Logs should not be treated as real-time packet monitoring. Amazon Virtual Private Cloud +1

### 2.7 Flow Logs troubleshooting scenarios

Consider this architecture:

```text
ECS Application: 10.0.11.20
        |
        | TCP 5432
        |
RDS PostgreSQL: 10.0.21.30
```

Suppose your application reports:

```text
connection to server at "10.0.21.30",
port 5432 failed: Connection timed out
```

You query Flow Logs and discover:

```text
10.0.11.20 10.0.21.30 49152 5432 6 10 800 REJECT
```

This indicates that traffic was rejected.

Investigate:

* Does the RDS Security Group allow inbound TCP 5432 from the ECS Security Group?

* Does the ECS Security Group allow outbound traffic?

* Do the subnet Network ACLs permit the traffic and return traffic?

* Are the route tables configured correctly?

* Are the source and destination IP addresses correct?

Another scenario:

```text
10.0.11.20 10.0.21.30 49152 5432 6 10 800 ACCEPT
```

The traffic was accepted by the relevant network controls, but the application still cannot connect.

Now investigate:

* Is PostgreSQL running?

* Is the database listening on port 5432?

* Does the database bind to the appropriate interface?

* Is the database overloaded?

* Is the application using the correct credentials and endpoint?

* Is a host-level firewall blocking the connection?

Remember: ACCEPT does not guarantee that the application successfully completed its connection.

### 3\. Amazon CloudWatch for VPC Monitoring

### 3.1 What is CloudWatch?

![Aws Cloudwatch PNG Logo — Download Free Transparent Logo](https://images.openai.com/static-rsc-4/to0juNHfL74C_Ox1r_oKK4nT9fVHjnwBn6AHMlCS66KVz7ckSHLg06HpNgoOaK4L_xDWkgGh6rL1cawXWnTbAxfGmXEkt11GtOLAxxZI7PUGc4q6OCiE9aFiWQn8hEbCkrQBXWtfXhcKxHWWTyd-kTfuxsR2YAGxqu9oHSfGNdIr9Ojt1WY0GBf5tWRhQovd?purpose=fullsize)

Amazon CloudWatch

Monitoring, metrics, logs, dashboards and alarms.

[Official documentation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html?utm_source=chatgpt.com)

CloudWatch is AWS's central monitoring and observability service.

It provides:

* Metrics

* Logs

* Dashboards

* Alarms

* Log Insights

* Metric filters

* Anomaly detection

For networking, CloudWatch is particularly useful for monitoring NAT Gateways, VPN connections, Transit Gateways, load balancers, and Flow Logs.

### 3.2 Important networking metrics

Some useful metrics include:

| Resource    | Metric                    | What it tells you                     |
| ----------- | ------------------------- | ------------------------------------- |
| NAT Gateway | BytesInFromSource         | Incoming bytes from private resources |
| NAT Gateway | BytesOutToDestination     | Outgoing bytes toward destinations    |
| NAT Gateway | ErrorPortAllocation       | Port allocation errors                |
| NAT Gateway | PacketsDropCount          | Dropped packets                       |
| NAT Gateway | ActiveConnectionCount     | Active connections                    |
| VPN         | TunnelState               | VPN tunnel availability               |
| VPN         | TunnelDataIn              | Incoming tunnel traffic               |
| VPN         | TunnelDataOut             | Outgoing tunnel traffic               |
| ALB         | TargetResponseTime        | Target response latency               |
| ALB         | HTTPCode_Target_5XX_Count | Target-generated HTTP errors          |

These metrics help distinguish networking problems from application problems.

For example, if NAT Gateway `ErrorPortAllocation` increases, you may be experiencing port allocation pressure.

### 3.3 Inspecting NAT Gateway metrics with AWS CLI

List NAT Gateways:

```bash
aws ec2 describe-nat-gateways \
  --filter Name=vpc-id,Values=vpc-0123456789abcdef0 \
  --region eu-central-1
```

Retrieve packet drop metrics:

```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/NATGateway \
  --metric-name PacketsDropCount \
  --dimensions \
    Name=NatGatewayId,Value=nat-0123456789abcdef0 \
  --start-time 2026-12-17T00:00:00Z \
  --end-time 2026-12-18T00:00:00Z \
  --period 300 \
  --statistics Sum \
  --region eu-central-1
```

Inspect port allocation errors:

```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/NATGateway \
  --metric-name ErrorPortAllocation \
  --dimensions \
    Name=NatGatewayId,Value=nat-0123456789abcdef0 \
  --start-time 2026-12-17T00:00:00Z \
  --end-time 2026-12-18T00:00:00Z \
  --period 300 \
  --statistics Sum \
  --region eu-central-1
```

These are example historical query windows; adjust them to the period you're investigating.

### 3.4 CloudWatch alarms

You can create alarms to detect networking issues.

For example, alert when a NAT Gateway experiences port allocation errors.

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name nat-port-allocation-errors \
  --namespace AWS/NATGateway \
  --metric-name ErrorPortAllocation \
  --dimensions \
    Name=NatGatewayId,Value=nat-0123456789abcdef0 \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 0 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:eu-central-1:123456789012:network-alerts \
  --region eu-central-1
```

This creates an alarm when the metric is greater than zero for two evaluation periods.

The SNS topic must exist, and the relevant notification subscribers must be configured.

### 3.5 CloudWatch dashboards

For production networking, a dashboard can provide a central view of:

* NAT Gateway traffic.

* NAT Gateway errors.

* VPN tunnel status.

* ALB response times.

* VPC Flow Log rejection counts.

* Network traffic patterns.

A useful dashboard structure:

Production Network Dashboard

NAT packet drops

### 0

Example metric

VPN tunnel

### 1

Example tunnel state

Rejected flows

### 12

Illustrative count

ALB target latency

### 45 ms

Illustrative latency

Illustrative dashboard layout, not live AWS metrics.

CloudWatch dashboards can combine metrics from multiple AWS services and Regions.

Official reference: [CloudWatch Dashboards](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Dashboards.html?utm_source=chatgpt.com).

### 4\. VPC Reachability Analyzer

### 4.1 What is Reachability Analyzer?

![Automating connectivity assessments with VPC Reachability Analyzer | Networking & Content Delivery](https://images.openai.com/static-rsc-4/a3diaf-lz81oNKO-tCdcsYSGAJY5ygdltAWcsRuUhcFl7sVo4MgZC4RwuDUkqibhnkfCGcl099yprwdFKEuVVGY5BOFr7SIvcdXegPqEK08inttNATQWRjHhkiirQe9orcfYOy_IVKIXumQqsCJq39VyQcwNMRf7F2WHNTiLGJ66ourqKmvH3hG0kf8hGdnM?purpose=fullsize)

VPC Reachability Analyzer

Static network connectivity analysis.

[Official documentation](https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html?utm_source=chatgpt.com)

Reachability Analyzer helps you determine whether traffic can travel between two AWS resources.

Unlike Flow Logs, it does not depend on observing actual traffic.

Instead, it examines your network configuration:

* Route tables

* Security Groups

* Network ACLs

* VPC Peering

* Transit Gateway

* Internet Gateway

* NAT Gateway

* Network interfaces

It builds a model of the network path and identifies potential blockers.

![Getting started with Reachability Analyzer - Amazon Virtual Private Cloud](https://images.openai.com/static-rsc-4/F5RYQmbRBXt66K6oQNMEgerJXstznWEyf1S-Rr2YQfRC2R-yaktrtWjaXFws4bWGw-1TdF3MB9kF8IWykxiShRjzvQnmGkuhZTcxm9ZtCmw_imLysW7u-Q3o92JFKaukU6vZEu802lRN9bx_4DTvLrC7X8YqT3wnhCr8PaXTcTFT7t1V5s8VBDwrGJwAAlbr?purpose=fullsize)

For example:

```text
ECS ENI
  |
  v
Route Table
  |
  v
Network ACL
  |
  v
RDS Security Group
  |
  v
RDS ENI
```

If connectivity is impossible, Reachability Analyzer can identify the component blocking the path.

Important distinction: Reachability Analyzer performs static configuration analysis. It does not send actual network packets, test application availability, or measure latency. Amazon Virtual Private Cloud +1

### 4.2 Creating a Network Insights Path

Suppose you want to check connectivity between:

```text
Source:      EC2 instance A
Destination: EC2 instance B
Protocol:    TCP
Port:        8080
```

First, create a network insights path:

```bash
aws ec2 create-network-insights-path \
  --source eni-11111111111111111 \
  --destination eni-22222222222222222 \
  --protocol tcp \
  --destination-port 8080 \
  --tag-specifications \
  'ResourceType=network-insights-path,Tags=[{Key=Name,Value=app-connectivity}]' \
  --region eu-central-1
```

The response contains a path ID:

```json
{
  "NetworkInsightsPath": {
    "NetworkInsightsPathId": "nip-0123456789abcdef0",
    "Protocol": "tcp",
    "DestinationPort": 8080
  }
}
```

Start the analysis:

```bash
aws ec2 start-network-insights-analysis \
  --network-insights-path-id nip-0123456789abcdef0 \
  --region eu-central-1
```

Inspect the analysis:

```bash
aws ec2 describe-network-insights-analyses \
  --network-insights-path-id nip-0123456789abcdef0 \
  --region eu-central-1
```

You can inspect a specific analysis by its analysis ID:

```bash
aws ec2 describe-network-insights-analyses \
  --network-insights-analysis-ids nia-0123456789abcdef0 \
  --region eu-central-1
```

The result includes information such as:

* `NetworkPathFound`

* `Explanations`

* `ForwardPathComponents`

* `ReturnPathComponents`

* Analysis status

If the path is blocked, inspect the explanations to find the blocking resource.

### 4.3 Example: Security Group blocking connectivity

Consider:

```text
EC2-A: 10.0.1.10
EC2-B: 10.0.2.20
```

EC2-A wants to connect to EC2-B on TCP 8080.

However, EC2-B's Security Group allows only port 80.

Reachability Analyzer can identify the Security Group rule preventing the requested path.

The fix might be:

```bash
aws ec2 authorize-security-group-ingress \
  --group-id sg-0123456789abcdef0 \
  --protocol tcp \
  --port 8080 \
  --source-group sg-0987654321abcdef0 \
  --region eu-central-1
```

Using a Security Group reference instead of an unrestricted CIDR is generally preferable for application-to-application communication.

### 4.4 Reachability Analyzer limitations

Keep these in mind:

* Source and destination resources must be in the same Region.

* Connected VPCs can be analyzed through supported Peering or Transit Gateway paths.

* Analysis is based on configuration, not actual packet transmission.

* It does not verify application processes or database availability.

* It does not measure packet loss or latency.

* IPv4 is supported for the analyzed paths; do not assume IPv6 connectivity is validated.

Use it to answer: Can this network path exist according to the current configuration?

### 5\. VPC Network Access Analyzer

### 5.1 What is Network Access Analyzer?

![New – Amazon VPC Network Access Analyzer | AWS News Blog](https://images.openai.com/static-rsc-4/kzAt7ZPEdANnsg-Ke0jOVVXSvhq-xvJrHQgE-g3DmG2vPKvDhm8wkwRwVcAlACdRhPAf11IzH5q3DQLXLZhh0OTJwRroNCcmeHx4Kg38hGcD2Sr5fV59hC0TyuqRzBSv6bkgOv6IixOP_mgA2qFn1kGTXIivZCqGE3m-xCUV51k6sczE61GCPOE5iydt46ht?purpose=fullsize)

VPC Network Access Analyzer

Network exposure and security architecture analysis.

[Official documentation](https://docs.aws.amazon.com/vpc/latest/network-access-analyzer/?utm_source=chatgpt.com)

Network Access Analyzer is another static network analysis service, but its purpose differs from Reachability Analyzer.

Reachability Analyzer asks:

> Can resource A communicate with resource B?

Network Access Analyzer asks:

> Which network paths exist that match a particular security requirement?

For example:

* Which EC2 instances can potentially receive traffic from the internet?

* Which resources can send traffic to the internet?

* Which resources have paths to a particular network?

* Are there unexpected network paths between environments?

* Does the network comply with intended isolation boundaries?

![AWS Network Access Analyzer Overview - DEV Community](https://images.openai.com/static-rsc-4/nobCUkEGF65-Ggw1jSTUK6Sd36Cyq5PKab3e6z5MHruKoiaZVlmuYmSxrghFkWVZXIZB3OHGEGzH4P7fPLLIjbeAe1OaMJQjiZSDEjHsH1EfibNtwso8XUZnaRdqHvRS7T65In-y_rIW1eeVdGRIZzqtYxUMs8fNw1FYEcq2wJOy6KenWc_eRSED7jm9kdzb?purpose=fullsize)

### 5.2 Network Access Scopes

Network Access Analyzer uses Network Access Scopes to define what kind of connectivity you want to identify.

A scope contains:

* Match conditions: Paths you want to identify.

* Exclusion conditions: Paths you want to exclude.

For example:

```text
Security Requirement:

Find every network path where:

Source:
    Internet Gateway

Destination:
    Network Interface

Exclude:
    Approved public web servers
```

The findings represent potential paths matching the scope.

### 5.3 Built-in scopes

AWS provides predefined scopes, including:

| Scope           | Purpose                                       |
| --------------- | --------------------------------------------- |
| All-IGW-Ingress | Identify inbound paths from Internet Gateways |
| AWS-IGW-Egress  | Identify outbound paths to Internet Gateways  |
| AWS-VPC-Ingress | Identify inbound paths into VPCs              |
| AWS-VPC-Egress  | Identify outbound paths from VPCs             |

These are useful starting points for reviewing network exposure. Amazon Virtual Private Cloud +1

### 5.4 Running Network Access Analyzer using AWS CLI

First, list available scopes:

```bash
aws ec2 describe-network-insights-access-scopes \
  --region eu-central-1
```

Choose the appropriate scope ID from the response.

Start an analysis:

```bash
aws ec2 start-network-insights-access-scope-analysis \
  --network-insights-access-scope-id nasa-0123456789abcdef0 \
  --region eu-central-1
```

Inspect the analysis:

```bash
aws ec2 describe-network-insights-access-scope-analyses \
  --region eu-central-1
```

Inspect findings:

```bash
aws ec2 describe-network-insights-access-scope-analysis-findings \
  --network-insights-access-scope-analysis-id nasa-0123456789abcdef0 \
  --region eu-central-1
```

The analysis can reveal paths involving Internet Gateways, Network Interfaces, Security Groups, route tables, and other supported networking components.

### 5.5 Reachability Analyzer vs Network Access Analyzer

This distinction is important.

| Feature          | Reachability Analyzer           | Network Access Analyzer              |
| ---------------- | ------------------------------- | ------------------------------------ |
| Primary purpose  | Connectivity debugging          | Network exposure analysis            |
| Analysis type    | Static                          | Static                               |
| Input            | Source and destination          | Network Access Scope                 |
| Output           | Path or blocking component      | Matching network paths               |
| Typical question | Can A reach B?                  | Which paths violate my requirements? |
| Typical use      | Debug an application connection | Audit unintended network access      |

Both services analyze configuration rather than sending packets. Neither replaces Flow Logs or actual application-level connectivity testing.

### 6\. Traffic analysis and connectivity debugging

Now let's combine the monitoring services into a practical troubleshooting methodology.

### 6.1 Understand the complete network path

Suppose you have this SaaS architecture:

![AWS Solutions Library | Amazon Web Services | AWS](https://images.openai.com/static-rsc-4/mTSUDlboGZmHCu_eGUgYe_VqAKGefHnSspqAkCTB8Hy41aI004l8RKBNyoVSTe3nGyxSa3ESurFtoXc2PttfFIkm7elAnDHx4EXUfPD-06ZB2MXiLh0tPCq3YJ7JsSUchdvr_4YQeljHChWdH9HTu6kwX3AfIOYocmbcXZLNZQkzEZG-27QB7E-vlGQv_4Jo?purpose=fullsize)

```text
Internet
   |
   v
Internet Gateway
   |
   v
Public Subnet
   |
   v
Application Load Balancer
   |
   v
Private Application Subnet
   |
   v
ECS Fargate
   |
   v
Private Database Subnet
   |
   v
RDS PostgreSQL
```

Suppose users report that the application is unavailable.

You should investigate the path layer by layer.

| Layer            | What to investigate                              |
| ---------------- | ------------------------------------------------ |
| DNS              | Does the application hostname resolve correctly? |
| Internet Gateway | Is the public route configured?                  |
| Route table      | Does the subnet have the expected route?         |
| ALB              | Is the load balancer accessible?                 |
| Target Group     | Are targets healthy?                             |
| Security Groups  | Are required ports allowed?                      |
| Network ACLs     | Are inbound and outbound traffic permitted?      |
| ECS              | Are tasks running and listening?                 |
| RDS              | Is the database accessible?                      |
| Application      | Are there application-level errors?              |

### 6.2 A systematic troubleshooting workflow

I recommend this sequence:

1\. Identify the failing connection

Source, destination, protocol and destination port.

2\. Inspect network configuration

Routes, Security Groups, NACLs and ENIs.

3\. Run Reachability Analyzer

Identify configuration-based connectivity blockers.

4\. Inspect VPC Flow Logs

Look for ACCEPT, REJECT and missing traffic records.

5\. Inspect CloudWatch metrics and application logs

Look for resource pressure, latency and application failures.

6\. Apply and verify the correction

Retest the actual application connection.

### 6.3 Useful AWS CLI troubleshooting commands

Inspect VPC configuration:

```bash
aws ec2 describe-vpcs \
  --vpc-ids vpc-0123456789abcdef0

aws ec2 describe-subnets \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0

aws ec2 describe-route-tables \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0
```

Inspect Security Groups:

```bash
aws ec2 describe-security-groups \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0
```

Inspect Network ACLs:

```bash
aws ec2 describe-network-acls \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0
```

Inspect network interfaces:

```bash
aws ec2 describe-network-interfaces \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0
```

Inspect VPC Flow Logs:

```bash
aws ec2 describe-flow-logs \
  --filter Name=resource-id,Values=vpc-0123456789abcdef0
```

Inspect load balancer target health:

```bash
aws elbv2 describe-target-health \
  --target-group-arn arn:aws:elasticloadbalancing:eu-central-1:123456789012:targetgroup/my-targets/1234567890123456
```

These commands give you a practical starting point for investigating network failures.

### 6.4 Common connectivity problems

| Symptom                              | Possible cause                               | Investigation                        |
| ------------------------------------ | -------------------------------------------- | ------------------------------------ |
| Connection timeout                   | SG or NACL blocking traffic                  | Flow Logs and Reachability Analyzer  |
| Connection refused                   | Service not listening                        | Application and host logs            |
| DNS resolution failure               | DNS configuration                            | Route 53 Resolver and DNS settings   |
| Private subnet cannot reach internet | NAT or route misconfiguration                | Route tables and NAT metrics         |
| ALB returns 502                      | Target connection failure                    | Target health and application logs   |
| ALB returns 504                      | Target timeout                               | Application latency and network path |
| RDS connection timeout               | Database SG, NACL or routing                 | Flow Logs and Reachability Analyzer  |
| Intermittent connectivity            | Capacity, application or network instability | CloudWatch and Flow Logs             |
| Unexpected internet exposure         | Unintended routing or security rules         | Network Access Analyzer              |

### 6.5 Important networking troubleshooting distinction

There are three different questions you should ask:

* Is the network configured to allow communication? Use Reachability Analyzer.

* What traffic was actually observed and accepted or rejected? Use VPC Flow Logs.

* Did the application successfully communicate? Use application-level tests and logs.

For example, a TCP connection might be permitted by the Security Group but fail because the application process is not listening.

This is why relying on a single monitoring service is insufficient.

### 7\. Implementing VPC Monitoring with Pulumi Python

Let's build a reusable monitoring component using Pulumi.

We will provision:

* CloudWatch Log Group.

* IAM Role for VPC Flow Logs.

* IAM permissions policy.

* VPC Flow Log.

* CloudWatch metric filter for rejected traffic.

* CloudWatch alarm for rejected traffic.

This is a useful foundation for production networking projects.

### 7.1 Project structure

```text
aws-vpc-monitoring/
│
├── Pulumi.yaml
├── Pulumi.dev.yaml
│
├── __main__.py
│
└── requirements.txt
```

Install dependencies:

```bash
uv add pulumi pulumi-aws
```

### 7.2 Configure Pulumi

`Pulumi.dev.yaml`:

```yaml
config:
  aws:region: eu-central-1

  vpc-monitoring:vpcId: vpc-0123456789abcdef0
```

For this example, the VPC already exists.

### 7.3 Create the CloudWatch Log Group

In `__main__.py`:

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

vpc_id = config.require("vpcId")

log_group = aws.cloudwatch.LogGroup(
    "vpc-flow-logs",
    name="/aws/vpc/flow-logs",
    retention_in_days=30,
    tags={
        "Environment": pulumi.get_stack(),
        "Purpose": "VPC Monitoring",
    },
)
```

Log retention is important because Flow Logs can generate substantial amounts of data.

Choose retention according to your security, operational and compliance requirements.

### 7.4 Create the IAM role

The VPC Flow Logs service needs permission to publish records to CloudWatch Logs.

```python

flow_logs_role = aws.iam.Role(
    "vpc-flow-logs-role",
    assume_role_policy="""{
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {
                "Service": "vpc-flow-logs.amazonaws.com"
            },
            "Action": "sts:AssumeRole"
        }]
    }""",
)

flow_logs_policy = aws.iam.RolePolicy(
    "vpc-flow-logs-policy",
    role=flow_logs_role.id,
    policy=log_group.arn.apply(
        lambda arn: __import__("json").dumps({
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Action": [
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                    "logs:DescribeLogGroups",
                    "logs:DescribeLogStreams",
                ],
                "Resource": [
                    arn,
                    f"{arn}:*",
                ],
            }],
        })
    ),
)
```

This is a scoped policy for the selected log group. AWS's documented minimum permissions also include `logs:CreateLogGroup`; we omit that permission because this example provisions the log group separately. Amazon Virtual Private Cloud +1

### 7.5 Create VPC Flow Logs

```python

flow_log = aws.ec2.FlowLog(
    "vpc-flow-log",
    vpc_id=vpc_id,
    traffic_type="ALL",
    log_destination_type="cloud-watch-logs",
    log_destination=log_group.arn,
    iam_role_arn=flow_logs_role.arn,
    max_aggregation_interval=60,
    tags={
        "Name": "study-vpc-flow-log",
        "Environment": pulumi.get_stack(),
    },
    opts=pulumi.ResourceOptions(
        depends_on=[flow_logs_policy],
    ),
)

pulumi.export("flow_log_id", flow_log.id)
pulumi.export("flow_log_group", log_group.name)
```

The Pulumi AWS provider exposes Flow Logs through `aws.ec2.FlowLog`. Pulumi Registry +1

### 7.6 Create a metric filter for rejected traffic

CloudWatch Logs can transform matching log records into CloudWatch metrics.

For the default V2 Flow Log format, the `action` field is in position 14.

Create a metric filter:

```python

rejected_filter = aws.cloudwatch.LogMetricFilter(
    "rejected-flow-filter",
    name="RejectedVPCFlows",
    log_group_name=log_group.name,
    pattern='[version, account_id, interface_id, srcaddr, dstaddr, srcport, dstport, protocol, packets, bytes, start, end, action="REJECT", log_status]',
    metric_transformation={
        "name": "RejectedFlows",
        "namespace": "VPC/NetworkMonitoring",
        "value": "1",
        "default_value": "0",
    },
)
```

Every matching rejected record contributes one to the metric.

Note that this is a count of matching Flow Log records, not an exact count of rejected TCP connection attempts or packets.

### 7.7 Create a CloudWatch alarm

```python

rejected_alarm = aws.cloudwatch.MetricAlarm(
    "rejected-flow-alarm",
    name="vpc-rejected-flow-alarm",
    namespace="VPC/NetworkMonitoring",
    metric_name="RejectedFlows",
    statistic="Sum",
    period=300,
    evaluation_periods=1,
    threshold=10,
    comparison_operator="GreaterThanOrEqualToThreshold",
    alarm_description=(
        "Investigate when at least 10 rejected flow records "
        "are observed within a five-minute period."
    ),
    treat_missing_data="notBreaching",
)
```

You can optionally add an SNS action:

```python
alarm = aws.cloudwatch.MetricAlarm(
    "network-alert",
    name="network-rejection-alert",
    namespace="VPC/NetworkMonitoring",
    metric_name="RejectedFlows",
    statistic="Sum",
    period=300,
    evaluation_periods=1,
    threshold=10,
    comparison_operator="GreaterThanOrEqualToThreshold",
    alarm_actions=[sns_topic.arn],
)
```

Here, `sns_topic` represents an SNS topic that you provision separately.

### 7.8 Export monitoring resources

```python
pulumi.export("vpc_id", vpc_id)
pulumi.export("flow_log_id", flow_log.id)
pulumi.export("log_group", log_group.name)
pulumi.export("alarm_name", rejected_alarm.name)
```

Deploy:

```bash
pulumi preview
pulumi up
```

This gives you a reusable monitoring foundation.

Production considerations:

* Protect log groups with appropriate IAM permissions.

* Consider CloudWatch Logs encryption.

* Choose retention policies carefully.

* Monitor delivery failures and `SKIPDATA`.

* Control log ingestion and storage costs.

* Avoid overly broad IAM policies.

* Consider S3 delivery and Athena for large-scale, long-term traffic analysis.

### 8\. Automating Reachability Analysis with Pulumi

Reachability Analyzer also has Pulumi support.

You can declare a Network Insights Path as infrastructure.

For example, suppose you have two existing network interfaces:

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

source_eni = config.require("sourceEni")
destination_eni = config.require("destinationEni")

path = aws.ec2.NetworkInsightsPath(
    "application-database-path",
    source=source_eni,
    destination=destination_eni,
    protocol="tcp",
    destination_port=5432,
    tags={
        "Name": "application-to-database",
        "Purpose": "Connectivity Analysis",
    },
)

pulumi.export("network_insights_path_id", path.id)
```

Configure the interfaces:

```bash
pulumi config set sourceEni eni-11111111111111111
pulumi config set destinationEni eni-22222222222222222
```

Deploy:

```bash
pulumi preview
pulumi up
```

Then start the analysis:

```bash
aws ec2 start-network-insights-analysis \
  --network-insights-path-id "$(pulumi stack output network_insights_path_id)" \
  --region eu-central-1
```

Inspect the results using `describe-network-insights-analyses`.

The distinction between infrastructure provisioning and running an analysis is useful: Pulumi maintains the path definition, while the AWS API starts individual analysis executions.

Documentation: [Pulumi NetworkInsightsPath](https://www.pulumi.com/registry/packages/aws/api-docs/ec2/networkinsightspath/?utm_source=chatgpt.com). Pulumi Registry

### 9\. Boto3 automation for network monitoring

Boto3 is useful when you want to integrate AWS network monitoring into Python applications, scheduled jobs, or internal DevOps tools.

For example, you can build a Python script that retrieves Flow Log configurations and starts Reachability Analyzer investigations.

### 9.1 Inspect existing VPC Flow Logs

```python
import boto3

session = boto3.Session(
    profile_name="development",
    region_name="eu-central-1",
)

ec2 = session.client("ec2")

response = ec2.describe_flow_logs()

for flow_log in response["FlowLogs"]:
    print({
        "id": flow_log["FlowLogId"],
        "resource": flow_log["ResourceId"],
        "traffic_type": flow_log.get("TrafficType"),
        "status": flow_log["FlowLogStatus"],
    })
```

### 9.2 Start Reachability Analyzer

```python
response = ec2.start_network_insights_analysis(
    NetworkInsightsPathId="nip-0123456789abcdef0"
)

analysis_id = response[
    "NetworkInsightsAnalysis"
]["NetworkInsightsAnalysisId"]

print("Analysis:", analysis_id)
```

Retrieve the results:

```python
response = ec2.describe_network_insights_analyses(
    NetworkInsightsAnalysisIds=[analysis_id]
)

for analysis in response["NetworkInsightsAnalyses"]:
    print("Status:", analysis["Status"])
    print("Reachable:", analysis.get("NetworkPathFound"))

    for explanation in analysis.get("Explanations", []):
        print(explanation)
```

In a production automation system, you should also handle AWS API errors, permissions, pagination where applicable, and asynchronous analysis completion.

### 10\. Production monitoring architecture

Let's bring everything together into a monitoring architecture suitable for a SaaS platform.

![VPC Flow Logs for Network Observability | AWS Observability Best Practices](https://images.openai.com/static-rsc-4/lTLiiyQ1JHuRoxT_QYJWARCTG7W-J-52Ij4_WsucSgp6lf45ja1X4xBHlW33TYAQMQeEZu7iqAK71vCkdsOlVSfoKqN8atkPDnI5mWRIBBh7G-c0zOF4yjmkvoXXOluoRSBaLIKbzIthEEYQN8FtFLcbaMgvTz_TOLZl_DO2srxqGJ1fs92Ih5b9Ta4qx5cJ?purpose=fullsize)

### Responsibilities of each component

| Component               | Responsibility                                   |
| ----------------------- | ------------------------------------------------ |
| VPC Flow Logs           | Record network traffic metadata                  |
| CloudWatch Logs         | Store Flow Log records                           |
| Logs Insights           | Analyze network traffic                          |
| CloudWatch Metrics      | Monitor networking metrics                       |
| CloudWatch Alarms       | Detect abnormal conditions                       |
| SNS                     | Deliver notifications                            |
| Reachability Analyzer   | Debug connectivity paths                         |
| Network Access Analyzer | Detect unintended network exposure               |
| Pulumi                  | Provision and maintain monitoring infrastructure |
| Boto3                   | Automate monitoring operations                   |

### Recommended monitoring policies

For a production SaaS environment, consider these policies:

* Enable Flow Logs for all production VPCs.

* Capture both accepted and rejected traffic where appropriate.

* Use centralized logging for multi-account environments.

* Configure log retention based on compliance requirements.

* Monitor NAT Gateway errors and packet drops.

* Monitor VPN tunnel availability.

* Monitor ALB target health and response times.

* Investigate unexpected rejected traffic.

* Periodically analyze internet-facing network paths.

* Automate infrastructure monitoring through Pulumi.

### Cost considerations

| Service                 | Cost consideration                                                                 |
| ----------------------- | ---------------------------------------------------------------------------------- |
| VPC Flow Logs           | No separate Flow Logs charge, but destination ingestion and storage can cost money |
| CloudWatch Logs         | Ingestion, storage and query costs                                                 |
| CloudWatch Alarms       | Charges depend on alarm type and usage                                             |
| Reachability Analyzer   | Charged per analysis                                                               |
| Network Access Analyzer | Charged based on analyzed network interfaces                                       |
| SNS                     | Usage-dependent notification charges                                               |

Check current regional pricing before enabling extensive monitoring.

### 11\. Troubleshooting reference sheet

Keep this table as a quick reference when working with AWS networking.

| Problem                           | First tool to use                      |
| --------------------------------- | -------------------------------------- |
| EC2 cannot connect to RDS         | Reachability Analyzer                  |
| Unknown rejected traffic          | VPC Flow Logs                          |
| Unexpected internet exposure      | Network Access Analyzer                |
| NAT Gateway failures              | CloudWatch Metrics                     |
| VPN tunnel down                   | CloudWatch Metrics                     |
| ALB returning 502/504             | ALB metrics and application logs       |
| DNS resolution failures           | Route 53 Resolver troubleshooting      |
| Intermittent network failures     | Flow Logs + CloudWatch                 |
| Unexpected cross-VPC connectivity | Network Access Analyzer                |
| Application connection refused    | Application and host-level diagnostics |

### 12\. Important AWS documentation

These are useful references for continuing your study.

* [VPC Flow Logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html?utm_source=chatgpt.com)

* [Amazon CloudWatch](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html?utm_source=chatgpt.com)

* [Reachability Analyzer](https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html?utm_source=chatgpt.com)

* [Network Access Analyzer](https://docs.aws.amazon.com/vpc/latest/network-access-analyzer/?utm_source=chatgpt.com)

* [Pulumi AWS FlowLog](https://www.pulumi.com/registry/packages/aws/api-docs/ec2/flowlog/?utm_source=chatgpt.com)

* [Boto3 EC2 API reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ec2.html?utm_source=chatgpt.com)

### 13\. Module 7 — Key takeaways

You should now understand the following concepts:

| Concept                  | What you should understand                                |
| ------------------------ | --------------------------------------------------------- |
| VPC Flow Logs            | How AWS records network traffic metadata                  |
| Flow Log records         | Source, destination, ports, protocols, actions            |
| CloudWatch Logs Insights | How to query and analyze network traffic                  |
| CloudWatch Metrics       | How to monitor NAT, VPN and load balancers                |
| CloudWatch Alarms        | How to detect network problems automatically              |
| Reachability Analyzer    | How to identify configuration-based connectivity blockers |
| Network Access Analyzer  | How to discover unintended network access                 |
| Boto3                    | How to automate network monitoring                        |
| Pulumi                   | How to provision reusable monitoring infrastructure       |

The most important lesson: Effective network troubleshooting requires combining configuration analysis, traffic observations, infrastructure metrics, and application-level diagnostics.

A successful Reachability Analyzer result does not guarantee application availability, and an ACCEPT Flow Log record does not guarantee a successful application connection.

These tools complement one another.

Coming next: Module 8 — Production VPC Architecture

We will bring together the networking concepts from the previous modules and explore:

* Designing multi-AZ production VPCs.

* Multi-account AWS networking.

* Hub-and-spoke architectures.

* Centralized egress and ingress.

* Shared networking services.

* Production SaaS networking architecture.

* Network isolation between tenants.

* Pulumi Python architecture and reusable components.

* Cost optimization and production best practices.
