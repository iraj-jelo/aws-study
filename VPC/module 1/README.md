### AWS VPC — Beginner to Intermediate Guide

AWS Networking · Beginner–Intermediate · 8 Modules · AWS CLI, Boto3 and Pulumi Python

![AWS Global Load Balancing and High Availability Architecture | Daniel López Azaña Portfolio](https://images.openai.com/static-rsc-4/l0u84SbKT41qOucs-CagjhTIj4vK1mms2TkjpUPBnP5TBKLIEizCntbAyLJCwJUKl6CMhoc4HQREGq7N4Okr3KioSOmeeQvyPVD0CG74-DMv2vTPJ0uUGTj4LLTC3SUYBmV3vRx06YX_FSoBFw-0IrjJFfmHCMjrmah_OqrN1Rpa1zE5VzkrMKCDMZb-L8VE?purpose=fullsize)

### Introduction

Amazon Virtual Private Cloud (VPC) is one of the fundamental services in AWS. It allows you to create an isolated virtual network in which you deploy and manage AWS resources such as:

* EC2 instances

* ECS and EKS clusters

* RDS databases

* Lambda functions

* Application Load Balancers

* Internal application services

Understanding VPC is essential before moving into more advanced AWS topics such as ECS, EKS, load balancing, hybrid cloud, and multi-account architectures.

This guide progresses from fundamental networking concepts to intermediate AWS networking architectures. Examples use AWS CLI, Python/Boto3, and primarily Pulumi Python for infrastructure provisioning.

### Course structure

![Lab 5 - Introduction to Networking | Sysadmin DeCal](https://images.openai.com/static-rsc-4/mVQHIeDjHINmyGVp3G-ZZKZVb72mLdwdNHHTFPVTjDh3MfGe-EizZ8gXJ4C3JhpnrK2yITmPJxsW5mtFPLclUXOXczMBYZtcMyVMiDyEm_yyJj6FktkgHsiirRhhuUykyyZ1Ew9izGug831jgBT8WWWBam80mGK2Ve2zpMYuOLEmamcZ0tQgTc02Af_0ocyW?purpose=fullsize)

Module 1 — VPC Fundamentals

VPC, IP addressing, CIDR, subnets, Availability Zones.

![Webサーバー公開までをおさらいする - パブリッククラウドを ひとつひとつ分かりやすく](https://images.openai.com/static-rsc-4/9AzFQCwkB0aGi0jeorktcY4i-VV3hMQRIVJbLeAV3ZHjsv7jrm7E0P3TKUWyZvr4wGVdSJC6LHUD5Ltnr4JzqNmdIOZR4Ya5n7KD-rCgi2xS02ayoT7gHOBjlrfWRUBj68qU4mP49e3bg9FG0C5mAijSkfxDtlWx6wQth8d-I7GPenxLwtNffxsYTEzNK7nP?purpose=fullsize)

Module 2 — VPC Connectivity

Internet Gateway, route tables, public and private subnets, NAT Gateway.

![Cloud Computing — Amazon Web Services (AWS) | by Rushabh Dabhade | Medium](https://images.openai.com/static-rsc-4/bqhT9dXcuq__buu6BR7Q99YHbzI5yd7yICh-LuzRAY49XZgbVNYqK0kc-DyUrgnQH5lHhp9EwP-15YOkyXEHeQee2zSsbjQo14nVEnRMYPPSx_UAQZad-2oG9VFDKBsDzD2eUmP7TTlMeEEyFjdnqp4rJ3oe0B3T4NXqbeMtHqX9pTtl1rHfVCUMMsIU_tfo?purpose=fullsize)

Module 3 — VPC Security

Security Groups, Network ACLs, traffic filtering and security architecture.

![Additional considerations - Hybrid Cloud DNS Options for Amazon VPC](https://images.openai.com/static-rsc-4/X_rSRszOLrHYuwQNH7mkkDnNsPCsPpYg2mQyrc2uKEeawM4pPRJUqouL7pJpAe4HIrlKJgNxp2bYGsZ9QT42G3iEhRF9YlJHBJ8QCssfnvOfNKMpzdfu85ULElLFkG0aSyWXxYACiVFMl-vw6rm7yRUPFVtt-498EG01oAM1gKuKzdTEG6VG9wXEINAFJO3Y?purpose=fullsize)

Module 4 — VPC DNS and DHCP

DNS resolution, DHCP options, Route 53 Resolver and private DNS.

![AWS PrivateLink を使用して VPC をサービスに接続する - Amazon Virtual Private Cloud](https://images.openai.com/static-rsc-4/Q8B_b2dg-SwgF8V3LZegw6WADsTN-9s7Ffev8uavJPdpf-ZDX9ISuZAxa5PrDSnHnsmQySFGf_RjZCQPxJ53bQnRZWxdxLKy-wx31OxXPCS9ET3DOazGE4sn-0cnCWsgwuB2PdZiBPpkUQrWmaTHx67ZeAtvXic1KK0ojK56NLOQ-eAYaB2AINgZtxZ2Q4Kg?purpose=fullsize)

Module 5 — Private Connectivity

VPC Endpoints, Gateway Endpoints, Interface Endpoints and PrivateLink.

![Conectar sua VPC a outras redes - Amazon Virtual Private Cloud](https://images.openai.com/static-rsc-4/2VNAnOZ2mRX73VLtfN7LSBGsjRYx8Kqvz5bXjc7V_bqi6lhB0DLlT-WDNvE8Ew7QXUXkiTlhzyYkAiX5w3PocCcfcj6n674LVIRPDRs8TRPfeAmmSznwyePS5E8_U4atEfnxk66BXl3KDs5LbsaePzLOT84E9ECRFsBT1tN2toaAnCBeQr0gYcvnCiHP9SWP?purpose=fullsize)

Module 6 — VPC Networking Between Networks

VPC Peering, Transit Gateway, Site-to-Site VPN and Direct Connect.

![Visualize and gain insights into your VPC Flow logs with Amazon Managed Grafana | AWS Cloud Operations Blog](https://images.openai.com/static-rsc-4/s_JtbzJpJrPi5jp2ZzcWd6wxuJHnxLb082S3P2U73-WjmIEQX6GyWqF-juFACjqZYUhD_jf2JwDhD6fYnezj8szYmex_jP1rfkosWqfHuCBVau1d_dmINCg0YuNgzPoi8aAY5Zzmlen5hLb_zsW6f4N0lM8CwTl1_my70VbKaip4oag_328O2Vh4puUxCkUC?purpose=fullsize)

Module 7 — VPC Monitoring and Troubleshooting

VPC Flow Logs, Reachability Analyzer, Network Access Analyzer and connectivity debugging.

![Design Better Networks: Integrating Account and Network Layers in AWS Design | by Tyler Robertson | Medium](https://images.openai.com/static-rsc-4/m92u41aw2hy0ys_Hy5bMwLiYJcUPT1NG3zbrDdmhVCbubzTU-QsF9JhG7uZBENtMn0k0Hn3qLz_6yVYP3_2IPSCt-YSbcAC6qm_xJdtKwkBQoBYaiVEIL-07LaHd9reqhryqFYJ0NYrkPBdqjeYO-LVwIZ7wg7X1JgMnJV6bT9-js0tcmwnC6btUzO3NAMF0?purpose=fullsize)

Module 8 — Production VPC Architecture

Multi-AZ design, hub-and-spoke, multi-account networking, infrastructure automation and SaaS architecture.

### Module 1 — VPC Fundamentals

### 1\. What is a VPC?

A VPC is a logically isolated network inside an AWS Region.

When you create a VPC, you define its private IP address range using CIDR notation.

For example:

```text
VPC CIDR: 10.0.0.0/16
```

This gives you 65,536 IPv4 addresses in the network address space, although AWS reserves five addresses in every subnet.

A VPC belongs to one AWS Region, but its subnets belong to individual Availability Zones.

![Understanding Cloud’s Nervous System: A Clear Guide to VPCs, Subnets, CIDR & Beyond | by Aishwarya Venkat | Medium](https://images.openai.com/static-rsc-4/SZ56xPHEUT1d_a43A6JZ7SLuLLcjBlYwwcdB-tq5pgWtyP_sSsYyHH_bZMwRZZcXhzjdvptNd4ry3KB97WyzuwRBrWd1sUnf_h1kelyLgmfdfjarNtxQVKxVtXSDeH_1hC11ur_9sgTn-R2x-9OSgcOGrXZHA-1VPk6NPJvXFz_qBdqTwBGQxXDIFgCmFago?purpose=fullsize)

Important characteristics:

* A VPC is regional.

* A subnet belongs to one Availability Zone.

* A VPC can contain multiple subnets.

* Subnets can be public or private depending on their routing configuration.

* Resources inside a VPC communicate through AWS networking infrastructure.

### 2\. IP addressing and CIDR

Before working with VPC, understand CIDR (Classless Inter-Domain Routing).

CIDR represents an IP network using an IP address and prefix length.

For example:

```text
10.0.0.0/16
```

The `/16` indicates that the first 16 bits represent the network portion.

Some common CIDR ranges:

| CIDR        | Total addresses |
| ----------- | --------------- |
| 10.0.0.0/8  | 16,777,216      |
| 10.0.0.0/16 | 65,536          |
| 10.0.0.0/24 | 256             |
| 10.0.0.0/25 | 128             |
| 10.0.0.0/26 | 64              |

For an AWS IPv4 subnet, AWS reserves five addresses, so usable addresses are total addresses minus five.

For example, a `/24` subnet provides 251 usable IPv4 addresses.

### Example VPC address plan

Consider this network:

```text
VPC: 10.0.0.0/16

├── Availability Zone A
│   ├── Public subnet:  10.0.1.0/24
│   └── Private subnet: 10.0.11.0/24
│
└── Availability Zone B
    ├── Public subnet:  10.0.2.0/24
    └── Private subnet: 10.0.12.0/24
```

![AWS For Everyone - Part IV: Networking Services, VPC, CIDR, CloudFront and more!](https://images.openai.com/static-rsc-4/bF73hdWNtFvATD9U2QcbChgCyPwjupF3QLmpSnSg-oI6rKwgDxRI19jTBjiE5rMG784vMtHYJU493ZB4wm8yR3YBO_-EoOyLJRAU3XyUAHeGAo0KO6Jnr4ny36SQ_xJw--ramWlW29ZG4NTJB3BzMuNCe8tA1UrU0EkvE32X_35UhNkDvl2GQ5tim9f09ol5?purpose=fullsize)

This is a common starting point for production architectures.

Important: Plan CIDR ranges carefully. Overlapping CIDRs can prevent VPC Peering and complicate Transit Gateway and hybrid networking.

### 3\. Creating a VPC using AWS CLI

First, configure your AWS credentials:

```bash
aws configure --profile development
```

Create a VPC:

```bash
aws ec2 create-vpc \
  --cidr-block 10.0.0.0/16 \
  --tag-specifications \
  'ResourceType=vpc,Tags=[{Key=Name,Value=study-vpc}]' \
  --profile development
```

The response includes the VPC ID:

```json
{
    "Vpc": {
        "VpcId": "vpc-0123456789abcdef0",
        "CidrBlock": "10.0.0.0/16",
        "State": "pending"
    }
}
```

Enable DNS support:

```bash
aws ec2 modify-vpc-attribute \
  --vpc-id vpc-0123456789abcdef0 \
  --enable-dns-support \
  --profile development
```

Enable DNS hostnames:

```bash
aws ec2 modify-vpc-attribute \
  --vpc-id vpc-0123456789abcdef0 \
  --enable-dns-hostnames \
  --profile development
```

These settings are important when working with private DNS, EC2 hostnames, and VPC endpoints.

### 4\. Creating a subnet

Create a subnet inside your VPC:

```bash
aws ec2 create-subnet \
  --vpc-id vpc-0123456789abcdef0 \
  --cidr-block 10.0.1.0/24 \
  --availability-zone eu-central-1a \
  --profile development
```

Create another subnet:

```bash
aws ec2 create-subnet \
  --vpc-id vpc-0123456789abcdef0 \
  --cidr-block 10.0.11.0/24 \
  --availability-zone eu-central-1a \
  --profile development
```

For now, think of these as two isolated network segments. Their actual public/private behavior will depend on their route tables.

### 5\. Working with VPC using Boto3

Boto3 provides a Python interface to the AWS EC2 networking API.

```python
import boto3

session = boto3.Session(
    profile_name="development",
    region_name="eu-central-1",
)

ec2 = session.client("ec2")

# Create VPC
response = ec2.create_vpc(
    CidrBlock="10.0.0.0/16"
)

vpc_id = response["Vpc"]["VpcId"]

# Enable DNS
ec2.modify_vpc_attribute(
    VpcId=vpc_id,
    EnableDnsSupport={"Value": True},
)

ec2.modify_vpc_attribute(
    VpcId=vpc_id,
    EnableDnsHostnames={"Value": True},
)

# Create subnet
subnet = ec2.create_subnet(
    VpcId=vpc_id,
    CidrBlock="10.0.1.0/24",
    AvailabilityZone="eu-central-1a",
)

subnet_id = subnet["Subnet"]["SubnetId"]

print("VPC:", vpc_id)
print("Subnet:", subnet_id)
```

For larger networking environments, I recommend using Pulumi rather than managing every resource through individual API calls.

### 6\. Creating a VPC using Pulumi Python

Pulumi lets you describe your infrastructure using normal programming languages.

Create a project:

```bash
mkdir aws-vpc
cd aws-vpc

pulumi new aws-python
```

Install the AWS provider:

```bash
uv add pulumi pulumi-aws
```

Example `__main__.py`:

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

cidr = config.get("cidr") or "10.0.0.0/16"

vpc = aws.ec2.Vpc(
    "study-vpc",
    cidr_block=cidr,
    enable_dns_support=True,
    enable_dns_hostnames=True,
    tags={
        "Name": "study-vpc",
        "Environment": "development",
    },
)

public_subnet = aws.ec2.Subnet(
    "public-subnet",
    vpc_id=vpc.id,
    cidr_block="10.0.1.0/24",
    availability_zone="eu-central-1a",
    map_public_ip_on_launch=True,
    tags={"Name": "public-subnet"},
)

private_subnet = aws.ec2.Subnet(
    "private-subnet",
    vpc_id=vpc.id,
    cidr_block="10.0.11.0/24",
    availability_zone="eu-central-1a",
    tags={"Name": "private-subnet"},
)

pulumi.export("vpc_id", vpc.id)
pulumi.export("public_subnet_id", public_subnet.id)
pulumi.export("private_subnet_id", private_subnet.id)
```

Deploy:

```bash
pulumi config set aws:region eu-central-1

pulumi preview
pulumi up
```

Notice that this example creates a VPC and two subnets, but does not yet configure internet connectivity.

That is intentional: a subnet is not automatically public simply because it has `map_public_ip_on_launch=True`.

We will explore the actual routing configuration in Module 2.

### 7\. Useful AWS CLI commands

These commands are useful when inspecting an existing network.

| Command                             | Purpose                    |
| ----------------------------------- | -------------------------- |
| aws ec2 describe-vpcs               | List VPCs                  |
| aws ec2 describe-subnets            | List subnets               |
| aws ec2 describe-availability-zones | List Availability Zones    |
| aws ec2 describe-vpc-attribute      | Inspect VPC attributes     |
| aws ec2 describe-route-tables       | Inspect routing            |
| aws ec2 describe-network-interfaces | Inspect network interfaces |
| aws ec2 describe-security-groups    | Inspect security groups    |

For example:

```bash
aws ec2 describe-vpcs \
  --profile development \
  --region eu-central-1
```

### 8\. Important concepts to remember

| Concept           | Meaning                                              |
| ----------------- | ---------------------------------------------------- |
| VPC               | Isolated virtual network                             |
| CIDR              | IP address range                                     |
| Subnet            | Network segment within a VPC                         |
| Availability Zone | Independent infrastructure location within a Region  |
| Public subnet     | Subnet with a route to an Internet Gateway           |
| Private subnet    | Subnet without a direct route to an Internet Gateway |
| DNS support       | Enables DNS resolution in a VPC                      |
| DNS hostnames     | Enables DNS hostnames for supported resources        |

One particularly important distinction:

Public and private are routing properties, not inherent subnet types.

A subnet becomes public when its associated route table provides a route to an Internet Gateway. An instance also needs an appropriate public IP address and security permissions to communicate directly with the internet.

### Recommended architecture for the rest of the guide

We will gradually build toward this architecture:

![Simple, Secure, and Highly Available Web Server AWS Architecture | by Ajie Nofrizan | Medium](https://images.openai.com/static-rsc-4/-DhIvQIU_eikHqv7SuWkM3cntAsenqTkZtG-G_QpF7ZIPgFk_xWBadh9DJfdWccoRWVdPf5YaYPGVBWf8MgH0SJpwk0xAGqnKB_2o0GDsTsriJN-w-L7DQTdZEEAjSsZnNps0W4kyw5w9lleFcMdHY1g_HaWTV0DfGmlSVTQ9Hk-E1xkRKHZ7G01uxkiwRkC?purpose=fullsize)

| Component                   | Purpose                                              |
| --------------------------- | ---------------------------------------------------- |
| VPC                         | Main network                                         |
| Public subnets              | Internet-facing load balancers                       |
| Private application subnets | ECS, EC2, application workloads                      |
| Private database subnets    | RDS and internal databases                           |
| Internet Gateway            | Public internet connectivity                         |
| NAT Gateway                 | Outbound internet connectivity for private resources |
| Route tables                | Network traffic routing                              |
| Security Groups             | Stateful instance/resource firewall                  |
| Network ACLs                | Stateless subnet-level filtering                     |
| VPC Endpoints               | Private access to AWS services                       |

A note about costs: NAT Gateways, interface VPC endpoints, Transit Gateways, and data transfer can incur AWS charges. We will distinguish free/basic networking resources from potentially expensive components when discussing them.

### Learning recommendation

Since Pulumi is useful for repeatable infrastructure management, I recommend this division:

* AWS CLI: Understand individual AWS networking operations and troubleshoot resources.

* Boto3: Automate networking tasks using Python.

* Pulumi Python: Build and maintain complete VPC architectures as Infrastructure as Code.

For local learning, you can also experiment with LocalStack, but verify its current support for individual networking features before relying on it. Some VPC networking behavior requires real AWS infrastructure.

Next: Module 2 — VPC Connectivity: Internet Gateway, route tables, public/private subnets, NAT Gateway, and how packets actually travel through an AWS VPC.
