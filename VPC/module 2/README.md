### Module 2 — VPC Connectivity

AWS Networking · Beginner–Intermediate · Internet Gateways, Route Tables, NAT Gateways and Routing

### 1\. Introduction

In Module 1, we created a VPC with two subnets:

```text
VPC: 10.0.0.0/16

├── Public subnet:  10.0.1.0/24
└── Private subnet: 10.0.11.0/24
```

However, creating a VPC and subnets does not automatically provide internet connectivity.

AWS networking requires several components to work together:

* Internet Gateway (IGW)

* Route Tables

* NAT Gateway

* Elastic IP addresses

* Subnet associations

* Public and private IP addresses

Understanding how these components interact is essential for deploying applications securely.

By the end of this module, you should understand how an EC2 instance in a public subnet accesses the internet, how a private instance accesses external services, and why private resources generally should not accept unsolicited internet connections.

### 2\. Understanding VPC routing

A route table determines where network traffic should go.

Every route contains three important elements:

* Destination: The target IP address range.

* Target: Where traffic should be forwarded.

* Priority: Which matching route should be selected.

For example:

| Destination  | Target           | Meaning                                                      |
| ------------ | ---------------- | ------------------------------------------------------------ |
| 10.0.0.0/16  | local            | Traffic within the VPC                                       |
| 0.0.0.0/0    | Internet Gateway | All IPv4 destinations otherwise unmatched go to the internet |
| 10.20.0.0/16 | Transit Gateway  | Traffic to another network                                   |

The `0.0.0.0/0` destination is called the default route.

It matches all IPv4 destinations that do not match a more specific route.

### Longest prefix match

AWS route tables use longest-prefix matching.

Consider:

```text
10.0.0.0/16  → local
10.20.0.0/16 → Transit Gateway
0.0.0.0/0    → Internet Gateway
```

A packet destined for `10.20.1.10` uses the Transit Gateway route because `/16` is more specific than `/0`.

A packet destined for `8.8.8.8` uses the default route through the Internet Gateway.

![AWS Transit Gateway — asymmetric routing, shared services VPC and beyond | by Vahe Sahakyan | The Startup | Medium](https://images.openai.com/static-rsc-4/kd9BIqRpYoNsPIZsXZVK7r-9pGlQROG4MalD32md6P9bPXHnVRp6QlBu_gdTYCOOLUIHREWVX6Q7DGTuxCcfhZ3OEm_Qn9lDFCFTblkmegF7q_rWx9hhNcFrpbCzeRYMvXX3LqGbPI_ISQX3cOeaBos2xQO1AYiTbDBi3BQGljetLwW4DvumT1Mfkal9axm9?purpose=fullsize)

An important distinction: route tables do not grant permission to communicate. They only determine the network path. Security Groups and Network ACLs control traffic permissions.

### 3\. Internet Gateway (IGW)

![Network Services | AWS](https://images.openai.com/static-rsc-4/_BLphRVEo2H3WEKFUNsjFmgeBmHepPbjHqqdg31yMHZl6wTEdL-ASneKz4x8Z6lM44XdqaYN_4R_L4gqNOiYo0VswrtTMPlrJpfJ8mjfKnNt9_YTVN5pm6Smt6GaEVUTumzFYm7ht1GZwjZar9ELCg-IWjHpu2-_ogsNz7yLY-qPqURTolxzt9XlSNJ4_vQS?purpose=fullsize)

Internet Gateway

An Internet Gateway provides a connection between a VPC and the public internet.

An Internet Gateway is a horizontally scaled, redundant AWS-managed component.

It supports IPv4 and IPv6 internet connectivity, subject to routing and security configuration.

An Internet Gateway alone does not make every subnet public.

You need:

* An Internet Gateway attached to the VPC.

* A route table with a route to the Internet Gateway.

* A subnet associated with that route table.

* A public IPv4 address or other appropriate public IPv6 configuration on the resource.

* Security rules permitting the traffic.

### 3.1 Create an Internet Gateway using AWS CLI

First, create the gateway:

```bash
aws ec2 create-internet-gateway \
  --tag-specifications \
  'ResourceType=internet-gateway,Tags=[{Key=Name,Value=study-igw}]' \
  --profile development \
  --region eu-central-1
```

Attach it to your VPC:

```bash
aws ec2 attach-internet-gateway \
  --internet-gateway-id igw-0123456789abcdef0 \
  --vpc-id vpc-0123456789abcdef0 \
  --profile development \
  --region eu-central-1
```

You can verify the attachment:

```bash
aws ec2 describe-internet-gateways \
  --internet-gateway-ids igw-0123456789abcdef0 \
  --profile development
```

### 3.2 Create an Internet Gateway using Boto3

```python
import boto3

session = boto3.Session(
    profile_name="development",
    region_name="eu-central-1",
)

ec2 = session.client("ec2")

# Create Internet Gateway
response = ec2.create_internet_gateway()

igw_id = response["InternetGateway"]["InternetGatewayId"]

# Attach it to the VPC
ec2.attach_internet_gateway(
    InternetGatewayId=igw_id,
    VpcId="vpc-0123456789abcdef0",
)

print("Internet Gateway:", igw_id)
```

### 4\. Route Tables

A route table defines how traffic leaves a subnet or a network interface.

Every VPC has a main route table, which is automatically created with the VPC.

When you create a subnet, AWS associates it with the main route table unless you explicitly associate another route table.

You can create additional route tables to control routing independently for different subnets.

### 4.1 Public route table

A public subnet typically has this configuration:

| Destination | Target           |
| ----------- | ---------------- |
| 10.0.0.0/16 | Local            |
| 0.0.0.0/0   | Internet Gateway |

![Medium](https://images.openai.com/static-rsc-4/5bnoOjZ9kvzQzg6tIuKzcig-5VuswnWa9Xu2KOk-ZjI92Y2Kha5iJH_sTz4ydg-4PyRM1RcOchS16bwbztMlqo_Tx4Kx8OBdXlrF8JPjZcPzgyOuLrKzKoOeJyeZZupRxyR9ZQnK1fanIaHhVBycydASbNC80jg5L8IcRkW4CdEMSevRqNGERGYLM0LRDL3-?purpose=fullsize)

The default route sends internet-bound traffic through the Internet Gateway.

### 4.2 Create a public route table

```bash
aws ec2 create-route-table \
  --vpc-id vpc-0123456789abcdef0 \
  --tag-specifications \
  'ResourceType=route-table,Tags=[{Key=Name,Value=public-rt}]' \
  --profile development
```

Create the internet route:

```bash
aws ec2 create-route \
  --route-table-id rtb-0123456789abcdef0 \
  --destination-cidr-block 0.0.0.0/0 \
  --gateway-id igw-0123456789abcdef0 \
  --profile development
```

Associate the route table with your public subnet:

```bash
aws ec2 associate-route-table \
  --route-table-id rtb-0123456789abcdef0 \
  --subnet-id subnet-0123456789abcdef0 \
  --profile development
```

Now the subnet has a route to the Internet Gateway.

But remember: this alone does not give its EC2 instances public IP addresses.

### 4.3 Automatically assign public IPv4 addresses

You can enable automatic public IP assignment when launching EC2 instances or configure it at the subnet level.

```bash
aws ec2 modify-subnet-attribute \
  --subnet-id subnet-0123456789abcdef0 \
  --map-public-ip-on-launch \
  --profile development
```

This means new instances launched in that subnet can automatically receive public IPv4 addresses, unless the launch configuration overrides the behavior.

An Elastic IP is a static public IPv4 address that you can allocate and associate with supported resources.

AWS note: Public IPv4 addresses are generally chargeable, including Elastic IP addresses and automatically assigned public IPv4 addresses.

### 5\. Private Subnets and NAT Gateway

A private subnet is generally used for resources that should not be directly reachable from the public internet.

Examples include:

* Application servers

* ECS tasks

* EKS worker nodes

* RDS databases

* Internal microservices

* Background processing workers

However, private resources sometimes need outbound internet access.

For example:

* Downloading software packages.

* Accessing external APIs.

* Pulling container images from public registries.

* Downloading operating system updates.

This is where NAT Gateway becomes useful.

### 5.1 What is a NAT Gateway?

![AWS Networking:  VPC, Internet Gateway, NAT Gateway, Route Table, Network ACL, Security Group, and Endpoints.](https://images.openai.com/static-rsc-4/yldaHsE_bajY90kyVuvcpc3JMPmHY0x5H2W3XFzEMEiIDd9uKHCsxM52fc73b42_qcHeL4FjloNQO9JKZK-efvoJ1ZhYFsqeg4xPvKaHufp2qRSnrUwMDnYEMsWKrt_92ms7cKxgDtwdCJ3JMFp0p50dz4m5F3DM8tKBDjSpSfUFHxychiW93fEVs6MmPTSZ?purpose=fullsize)

Network Address Translation Gateway

NAT Gateway allows resources in private subnets to initiate connections to external IPv4 destinations without exposing their private IP addresses directly.

Consider this architecture:

![If AWS Networking Confuses You — This Guide Is Your Missing Map | by Muhammad Shahbaj | Medium](https://images.openai.com/static-rsc-4/Ec2waY3UUyc1VWBggxuUzdfoVHvbLPI5-S-K86JtCemubcBW2C7QpASLKmy0UbPTAEIkqYQGAqaSPHeU92vVncM4zfpeLagYdbsWWaTJ-_QbFzftYA4RTFxBOu9hCZZEtM8q1dfuss-R4XX3NB-wJvECN4EkaMZ9pTBALSDzJAv2hrm2-PnXRnI4YKOiLdbr?purpose=fullsize)

The traffic flow is:

* An EC2 instance in a private subnet sends a request to an external server.

* Its route table sends the request to a NAT Gateway.

* The NAT Gateway translates the source private IP address to its associated public Elastic IP.

* The NAT Gateway sends the request through the Internet Gateway.

* The external server receives the request.

* The response returns through the Internet Gateway and NAT Gateway.

* NAT Gateway translates the destination back to the private instance address.

The private EC2 instance does not need its own public IPv4 address.

### 5.2 NAT Gateway vs Internet Gateway

These two components have different responsibilities.

| Feature                             | Internet Gateway                        | NAT Gateway                                          |
| ----------------------------------- | --------------------------------------- | ---------------------------------------------------- |
| Purpose                             | Internet connectivity                   | Outbound internet connectivity for private resources |
| Public IPv4                         | Supports public IP communication        | Uses an Elastic IP for public NAT                    |
| Direct inbound internet connections | Possible with appropriate configuration | Not supported for unsolicited inbound connections    |
| Typical location                    | Attached to VPC                         | Deployed in a public subnet                          |
| Route target                        | Internet Gateway                        | NAT Gateway                                          |

Important: NAT Gateway is not a replacement for an Internet Gateway. A public NAT Gateway itself needs an Internet Gateway route to access the internet.

### 5.3 Create a NAT Gateway using AWS CLI

First, allocate an Elastic IP:

```bash
aws ec2 allocate-address \
  --domain vpc \
  --profile development \
  --region eu-central-1
```

Example response:

```json
{
    "AllocationId": "eipalloc-0123456789abcdef0",
    "PublicIp": "203.0.113.10"
}
```

The address above is illustrative.

Create the NAT Gateway in your public subnet:

```bash
aws ec2 create-nat-gateway \
  --subnet-id subnet-0123456789abcdef0 \
  --allocation-id eipalloc-0123456789abcdef0 \
  --tag-specifications \
  'ResourceType=natgateway,Tags=[{Key=Name,Value=study-nat}]' \
  --profile development \
  --region eu-central-1
```

NAT Gateways have a provisioning lifecycle. Wait until the gateway reaches the `available` state before depending on it.

Check its status:

```bash
aws ec2 describe-nat-gateways \
  --nat-gateway-ids nat-0123456789abcdef0 \
  --profile development
```

### 5.4 Configure the private route table

Create a private route table:

```bash
aws ec2 create-route-table \
  --vpc-id vpc-0123456789abcdef0 \
  --tag-specifications \
  'ResourceType=route-table,Tags=[{Key=Name,Value=private-rt}]' \
  --profile development
```

Add a default route pointing to the NAT Gateway:

```bash
aws ec2 create-route \
  --route-table-id rtb-0987654321abcdef0 \
  --destination-cidr-block 0.0.0.0/0 \
  --nat-gateway-id nat-0123456789abcdef0 \
  --profile development
```

Associate this route table with the private subnet:

```bash
aws ec2 associate-route-table \
  --route-table-id rtb-0987654321abcdef0 \
  --subnet-id subnet-0987654321abcdef0 \
  --profile development
```

Your private subnet can now send IPv4 internet-bound traffic through the NAT Gateway.

### 6\. Complete VPC Connectivity Architecture

Let's combine what we've learned.

![Simple, Secure, and Highly Available Web Server AWS Architecture | by Ajie Nofrizan | Medium](https://images.openai.com/static-rsc-4/-DhIvQIU_eikHqv7SuWkM3cntAsenqTkZtG-G_QpF7ZIPgFk_xWBadh9DJfdWccoRWVdPf5YaYPGVBWf8MgH0SJpwk0xAGqnKB_2o0GDsTsriJN-w-L7DQTdZEEAjSsZnNps0W4kyw5w9lleFcMdHY1g_HaWTV0DfGmlSVTQ9Hk-E1xkRKHZ7G01uxkiwRkC?purpose=fullsize)

A production-oriented architecture might look like this:

```text
                         INTERNET
                             |
                      Internet Gateway
                             |
              +--------------+--------------+
              |                             |
        Public Subnet A               Public Subnet B
          AZ: eu-1a                     AZ: eu-1b
              |                             |
          NAT GW A                      NAT GW B
              |                             |
       +------+-------+              +------+-------+
       |              |              |              |
  Private App A  Private DB A   Private App B  Private DB B
       |              |              |              |
     ECS/EC2         RDS           ECS/EC2         RDS
```

The route tables would look approximately like this:

Public route table

| Destination | Target |
| ----------- | ------ |
| 10.0.0.0/16 | local  |
| 0.0.0.0/0   | IGW    |

Private application route table A

| Destination | Target        |
| ----------- | ------------- |
| 10.0.0.0/16 | local         |
| 0.0.0.0/0   | NAT Gateway A |

Private application route table B

| Destination | Target        |
| ----------- | ------------- |
| 10.0.0.0/16 | local         |
| 0.0.0.0/0   | NAT Gateway B |

Private database route table

| Destination | Target |
| ----------- | ------ |
| 10.0.0.0/16 | local  |

The database subnets do not need a default internet route if their workloads do not require external connectivity.

### Why use two NAT Gateways?

NAT Gateways are deployed in a particular Availability Zone.

If both application subnets use a single NAT Gateway in AZ A, an outage affecting AZ A can interrupt outbound connectivity from workloads in AZ B.

There are two common approaches:

* High availability: Deploy one NAT Gateway per AZ and route each private subnet through its local NAT Gateway.

* Cost optimization: Use one NAT Gateway for multiple AZs, accepting an availability dependency and potentially cross-AZ data transfer costs.

For production architectures, one NAT Gateway per AZ is generally preferable when the availability requirements justify the additional cost.

### NAT Gateway types

AWS supports two NAT Gateway types:

| Type                | Characteristics                                                                                                 |
| ------------------- | --------------------------------------------------------------------------------------------------------------- |
| Public NAT Gateway  | Provides outbound connectivity to public IPv4 destinations through an Internet Gateway                          |
| Private NAT Gateway | Used for connectivity to other private networks, typically through a Transit Gateway or Virtual Private Gateway |

A private NAT Gateway does not provide direct internet connectivity through an Internet Gateway.

### 7\. Implementing Connectivity with Pulumi Python

Now let's translate the architecture into Infrastructure as Code.

We'll assume you already have the following resources from Module 1:

```python
vpc
public_subnet
private_subnet
```

### 7.1 Internet Gateway and public routing

```python

import pulumi_aws as aws

# Create and attach Internet Gateway
igw = aws.ec2.InternetGateway(
    "study-igw",
    vpc_id=vpc.id,
    tags={"Name": "study-igw"},
)

# Public route table
public_rt = aws.ec2.RouteTable(
    "public-rt",
    vpc_id=vpc.id,
    routes=[
        aws.ec2.RouteTableRouteArgs(
            cidr_block="0.0.0.0/0",
            gateway_id=igw.id,
        ),
    ],
    tags={"Name": "public-rt"},
)

# Associate public subnet
public_association = aws.ec2.RouteTableAssociation(
    "public-rt-association",
    subnet_id=public_subnet.id,
    route_table_id=public_rt.id,
)
```

### 7.2 NAT Gateway

The NAT Gateway requires an Elastic IP address.

```python

# Allocate Elastic IP
nat_eip = aws.ec2.Eip(
    "nat-eip",
    domain="vpc",
    tags={"Name": "study-nat-eip"},
)

# Create NAT Gateway in public subnet
nat_gateway = aws.ec2.NatGateway(
    "study-nat",
    allocation_id=nat_eip.id,
    subnet_id=public_subnet.id,
    tags={"Name": "study-nat"},
    opts=pulumi.ResourceOptions(
        depends_on=[igw],
    ),
)
```

This snippet uses `pulumi.ResourceOptions`, so add the following import if it isn't already present:

```python
import pulumi
```

### 7.3 Private route table

```python

private_rt = aws.ec2.RouteTable(
    "private-rt",
    vpc_id=vpc.id,
    routes=[
        aws.ec2.RouteTableRouteArgs(
            cidr_block="0.0.0.0/0",
            nat_gateway_id=nat_gateway.id,
        ),
    ],
    tags={"Name": "private-rt"},
)

private_association = aws.ec2.RouteTableAssociation(
    "private-rt-association",
    subnet_id=private_subnet.id,
    route_table_id=private_rt.id,
)

pulumi.export("vpc_id", vpc.id)
pulumi.export("internet_gateway_id", igw.id)
pulumi.export("nat_gateway_id", nat_gateway.id)
pulumi.export("public_route_table_id", public_rt.id)
pulumi.export("private_route_table_id", private_rt.id)
```

Deploy:

```bash
pulumi preview
pulumi up
```

Pulumi automatically tracks dependencies through resource outputs. For example, the private route waits for the NAT Gateway ID to become available.

Production note: The example above is a single-AZ demonstration. For a multi-AZ deployment, create separate public subnets, Elastic IPs, NAT Gateways, private route tables, and subnet associations for each AZ.

### 8\. Understanding packet flows

Let's examine what happens when different resources communicate.

### Scenario A — Public EC2 instance accesses the internet

Suppose an EC2 instance has:

```text
Private IP: 10.0.1.10
Public IP:  198.51.100.10
Destination: 8.8.8.8
```

Traffic flow:

![VPC Traffic Flow and Security — AWS Project #6 | by Alexis Patterson | Medium](https://images.openai.com/static-rsc-4/H_yl4i-YcA5cZJ0FW-u1CB_aCdErV4CvPbM8PMpPYi3EtW4C6PcbSU_3zILQo9RBFccfPTOer1T-qDqymCD4MBqbHY2isvzfJ1Bl6PA0g1IsVMH1vCMq5qOR1WgAlKxEv_g4Zv5MfCgZhGY25zi29JB-rCJlt6IlayDzrCkRg0IOmXPOXMKAObSRV27gK0Xy?purpose=fullsize)

* EC2 sends a packet to `8.8.8.8`.

* The subnet's route table matches `0.0.0.0/0`.

* Traffic is forwarded to the Internet Gateway.

* The Internet Gateway performs the public/private IPv4 address mapping.

* The packet reaches the internet.

The Internet Gateway performs one-to-one NAT for public IPv4 addresses associated with instances.

### Scenario B — Private EC2 instance accesses the internet

Suppose:

```text
Private IP: 10.0.11.10
Destination: 8.8.8.8
```

Traffic flow:

![Mastering NAT Gateways in AWS VPC | by Nishant Gupta | Data Science Collective | Medium](https://images.openai.com/static-rsc-4/EP4B4NmVVvYh5epegzE62cxq73dYj_IE9WcB7J9j2pOqsPjC5EY3y0rULyKUXst-xBALQTvO8sx5YO_K27EE9TcBArJqFSRbFhqh8m09dxUaeOa2hT4hO0p3aKT_okJabd_Ha6MJX90ZT2JHq_IY-xcaTX4twVRAFe0yAKkvneb3ex_4erEEV9RcYg3inm0O?purpose=fullsize)

* EC2 sends a packet to `8.8.8.8`.

* Its route table matches `0.0.0.0/0`.

* Traffic is forwarded to NAT Gateway.

* NAT Gateway translates the source address.

* Traffic reaches the Internet Gateway.

* Internet Gateway forwards it to the internet.

* The response returns through the same NAT Gateway.

The instance remains privately addressed.

### Scenario C — Private EC2 instance communicates with another VPC resource

Suppose:

```text
EC2 A: 10.0.11.10
RDS:   10.0.12.20
```

Both belong to the same VPC.

Their route tables contain:

```text
10.0.0.0/16 → local
```

Traffic travels internally through the VPC networking infrastructure.

No NAT Gateway or Internet Gateway is required.

However, the relevant security rules must still permit the connection.

### 9\. IPv6 Connectivity

So far, we've focused on IPv4.

AWS VPC also supports IPv6 addressing.

IPv6 introduces an important difference: globally routable IPv6 addresses do not require NAT in the same way IPv4 private addresses do.

For example:

```text
IPv4:
10.0.11.10

IPv6:
2001:db8:1234:1::10
```

The IPv6 prefix above is illustrative documentation space, not an actual AWS-assigned prefix.

### 9.1 Internet connectivity with IPv6

For IPv6 internet connectivity, a subnet typically needs:

* An IPv6 CIDR allocation.

* An IPv6 address assigned to the resource.

* A route to an Internet Gateway.

* Appropriate security permissions.

An IPv6 default route looks like this:

```text
::/0 → Internet Gateway
```

### 9.2 Egress-only Internet Gateway

What if an IPv6 instance needs outbound internet access but should not accept unsolicited inbound internet connections?

AWS provides the Egress-only Internet Gateway.

![How I Learned AWS Batch: A Hands-On Journey with a Simple Python Job | by Emmanuel Ugwu | Medium](https://images.openai.com/static-rsc-4/KFzYCp7lv1FTtqBQZl1r4Q2JPrwujtnM0gNVpTtfTjKwwep9S044E0QvheVn5mgDak4XtPsdsLNY-r5FcQmgpej1XjN_gyNu12Hd11Aj-OcNIK7P3QTOkz273_lHoGO4rFv4bhDWM2TFScTqBU3DMoeg58FXGBE1cWK4e3lYtE3B73HppVdqPueMAxekwNzF?purpose=fullsize)

It works similarly to the outbound-only connectivity concept of a public NAT Gateway, but for IPv6.

Example routing:

| Destination        | Target          |
| ------------------ | --------------- |
| 10.0.0.0/16        | local           |
| 2001:db8:1234::/56 | local           |
| ::/0               | Egress-only IGW |

Unlike IPv4 NAT Gateway, the Egress-only Internet Gateway does not perform address translation.

### 9.3 NAT Gateway and IPv6 comparison

| Feature                          | IPv4 NAT Gateway | IPv6 Egress-only IGW              |
| -------------------------------- | ---------------- | --------------------------------- |
| Protocol                         | IPv4             | IPv6                              |
| Address translation              | Yes              | No                                |
| Outbound connectivity            | Yes              | Yes                               |
| Unsolicited inbound connectivity | No               | No                                |
| Public IP required on instance   | No               | IPv6 address is globally routable |

### 10\. Inspecting and Troubleshooting Routing

AWS provides several CLI commands that are particularly useful for understanding network behavior.

### Inspect route tables

```bash
aws ec2 describe-route-tables \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0 \
  --profile development \
  --region eu-central-1
```

### Inspect Internet Gateways

```bash
aws ec2 describe-internet-gateways \
  --filters Name=attachment.vpc-id,Values=vpc-0123456789abcdef0 \
  --profile development
```

### Inspect NAT Gateways

```bash
aws ec2 describe-nat-gateways \
  --filter Name=vpc-id,Values=vpc-0123456789abcdef0 \
  --profile development
```

### Inspect subnet associations

```bash
aws ec2 describe-subnets \
  --filters Name=vpc-id,Values=vpc-0123456789abcdef0 \
  --query 'Subnets[*].[SubnetId,CidrBlock,AvailabilityZone,MapPublicIpOnLaunch]' \
  --output table \
  --profile development
```

### Check an individual route table

```bash
aws ec2 describe-route-tables \
  --route-table-ids rtb-0123456789abcdef0 \
  --query 'RouteTables[*].Routes' \
  --output table \
  --profile development
```

### Common connectivity problems

| Problem                                 | Possible cause                                   |
| --------------------------------------- | ------------------------------------------------ |
| Public EC2 cannot access internet       | Missing IGW route                                |
| Public EC2 has no public IP             | Public IPv4 assignment disabled                  |
| Private EC2 cannot access internet      | Missing NAT Gateway route                        |
| NAT Gateway is unavailable              | Provisioning or subnet/EIP configuration problem |
| Private subnet cannot reach another VPC | Missing peering/TGW route                        |
| Internet connection times out           | Security Group, NACL, firewall or routing issue  |
| Only some destinations work             | More-specific route takes precedence             |
| IPv6 traffic fails                      | Missing IPv6 CIDR, address, or IPv6 route        |

One important troubleshooting principle:

Check the complete network path, not just the subnet's route table.

For example, a working NAT Gateway does not guarantee that an EC2 instance can access the internet. Security Groups, Network ACLs, DNS resolution, and the destination service can all affect connectivity.

### 11\. Cost and Availability Considerations

Networking resources have different cost characteristics.

| Resource                 | Cost considerations                                |
| ------------------------ | -------------------------------------------------- |
| VPC                      | No additional hourly charge                        |
| Subnets                  | No additional hourly charge                        |
| Route tables             | No additional hourly charge                        |
| Internet Gateway         | No additional hourly charge for the gateway itself |
| NAT Gateway              | Hourly charge and data processing charges          |
| Elastic IP / public IPv4 | Applicable public IPv4 charges                     |
| Data transfer            | Depends on traffic path and destination            |
| Egress-only IGW          | No additional hourly charge for the gateway itself |

NAT Gateway is often one of the more expensive components in small AWS learning environments.

For cost-sensitive workloads, consider:

* Deploying NAT only where necessary.

* Using VPC Gateway Endpoints for S3 and DynamoDB.

* Using Interface Endpoints where private service access is important.

* Monitoring cross-AZ traffic.

* Removing unused NAT Gateways and Elastic IP allocations.

We'll explore VPC Endpoints in Module 5.

### 12\. Resource Cleanup

Networking resources can incur charges, particularly NAT Gateways and public IPv4 addresses.

When you finish experimenting, clean up resources in dependency order.

For example:

1\. Delete the NAT Gateway

```bash
aws ec2 delete-nat-gateway \
  --nat-gateway-id nat-0123456789abcdef0 \
  --profile development
```

Wait until its state becomes `deleted`.

2\. Release the Elastic IP

```bash
aws ec2 release-address \
  --allocation-id eipalloc-0123456789abcdef0 \
  --profile development
```

3\. Detach and delete the Internet Gateway

```bash
aws ec2 detach-internet-gateway \
  --internet-gateway-id igw-0123456789abcdef0 \
  --vpc-id vpc-0123456789abcdef0 \
  --profile development

aws ec2 delete-internet-gateway \
  --internet-gateway-id igw-0123456789abcdef0 \
  --profile development
```

4\. Delete the VPC

First remove its subnets, custom route tables, and other dependent resources.

```bash
aws ec2 delete-vpc \
  --vpc-id vpc-0123456789abcdef0 \
  --profile development
```

If you provisioned the architecture with Pulumi, the simpler cleanup method is:

```bash
pulumi destroy
```

This removes the resources managed by the stack, subject to dependencies and deletion protection settings.

### 13\. Key Takeaways

The most important concepts from this module:

| Component        | Responsibility                                            |
| ---------------- | --------------------------------------------------------- |
| Internet Gateway | Connects a VPC to the internet                            |
| Route Table      | Determines where traffic goes                             |
| Public Subnet    | Has a route to an Internet Gateway                        |
| Private Subnet   | Has no direct Internet Gateway route                      |
| NAT Gateway      | Provides outbound IPv4 connectivity for private resources |
| Elastic IP       | Static public IPv4 address                                |
| Egress-only IGW  | Outbound-only IPv6 internet connectivity                  |
| Local Route      | Enables communication within VPC CIDR ranges              |

### The most important networking distinction

Public subnet

Internet Gateway route

```text
0.0.0.0/0 → IGW
```

Resources need appropriate public addressing and security permissions for direct internet communication.

Private application subnet

NAT Gateway route

```text
0.0.0.0/0 → NAT Gateway
```

Resources can initiate outbound IPv4 internet connections without having public IPv4 addresses.

Private database subnet

Internal routing

```text
10.0.0.0/16 → local
```

Resources communicate internally without requiring internet connectivity.

### 14\. How this applies to real infrastructure

Consider a SaaS application deployed using FastAPI, PostgreSQL, ECS Fargate, and an Application Load Balancer.

A sensible network design would be:

![Accelerate Migration and Modernization with a Reusable Solution to Deploy Container Applications on AWS | AWS Partner Network (APN) Blog](https://images.openai.com/static-rsc-4/wS6JIqqWzwYcnxuuSjNJA0V7i6t9U9ceNDoupl5n09zMpWNhoJCbOwvrUlVW6EIXDDuH77V7i5ZzzdTyKGeMGevvy8xfDgfrM4smklSoCTSLju3Md9jJdIXoRyutPVxmWECr3lcbIjdiJahM0vlJ-RDYb2dEqczagb-EA_GbQhMMz9kgKnZi5hxtkGQ3Ka-Z?purpose=fullsize)

| Component                 | Network placement           |
| ------------------------- | --------------------------- |
| Application Load Balancer | Public subnets              |
| ECS Fargate tasks         | Private application subnets |
| PostgreSQL / RDS          | Private database subnets    |
| NAT Gateway               | Public subnets              |
| Internet Gateway          | Attached to VPC             |

The request flow:

* A user sends an HTTPS request.

* The Application Load Balancer receives it.

* The load balancer forwards the request to an ECS task.

* The ECS task communicates with PostgreSQL through private networking.

* If the task needs an external API, its outbound traffic uses NAT Gateway.

This architecture keeps application containers and databases away from direct public internet access.

### Next module

Module 3 — VPC Security

We'll cover:

* Security Groups and stateful firewall behavior.

* Network ACLs and stateless filtering.

* Inbound and outbound rules.

* Ephemeral ports and return traffic.

* Security Group references and communication between resources.

* Security Group vs Network ACL differences.

* Least-privilege networking for ECS, EC2, ALB, and RDS.

* Pulumi Python and AWS CLI implementations.

The next module is particularly important because correct routing does not automatically mean that traffic is allowed.
