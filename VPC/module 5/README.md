### Module 5 — Private Connectivity

### Introduction

One of the most important challenges in AWS networking is allowing applications to communicate with AWS services without accessing the public internet.

Imagine deploying a FastAPI application on Amazon ECS using AWS Fargate:

* Your application runs inside private subnets.

* It needs to download container images from Amazon ECR.

* It needs to retrieve database credentials from AWS Secrets Manager.

* It needs to write application logs to CloudWatch.

* It needs to download files from S3.

* It needs to communicate with DynamoDB.

A traditional solution is to deploy a NAT Gateway and route outbound traffic through it.

However, this introduces additional costs and creates an unnecessary dependency on outbound internet connectivity for communication with AWS services.

AWS VPC Endpoints provide another solution.

They allow resources inside a VPC to communicate with supported AWS services through private networking connections.

![How to Optimize VPC Endpoint for Amazon ECR Images](https://images.openai.com/static-rsc-4/avmpz6RYtHQnBze-pZE4WnRRjbzoPoJNAw-37toeWpps7KOLh1Xpj3_5OoVX07Tw6U9aYYyUe1m6IRHS8kBgJ07YpOLjI616btOSs2TjwUPj-fdSNSUEq3g0mpPuXbn_S_HafCUJMLTI8RxXdE6oqatgG2Ui5NqouhCP1yHe9KVJu_Ny8fh3t2xkZb5ZJtoq?purpose=fullsize)

By the end of this module, you should understand how to build a private ECS/Fargate architecture that accesses AWS services without requiring a NAT Gateway for those service connections.

### 1\. What are VPC Endpoints?

A VPC Endpoint provides a private connection between your VPC and supported AWS services.

Without VPC Endpoints, applications commonly access AWS services through public service endpoints.

For example:

```text
ECS Task
   |
   | HTTPS request
   v
Public AWS Service Endpoint
   |
   v
Amazon S3
```

This typically requires a route to an internet gateway or NAT Gateway, depending on the application's networking configuration.

With a VPC Endpoint:

```text
ECS Task
   |
   | Private AWS network
   v
VPC Endpoint
   |
   v
Amazon S3
```

The application can communicate with the service without sending traffic through a NAT Gateway or public internet gateway.

### Why are VPC Endpoints important?

There are several reasons to use them:

| Benefit              | Explanation                                                    |
| -------------------- | -------------------------------------------------------------- |
| Private connectivity | Access AWS services without public internet routing            |
| Reduced NAT costs    | Avoid NAT processing charges for supported service traffic     |
| Security             | Reduce exposure to public network paths                        |
| Network isolation    | Support architectures without general outbound internet access |
| Access control       | Apply endpoint policies and security group restrictions        |
| Reliability          | Reduce dependence on external internet connectivity            |

An important distinction: VPC Endpoints do not automatically make your entire application private. They provide private connectivity to specific supported services. Other external destinations may still require NAT, a proxy, VPN, or another connectivity solution.

### 2\. Types of VPC Endpoints

AWS provides different endpoint types for different networking requirements.

The two most important types are:

* Gateway Endpoints

* Interface Endpoints

There are also other endpoint types, including Gateway Load Balancer Endpoints and Resource Endpoints.

VPC Endpoint types

Gateway

Gateway Endpoint

* Amazon S3

* Amazon DynamoDB

    Uses route-table entries. No endpoint ENI or hourly endpoint charge.

Interface

Interface Endpoint

* ECR

* Secrets Manager

* CloudWatch Logs

* Systems Manager

* KMS

* STS

    Uses AWS PrivateLink and network interfaces inside your subnets.

Other

Additional endpoint types

* Gateway Load Balancer Endpoint

* Resource Endpoint

* Service Network Endpoint

    Support specialized inspection and private service connectivity scenarios.

Let's examine the two primary types in detail.

### 3\. Gateway Endpoints

Gateway Endpoints provide private connectivity to two AWS services:

* Amazon S3

* Amazon DynamoDB

They work by adding routes to your VPC route tables.

Unlike Interface Endpoints, Gateway Endpoints do not create Elastic Network Interfaces (ENIs) inside your subnets.

![VPC \[ Virtual Private Cloud\] Setup & VPC Endpoints - DEV Community](https://images.openai.com/static-rsc-4/Jzz36Z4mEjhZUOh7cQ4qWznJBktHRPIkzxnEXTzIIpGdFd8dP4ohgg45J4k8Qn31YwdHcQn7KT6BpiVB76OghVNpGvGY9Uj8NhLMWWcqi-EPp1ZQZwnvHw-iU1RLTBve74o9X_TY6NKt0BWDbejSDGeD2bOUAMoyXkjIBpw3ZS_hjg2Ops_P-liGD4m0nGB6?purpose=fullsize)

### 3.1 How Gateway Endpoints work

Suppose you have this architecture:

```text
VPC: 10.0.0.0/16

Private Subnet: 10.0.11.0/24

ECS Task
   |
   | Request to S3
   v
Route Table
   |
   | S3 Prefix List Route
   v
S3 Gateway Endpoint
   |
   v
Amazon S3
```

The route table contains a special route for the S3 service prefix list.

For example:

| Destination | Target        |
| ----------- | ------------- |
| 10.0.0.0/16 | local         |
| pl-xxxxxxxx | vpce-xxxxxxxx |

The `pl-xxxxxxxx` represents an AWS-managed prefix list containing the relevant service IP address ranges.

When an application sends traffic to an S3 address, the route table directs matching traffic to the Gateway Endpoint.

Important: Gateway Endpoints are not general-purpose gateways. You cannot use them for ECR, Secrets Manager, CloudWatch, or arbitrary AWS services.

### 3.2 Creating an S3 Gateway Endpoint using AWS CLI

First, identify your VPC:

```bash
aws ec2 describe-vpcs \
  --filters "Name=tag:Name,Values=study-vpc"
```

Identify the route table:

```bash
aws ec2 describe-route-tables \
  --filters "Name=vpc-id,Values=vpc-xxxxxxxx"
```

Create the endpoint:

```bash
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-xxxxxxxx \
  --service-name com.amazonaws.eu-central-1.s3 \
  --vpc-endpoint-type Gateway \
  --route-table-ids rtb-xxxxxxxx \
  --tag-specifications \
  'ResourceType=vpc-endpoint,Tags=[{Key=Name,Value=s3-endpoint}]'
```

For DynamoDB, use:

```bash
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-xxxxxxxx \
  --service-name com.amazonaws.eu-central-1.dynamodb \
  --vpc-endpoint-type Gateway \
  --route-table-ids rtb-xxxxxxxx
```

Both endpoint types use route tables rather than subnet associations.

### 3.3 Boto3 implementation

```python
import boto3

session = boto3.Session(
    profile_name="development",
    region_name="eu-central-1",
)

ec2 = session.client("ec2")

response = ec2.create_vpc_endpoint(
    VpcId="vpc-xxxxxxxx",
    ServiceName="com.amazonaws.eu-central-1.s3",
    VpcEndpointType="Gateway",
    RouteTableIds=[
        "rtb-xxxxxxxx",
    ],
)

print(response["VpcEndpoint"]["VpcEndpointId"])
```

### 3.4 Gateway Endpoint policies

You can associate an endpoint policy with a Gateway Endpoint.

An endpoint policy controls which AWS principals and resources can be accessed through that endpoint.

For example, you might want an ECS application to access only one S3 bucket.

Example endpoint policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": [
        "arn:aws:s3:::my-private-app-bucket/*"
      ]
    }
  ]
}
```

Apply it during endpoint creation using:

```bash
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-xxxxxxxx \
  --service-name com.amazonaws.eu-central-1.s3 \
  --vpc-endpoint-type Gateway \
  --route-table-ids rtb-xxxxxxxx \
  --policy-document file://s3-endpoint-policy.json
```

Remember that endpoint policies do not replace IAM policies or S3 bucket policies.

An operation must be permitted by all applicable authorization controls.

### 3.5 Important considerations

* Gateway Endpoints are available within the same Region as the VPC.

* They are associated with route tables.

* They do not require security groups.

* They do not consume subnet IP addresses.

* There is no hourly endpoint charge or endpoint data-processing charge.

* S3 and DynamoDB traffic routed through the endpoint avoids NAT Gateway processing charges.

### 4\. Interface Endpoints and AWS PrivateLink

Interface Endpoints are more flexible than Gateway Endpoints.

They provide private connectivity to many AWS services and supported services hosted by other AWS accounts.

They use AWS PrivateLink technology.

![Interface Endpoint :: AWS Workshop](https://images.openai.com/static-rsc-4/Nn0gOARzIUlEFPPtplDQq-RT3BQvEExx-Z8SByKpiGtNihva5bR6436Eoe4ifG1-sT_qmuwLlYktX_1YRZYEbDSKx70XbjmfwuR2wZ1Cle2LUyCSydLS2Ibl5BzMPO73XLc3faH1fWdIQMb0vLMSr_O0F6R3HNGfOcD3pZeJjn54GZaN963gEkGaIjnA2SdH?purpose=fullsize)

### 4.1 How Interface Endpoints work

An Interface Endpoint creates one or more Elastic Network Interfaces (ENIs) inside your selected subnets.

These ENIs receive private IP addresses.

For example:

```text
VPC: 10.0.0.0/16

Private Subnet A: 10.0.11.0/24

┌─────────────────────────────┐
│                             │
│ ECS Task                    │
│ 10.0.11.10                  │
│       |                     │
│       | HTTPS               │
│       v                     │
│ Interface Endpoint ENI      │
│ 10.0.11.50                  │
│       |                     │
└───────|─────────────────────┘
        |
        v
   AWS PrivateLink
        |
        v
   AWS Service
```

The endpoint ENI acts as a private entry point to the service.

### 4.2 Interface Endpoint vs Gateway Endpoint

| Feature                | Gateway      | Interface                         |
| ---------------------- | ------------ | --------------------------------- |
| Main technology        | Route tables | PrivateLink                       |
| Network interfaces     | No           | Yes                               |
| Security groups        | No           | Yes                               |
| Subnet association     | No           | Yes                               |
| Route table changes    | Yes          | Not normally                      |
| Endpoint policies      | Supported    | Supported for applicable services |
| Hourly endpoint charge | No           | Yes                               |
| Supported services     | S3, DynamoDB | Many AWS services                 |

### 4.3 Common Interface Endpoint services

Here are some particularly useful endpoints when building container-based architectures.

| AWS service           | Endpoint service name suffix |
| --------------------- | ---------------------------- |
| ECR API               | ecr.api                      |
| ECR Docker Registry   | ecr.dkr                      |
| Secrets Manager       | secretsmanager               |
| CloudWatch Logs       | logs                         |
| CloudWatch Monitoring | monitoring                   |
| Systems Manager       | ssm                          |
| KMS                   | kms                          |
| STS                   | sts                          |
| ECS                   | ecs                          |
| ECS Agent             | ecs-agent                    |
| ECS Telemetry         | ecs-telemetry                |

These are generally regional interface endpoint services, but availability and requirements should be checked for your selected Region and service.

### 5\. Creating an Interface Endpoint

Let's create a Secrets Manager Interface Endpoint.

### 5.1 Create a security group

Interface Endpoints have security groups attached to their endpoint ENIs.

The security group must allow inbound HTTPS traffic from your application.

```bash
aws ec2 create-security-group \
  --group-name vpce-security-group \
  --description "Allow HTTPS from private applications" \
  --vpc-id vpc-xxxxxxxx
```

Authorize inbound traffic:

```bash
aws ec2 authorize-security-group-ingress \
  --group-id sg-xxxxxxxx \
  --protocol tcp \
  --port 443 \
  --source-group sg-application
```

Here, `sg-application` represents the actual security group ID of your application.

You also need outbound connectivity from the application security group and any applicable endpoint security group egress restrictions.

### 5.2 Create the endpoint

```bash
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-xxxxxxxx \
  --service-name com.amazonaws.eu-central-1.secretsmanager \
  --vpc-endpoint-type Interface \
  --subnet-ids subnet-xxxxxxxx subnet-yyyyyyyy \
  --security-group-ids sg-xxxxxxxx \
  --private-dns-enabled
```

Notice the following options:

* `--subnet-ids`: Determines where endpoint ENIs are created.

* `--security-group-ids`: Controls access to those ENIs.

* `--private-dns-enabled`: Enables normal AWS service DNS names to resolve privately within the VPC.

### 5.3 Boto3 implementation

```python
import boto3

ec2 = boto3.Session(
    profile_name="development",
    region_name="eu-central-1",
).client("ec2")

response = ec2.create_vpc_endpoint(
    VpcId="vpc-xxxxxxxx",
    ServiceName="com.amazonaws.eu-central-1.secretsmanager",
    VpcEndpointType="Interface",
    SubnetIds=[
        "subnet-xxxxxxxx",
        "subnet-yyyyyyyy",
    ],
    SecurityGroupIds=[
        "sg-xxxxxxxx",
    ],
    PrivateDnsEnabled=True,
)

print(response["VpcEndpoint"]["VpcEndpointId"])
```

### 5.4 Checking endpoint status

```bash
aws ec2 describe-vpc-endpoints \
  --filters "Name=vpc-id,Values=vpc-xxxxxxxx"
```

Look for:

```json
{
  "State": "available",
  "VpcEndpointType": "Interface",
  "PrivateDnsEnabled": true
}
```

### 6\. VPC Endpoint DNS resolution

DNS is an important part of Interface Endpoints.

When you create an Interface Endpoint, AWS assigns private IP addresses to its endpoint ENIs.

But how does your application know it should use those private IP addresses instead of public AWS service addresses?

The answer is Private DNS.

### 6.1 Without Private DNS

Suppose your application calls Secrets Manager using Boto3:

```python
import boto3

client = boto3.client(
    "secretsmanager",
    region_name="eu-central-1",
)

response = client.get_secret_value(
    SecretId="production/database",
)

print(response["SecretString"])
```

By default, the application uses:

```text
secretsmanager.eu-central-1.amazonaws.com
```

Without private DNS, this hostname normally resolves to public service IP addresses.

Your application would need an appropriate network path to reach them.

### 6.2 With Private DNS

When you enable Private DNS on the Interface Endpoint, AWS creates private DNS records that map the normal service hostname to the endpoint's private IP addresses.

![テクニカルインストラクターと学ぶインターフェース型とゲートウェイ型の VPC エンドポイント - builders.flash☆ - 変化を求めるデベロッパーを応援するウェブマガジン | AWS](https://images.openai.com/static-rsc-4/pUOBa89k_g7uCz2b8QZgRvS-UjYJwrG42d7Sn5EeWAwqYCOVY_lHrpc3gIhUhTU2E1_i3cO7QLCZuaZe-FMcMHXKiQHr8wuCvwwAc6ZI_Y9rr9ojlK7zXRvqpT4mFX6bAM4mspkgOz2AjIUPOYQZHPb7rxjfVUIduZ-mGpGansWC_b-g97PmXunOQi7DLWVB?purpose=fullsize)

Conceptually:

```text
Application
    |
    | secretsmanager.eu-central-1.amazonaws.com
    v
Route 53 VPC Resolver
    |
    | Private DNS record
    v
10.0.11.50
    |
    v
Interface Endpoint ENI
    |
    v
AWS Secrets Manager
```

The application doesn't need to know about the endpoint ID or endpoint-specific DNS hostname.

It simply uses the normal AWS SDK.

This is particularly useful because you don't need to modify application code when moving from an internet-connected environment to a private environment.

### 6.3 Requirements for Private DNS

For standard Interface Endpoint private DNS functionality, ensure:

* VPC DNS resolution is enabled.

* VPC DNS hostnames are enabled.

* Private DNS is enabled on the Interface Endpoint.

* The endpoint security group allows inbound HTTPS traffic from your application.

You can inspect VPC attributes:

```bash
aws ec2 describe-vpc-attribute \
  --vpc-id vpc-xxxxxxxx \
  --attribute enableDnsSupport

aws ec2 describe-vpc-attribute \
  --vpc-id vpc-xxxxxxxx \
  --attribute enableDnsHostnames
```

Check DNS resolution from an EC2 instance:

```bash
nslookup secretsmanager.eu-central-1.amazonaws.com
```

Or:

```bash
dig secretsmanager.eu-central-1.amazonaws.com
```

When private DNS is configured correctly, the response should contain private IP addresses associated with the endpoint.

Important: Private DNS changes how the hostname resolves. It does not grant authorization to access the AWS service. IAM and endpoint policies still apply.

AWS documentation: [Creating an Interface Endpoint](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html?utm_source=chatgpt.com) and [Configuring Interface Endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/interface-endpoints.html?utm_source=chatgpt.com).

### 7\. Endpoint policies and security groups

Private connectivity does not automatically mean unrestricted access.

AWS provides several independent security mechanisms that work together.

### 7.1 Endpoint policies

An endpoint policy is a resource policy attached to a VPC Endpoint.

It controls which principals and actions can pass through that endpoint.

For example, consider an application that needs to read objects from one particular S3 bucket.

You can configure an endpoint policy that restricts access to that bucket.

Example:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowSpecificBucket",
      "Effect": "Allow",
      "Principal": "*",
      "Action": [
        "s3:GetObject"
      ],
      "Resource": [
        "arn:aws:s3:::my-private-app-bucket/*"
      ]
    }
  ]
}
```

The policy does not grant IAM permissions to the application. It only restricts what can be accessed through the endpoint.

### 7.2 Security groups

Interface Endpoints have security groups attached to their ENIs.

Consider:

```text
ECS Task
Security Group: sg-app

       |
       | TCP 443
       v

Interface Endpoint
Security Group: sg-vpce

       |
       v

Secrets Manager
```

The endpoint security group needs an inbound rule:

| Type  | Protocol | Port | Source |
| ----- | -------- | ---- | ------ |
| HTTPS | TCP      | 443  | sg-app |

The application security group must allow outbound HTTPS traffic to the endpoint.

Security Groups are stateful, so response traffic is automatically permitted for established connections.

Gateway Endpoints do not have security groups. Their traffic is controlled through route tables, the applicable network security controls, endpoint policies, and IAM.

### 7.3 How authorization layers work together

For an application accessing Secrets Manager, consider these layers:

| Layer                           | Responsibility                                            |
| ------------------------------- | --------------------------------------------------------- |
| Application security group      | Allows outbound network traffic                           |
| Endpoint security group         | Allows inbound HTTPS traffic                              |
| Network ACL                     | Allows traffic between subnet and endpoint ENI            |
| Endpoint policy                 | Restricts access through the endpoint                     |
| IAM policy                      | Defines application permissions                           |
| Secrets Manager resource policy | Controls resource-level access where configured           |
| KMS key policy                  | Controls access to encrypted secret data where applicable |

For a successful request, all applicable network and authorization requirements must be satisfied.

A common troubleshooting mistake is to modify the security group when the real problem is an IAM `AccessDeniedException`.

### 8\. Private access to important AWS services

Now let's examine the services you are likely to need in a private application architecture.

### 8.1 Amazon ECR

![Dive deep into Amazon ECR (ECRの裏側の仕組みを知ろう)](https://images.openai.com/static-rsc-4/d5izt0ZEaPLqUIrj0lD2XM4dNr7KpNp75TaWvIO6nCHJi5msYySnAiv3EuP_KTXwSdZVkkRU9EsE0_rqPXsxPOp9pS5hRZn2a5VcAzTw0vfwe3B80pk7dDiDQu6Y5qdzvurjti9cblXprgoSbqEr3cfdotNUqWWPA2U80M6saT770zAG0sHLpEEA-a80WsBa?purpose=fullsize)

Amazon ECR stores Docker and OCI container images.

When an ECS/Fargate task starts, it needs to download its container image.

For private ECR repositories, the required endpoints for Fargate platform version 1.4.0 or later are:

| Endpoint            | Purpose                                    |
| ------------------- | ------------------------------------------ |
| ecr.api             | ECR API operations and authorization token |
| ecr.dkr             | Docker Registry API                        |
| S3 Gateway Endpoint | Downloads image layers stored in S3        |

This third requirement is easy to overlook.

ECR uses S3 to store image layers. The ECR endpoints alone are not sufficient for private image pulls.

AWS explicitly documents this requirement in its [ECR VPC Endpoint documentation](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html?utm_source=chatgpt.com).

### 8.2 Secrets Manager

![How to connect to AWS Secrets Manager service within a Virtual Private Cloud | AWS Security Blog](https://images.openai.com/static-rsc-4/1ei5eExywa__WUiC053KpmrxAev45MhyFBCKJaNZ3rEaQHmpV_xiYxB_yk-hraTIhL_NbZwPfz9yHMaMM1S6EeLHD5L1fKspyveIyOIUqMTDMsDcMi4Zp4MZu081Ptx-lhLy_AD1KKnfDBsD9Be1xB_hqK0VmUJ9gViFUfIPc7ZKXe2uEzMkX8e3UL6GQ3eT?purpose=fullsize)

Secrets Manager stores sensitive information such as:

* Database credentials

* API keys

* Application secrets

* Third-party service credentials

Create an Interface Endpoint:

```text
com.amazonaws.eu-central-1.secretsmanager
```

Your application can retrieve secrets using the normal SDK:

```python
import boto3

client = boto3.client("secretsmanager")

secret = client.get_secret_value(
    SecretId="production/database"
)

credentials = secret["SecretString"]
```

The application also needs an IAM permission such as:

```json
{
  "Effect": "Allow",
  "Action": [
    "secretsmanager:GetSecretValue"
  ],
  "Resource": "arn:aws:secretsmanager:eu-central-1:123456789012:secret:production/database-*"
}
```

If the secret uses a customer-managed KMS key, the principal also needs the applicable KMS permissions and the key policy must allow access.

### 8.3 CloudWatch Logs

![Diving into Amazon ECS task history with Container Insights | Nathan Peck](https://images.openai.com/static-rsc-4/BXAbKos7Il8Vkim1L5ZCUlhGsOPyX33nLTlyPNSVHCy7WlklGwqiJSMzWysW5lko8Qm3sSxwcbZybwMlnvVKXGV8bl1ppvgcKytG7eNffN1T6S0-boK3Ul0fEydalj_LvwHITbCCRs58OmgI1VlQs47S29iS0NqW9VyQvo8PdElGT9qBZadNNhh6L9A1zVmZ?purpose=fullsize)

ECS applications commonly send container logs to CloudWatch Logs using the `awslogs` log driver.

Create:

```text
com.amazonaws.eu-central-1.logs
```

This allows log delivery without requiring general internet connectivity.

The task execution role needs appropriate CloudWatch Logs permissions, including:

* `logs:CreateLogStream`

* `logs:PutLogEvents`

Depending on your logging configuration, it might also need `logs:CreateLogGroup`.

### 8.4 Other AWS services

Here are additional endpoints worth knowing:

| Service               | Endpoint                                  |
| --------------------- | ----------------------------------------- |
| AWS KMS               | com.amazonaws.eu-central-1.kms            |
| AWS STS               | com.amazonaws.eu-central-1.sts            |
| Systems Manager       | com.amazonaws.eu-central-1.ssm            |
| CloudWatch Monitoring | com.amazonaws.eu-central-1.monitoring     |
| DynamoDB              | com.amazonaws.eu-central-1.dynamodb       |
| SQS                   | com.amazonaws.eu-central-1.sqs            |
| SNS                   | com.amazonaws.eu-central-1.sns            |
| Secrets Manager       | com.amazonaws.eu-central-1.secretsmanager |

The DynamoDB endpoint in this table is a Gateway Endpoint, not an Interface Endpoint.

Some services offer more than one endpoint type, and service availability varies by Region.

You can discover available endpoint services using:

```bash
aws ec2 describe-vpc-endpoint-services \
  --region eu-central-1
```

Filter the results:

```bash
aws ec2 describe-vpc-endpoint-services \
  --filters \
  Name=service-name,Values=com.amazonaws.eu-central-1.secretsmanager
```

### 9\. Building a private ECS/Fargate architecture without NAT

This is probably the most practically important section of this module.

Let's design a FastAPI application running on ECS Fargate.

### 9.1 Architecture

Requirements:

* ECS Fargate tasks run in private subnets.

* Images are pulled from private ECR repositories.

* Credentials are retrieved from Secrets Manager.

* Logs are sent to CloudWatch.

* Application files are stored in S3.

* No NAT Gateway is required for these AWS service connections.

* No public IP addresses are assigned to application tasks.

![ECS FargateでVPCエンドポイントを使用する](https://images.openai.com/static-rsc-4/hem6F8VbnoZWVmGZ5LY009QOeAyelu-kdyQKRd9CAVabAo9J8RKaoRv9zL5aA1DRTQ5BMvKclpOb-nbPH441mHJofFOgzNaFzCWUUKUBYZ4DEBr4CEWZEnWQd-cx4KbaU_Of-pPxO3da_QDYDPec8h7UmEsyG8etNjw0MvBQIgboAZ12QraBpg-Vefg6G6-a?purpose=fullsize)

The endpoint architecture:

| Resource            | Endpoint type |
| ------------------- | ------------- |
| ECR API             | Interface     |
| ECR Docker Registry | Interface     |
| S3                  | Gateway       |
| Secrets Manager     | Interface     |
| CloudWatch Logs     | Interface     |

If the application also calls KMS, STS, SQS, or other services directly, add the corresponding endpoints.

### 9.2 Important distinction: Task execution role vs task role

ECS uses two different IAM roles.

Task Execution Role

Used by the ECS/Fargate infrastructure to perform operations such as:

* Pulling container images from ECR.

* Sending container logs to CloudWatch.

* Retrieving secrets configured through ECS task definitions.

Task Role

Used by the application running inside the container.

For example:

```python
import boto3

s3 = boto3.client("s3")

s3.put_object(
    Bucket="my-private-app-bucket",
    Key="reports/report.json",
    Body=b'{"status": "completed"}',
)
```

The task role needs `s3:PutObject` permission.

The task execution role and task role should not be confused. Their permissions serve different purposes.

### 9.3 Endpoint requirements for Fargate

For Fargate platform version 1.4.0 or later:

| Requirement    | Why                                                  |
| -------------- | ---------------------------------------------------- |
| ecr.api        | ECR API and authorization                            |
| ecr.dkr        | Container image registry                             |
| S3 Gateway     | Container image layer downloads                      |
| logs           | CloudWatch log delivery                              |
| secretsmanager | ECS secret injection or application secret retrieval |

The last two depend on your application configuration.

For example, if you don't use CloudWatch Logs, you don't need its endpoint solely for logging. If you don't retrieve secrets from Secrets Manager, you don't need that endpoint either.

Fargate tasks do not generally require ECS control-plane interface endpoints for ordinary task operation. Those endpoints are relevant to other ECS scenarios, especially ECS on EC2.

Also, the first pull of an image through an ECR pull-through cache rule can have additional NAT requirements. Don't assume every ECR image distribution scenario works with the same endpoint-only configuration. Amazon ECR +1

### 10\. Implementing the architecture using Pulumi Python

Let's implement the endpoint infrastructure using Pulumi.

We will assume that the following resources already exist:

* VPC

* Two private subnets

* Private subnet route tables

* Application security group

For this example:

```text
VPC:             vpc-xxxxxxxx
Private Subnet A: subnet-aaaa
Private Subnet B: subnet-bbbb
Route Table A:    rtb-aaaa
Route Table B:    rtb-bbbb
Application SG:   sg-app
```

### 10.1 Create the endpoint security group

The endpoint security group allows HTTPS connections from application tasks.

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

vpc_id = config.require("vpcId")
app_security_group_id = config.require("appSecurityGroupId")

private_subnet_ids = [
    config.require("privateSubnetA"),
    config.require("privateSubnetB"),
]

private_route_table_ids = [
    config.require("privateRouteTableA"),
    config.require("privateRouteTableB"),
]

region = aws.get_region()

endpoint_sg = aws.ec2.SecurityGroup(
    "vpc-endpoint-sg",
    vpc_id=vpc_id,
    description="Allow HTTPS from application tasks",
    ingress=[
        aws.ec2.SecurityGroupIngressArgs(
            protocol="tcp",
            from_port=443,
            to_port=443,
            security_groups=[app_security_group_id],
            description="HTTPS from ECS applications",
        )
    ],
    egress=[
        aws.ec2.SecurityGroupEgressArgs(
            protocol="-1",
            from_port=0,
            to_port=0,
            cidr_blocks=["0.0.0.0/0"],
            description="Allow outbound traffic",
        )
    ],
    tags={
        "Name": "vpc-endpoint-sg",
    },
)
```

For stricter egress control, replace the unrestricted egress rule with the specific destinations and protocols required by your architecture.

### 10.2 Create the S3 Gateway Endpoint

```python

s3_endpoint = aws.ec2.VpcEndpoint(
    "s3-gateway-endpoint",
    vpc_id=vpc_id,
    service_name=region.apply(
        lambda r: f"com.amazonaws.{r.name}.s3"
    ),
    vpc_endpoint_type="Gateway",
    route_table_ids=private_route_table_ids,
    tags={
        "Name": "s3-gateway-endpoint",
    },
)
```

This automatically associates the Gateway Endpoint with both private route tables.

AWS adds the corresponding S3 prefix-list routes.

### 10.3 Create Interface Endpoints

We can create multiple Interface Endpoints using a Python loop.

Each endpoint is associated with both private subnets.

```python

interface_services = [
    "ecr.api",
    "ecr.dkr",
    "secretsmanager",
    "logs",
]

interface_endpoints = {}

for service in interface_services:
    endpoint = aws.ec2.VpcEndpoint(
        f"{service}-endpoint",
        vpc_id=vpc_id,
        service_name=region.apply(
            lambda r, s=service: (
                f"com.amazonaws.{r.name}.{s}"
            )
        ),
        vpc_endpoint_type="Interface",
        subnet_ids=private_subnet_ids,
        security_group_ids=[endpoint_sg.id],
        private_dns_enabled=True,
        tags={
            "Name": f"{service}-endpoint",
        },
    )

    interface_endpoints[service] = endpoint

pulumi.export(
    "s3_endpoint_id",
    s3_endpoint.id,
)

for service, endpoint in interface_endpoints.items():
    pulumi.export(
        f"{service}_endpoint_id",
        endpoint.id,
    )
```

This creates:

```text
VPC
│
├── S3 Gateway Endpoint
│   ├── Private Route Table A
│   └── Private Route Table B
│
├── ECR API Interface Endpoint
│   ├── Private Subnet A
│   └── Private Subnet B
│
├── ECR Docker Interface Endpoint
│   ├── Private Subnet A
│   └── Private Subnet B
│
├── Secrets Manager Interface Endpoint
│   ├── Private Subnet A
│   └── Private Subnet B
│
└── CloudWatch Logs Interface Endpoint
    ├── Private Subnet A
    └── Private Subnet B
```

The result is a reusable networking component that can be shared across multiple ECS services.

### 10.4 Pulumi configuration

Set the required configuration:

```bash
pulumi config set vpcId vpc-xxxxxxxx

pulumi config set appSecurityGroupId sg-xxxxxxxx

pulumi config set privateSubnetA subnet-aaaa
pulumi config set privateSubnetB subnet-bbbb

pulumi config set privateRouteTableA rtb-aaaa
pulumi config set privateRouteTableB rtb-bbbb
```

Deploy:

```bash
pulumi preview
pulumi up
```

### 10.5 Production considerations

The previous implementation is a useful starting point, but a production component should also consider:

* Custom endpoint policies.

* Explicit subnet and Availability Zone validation.

* Service-specific security groups.

* Endpoint IP address types.

* IPv6 requirements.

* Private DNS compatibility.

* Resource tagging.

* Endpoint dependencies.

* Cost management.

For example, you can make an endpoint policy configurable through Pulumi configuration instead of hardcoding it.

### 11\. AWS CLI: Complete endpoint creation reference

Here is a consolidated Bash script for creating the endpoints used by our example.

It assumes that the VPC, subnets, route tables, and security groups already exist.

```bash

#!/usr/bin/env bash

set -euo pipefail

REGION="eu-central-1"
VPC_ID="vpc-xxxxxxxx"

SUBNET_A="subnet-aaaa"
SUBNET_B="subnet-bbbb"

RT_A="rtb-aaaa"
RT_B="rtb-bbbb"

ENDPOINT_SG="sg-xxxxxxxx"

# S3 Gateway Endpoint
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --service-name "com.amazonaws.${REGION}.s3" \
  --vpc-endpoint-type Gateway \
  --route-table-ids "$RT_A" "$RT_B"

# ECR API
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --service-name "com.amazonaws.${REGION}.ecr.api" \
  --vpc-endpoint-type Interface \
  --subnet-ids "$SUBNET_A" "$SUBNET_B" \
  --security-group-ids "$ENDPOINT_SG" \
  --private-dns-enabled

# ECR Docker Registry
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --service-name "com.amazonaws.${REGION}.ecr.dkr" \
  --vpc-endpoint-type Interface \
  --subnet-ids "$SUBNET_A" "$SUBNET_B" \
  --security-group-ids "$ENDPOINT_SG" \
  --private-dns-enabled

# Secrets Manager
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --service-name "com.amazonaws.${REGION}.secretsmanager" \
  --vpc-endpoint-type Interface \
  --subnet-ids "$SUBNET_A" "$SUBNET_B" \
  --security-group-ids "$ENDPOINT_SG" \
  --private-dns-enabled

# CloudWatch Logs
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --service-name "com.amazonaws.${REGION}.logs" \
  --vpc-endpoint-type Interface \
  --subnet-ids "$SUBNET_A" "$SUBNET_B" \
  --security-group-ids "$ENDPOINT_SG" \
  --private-dns-enabled

echo "VPC endpoints created."
```

Check the endpoints:

```bash
aws ec2 describe-vpc-endpoints \
  --region eu-central-1 \
  --filters "Name=vpc-id,Values=vpc-xxxxxxxx" \
  --query 'VpcEndpoints[*].[VpcEndpointId,ServiceName,VpcEndpointType,State]'
```

Remember that the endpoint ENIs need time to become available after creation.

### 12\. Boto3: Endpoint management and inspection

Boto3 is especially useful for automating endpoint discovery and monitoring.

### List available endpoint services

```python
import boto3

ec2 = boto3.client(
    "ec2",
    region_name="eu-central-1",
)

response = ec2.describe_vpc_endpoint_services()

for service in response["ServiceDetails"]:
    print(
        service["ServiceName"],
        service.get("ServiceType"),
    )
```

### List endpoints in a VPC

```python
response = ec2.describe_vpc_endpoints(
    Filters=[
        {
            "Name": "vpc-id",
            "Values": ["vpc-xxxxxxxx"],
        }
    ]
)

for endpoint in response["VpcEndpoints"]:
    print(
        endpoint["VpcEndpointId"],
        endpoint["ServiceName"],
        endpoint["VpcEndpointType"],
        endpoint["State"],
    )
```

### Modify an endpoint policy

```python
import json

policy = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": "*",
            "Action": [
                "s3:GetObject",
            ],
            "Resource": [
                "arn:aws:s3:::my-private-app-bucket/*"
            ],
        }
    ],
}

ec2.modify_vpc_endpoint(
    VpcEndpointId="vpce-xxxxxxxx",
    PolicyDocument=json.dumps(policy),
)
```

For more advanced automation, you can combine Boto3 with AWS Config or scheduled Lambda functions to identify missing endpoints or endpoints that are no longer required.

### 13\. VPC Endpoints and NAT Gateway: Cost comparison

VPC Endpoints can significantly reduce networking costs, especially when private applications frequently access AWS services.

However, Interface Endpoints are not free.

| Feature                          | NAT Gateway           | Gateway Endpoint | Interface Endpoint |
| -------------------------------- | --------------------- | ---------------- | ------------------ |
| Hourly charge                    | Yes                   | No               | Yes, per AZ        |
| Data processing charge           | Yes                   | No               | Yes                |
| Private AWS service connectivity | Through NAT           | Yes              | Yes                |
| General internet access          | Yes                   | No               | No                 |
| Security group                   | NAT SG not applicable | No               | Yes                |
| S3 support                       | Yes                   | Yes              | Yes                |
| Secrets Manager support          | Yes, through NAT      | No               | Yes                |

Actual prices depend on Region, data volume, and current AWS pricing. Cross-AZ data transfer and other applicable networking charges may also matter.

### An important architectural decision

Consider an ECS application that:

* Pulls images from ECR.

* Writes logs to CloudWatch.

* Retrieves secrets.

* Stores files in S3.

* Calls an external payment API.

You could use:

Option A — NAT Gateway

All outbound requests use NAT.

Option B — VPC Endpoints plus NAT Gateway

AWS service traffic uses private endpoints, while external API traffic uses NAT.

Option C — VPC Endpoints only

AWS service traffic uses private endpoints. External API access is unavailable unless another connectivity mechanism is provided.

My architectural recommendation

For most production ECS/Fargate applications, Option B is a practical balance.

It provides private connectivity to AWS services while preserving controlled access to external APIs.

If your application has no external connectivity requirements, Option C can provide a more isolated environment.

AWS documentation: [AWS PrivateLink pricing and architecture](https://docs.aws.amazon.com/vpc/latest/privatelink/privatelink-access-aws-services.html?utm_source=chatgpt.com) and [Best practices for connecting ECS to AWS services](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/networking-connecting-vpc.html?utm_source=chatgpt.com).

### 14\. Common problems and troubleshooting

VPC Endpoint configurations can fail for several reasons.

Here are some common issues.

| Problem                             | Possible cause                                | What to check                       |
| ----------------------------------- | --------------------------------------------- | ----------------------------------- |
| Connection timeout                  | Endpoint SG blocks HTTPS                      | Inbound TCP 443                     |
| AccessDeniedException               | Missing IAM permission                        | Task role or execution role         |
| DNS resolves to public IP           | Private DNS disabled                          | Endpoint DNS configuration          |
| ECR image pull failure              | Missing ECR endpoint                          | ecr.api and ecr.dkr                 |
| ECR image pull failure              | Missing S3 Gateway Endpoint                   | S3 route table association          |
| CloudWatch logs unavailable         | Missing Logs endpoint                         | com.amazonaws.region.logs           |
| Endpoint unavailable                | Incorrect subnet or service configuration     | Endpoint state and subnet           |
| Secrets retrieval fails             | KMS authorization issue                       | KMS key policy and IAM              |
| Connection timeout despite endpoint | Network ACL or application egress restriction | Both directions and ephemeral ports |

### Useful troubleshooting commands

Inspect endpoint details:

```bash
aws ec2 describe-vpc-endpoints \
  --vpc-endpoint-ids vpce-xxxxxxxx
```

Inspect endpoint network interfaces:

```bash
aws ec2 describe-network-interfaces \
  --filters \
  "Name=vpc-id,Values=vpc-xxxxxxxx"
```

Inspect route tables:

```bash
aws ec2 describe-route-tables \
  --filters "Name=vpc-id,Values=vpc-xxxxxxxx"
```

Test DNS:

```bash
nslookup ecr.api.eu-central-1.amazonaws.com
nslookup secretsmanager.eu-central-1.amazonaws.com
```

Test HTTPS connectivity from an application container:

```bash
curl -v https://secretsmanager.eu-central-1.amazonaws.com
```

A successful TLS connection confirms network connectivity, not necessarily AWS authorization.

### 15\. Important architectural considerations

### 15.1 High availability

For production Interface Endpoints, deploy endpoint ENIs in multiple Availability Zones.

For example:

```text
VPC
│
├── AZ-A
│   ├── ECS Tasks
│   └── Interface Endpoint ENI
│
└── AZ-B
    ├── ECS Tasks
    └── Interface Endpoint ENI
```

This improves availability and provides local endpoint connectivity within each AZ.

Remember that Interface Endpoints are billed per provisioned Availability Zone.

### 15.2 S3 Gateway Endpoint vs S3 Interface Endpoint

S3 is a special case because it supports both endpoint types.

| Requirement                                                       | Recommended endpoint |
| ----------------------------------------------------------------- | -------------------- |
| ECS tasks accessing S3 in the same Region                         | Gateway              |
| EC2 instances accessing S3 in the same Region                     | Gateway              |
| On-premises systems accessing S3 privately                        | Interface            |
| Access from connected VPCs through supported network connectivity | Interface            |
| Minimize endpoint costs for VPC workloads                         | Gateway              |

Gateway Endpoints cannot be extended through VPC Peering, Transit Gateway, VPN, or Direct Connect.

For those scenarios, consider an S3 Interface Endpoint.

You can also use both endpoint types in the same VPC. Amazon Virtual Private Cloud +1

### 15.3 PrivateLink for your own applications

PrivateLink isn't limited to AWS services.

You can expose your own application running in one VPC to consumers in another VPC.

For example:

![Building SaaS Services for AWS Customers with PrivateLink | AWS Architecture Blog](https://images.openai.com/static-rsc-4/EHKAqY_yzNptLdLlBOEdcdEVvJkmpojvuwQEQuGK1zUtsMzWH9kxGxbvToSm9Dp6deeMMEtcjUFCdF7ql-5SkqV-rvOsYhOJ1Fp8dVkYJicKM0HuIY1yE1UL4I0ptyxW_B44wBtzgAbcnigfdxpMBVBo2cOgA31yybvmlWaJ41nPwSCky2BYSU6o-nRrNlYq?purpose=fullsize)

Imagine you operate a SaaS platform with a private API.

You can:

* Deploy your API behind a Network Load Balancer.

* Create a VPC Endpoint Service.

* Allow specific AWS accounts to connect.

* Let customers create Interface Endpoints in their own VPCs.

The customer accesses your API through private IP addresses without requiring VPC Peering.

This is particularly useful for enterprise SaaS platforms, private APIs, and multi-account environments.

### 16\. Pulumi implementation correction

One small correction to the earlier Pulumi snippets: `aws.get_region()` returns a region result directly, rather than an Output that should be passed to `.apply()`.

Use:

```python
region = aws.get_region().name
```

Then define service names using ordinary Python strings:

```python
service_name = f"com.amazonaws.{region}.secretsmanager"
```

For the endpoint loop:

```python
for service in interface_services:
    endpoint = aws.ec2.VpcEndpoint(
        f"{service}-endpoint",
        vpc_id=vpc_id,
        service_name=f"com.amazonaws.{region}.{service}",
        vpc_endpoint_type="Interface",
        subnet_ids=private_subnet_ids,
        security_group_ids=[endpoint_sg.id],
        private_dns_enabled=True,
    )
```

This is the correct approach for the synchronous Pulumi AWS region lookup.

### 17\. Final architecture reference

Let's summarize the private ECS/Fargate architecture.

![Accelerate Migration and Modernization with a Reusable Solution to Deploy Container Applications on AWS | AWS Partner Network (APN) Blog](https://images.openai.com/static-rsc-4/wS6JIqqWzwYcnxuuSjNJA0V7i6t9U9ceNDoupl5n09zMpWNhoJCbOwvrUlVW6EIXDDuH77V7i5ZzzdTyKGeMGevvy8xfDgfrM4smklSoCTSLju3Md9jJdIXoRyutPVxmWECr3lcbIjdiJahM0vlJ-RDYb2dEqczagb-EA_GbQhMMz9kgKnZi5hxtkGQ3Ka-Z?purpose=fullsize)

| Component                | Networking mechanism                    |
| ------------------------ | --------------------------------------- |
| ECS Fargate application  | Private subnet                          |
| ECR API                  | Interface Endpoint                      |
| ECR Docker Registry      | Interface Endpoint                      |
| ECR image layers         | S3 Gateway Endpoint                     |
| Application file storage | S3 Gateway Endpoint                     |
| Secrets Manager          | Interface Endpoint                      |
| CloudWatch Logs          | Interface Endpoint                      |
| DynamoDB                 | Gateway Endpoint                        |
| External APIs            | NAT Gateway or another egress mechanism |

### Key takeaways

* VPC Endpoints provide private connectivity to AWS services.

* Gateway Endpoints are designed for S3 and DynamoDB.

* Interface Endpoints use AWS PrivateLink and endpoint ENIs.

* Private DNS allows applications to use normal AWS service hostnames.

* Endpoint policies, IAM policies, security groups, and resource policies serve different security purposes.

* ECS/Fargate can access ECR, S3, Secrets Manager, and CloudWatch without a NAT Gateway when the required endpoints and permissions are configured.

* PrivateLink can also expose your own services privately to other AWS accounts.

### 18\. Official AWS documentation

These are useful references for deeper technical understanding:

* [AWS — Gateway Endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html?utm_source=chatgpt.com)

* [AWS — Creating Interface Endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html?utm_source=chatgpt.com)

* [AWS — Configuring Interface Endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/interface-endpoints.html?utm_source=chatgpt.com)

* [AWS — ECR VPC Endpoints](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html?utm_source=chatgpt.com)

* [AWS — ECS Interface Endpoints](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/vpc-endpoints.html?utm_source=chatgpt.com)

* [AWS — S3 Gateway Endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html?utm_source=chatgpt.com)

* [AWS — PrivateLink for S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/privatelink-interface-endpoints.html?utm_source=chatgpt.com)

* [AWS — ECS Networking Best Practices](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/networking-connecting-vpc.html?utm_source=chatgpt.com)

### What's next?

Module 6 — VPC Networking Between Networks

We will cover:

* VPC Peering and its limitations.

* Cross-account and cross-region VPC connectivity.

* AWS Transit Gateway and hub-and-spoke architectures.

* Transit Gateway route tables and attachments.

* Site-to-Site VPN.

* AWS Direct Connect.

* Hybrid connectivity between AWS and on-premises networks.

* Pulumi Python and AWS CLI implementations.

* Designing multi-VPC networking for production SaaS platforms.
