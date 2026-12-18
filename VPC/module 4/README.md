### Module 4 — VPC DNS and DHCP

AWS Networking · Beginner–Intermediate · DNS Architecture, Route 53, DHCP, Private DNS and Hybrid DNS

![Inbound + Outbound Resolver Endpoints on AWS: A Practical Guide | by Jayantgulati | Medium](https://images.openai.com/static-rsc-4/dI5SLTTfLIx2QGFySUgv3h9_yOpo342tKz6gtmuJQd31SxL_U_TLYIK3CvYGDLbynfJQFSNTaw87XxABWL6ryQqyUVM6r4x4tNOw67ahD8_-N4sbWO9nT8Z-ZJR9U39HvLu-5ICtCEUIljAW5bU_gohRJPCPBxf7lFIsbbiSJPUUev6L6ebdvuxBOUhaNPRN?purpose=fullsize)

### 1\. Introduction

DNS (Domain Name System) is a fundamental component of almost every network architecture.

When an application communicates with another service using a domain name, DNS translates that name into an IP address.

For example:

```text
Application
    |
    | requests api.internal.example.com
    |
    v
DNS Resolver
    |
    | resolves domain name
    |
    v
10.0.11.25
    |
    v
Application connects to 10.0.11.25
```

In AWS, DNS is integrated deeply into VPC networking.

You will encounter DNS when working with:

* EC2 instances communicating with other EC2 instances.

* ECS services communicating through internal service names.

* EKS workloads communicating with Kubernetes services.

* RDS databases using DNS endpoints.

* Internal application load balancers.

* Private hosted zones.

* Hybrid environments connecting AWS to on-premises networks.

* AWS services accessed through VPC endpoints.

This module covers two closely related technologies:

| Technology | Responsibility                                                               |
| ---------- | ---------------------------------------------------------------------------- |
| DNS        | Resolves domain names into IP addresses and other records.                   |
| DHCP       | Provides network configuration to clients, including DNS server information. |

An important distinction: DHCP does not resolve domain names. It helps network clients discover which DNS resolver they should use.

### 2\. DNS fundamentals

Before exploring AWS DNS, let's establish some important concepts.

### 2.1 DNS records

DNS uses different record types to store information about domain names.

| Record | Purpose                               | Example                     |
| ------ | ------------------------------------- | --------------------------- |
| A      | Maps a name to an IPv4 address        | api.example.com → 10.0.1.10 |
| AAAA   | Maps a name to an IPv6 address        | IPv6 address                |
| CNAME  | Maps one name to another name         | www → example.com           |
| MX     | Defines mail servers                  | Mail routing                |
| TXT    | Stores arbitrary text information     | Domain verification         |
| NS     | Identifies authoritative name servers | DNS delegation              |
| PTR    | Reverse DNS lookup                    | IP → hostname               |
| SRV    | Defines service location and port     | Service discovery           |
| SOA    | Defines zone authority information    | Zone metadata               |

For example, an internal application might have:

```text
api.internal.example.com      A       10.0.11.25

database.internal.example.com A       10.0.12.50

monitor.internal.example.com  A       10.0.11.80
```

An application can use these names instead of hardcoding IP addresses.

This is especially useful when infrastructure changes frequently.

### 2.2 Recursive and authoritative DNS servers

Two DNS roles are important:

Recursive resolver

* Receives DNS queries from clients.

* Searches its cache.

* Performs additional DNS lookups when necessary.

* Returns the resolved answer to the client.

Authoritative DNS server

* Holds DNS records for a particular DNS zone.

* Provides authoritative answers for those records.

For example:

```text
Client
  |
  v
Recursive Resolver
  |
  v
Authoritative DNS Server
  |
  v
DNS Record
```

The recursive resolver does not necessarily own the DNS records. It obtains answers from authoritative servers and caches them.

### 2.3 DNS resolution inside a VPC

AWS provides an internal DNS resolver for every VPC.

This resolver is sometimes called the Amazon-provided DNS server or Route 53 Resolver.

It is available at:

```text
VPC network address + 2
```

For example:

```text
VPC CIDR: 10.0.0.0/16

DNS resolver: 10.0.0.2
```

For another VPC:

```text
VPC CIDR: 172.16.0.0/16

DNS resolver: 172.16.0.2
```

The resolver is automatically available inside the VPC.

You do not need to deploy a DNS server manually.

Important AWS DNS addresses

| Address         | Meaning                             |
| --------------- | ----------------------------------- |
| 10.0.0.1        | VPC network address + 1; VPC router |
| 10.0.0.2        | Amazon-provided DNS resolver        |
| 169.254.169.253 | Link-local address of Amazon DNS    |
| fd00:ec2::253   | Amazon DNS IPv6 address             |

These are examples of the standard IPv4 and IPv6 resolver addresses; the IPv4 VPC+2 address depends on your actual VPC CIDR.

AWS also reserves the VPC network address, VPC+1, VPC+2, VPC+3, and the final IPv4 address in each subnet.

Important: The VPC+2 resolver is not an ordinary EC2 instance. You cannot SSH into it, manage its operating system, or attach a security group to it.

### 3\. DNS resolution and DNS hostnames in VPC

AWS provides two important VPC attributes:

* `enableDnsSupport`

* `enableDnsHostnames`

They are related but serve different purposes.

### 3.1 enableDnsSupport

Controls whether DNS resolution is supported through the Amazon-provided DNS resolver.

When enabled:

* EC2 instances can resolve supported AWS DNS names.

* Instances can resolve records in associated Route 53 private hosted zones.

* Instances can use the Amazon-provided DNS resolver.

When disabled, Amazon-provided DNS resolution is unavailable.

### 3.2 enableDnsHostnames

Controls whether instances with public IP addresses receive public DNS hostnames and enables the relevant DNS hostname functionality.

For typical VPC architectures using public and private DNS, enable both attributes.

| DNS support | DNS hostnames | Result                                                           |
| ----------- | ------------- | ---------------------------------------------------------------- |
| Disabled    | Disabled      | DNS resolution disabled                                          |
| Enabled     | Disabled      | Resolver available; public DNS hostname functionality restricted |
| Enabled     | Enabled       | Normal DNS functionality                                         |
| Disabled    | Enabled       | Not a valid combination for enabling DNS hostname functionality  |

### 3.3 AWS CLI implementation

Inspect the current configuration:

```bash
aws ec2 describe-vpc-attribute \
  --vpc-id vpc-0123456789abcdef0 \
  --attribute enableDnsSupport

aws ec2 describe-vpc-attribute \
  --vpc-id vpc-0123456789abcdef0 \
  --attribute enableDnsHostnames
```

Enable DNS support:

```bash
aws ec2 modify-vpc-attribute \
  --vpc-id vpc-0123456789abcdef0 \
  --enable-dns-support
```

Enable DNS hostnames:

```bash
aws ec2 modify-vpc-attribute \
  --vpc-id vpc-0123456789abcdef0 \
  --enable-dns-hostnames
```

### 3.4 Boto3 implementation

```python
import boto3

ec2 = boto3.client(
    "ec2",
    region_name="eu-central-1",
)

vpc_id = "vpc-0123456789abcdef0"

# Enable DNS support
ec2.modify_vpc_attribute(
    VpcId=vpc_id,
    EnableDnsSupport={"Value": True},
)

# Enable DNS hostnames
ec2.modify_vpc_attribute(
    VpcId=vpc_id,
    EnableDnsHostnames={"Value": True},
)

# Inspect DNS configuration
for attribute in [
    "enableDnsSupport",
    "enableDnsHostnames",
]:
    result = ec2.describe_vpc_attribute(
        VpcId=vpc_id,
        Attribute=attribute,
    )

    print(attribute, result)
```

### 3.5 Pulumi Python implementation

```python
import pulumi
import pulumi_aws as aws

vpc = aws.ec2.Vpc(
    "application-vpc",
    cidr_block="10.0.0.0/16",

    enable_dns_support=True,
    enable_dns_hostnames=True,

    tags={
        "Name": "application-vpc",
        "Environment": "development",
    },
)

pulumi.export("vpc_id", vpc.id)
```

These attributes are particularly important when using Route 53 private hosted zones and private DNS for VPC endpoints.

### 4\. DHCP Option Sets

### 4.1 What is DHCP?

DHCP stands for Dynamic Host Configuration Protocol.

It allows network devices to receive network configuration automatically instead of requiring administrators to configure every parameter manually.

In AWS, EC2 instances use DHCP to obtain network configuration.

A DHCP server can provide:

* Domain name.

* DNS server addresses.

* NTP (Network Time Protocol) servers.

* NetBIOS name servers.

* NetBIOS node type.

AWS provides a default DHCP option set for every VPC.

![DHCP Là Gì? Tìm Hiểu Cách Hoạt Động Và Vai Trò Quan Trọng Trong Mạng Máy Tính - Tài Liệu - VPS Toàn Cầu - Tốc Độ Cao - Hiệu Năng Mạnh Mẽ - Giá Rẻ](https://images.openai.com/static-rsc-4/w6ThYE0mePE4EeyhUw2__C58QCi_if3J607lbzcorrtIlW-z_nFC36NsZoMW3RUao-V22hdw-aK8PJDKxkOJ9AEKJQ6afB8MStNJKVqLk_iXMBVwdJ0GQe8BJnYtl7Tvv-KaypYa_zdcpRquXFlRYd-M8RGaW2Or6J3S-hkGqQ9Io1EkQBpCo9ZM-IERd5eG?purpose=fullsize)

A simplified DHCP process:

* An instance requests network configuration.

* The DHCP server provides an available configuration.

* The instance receives its network settings.

* The instance uses the provided DNS server and other configuration values.

### 4.2 AWS DHCP Option Set

A DHCP option set controls the network configuration supplied to instances in a VPC.

Consider this example:

```text
VPC: 10.0.0.0/16

DHCP Option Set:
    domain-name: internal.example.com

    domain-name-servers:
        AmazonProvidedDNS

    ntp-servers:
        Amazon Time Sync Service
```

The `AmazonProvidedDNS` setting tells instances to use the Amazon DNS resolver.

Alternatively, you can configure custom DNS servers.

For example:

```text
Domain name: internal.example.com

DNS servers:
    10.100.0.10
    10.100.0.11
```

These addresses might represent internal DNS servers running on EC2 or on-premises infrastructure.

### Important DHCP characteristics

* A VPC can be associated with only one DHCP option set at a time.

* One DHCP option set can be associated with multiple VPCs.

* You cannot modify an existing DHCP option set.

* To change its configuration, create another option set and associate it with the VPC.

* Instances generally obtain updated DHCP configuration through lease renewal or network configuration refresh; changing the option set does not guarantee immediate application to every running instance.

Amazon Virtual Private Cloud +1

### 4.3 Creating a DHCP Option Set using AWS CLI

Create a custom DHCP option set:

```bash
aws ec2 create-dhcp-options \
  --dhcp-configurations \
    "Key=domain-name,Values=internal.example.com" \
    "Key=domain-name-servers,Values=AmazonProvidedDNS" \
    "Key=ntp-servers,Values=169.254.169.123" \
  --tag-specifications \
    'ResourceType=dhcp-options,Tags=[{Key=Name,Value=internal-dhcp}]' \
  --region eu-central-1
```

The example uses the Amazon Time Sync Service IPv4 endpoint as the NTP server.

The response contains a DHCP option set ID:

```json
{
    "DhcpOptions": {
        "DhcpOptionsId": "dopt-0123456789abcdef0"
    }
}
```

Associate it with your VPC:

```bash
aws ec2 associate-dhcp-options \
  --dhcp-options-id dopt-0123456789abcdef0 \
  --vpc-id vpc-0123456789abcdef0 \
  --region eu-central-1
```

Inspect DHCP option sets:

```bash
aws ec2 describe-dhcp-options \
  --region eu-central-1
```

Inspect your VPC association:

```bash
aws ec2 describe-vpcs \
  --vpc-ids vpc-0123456789abcdef0 \
  --query 'Vpcs[0].DhcpOptionsId'
```

### 4.4 Boto3 implementation

```python
import boto3

ec2 = boto3.client(
    "ec2",
    region_name="eu-central-1",
)

# Create DHCP options
response = ec2.create_dhcp_options(
    DhcpConfigurations=[
        {
            "Key": "domain-name",
            "Values": ["internal.example.com"],
        },
        {
            "Key": "domain-name-servers",
            "Values": ["AmazonProvidedDNS"],
        },
        {
            "Key": "ntp-servers",
            "Values": ["169.254.169.123"],
        },
    ],
    TagSpecifications=[
        {
            "ResourceType": "dhcp-options",
            "Tags": [
                {
                    "Key": "Name",
                    "Value": "internal-dhcp",
                }
            ],
        }
    ],
)

dhcp_options_id = response["DhcpOptions"]["DhcpOptionsId"]

# Associate with VPC
ec2.associate_dhcp_options(
    DhcpOptionsId=dhcp_options_id,
    VpcId="vpc-0123456789abcdef0",
)

print("DHCP options:", dhcp_options_id)
```

### 4.5 Pulumi Python implementation

Pulumi provides the `aws.ec2.VpcDhcpOptions` resource.

```python
import pulumi
import pulumi_aws as aws

vpc = aws.ec2.Vpc(
    "application-vpc",
    cidr_block="10.0.0.0/16",
    enable_dns_support=True,
    enable_dns_hostnames=True,
)

dhcp_options = aws.ec2.VpcDhcpOptions(
    "application-dhcp",
    domain_name="internal.example.com",
    domain_name_servers=["AmazonProvidedDNS"],
    ntp_servers=["169.254.169.123"],
    tags={
        "Name": "application-dhcp",
    },
)

dhcp_association = aws.ec2.VpcDhcpOptionsAssociation(
    "application-dhcp-association",
    vpc_id=vpc.id,
    dhcp_options_id=dhcp_options.id,
)

pulumi.export("dhcp_options_id", dhcp_options.id)
```

### When should you use custom DHCP options?

Typical use cases include:

| Scenario                        | Configuration                            |
| ------------------------------- | ---------------------------------------- |
| Default AWS networking          | AmazonProvidedDNS                        |
| Corporate DNS                   | Custom internal DNS servers              |
| Active Directory                | Domain-specific DNS servers              |
| Hybrid cloud                    | Internal DNS with conditional forwarding |
| Centralized time infrastructure | Custom NTP servers                       |

Recommendation: Keep `AmazonProvidedDNS` unless you have a clear requirement for custom DNS infrastructure. Custom DNS servers introduce additional availability, routing, and forwarding responsibilities.

### 5\. Route 53 Private Hosted Zones

### 5.1 What is Amazon Route 53?

![Amazon Data Firehose | AWS News Blog](https://images.openai.com/static-rsc-4/-jXqbMk7TU3BZbLfL6RxpmxeVLOarCuNNHkU-QfTL7XuRC4083y9qfJ4f9cdpuIm_wVuVV37Gy37oOJbQ3p4sim-UwgRrT_q8LnS7hv8w4O8WP7hGvPS5BvUNRqhutLnw_dFuoKkN4i7jr7thKQypFncFJSiUtgZjD9U5WoYi9WadBYrDdUghx6lR9IgiALO?purpose=fullsize)

Amazon Route 53

AWS managed DNS, domain registration and traffic routing service.

[Official website](https://aws.amazon.com/route53/?utm_source=chatgpt.com)

Route 53 provides several DNS capabilities:

* Public hosted zones.

* Private hosted zones.

* DNS health checks.

* DNS routing policies.

* Domain registration.

* Resolver endpoints and forwarding rules.

For this module, we focus on private hosted zones.

### 5.2 Public vs private hosted zones

A hosted zone is a container for DNS records.

There are two important types.

![Routing Policies - AWS SA Professional](https://images.openai.com/static-rsc-4/g3xOchyc6ux5tji49oh-KwNnb2_rB4LVsZc_9a6lkJQ1TNry2Dumnijh2BJWPO5SHFFfg4wBLTZzQp7w-YgC0TSUivWzXayP8QaZbT__sePUQh4yJQKv8JrvWWNGZPv-newDD5BNz1131kGegdfyVtOAWI4OXyjyiXTN9eKh3_DRBzvbRGQiUIV42seHDvAd?purpose=fullsize)

Public hosted zone

Contains DNS records publicly resolvable through the internet.

![Route 53 Private Hosted Zone and DNS resolution within VPC | by Sourav Karmakar | Medium](https://images.openai.com/static-rsc-4/bxgsmUjyIyI_LD_FIcYcKYWe6P8GjAhc5D43aEqf6rZc11kx8Xtgk3BndRZaIap3eusjMRzvNd30_QklRrCdTnK6skLjFiyOqIK5DfoaZo8e-llDdMFETluZhOXPF3v1yb_ShRR1TUDDzuDDQ3hPjtYiqb9rC-3C0_rEUI7TubolcpU-QUqU3JUP_MsTn3hd?purpose=fullsize)

Private hosted zone

Contains DNS records resolvable through associated VPCs using VPC Resolver.

Example public records:

```text
example.com
    www.example.com
    api.example.com
    mail.example.com
```

Example private records:

```text
internal.example.com
    api.internal.example.com
    database.internal.example.com
    redis.internal.example.com
```

Private hosted zones do not publish their records to the public DNS system.

### 5.3 Private hosted zone architecture

Imagine that you have three application components:

```text
Frontend
    |
    v
api.internal.example.com
    |
    v
Application Service
    |
    v
database.internal.example.com
    |
    v
RDS Database
```

Instead of hardcoding IP addresses, applications use stable DNS names.

![\[AWS\] 7. AWS Route 53, DNS (Domain Name System), Routing Policies - DEV Community](https://images.openai.com/static-rsc-4/h-2-zQUMp_EYxdWNYsmNFe2UCtDfu54EovoAOCjaGErvCR1b7d0fywRNGMShMKear7jVUUYMTTPLOJz1NTM8vQDVxEqBrZE_KEKuLnK0AUThmE4fi1y5wbynPDWFnYZp1l7kFz6K0nazFsNT9_isDP10eK_IOw4dPUMh4rsRzoridzkDnvmoWvlLc2omEgE-?purpose=fullsize)

Suppose your infrastructure has:

| Resource     | Private IP | DNS name                      |
| ------------ | ---------- | ----------------------------- |
| Internal ALB | 10.0.11.20 | api.internal.example.com      |
| RDS          | 10.0.12.30 | database.internal.example.com |
| Redis        | 10.0.12.40 | redis.internal.example.com    |

You create the corresponding DNS records in a private hosted zone.

An application can then connect using:

```python
DATABASE_URL = (
    "postgresql://app:password@"
    "database.internal.example.com:5432/app"
)
```

The application doesn't need to know the database's current IP address.

For production, use Secrets Manager or another secret-management system for credentials rather than embedding them in source code.

### 5.4 Creating a private hosted zone using AWS CLI

Create a hosted zone:

```bash
aws route53 create-hosted-zone \
  --name internal.example.com \
  --vpc VPCRegion=eu-central-1,VPCId=vpc-0123456789abcdef0 \
  --hosted-zone-config PrivateZone=true \
  --caller-reference "internal-zone-001"
```

The response contains a hosted zone ID.

Create an A record:

```bash
aws route53 change-resource-record-sets \
  --hosted-zone-id Z0123456789ABCDE \
  --change-batch '{
    "Changes": [
      {
        "Action": "UPSERT",
        "ResourceRecordSet": {
          "Name": "api.internal.example.com",
          "Type": "A",
          "TTL": 60,
          "ResourceRecords": [
            {
              "Value": "10.0.11.20"
            }
          ]
        }
      }
    ]
  }'
```

Create a database record:

```bash
aws route53 change-resource-record-sets \
  --hosted-zone-id Z0123456789ABCDE \
  --change-batch '{
    "Changes": [
      {
        "Action": "UPSERT",
        "ResourceRecordSet": {
          "Name": "database.internal.example.com",
          "Type": "A",
          "TTL": 60,
          "ResourceRecords": [
            {
              "Value": "10.0.12.30"
            }
          ]
        }
      }
    ]
  }'
```

Inspect records:

```bash
aws route53 list-resource-record-sets \
  --hosted-zone-id Z0123456789ABCDE
```

### Associating another VPC

A private hosted zone can be associated with multiple VPCs.

For example:

```text
Private Hosted Zone:
internal.example.com

       |
       +--------------------+
       |                    |
       v                    v
   VPC-A                  VPC-B
  10.0.0.0/16          172.16.0.0/16
       |                    |
       v                    v
   EC2/ECS               EC2/ECS
```

Both VPCs can resolve records in the same private hosted zone.

Associate another VPC:

```bash
aws route53 associate-vpc-with-hosted-zone \
  --hosted-zone-id Z0123456789ABCDE \
  --vpc VPCRegion=eu-central-1,VPCId=vpc-0abcdef1234567890 \
  --comment "Associate application VPC"
```

For cross-account associations, the hosted-zone owner must first authorize the association, and the VPC owner must complete it.

Amazon Virtual Private Cloud +1

### 5.5 Boto3 implementation

Route 53 uses a separate Boto3 client from EC2.

```python
import boto3
import uuid

route53 = boto3.client("route53")

# Create private hosted zone
response = route53.create_hosted_zone(
    Name="internal.example.com",
    VPC={
        "VPCRegion": "eu-central-1",
        "VPCId": "vpc-0123456789abcdef0",
    },
    CallerReference=str(uuid.uuid4()),
    HostedZoneConfig={
        "PrivateZone": True,
    },
)

zone_id = response["HostedZone"]["Id"].split("/")[-1]

# Create DNS record
route53.change_resource_record_sets(
    HostedZoneId=zone_id,
    ChangeBatch={
        "Changes": [
            {
                "Action": "UPSERT",
                "ResourceRecordSet": {
                    "Name": "api.internal.example.com",
                    "Type": "A",
                    "TTL": 60,
                    "ResourceRecords": [
                        {"Value": "10.0.11.20"}
                    ],
                },
            }
        ]
    },
)

print("Hosted zone:", zone_id)
```

### 5.6 Pulumi Python implementation

Pulumi provides resources for:

* `aws.route53.Zone`

* `aws.route53.Record`

* `aws.route53.ZoneAssociation`

Example:

```python

import pulumi
import pulumi_aws as aws

vpc = aws.ec2.Vpc(
    "application-vpc",
    cidr_block="10.0.0.0/16",
    enable_dns_support=True,
    enable_dns_hostnames=True,
)

# Private hosted zone
private_zone = aws.route53.Zone(
    "internal-zone",
    name="internal.example.com",
    vpcs=[
        {
            "vpc_id": vpc.id,
            "vpc_region": "eu-central-1",
        }
    ],
    comment="Internal application DNS",
)

# Internal application record
api_record = aws.route53.Record(
    "api-record",
    zone_id=private_zone.zone_id,
    name="api.internal.example.com",
    type="A",
    ttl=60,
    records=["10.0.11.20"],
)

# Database record
database_record = aws.route53.Record(
    "database-record",
    zone_id=private_zone.zone_id,
    name="database.internal.example.com",
    type="A",
    ttl=60,
    records=["10.0.12.30"],
)

pulumi.export("private_zone_id", private_zone.zone_id)
pulumi.export("api_dns", api_record.fqdn)
pulumi.export("database_dns", database_record.fqdn)
```

For another VPC in the same Region:

```python
another_vpc = aws.ec2.Vpc(
    "another-vpc",
    cidr_block="172.16.0.0/16",
    enable_dns_support=True,
    enable_dns_hostnames=True,
)

association = aws.route53.ZoneAssociation(
    "another-vpc-zone-association",
    zone_id=private_zone.zone_id,
    vpc_id=another_vpc.id,
    vpc_region="eu-central-1",
)
```

The associated VPC must have DNS support and DNS hostnames enabled for private hosted zone resolution.

### 6\. Route 53 Resolver — Inbound and Outbound Endpoints

This is one of the most important topics when building hybrid cloud architectures.

### 6.1 What is Route 53 Resolver?

Route 53 Resolver is the DNS resolution service integrated into VPC.

It resolves:

* Public DNS records.

* AWS-provided private DNS names.

* Private hosted zone records.

* DNS queries forwarded through Resolver rules.

By default, it is available inside every VPC.

However, what happens when you need DNS resolution between AWS and an external network?

For example:

* An AWS application needs to resolve an on-premises Active Directory server.

* An office computer needs to resolve an internal AWS application.

* Two corporate networks use different DNS servers.

* Multiple VPCs need centralized DNS management.

This is where Resolver endpoints become useful.

### 6.2 Inbound Resolver Endpoint

On-premises → AWS

An inbound endpoint allows DNS queries from an external network to enter AWS DNS resolution.

Example:

```text
On-premises network
        |
        v
On-premises DNS Server
        |
        | DNS query:
        | api.internal.example.com
        |
        v
VPN / Direct Connect
        |
        v
Route 53 Inbound Endpoint
        |
        v
Amazon VPC Resolver
        |
        v
Private Hosted Zone
        |
        v
10.0.11.20
```

Imagine your company has:

```text
On-premises network: 192.168.0.0/16

AWS VPC: 10.0.0.0/16

Internal domain:
internal.example.com
```

An employee on the corporate network wants to access:

```text
api.internal.example.com
```

The corporate DNS server forwards the query to the inbound Resolver endpoint.

The inbound endpoint forwards it to the VPC Resolver, which resolves the private hosted zone record.

The DNS response returns to the corporate DNS server and then to the employee.

Use inbound endpoints when external DNS clients need to resolve names hosted in AWS.

### 6.3 Outbound Resolver Endpoint

AWS → On-premises

An outbound endpoint allows DNS queries originating inside AWS to be forwarded to an external DNS server.

Example:

```text
AWS EC2 Instance
       |
       v
Amazon VPC Resolver
       |
       | Query:
       | ad.company.local
       |
       v
Resolver Rule
       |
       v
Outbound Endpoint
       |
       v
VPN / Direct Connect
       |
       v
Corporate DNS Server
       |
       v
192.168.10.20
```

Imagine your company has Active Directory:

```text
Domain:
company.local

Domain Controller:
192.168.10.10

DNS Server:
192.168.10.10
```

An application in AWS needs to resolve:

```text
ldap.company.local
```

You create an outbound Resolver endpoint and a forwarding rule for:

```text
company.local
```

The VPC Resolver forwards matching queries to `192.168.10.10`.

Use outbound endpoints when AWS resources need to resolve DNS names hosted outside AWS.

### 6.4 Inbound vs outbound comparison

| Feature                        | Inbound                             | Outbound                           |
| ------------------------------ | ----------------------------------- | ---------------------------------- |
| Query direction                | External → AWS                      | AWS → External                     |
| Endpoint receives queries from | External DNS servers                | VPC Resolver                       |
| Endpoint forwards queries to   | VPC Resolver                        | External DNS servers               |
| Common use case                | Resolve AWS private DNS from office | Resolve corporate domains from AWS |
| Requires DNS forwarding rules  | On external DNS                     | In AWS Resolver                    |
| Security group                 | Allow inbound TCP/UDP 53            | Allow outbound TCP/UDP 53          |

![Hybrid DNS resolution using Route 53 Endpoints |
    tecRacer Amazon AWS Blog](https://images.openai.com/static-rsc-4/OIVs7F1qVg4EkooEIO1Lwspp4UTYIfhVLSE8-KDLfr96gu4t9zy14iXkH_mwbWtnW4pH1_rjyME1NsqWPVckNbDjewgCTy0aXROOGm_7DjX7EOh1LOtxDQQohGaHHyPJAC2s3t5dWuwyZVgDgjZTg1k2yCftWc26qVCgasZpzsK-PxhOf3u2ixSlvhZj2SWI?purpose=fullsize)

### 6.5 Important endpoint architecture considerations

Resolver endpoints create elastic network interfaces in your VPC.

Each endpoint requires at least two IP addresses in different Availability Zones.

For example:

```text
VPC: 10.0.0.0/16

Inbound Endpoint
    |
    +-- AZ-A: 10.0.1.10
    |
    +-- AZ-B: 10.0.2.10

Outbound Endpoint
    |
    +-- AZ-A: 10.0.1.20
    |
    +-- AZ-B: 10.0.2.20
```

These addresses are private addresses inside your VPC.

AWS recommends deploying endpoints across different Availability Zones for availability.

Amazon Route 53 +2

### 6.6 Security Groups for Resolver endpoints

Resolver endpoints use security groups to control DNS traffic.

For an inbound endpoint, allow DNS queries from your corporate network:

```text
Inbound:
    Protocol: UDP
    Port: 53
    Source: 192.168.0.0/16

Inbound:
    Protocol: TCP
    Port: 53
    Source: 192.168.0.0/16
```

For an outbound endpoint:

```text
Outbound:
    Protocol: UDP
    Port: 53
    Destination: 192.168.0.0/16

Outbound:
    Protocol: TCP
    Port: 53
    Destination: 192.168.0.0/16
```

Remember that DNS uses UDP for most queries, but TCP is also required for larger responses and other DNS operations.

The security groups on the corporate DNS servers and the intervening network firewalls must also permit the traffic.

### 7\. DNS Forwarding Rules

Creating an outbound endpoint is not sufficient.

You also need Resolver rules to tell AWS which queries should be forwarded.

### 7.1 What is a forwarding rule?

A forwarding rule associates a domain suffix with one or more DNS server IP addresses.

Example:

```text
Domain: company.local

Forward queries to:
    192.168.10.10
    192.168.10.11
```

When an EC2 instance queries:

```text
ldap.company.local
```

The VPC Resolver identifies the matching rule and forwards the query through the outbound endpoint.

A different domain might use another rule:

```text
Domain: partner.example.net

Forward queries to:
    192.168.20.10
```

### 7.2 Forwarding rule types

Route 53 Resolver supports several rule types.

| Rule type | Purpose                                                                                   |
| --------- | ----------------------------------------------------------------------------------------- |
| FORWARD   | Forward matching queries to specified DNS servers                                         |
| SYSTEM    | Override forwarding behavior and use the standard Resolver behavior                       |
| DELEGATE  | Delegate DNS resolution to another DNS authority using supported delegation functionality |

For beginner architectures, concentrate on `FORWARD` and `SYSTEM`.

A more specific matching domain rule takes precedence over a less specific matching rule.

For example:

```text
Rule 1:
example.com → DNS Server A

Rule 2:
dev.example.com → DNS Server B
```

Queries for `dev.example.com` use Rule 2.

### 7.3 Creating an outbound endpoint using AWS CLI

First, create a security group:

```bash
aws ec2 create-security-group \
  --group-name resolver-outbound-sg \
  --description "Route 53 outbound endpoint security group" \
  --vpc-id vpc-0123456789abcdef0 \
  --region eu-central-1
```

Allow outbound DNS:

```bash
aws ec2 authorize-security-group-egress \
  --group-id sg-0123456789abcdef0 \
  --ip-permissions '[
    {
      "IpProtocol": "udp",
      "FromPort": 53,
      "ToPort": 53,
      "IpRanges": [
        {"CidrIp": "192.168.0.0/16"}
      ]
    },
    {
      "IpProtocol": "tcp",
      "FromPort": 53,
      "ToPort": 53,
      "IpRanges": [
        {"CidrIp": "192.168.0.0/16"}
      ]
    }
  ]'
```

Create the outbound endpoint:

```bash
aws route53resolver create-resolver-endpoint \
  --creator-request-id "outbound-dns-001" \
  --name "corporate-outbound" \
  --direction OUTBOUND \
  --security-group-ids sg-0123456789abcdef0 \
  --ip-addresses \
    SubnetId=subnet-aaa11111111111111,Ip=10.0.1.20 \
    SubnetId=subnet-bbb22222222222222,Ip=10.0.2.20 \
  --region eu-central-1
```

The endpoint must be created in subnets belonging to the same VPC.

The example assumes that those subnets belong to different Availability Zones and that the chosen IP addresses are available.

### 7.4 Create a forwarding rule

```bash
aws route53resolver create-resolver-rule \
  --creator-request-id "corporate-forward-001" \
  --name "company-local-forward" \
  --rule-type FORWARD \
  --domain-name company.local \
  --resolver-endpoint-id rslvr-out-0123456789abcdef0 \
  --target-ips \
    Ip=192.168.10.10,Port=53 \
    Ip=192.168.10.11,Port=53 \
  --region eu-central-1
```

Associate the rule with your VPC:

```bash
aws route53resolver associate-resolver-rule \
  --resolver-rule-id rslvr-rr-0123456789abcdef0 \
  --vpc-id vpc-0123456789abcdef0 \
  --name "corporate-dns-association" \
  --region eu-central-1
```

Now, queries for `company.local` originating from that VPC can be forwarded to your corporate DNS servers.

### 7.5 Boto3 implementation

```python
import boto3
import uuid

resolver = boto3.client(
    "route53resolver",
    region_name="eu-central-1",
)

# Create outbound endpoint
endpoint = resolver.create_resolver_endpoint(
    CreatorRequestId=str(uuid.uuid4()),
    Name="corporate-outbound",
    Direction="OUTBOUND",
    SecurityGroupIds=[
        "sg-0123456789abcdef0"
    ],
    IpAddresses=[
        {
            "SubnetId": "subnet-aaa11111111111111",
            "Ip": "10.0.1.20",
        },
        {
            "SubnetId": "subnet-bbb22222222222222",
            "Ip": "10.0.2.20",
        },
    ],
)

endpoint_id = endpoint["ResolverEndpoint"]["Id"]

# Create forwarding rule
rule = resolver.create_resolver_rule(
    CreatorRequestId=str(uuid.uuid4()),
    Name="company-local-forward",
    RuleType="FORWARD",
    DomainName="company.local",
    ResolverEndpointId=endpoint_id,
    TargetIps=[
        {
            "Ip": "192.168.10.10",
            "Port": 53,
        },
        {
            "Ip": "192.168.10.11",
            "Port": 53,
        },
    ],
)

rule_id = rule["ResolverRule"]["Id"]

# Associate rule with VPC
resolver.associate_resolver_rule(
    ResolverRuleId=rule_id,
    VPCId="vpc-0123456789abcdef0",
    Name="corporate-dns-association",
)

print("Endpoint:", endpoint_id)
print("Rule:", rule_id)
```

In production automation, wait for the endpoint and rule to reach their operational states before depending on them.

### 8\. DNS Forwarding Between AWS and On-Premises Networks

Now let's combine inbound and outbound endpoints.

This is a common enterprise hybrid DNS architecture.

### 8.1 Complete hybrid DNS architecture

Imagine the following infrastructure:

![Top 20 Amazon CloudFront Interview Questions and Answers (2025 Edition) | by Shivani Kumari @CloudDevOps Engineer | Medium](https://images.openai.com/static-rsc-4/tLzTs0pe2QbSCqHoWxV9OCBFfdxLsXbb6Qb1fRxV3XIh0e2vHFqL41uBO4zOf-pVxbKejrPNPjM7GVmdwNuFjl4bv1odXyvgfKsiMj70bOraj1UbTYNVpDfeI7U-SnIGE-IeE_TEpSrCwLfeXxAcWdYhlBSNEMSUg3tnfRRIgRWppyc2A3qYvheT5ylDpRvp?purpose=fullsize)

Network configuration:

| Component           | Network              |
| ------------------- | -------------------- |
| AWS VPC             | 10.0.0.0/16          |
| Corporate network   | 192.168.0.0/16       |
| AWS private DNS     | internal.example.com |
| Corporate DNS       | 192.168.10.10        |
| Corporate AD domain | company.local        |

There are two directions of DNS resolution.

Direction A: AWS resolves corporate DNS

```text
EC2
 |
 v
VPC Resolver
 |
 v
Outbound Endpoint
 |
 v
Corporate DNS
 |
 v
company.local
```

Direction B: Corporate network resolves AWS DNS

```text
Corporate Client
 |
 v
Corporate DNS
 |
 v
Inbound Endpoint
 |
 v
VPC Resolver
 |
 v
internal.example.com
```

### 8.2 Required components

| Component                          | Responsibility                                   |
| ---------------------------------- | ------------------------------------------------ |
| Site-to-Site VPN or Direct Connect | Network connectivity                             |
| Inbound endpoint                   | Allows external DNS queries into AWS             |
| Outbound endpoint                  | Allows AWS DNS queries to reach corporate DNS    |
| Forwarding rule                    | Defines which DNS queries are forwarded          |
| Private hosted zone                | Stores internal AWS DNS records                  |
| Security Groups                    | Permit DNS traffic                               |
| Route tables                       | Ensure endpoint and DNS server IPs are reachable |

Important: Resolver endpoints do not create network connectivity. You must already have an appropriate network path between AWS and the external DNS servers.

For on-premises connectivity, use VPN or Direct Connect. For another VPC, establish suitable connectivity and routing between the networks.

### 8.3 A critical DNS forwarding rule

Never configure on-premises DNS servers to forward private AWS DNS queries directly to:

```text
10.0.0.2
```

or another VPC's `VPC CIDR + 2` address.

AWS does not support forwarding private DNS queries to VPC+2 from external networks. Use the inbound Resolver endpoint instead.

This distinction is important because the VPC+2 resolver is intended for DNS clients inside the VPC.

Amazon Route 53 +2

### 9\. Private DNS for Internal Applications and AWS Services

DNS becomes particularly valuable when designing distributed applications.

Let's examine some common use cases.

### 9.1 Internal Application Load Balancer

Suppose you deploy an internal ALB:

```text
internal-api-alb
```

AWS provides an ALB DNS name similar to:

```text
internal-api-alb-123456.eu-central-1.elb.amazonaws.com
```

You can create a Route 53 private hosted zone record:

```text
api.internal.example.com
```

Instead of storing the ALB's DNS name in every application, clients use your custom internal name.

For an ALB, use an Alias record rather than a hardcoded IP address.

Example Pulumi:

```python
import pulumi
import pulumi_aws as aws

# Assume this ALB already exists.
alb = aws.lb.get_load_balancer(
    name="internal-api-alb"
)

zone = aws.route53.get_zone(
    name="internal.example.com",
    private_zone=True,
)

api_record = aws.route53.Record(
    "internal-api",
    zone_id=zone.zone_id,
    name="api.internal.example.com",
    type="A",
    aliases=[
        {
            "name": alb.dns_name,
            "zone_id": alb.zone_id,
            "evaluate_target_health": True,
        }
    ],
)
```

The advantage is that the ALB can change its underlying IP addresses without requiring DNS record updates.

### 9.2 Private DNS for Interface VPC Endpoints

AWS services can be accessed privately through VPC endpoints.

For example:

* Secrets Manager

* ECR API

* ECR Docker Registry

* CloudWatch Logs

* Systems Manager

* KMS

An interface endpoint creates elastic network interfaces inside your VPC.

With private DNS enabled, supported AWS service hostnames resolve to private endpoint IP addresses from within the VPC.

For example:

```text
secretsmanager.eu-central-1.amazonaws.com
```

Instead of resolving to a public service address, the hostname resolves to the private addresses associated with your interface endpoint.

![VPC Endpoints - AWS SA Professional](https://images.openai.com/static-rsc-4/9CxHTl2x7RAH8knM5TLrFH6a8t1DIFUZa1NUMF2h2UlsXby5zmeVOB5-z-9NZGgD8UESCOg98Wvz33OxudWF4BrZC4A8KCkW1Tz59A3HSbgEO8uCWQ5VB2eUg3jMt0wRMLLPrTjiv4blUIQFHA9ttNN9WmrrABqC7-HbCbLCKFhSoTOB2sokfhI6SaQYsfsu?purpose=fullsize)

Pulumi example:

```python
import pulumi_aws as aws

endpoint = aws.ec2.VpcEndpoint(
    "secretsmanager-endpoint",
    vpc_id="vpc-0123456789abcdef0",
    service_name=(
        "com.amazonaws.eu-central-1.secretsmanager"
    ),
    vpc_endpoint_type="Interface",
    subnet_ids=[
        "subnet-aaa11111111111111",
        "subnet-bbb22222222222222",
    ],
    security_group_ids=[
        "sg-0123456789abcdef0",
    ],
    private_dns_enabled=True,
)
```

The endpoint's security group must allow HTTPS (TCP 443) from the application workloads.

Important: Private DNS for interface endpoints requires both VPC DNS attributes to be enabled. It can also conflict with existing private hosted zones or custom DNS arrangements using the same service domain.

### 9.3 Private DNS for ECS services

Imagine you have an ECS application consisting of:

```text
Frontend
   |
   v
Backend API
   |
   v
Database
   |
   v
Redis
```

You could create DNS names such as:

```text
frontend.internal.example.com
api.internal.example.com
database.internal.example.com
redis.internal.example.com
```

There are several ways to implement service discovery:

| Solution                     | Description                                     |
| ---------------------------- | ----------------------------------------------- |
| Route 53 private hosted zone | Custom internal DNS records                     |
| AWS Cloud Map                | Managed service discovery                       |
| ECS Service Connect          | Simplifies ECS service-to-service connectivity  |
| Kubernetes DNS               | Native DNS discovery inside Kubernetes clusters |

For ECS applications, Cloud Map and ECS Service Connect are particularly useful when service instances change dynamically.

Do not use static A records pointing to ephemeral ECS task IP addresses unless you have an automated mechanism to keep the records updated.

### 9.4 Private DNS for RDS

RDS provides DNS endpoints automatically.

Example:

```text
database.cluster-abc123.eu-central-1.rds.amazonaws.com
```

Applications should use the RDS endpoint rather than hardcoding its IP address.

Why?

Because RDS may change the IP address associated with the endpoint during failover or maintenance.

You can also create a custom private Route 53 record pointing to the RDS endpoint using an appropriate DNS record configuration, such as a CNAME.

For example:

```text
database.internal.example.com
       |
       v
database.cluster-abc123.eu-central-1.rds.amazonaws.com
```

This gives your applications a consistent internal naming convention.

### 10\. Pulumi Python — Complete DNS Architecture

Let's bring the concepts together in a reusable Pulumi architecture.

The following example provisions:

* A VPC with DNS support.

* Two private subnets in different Availability Zones.

* A DHCP option set.

* A private hosted zone.

* An internal API DNS record.

* An outbound Resolver endpoint.

* A corporate DNS forwarding rule.

* An association between the forwarding rule and the VPC.

This is a simplified hybrid DNS infrastructure. It assumes that the corporate network is already reachable through an existing VPN or Direct Connect connection.

### 10.1 Architecture

![Résolution des requêtes DNS entre les VPC et votre réseau - Amazon Route 53](https://images.openai.com/static-rsc-4/zBL_TmN-16zGph_9CJCJYuqog-NlIJw4qRQ3YBK92pilHyBXzQyCEUxGpJcNyea6U7R-RWRqxyWBLlu92bYvMAD91HDGyhMxJjIQbbhPKVOcXHKfG8CUSNWm5Qtklxk3b6dmLleeO_nIqWpzDuj1TZ1pYSyeq184UOv2SFMUB6YUTUSKCws5SAB0CEtMwcaI?purpose=fullsize)

### 10.2 Pulumi implementation

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

region = config.get("region") or "eu-central-1"
corporate_dns = config.require("corporateDns")

# -------------------------------------------------
# VPC
# -------------------------------------------------

vpc = aws.ec2.Vpc(
    "dns-vpc",
    cidr_block="10.0.0.0/16",
    enable_dns_support=True,
    enable_dns_hostnames=True,
    tags={"Name": "dns-vpc"},
)

# -------------------------------------------------
# Availability Zones
# -------------------------------------------------

azs = aws.get_availability_zones(
    state="available",
)

# -------------------------------------------------
# Private subnets
# -------------------------------------------------

subnet_a = aws.ec2.Subnet(
    "dns-subnet-a",
    vpc_id=vpc.id,
    cidr_block="10.0.1.0/24",
    availability_zone=azs.names[0],
    tags={"Name": "dns-subnet-a"},
)

subnet_b = aws.ec2.Subnet(
    "dns-subnet-b",
    vpc_id=vpc.id,
    cidr_block="10.0.2.0/24",
    availability_zone=azs.names[1],
    tags={"Name": "dns-subnet-b"},
)

# -------------------------------------------------
# DHCP options
# -------------------------------------------------

dhcp_options = aws.ec2.VpcDhcpOptions(
    "dns-dhcp",
    domain_name="internal.example.com",
    domain_name_servers=["AmazonProvidedDNS"],
    tags={"Name": "dns-dhcp"},
)

dhcp_association = aws.ec2.VpcDhcpOptionsAssociation(
    "dns-dhcp-association",
    vpc_id=vpc.id,
    dhcp_options_id=dhcp_options.id,
)

# -------------------------------------------------
# Private hosted zone
# -------------------------------------------------

private_zone = aws.route53.Zone(
    "internal-zone",
    name="internal.example.com",
    vpcs=[{
        "vpc_id": vpc.id,
        "vpc_region": region,
    }],
)

api_record = aws.route53.Record(
    "internal-api",
    zone_id=private_zone.zone_id,
    name="api.internal.example.com",
    type="A",
    ttl=60,
    records=["10.0.1.100"],
)

# -------------------------------------------------
# Resolver endpoint security group
# -------------------------------------------------

resolver_sg = aws.ec2.SecurityGroup(
    "resolver-sg",
    vpc_id=vpc.id,
    description="Route 53 outbound resolver",
    egress=[
        {
            "protocol": "udp",
            "from_port": 53,
            "to_port": 53,
            "cidr_blocks": [corporate_dns],
            "description": "DNS UDP",
        },
        {
            "protocol": "tcp",
            "from_port": 53,
            "to_port": 53,
            "cidr_blocks": [corporate_dns],
            "description": "DNS TCP",
        },
    ],
)

# -------------------------------------------------
# Outbound Resolver endpoint
# -------------------------------------------------

outbound = aws.route53.ResolverEndpoint(
    "corporate-outbound",
    name="corporate-outbound",
    direction="OUTBOUND",
    security_group_ids=[resolver_sg.id],
    ip_addresses=[
        {"subnet_id": subnet_a.id},
        {"subnet_id": subnet_b.id},
    ],
)

# -------------------------------------------------
# Forwarding rule
# -------------------------------------------------

forward_rule = aws.route53.ResolverRule(
    "corporate-dns-rule",
    domain_name="company.local",
    rule_type="FORWARD",
    resolver_endpoint_id=outbound.id,
    target_ips=[
        {
            "ip": "192.168.10.10",
            "port": 53,
        },
        {
            "ip": "192.168.10.11",
            "port": 53,
        },
    ],
)

# -------------------------------------------------
# Associate forwarding rule with VPC
# -------------------------------------------------

rule_association = aws.route53.ResolverRuleAssociation(
    "corporate-rule-association",
    resolver_rule_id=forward_rule.id,
    vpc_id=vpc.id,
)

# -------------------------------------------------
# Exports
# -------------------------------------------------

pulumi.export("vpc_id", vpc.id)
pulumi.export("private_zone_id", private_zone.zone_id)
pulumi.export("api_dns", api_record.fqdn)
pulumi.export("resolver_endpoint_id", outbound.id)
pulumi.export("resolver_rule_id", forward_rule.id)
```

Configure the stack:

```bash
pulumi config set region eu-central-1

pulumi config set corporateDns 192.168.0.0/16

pulumi preview
pulumi up
```

A few production considerations:

* The subnet CIDRs must be reachable from the corporate DNS servers.

* The corporate DNS servers must permit incoming DNS traffic from the outbound endpoint IP addresses.

* The VPC must have routes to the corporate network.

* The corporate network must have return routes to the endpoint subnets.

* The outbound endpoint needs two IP addresses in separate Availability Zones.

* If you also need corporate clients to resolve AWS private DNS, create an inbound endpoint and configure conditional forwarding on the corporate DNS servers.

For a real production deployment, also provision the network connectivity, endpoint monitoring, and appropriate security group ingress and egress rules.

### 11\. DNS Troubleshooting

DNS problems can be particularly difficult to diagnose because an application might have perfectly valid network connectivity but still fail to resolve a hostname.

Consider:

```text
Application
    |
    v
DNS lookup
    |
    X
DNS resolution failed
```

The application never gets the destination IP address, so it cannot establish the connection.

### 11.1 Testing DNS resolution from Linux

Use `nslookup`:

```bash
nslookup api.internal.example.com
```

Use `dig`:

```bash
dig api.internal.example.com
```

Query the Amazon DNS resolver explicitly:

```bash
dig @10.0.0.2 api.internal.example.com
```

Query a public domain:

```bash
dig @10.0.0.2 amazon.com
```

Query a corporate domain:

```bash
dig @10.0.0.2 ldap.company.local
```

The last query should work if the appropriate outbound endpoint and forwarding rule are configured.

Inspect the resolver configuration:

```bash
cat /etc/resolv.conf
```

On systems using systemd:

```bash
resolvectl status
```

### 11.2 Common DNS errors

| Symptom                                  | Possible cause                                                      |
| ---------------------------------------- | ------------------------------------------------------------------- |
| NXDOMAIN                                 | DNS name or record does not exist                                   |
| SERVFAIL                                 | Resolver or upstream DNS failure                                    |
| Connection timed out                     | Network, firewall or endpoint issue                                 |
| Public names resolve, private names fail | Private hosted zone association or DNS attributes                   |
| AWS names resolve, corporate names fail  | Missing forwarding rule or unreachable corporate DNS                |
| DNS works in one VPC but not another     | Missing private zone or rule association                            |
| DNS works intermittently                 | Resolver availability, upstream DNS, throttling or network problems |

### 11.3 Troubleshooting checklist

VPC DNS troubleshooting

Use this sequence when investigating a DNS failure.

0 / 10 checked

Reset

Check enableDnsSupport and enableDnsHostnames.

Check the DHCP option set associated with the VPC.

Check the DNS server configured on the EC2 instance.

Verify that the private hosted zone is associated with the VPC.

Verify that the DNS record exists and is correct.

Check Resolver endpoint status and IP addresses.

Check forwarding rule configuration and VPC association.

Verify security groups allow TCP and UDP port 53.

Verify route tables and VPN or Direct Connect connectivity.

Check corporate DNS logs and Resolver query logs.

### 11.4 Route 53 Resolver Query Logging

AWS allows you to capture DNS queries made through the VPC Resolver.

You can send query logs to:

* CloudWatch Logs.

* Amazon S3.

* Amazon Data Firehose.

Query logs can help identify:

* Which resources are making DNS queries.

* Which domain names are being requested.

* Whether queries are successful.

* Whether applications are repeatedly querying nonexistent domains.

This is particularly valuable for troubleshooting distributed applications and monitoring unexpected DNS activity.

You can also use Route 53 Resolver DNS Firewall to control DNS queries and block access to specified domains.

These features are useful additions to the observability and security architecture we will develop in later modules.

### 12\. Important AWS DNS Concepts — Quick Reference

| Concept                      | Main responsibility                          |
| ---------------------------- | -------------------------------------------- |
| AmazonProvidedDNS            | Default VPC DNS resolver                     |
| VPC+2                        | Address of the VPC Resolver                  |
| DHCP Option Set              | Provides DNS and other network configuration |
| Route 53 Public Hosted Zone  | Public DNS records                           |
| Route 53 Private Hosted Zone | Private DNS records                          |
| Inbound Resolver Endpoint    | External DNS → AWS                           |
| Outbound Resolver Endpoint   | AWS DNS → External DNS                       |
| Resolver Forwarding Rule     | Determines which queries are forwarded       |
| Resolver Query Logging       | DNS observability                            |
| DNS Firewall                 | DNS query filtering                          |

### 12.1 Inbound endpoint implementation reference

For completeness, the following is the CLI equivalent of the inbound endpoint configuration discussed earlier:

```bash
aws route53resolver create-resolver-endpoint \
  --creator-request-id "inbound-dns-001" \
  --name "corporate-inbound" \
  --direction INBOUND \
  --security-group-ids sg-0123456789abcdef0 \
  --ip-addresses \
    SubnetId=subnet-aaa11111111111111,Ip=10.0.1.30 \
    SubnetId=subnet-bbb22222222222222,Ip=10.0.2.30 \
  --region eu-central-1
```

For this endpoint, its security group must allow inbound UDP and TCP port 53 from the corporate network.

The Boto3 implementation uses the same `create_resolver_endpoint()` method as the outbound example, with:

```python
Direction="INBOUND"
```

The `IpAddresses` and security group configuration are otherwise structured similarly.

The corporate DNS server must then be configured with a conditional forwarder:

```text
Domain:
internal.example.com

Forward to:
10.0.1.30
10.0.2.30
```

The private hosted zone must be associated with the VPC containing the inbound endpoint.

### 13\. Practical Architecture Recommendations

Here are some patterns worth understanding before moving into advanced networking.

| Architecture               | Recommended DNS approach                        |
| -------------------------- | ----------------------------------------------- |
| Single VPC application     | AmazonProvidedDNS                               |
| Internal applications      | Route 53 private hosted zone                    |
| ECS microservices          | Cloud Map / ECS Service Connect                 |
| Private RDS database       | Native RDS endpoint or private DNS alias        |
| Multiple VPCs              | Shared private hosted zones and Resolver rules  |
| AWS + Active Directory     | Inbound and outbound Resolver endpoints         |
| Private AWS service access | Interface endpoints with private DNS            |
| Multi-account environment  | Centralized Resolver endpoints and shared rules |

### 13.1 Important design considerations

1\. Don't unnecessarily replace AmazonProvidedDNS.

It provides integration with AWS private DNS names and Route 53 private hosted zones.

2\. Use private hosted zones for stable application naming.

Avoid hardcoding private IP addresses in application configurations.

3\. Use Resolver endpoints for hybrid DNS.

Do not send external DNS queries directly to VPC+2.

4\. Deploy Resolver endpoints across Availability Zones.

This improves DNS availability.

5\. Avoid DNS forwarding loops.

For example, don't configure an outbound rule that forwards queries back to an inbound endpoint in a way that causes the same query to circulate repeatedly.

6\. Consider DNS caching and TTLs.

Short TTLs can help with changing records, but excessive DNS queries can increase resolver load and costs.

7\. Understand private hosted zone associations.

VPC connectivity alone does not automatically make another VPC able to resolve your private hosted zone. Associate the zone or configure appropriate DNS forwarding.

Amazon Route 53 +2

### 14\. Module Summary

You have now covered the DNS and DHCP components of AWS VPC networking.

The most important architecture to remember is:

AWS DNS architecture

EC2 / ECS / EKS / RDS clients

DNS requests

Amazon VPC Resolver

VPC+2 · Recursive DNS resolution

Private Hosted Zones

Internal AWS DNS records

Outbound Endpoints

Corporate DNS forwarding

On-premises DNS / Public DNS

External DNS resolution

### Official AWS documentation

These are useful references for deeper technical details:

* [Understanding Amazon DNS](https://docs.aws.amazon.com/vpc/latest/userguide/AmazonDNS-concepts.html?utm_source=chatgpt.com)

* [DHCP Option Sets](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_DHCP_Options.html?utm_source=chatgpt.com)

* [Route 53 Private Hosted Zones](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/hosted-zones-private.html?utm_source=chatgpt.com)

* [Route 53 VPC Resolver](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver.html?utm_source=chatgpt.com)

* [Resolving DNS Queries Between VPCs and Your Network](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver-overview-DSN-queries-to-vpc.html?utm_source=chatgpt.com)

* [Pulumi — Resolver Endpoint](https://www.pulumi.com/registry/packages/aws/api-docs/route53/resolverendpoint/?utm_source=chatgpt.com)

Next module: Module 5 — Private Connectivity

We will cover:

* VPC Endpoints and why they matter.

* Gateway Endpoints (S3 and DynamoDB).

* Interface Endpoints and PrivateLink.

* Endpoint policies and security groups.

* Private access to ECR, S3, Secrets Manager, CloudWatch and other AWS services.

* VPC Endpoint DNS resolution.

* AWS CLI, Boto3 and Pulumi Python implementations.

This module will be particularly useful when designing private ECS/Fargate architectures that need to access AWS services without relying on NAT Gateways or public internet connectivity.
