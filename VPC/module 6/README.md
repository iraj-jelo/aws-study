### Module 6 — VPC Networking Between Networks

AWS VPC · Beginner–Intermediate · Networking Architecture · AWS CLI · Pulumi Python

### Introduction

So far, we have focused primarily on networking inside a single VPC. In production environments, however, applications rarely operate in isolation.

Consider a SaaS platform running on AWS:

* Application workloads run in one VPC.

* Databases run in another VPC.

* Monitoring infrastructure runs in a shared-services VPC.

* Different customers or business units have separate AWS accounts.

* An on-premises data center needs access to AWS resources.

* Multiple AWS Regions host geographically distributed workloads.

How do these networks communicate securely?

AWS provides several networking services and architectures for connecting independent networks:

* VPC Peering — Direct private connectivity between two VPCs.

* AWS Transit Gateway (TGW) — Centralized connectivity between many VPCs and external networks.

* AWS Site-to-Site VPN — Encrypted connectivity between AWS and external networks over the internet.

* AWS Direct Connect — Dedicated network connectivity between your infrastructure and AWS.

![Cloud Networking: How Cloud Computing is Changing Network Architecture](https://images.openai.com/static-rsc-4/HAK-dBKzkD1jNnrW2QZ6-ywzgLxHmgup1mBWFiHB5vm6mbHaAjbaiKoOGmSYC7vPKr8i6ASbI838xqqQhkK8LT99cEfQyerjhnH_cl2sWoJQIyLzFcE6yyhK83e_ARYWWbLPte7J0qGEEQ2cExJgI6MkjbEOMFe_o9RGvm30FFntoDTtkACmg6JzLSlwr4fk?purpose=fullsize)

By the end of this module, you should understand when to use each technology and how to implement a multi-VPC networking architecture using Pulumi Python.

### 1\. VPC Peering

### 1.1 What is VPC Peering?

VPC Peering creates a private network connection between two VPCs.

It allows resources in different VPCs to communicate using private IP addresses, without requiring traffic to traverse the public internet.

For example:

![Amazon Virtual Private Cloud Connectivity Options Whitepaper (2018) :: My New Hugo Site](https://images.openai.com/static-rsc-4/pvT3ZabloEdD9Idvr_YFZ8XP8d7KGiL7NgXF3JfPDkeoc5nFzGvnGqMbD4BIJoJc1l2maTGaFbGr2e_1xg7DWOPVrOovDEFaXiOZWrw-sz3P_37Pme5_ryN7slhl5WvUM-ibZfynp3g_bbngEGRgfvDitzfrJbQS-RcPfSBEdbBsYUG-F1HQuFvG7GINNOyC?purpose=fullsize)

Imagine two VPCs:

```text
VPC-A: 10.0.0.0/16
VPC-B: 10.1.0.0/16
```

VPC-A contains application servers, while VPC-B contains databases.

Without VPC Peering, the two VPCs do not automatically have private network connectivity.

With VPC Peering, they can communicate through private IP addresses.

A typical architecture:

```text
                 AWS Region
        ┌─────────────────────────────┐
        │                             │
        │   VPC-A                     │
        │   10.0.0.0/16               │
        │                             │
        │   Application Servers       │
        │        10.0.1.10            │
        │            │                │
        │            │                │
        │      VPC Peering            │
        │            │                │
        │            │                │
        │   VPC-B                     │
        │   10.1.0.0/16               │
        │                             │
        │   Database Server           │
        │        10.1.1.10            │
        │                             │
        └─────────────────────────────┘
```

The communication is private, but you must configure routing and security rules.

### 1.2 How VPC Peering works

Creating a peering connection does not automatically configure all the necessary routing.

You need three important configurations:

1\. Create the peering connection

VPC-A requests a peering connection with VPC-B.

2\. Accept the peering request

The owner of VPC-B accepts the connection. For same-account and same-Region configurations, this can be done by the same AWS principal if it has the required permissions.

3\. Configure route tables

Each VPC needs a route pointing to the other VPC's CIDR through the peering connection.

Example:

| Route table       | Destination | Target     |
| ----------------- | ----------- | ---------- |
| VPC-A route table | 10.1.0.0/16 | pcx-123456 |
| VPC-B route table | 10.0.0.0/16 | pcx-123456 |

You must also configure Security Groups and Network ACLs appropriately.

### 1.3 Creating VPC Peering using AWS CLI

Assume:

```bash
VPC_A="vpc-aaaaaaaa"
VPC_B="vpc-bbbbbbbb"
```

Create a peering connection:

```bash
aws ec2 create-vpc-peering-connection \
  --vpc-id "$VPC_A" \
  --peer-vpc-id "$VPC_B" \
  --region eu-central-1
```

The response contains the peering connection ID:

```json
{
    "VpcPeeringConnection": {
        "VpcPeeringConnectionId": "pcx-123456789",
        "Status": {
            "Code": "initiating-request"
        }
    }
}
```

Accept the connection:

```bash
aws ec2 accept-vpc-peering-connection \
  --vpc-peering-connection-id pcx-123456789 \
  --region eu-central-1
```

Add a route in VPC-A:

```bash
aws ec2 create-route \
  --route-table-id rtb-aaaaaaaa \
  --destination-cidr-block 10.1.0.0/16 \
  --vpc-peering-connection-id pcx-123456789
```

Add a reverse route in VPC-B:

```bash
aws ec2 create-route \
  --route-table-id rtb-bbbbbbbb \
  --destination-cidr-block 10.0.0.0/16 \
  --vpc-peering-connection-id pcx-123456789
```

At this point, routing is configured. Security Groups and Network ACLs must still allow the traffic.

### 1.4 VPC Peering limitations

VPC Peering is relatively simple, but it has important limitations.

### No transitive routing

This is one of its most important limitations.

Consider three VPCs:

```text
VPC-A ───── VPC-B ───── VPC-C
```

Suppose:

* VPC-A is peered with VPC-B.

* VPC-B is peered with VPC-C.

Can VPC-A communicate with VPC-C through VPC-B?

No.

VPC Peering does not support transitive routing.

You need a direct peering connection between A and C, or a centralized networking architecture such as Transit Gateway.

![AWS Certified Advanced Networking – Specialty (ANS-C01) Certification Guide | Security | eBook](https://images.openai.com/static-rsc-4/Yj5HqB-TNLhJHiulkFYZZ6HrN9uIdcYnvQJlEyS4WtfQULe7E8Uqpo3JiVJc2VTZdGkeJ1j4UFMW4bCWXH1WX0AqOALBl4LmSz1POEXFVT90YVdaGqRwTI5rf07UJFTfiOCKbFJEEp8I94lvaRt7l8NBSgrt1yuP-yEempDLeiv5gFcD-o8z3qDiBlRKJtsU?purpose=fullsize)

### CIDR overlap restrictions

VPC Peering does not support overlapping IPv4 CIDR blocks between the two VPCs.

For example:

```text
VPC-A: 10.0.0.0/16
VPC-B: 10.0.1.0/24
```

These ranges overlap, so they cannot be peered.

This is why IP address planning is extremely important when designing multi-VPC environments.

### No edge-to-edge routing

A VPC cannot use its peering connection to access another VPC's:

* Internet Gateway

* NAT Gateway

* VPN connection

* Direct Connect connection

* Transit Gateway

For example, if VPC-A is peered with VPC-B, VPC-A cannot use VPC-B's NAT Gateway as its internet gateway.

### No transitive security assumptions

Peering also does not automatically provide connectivity between resources. Routing, security policies, and DNS behavior need separate configuration.

### 1.5 Cross-account and cross-region VPC Peering

VPC Peering supports:

* Same-account, same-Region connectivity.

* Cross-account, same-Region connectivity.

* Cross-account, cross-Region connectivity.

* Same-account, cross-Region connectivity.

For cross-account peering, the requester specifies the peer AWS account ID.

Example:

```bash
aws ec2 create-vpc-peering-connection \
  --vpc-id vpc-aaaaaaaa \
  --peer-vpc-id vpc-bbbbbbbb \
  --peer-owner-id 123456789012 \
  --peer-region us-east-1 \
  --region eu-central-1
```

The owner of the peer VPC must accept the request in the peer Region:

```bash
aws ec2 accept-vpc-peering-connection \
  --vpc-peering-connection-id pcx-123456789 \
  --region us-east-1
```

Cross-account deployments require suitable IAM permissions in both accounts.

For cross-Region peering, AWS carries the traffic over its private network infrastructure rather than sending it across the public internet.

Important: VPC Peering is not a global network. You need to manage each connection and its routes individually.

### 2\. AWS Transit Gateway

### 2.1 What is Transit Gateway?

AWS Transit Gateway (TGW) is a centralized networking service that connects multiple VPCs and external networks.

Think of it as a cloud router.

Instead of establishing individual peering connections between every VPC, you connect each VPC to a central Transit Gateway.

![REL02-BP04 Preferir topologias hub-and-spoke em vez de malha muitos para muitos - Pilar Confiabilidade](https://images.openai.com/static-rsc-4/SZL4vwmiz-PCJ0KxNR9ddnTaZVUM2l8f_23izAeNdxkG5rNjAn4kMk8fPJzSKV-ee6G3xYCudrer0Y7PbYYJBIyCaHw5unQIgHT4ImtSj5p11Cke_Mtulhn0a3U7DdlKUYGHJFUs6MWXxrAm8kCcuKNbRELVWDpVwpIvSwOyMq8MJElpDlOFyWAie_SLgO1W?purpose=fullsize)

Example:

```text
                   Transit Gateway
                          |
           ┌──────────────┼──────────────┐
           |              |              |
         VPC-A          VPC-B          VPC-C
           |              |              |
        Apps           Database       Monitoring
```

This architecture is known as hub-and-spoke.

The Transit Gateway acts as the hub, while VPCs and external networks act as spokes.

### Why use Transit Gateway?

Consider an organization with 15 VPCs.

With full-mesh VPC Peering, the number of required connections is:

N = \\frac{n(n-1)}{2}

For 15 VPCs:

N = \\frac{15 \\times 14}{2} = 105

That means 105 peering connections.

With Transit Gateway, you generally need one attachment per VPC:

```text
15 VPCs = 15 TGW VPC attachments
```

This significantly simplifies network management.

Transit Gateway also supports transitive routing, subject to routing-table and security configuration.

### 2.2 Transit Gateway components

There are several important components.

| Component       | Purpose                                                                  |
| --------------- | ------------------------------------------------------------------------ |
| Transit Gateway | Centralized network router                                               |
| TGW Attachment  | Connects a VPC or external network to TGW                                |
| TGW Route Table | Determines where traffic is forwarded                                    |
| Association     | Associates an attachment with a TGW route table                          |
| Propagation     | Advertises routes from an attachment into a TGW route table              |
| Appliance Mode  | Helps preserve symmetric routing through supported inspection appliances |

A Transit Gateway can have multiple route tables.

This allows you to create network segmentation and control which VPCs can communicate.

### 2.3 Transit Gateway attachments

An attachment connects a network to a Transit Gateway.

Supported attachment types include:

* VPC attachments.

* Site-to-Site VPN attachments.

* Direct Connect Gateway associations.

* Transit Gateway peering attachments.

* Connect attachments.

For VPC attachments, you select subnets in the Availability Zones that should provide connectivity to the Transit Gateway.

For production designs, use subnets in multiple Availability Zones to improve resilience.

### 2.4 Transit Gateway route tables

Transit Gateway route tables are different from ordinary VPC route tables.

A VPC route table determines where traffic leaves a subnet.

A TGW route table determines where traffic arriving at the Transit Gateway is forwarded.

Consider:

```text
Application VPC
10.0.0.0/16

Database VPC
10.1.0.0/16

Monitoring VPC
10.2.0.0/16
```

The application VPC sends traffic for `10.1.0.0/16` to the TGW.

The TGW then checks its associated route table and forwards traffic to the database attachment.

![AWS Transit Gateway (TGW) Explained](https://images.openai.com/static-rsc-4/8UugfNUeNvUAo30S4tdnyW4r7eEJcYrPoJdr0nFWvxf4QVJHsPrtaQEg1kfZ5lxaP2RnRBrjWCszKCcdrALfnCBQS9N-UOCyy8xSKDQAqUAcg_PADLnHwGpfoV161j7ZpS7KzjzcVdzHWeQ22bDxoWnMKeYUElzGncJwZ90OPtTqZOsh3U8GFdsqB_O6DLr9?purpose=fullsize)

### Association

An attachment is associated with one TGW route table at a time.

This determines which route table is used for traffic entering TGW through that attachment.

### Propagation

Propagation allows routes from an attachment to be automatically advertised into a TGW route table.

For example:

```text
Database VPC attachment
          |
          | Propagation
          v
Application TGW Route Table
          |
          v
10.1.0.0/16 → Database attachment
```

You can also configure static TGW routes manually.

### Example: Network segmentation

Suppose you have:

```text
Production VPC
Development VPC
Shared Services VPC
```

You may want:

* Production to access shared services.

* Development to access shared services.

* Development and production to remain isolated.

* Shared services to communicate with both.

You can create separate TGW route tables:

```text
TGW
│
├── Production Route Table
│   └── Shared Services
│
├── Development Route Table
│   └── Shared Services
│
└── Shared Services Route Table
    ├── Production
    └── Development
```

This is a common enterprise networking pattern.

### 2.5 Creating a Transit Gateway using AWS CLI

Let's create a Transit Gateway.

```bash
aws ec2 create-transit-gateway \
  --description "Production Network Hub" \
  --options \
    AmazonSideAsn=64512,\
DefaultRouteTableAssociation=disable,\
DefaultRouteTablePropagation=disable,\
DnsSupport=enable,\
VpnEcmpSupport=enable \
  --tag-specifications \
    'ResourceType=transit-gateway,Tags=[{Key=Name,Value=production-tgw}]' \
  --region eu-central-1
```

Here are some important options:

| Option                       | Explanation                                                                  |
| ---------------------------- | ---------------------------------------------------------------------------- |
| AmazonSideAsn                | ASN used by the Transit Gateway for BGP                                      |
| DefaultRouteTableAssociation | Whether attachments automatically associate with the default TGW route table |
| DefaultRouteTablePropagation | Whether attachments automatically propagate routes into the default table    |
| DnsSupport                   | Enables DNS support                                                          |
| VpnEcmpSupport               | Enables equal-cost multipath routing for supported VPN routes                |

For this example, automatic association and propagation are disabled because we want explicit control over network segmentation.

### Create a VPC attachment

```bash
aws ec2 create-transit-gateway-vpc-attachment \
  --transit-gateway-id tgw-12345678 \
  --vpc-id vpc-aaaaaaaa \
  --subnet-ids \
    subnet-11111111 \
    subnet-22222222 \
  --tag-specifications \
    'ResourceType=transit-gateway-attachment,Tags=[{Key=Name,Value=application-attachment}]' \
  --region eu-central-1
```

Use dedicated subnets for TGW attachments, preferably in multiple Availability Zones.

### Create a Transit Gateway route table

```bash
aws ec2 create-transit-gateway-route-table \
  --transit-gateway-id tgw-12345678 \
  --tag-specifications \
    'ResourceType=transit-gateway-route-table,Tags=[{Key=Name,Value=production-routes}]' \
  --region eu-central-1
```

### Associate the VPC attachment

```bash
aws ec2 associate-transit-gateway-route-table \
  --transit-gateway-route-table-id tgw-rtb-12345678 \
  --transit-gateway-attachment-id tgw-attach-12345678
```

### Enable route propagation

```bash
aws ec2 enable-transit-gateway-route-table-propagation \
  --transit-gateway-route-table-id tgw-rtb-12345678 \
  --transit-gateway-attachment-id tgw-attach-12345678
```

### Configure VPC route tables

The VPC route table must send traffic destined for the other VPC to the Transit Gateway.

```bash
aws ec2 create-route \
  --route-table-id rtb-aaaaaaaa \
  --destination-cidr-block 10.1.0.0/16 \
  --transit-gateway-id tgw-12345678
```

Repeat the configuration in the destination VPC, with a route back to the source network.

Important: A complete TGW connection requires routing on both sides:

* The source VPC route table.

* The TGW route table.

* The destination VPC route table.

Security Groups and Network ACLs must also permit the traffic.

### 3\. Transit Gateway with Pulumi Python

Let's implement a small hub-and-spoke architecture.

Our example:

```text
Region: eu-central-1

VPC-A: 10.0.0.0/16
VPC-B: 10.1.0.0/16
VPC-C: 10.2.0.0/16

              Transit Gateway
                /    |    \
               /     |     \
           VPC-A   VPC-B   VPC-C
```

We will create:

* Three VPCs.

* One Transit Gateway.

* Three VPC attachments.

* One TGW route table.

* Route propagation.

* VPC routes.

### 3.1 Project configuration

```bash
mkdir aws-tgw
cd aws-tgw

pulumi new aws-python
uv add pulumi pulumi-aws
```

Configure the region:

```bash
pulumi config set aws:region eu-central-1
```

### 3.2 Pulumi implementation

The following example uses a shared TGW route table. It allows all three VPCs to exchange traffic, provided their VPC routes and security rules permit it.

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

region = config.get("aws:region") or "eu-central-1"

networks = {
    "app": "10.0.0.0/16",
    "database": "10.1.0.0/16",
    "shared": "10.2.0.0/16",
}

# Create VPCs
vpcs = {}

for name, cidr in networks.items():
    vpcs[name] = aws.ec2.Vpc(
        f"{name}-vpc",
        cidr_block=cidr,
        enable_dns_support=True,
        enable_dns_hostnames=True,
        tags={"Name": f"{name}-vpc"},
    )

# Create Transit Gateway
tgw = aws.ec2transitgateway.TransitGateway(
    "main-tgw",
    description="Central networking hub",
    amazon_side_asn=64512,
    default_route_table_association="disable",
    default_route_table_propagation="disable",
    dns_support="enable",
    vpn_ecmp_support="enable",
    tags={"Name": "main-tgw"},
)

# Create one TGW route table
tgw_routes = aws.ec2transitgateway.RouteTable(
    "main-tgw-routes",
    transit_gateway_id=tgw.id,
    tags={"Name": "main-tgw-routes"},
)

attachments = {}
subnets = {}

# Create an attachment subnet in two AZs
for name, vpc in vpcs.items():
    subnet_ids = []

    for index, az in enumerate(
        ["eu-central-1a", "eu-central-1b"]
    ):
        subnet = aws.ec2.Subnet(
            f"{name}-tgw-subnet-{index}",
            vpc_id=vpc.id,
            cidr_block=f"10.{list(networks).index(name)}.{100 + index}.0/24",
            availability_zone=az,
            tags={"Name": f"{name}-tgw-{az}"},
        )
        subnet_ids.append(subnet.id)

    subnets[name] = subnet_ids

    attachments[name] = (
        aws.ec2transitgateway.VpcAttachment(
            f"{name}-attachment",
            transit_gateway_id=tgw.id,
            vpc_id=vpc.id,
            subnet_ids=subnet_ids,
            dns_support="enable",
            tags={"Name": f"{name}-attachment"},
        )
    )

    aws.ec2transitgateway.RouteTableAssociation(
        f"{name}-association",
        transit_gateway_attachment_id=attachments[name].id,
        transit_gateway_route_table_id=tgw_routes.id,
    )

    aws.ec2transitgateway.RouteTablePropagation(
        f"{name}-propagation",
        transit_gateway_attachment_id=attachments[name].id,
        transit_gateway_route_table_id=tgw_routes.id,
    )

# Create one VPC route table per VPC
for name, vpc in vpcs.items():
    route_table = aws.ec2.RouteTable(
        f"{name}-routes",
        vpc_id=vpc.id,
        routes=[
            aws.ec2.RouteTableRouteArgs(
                cidr_block=cidr,
                transit_gateway_id=tgw.id,
            )
            for other_name, cidr in networks.items()
            if other_name != name
        ],
        tags={"Name": f"{name}-routes"},
    )

    # Associate the route table with both attachment subnets
    for index, subnet_id in enumerate(subnets[name]):
        aws.ec2.MainRouteTableAssociation(
            f"{name}-main-association-{index}",
            vpc_id=vpc.id,
            route_table_id=route_table.id,
        ) if index == 0 else None

pulumi.export("transit_gateway_id", tgw.id)
pulumi.export(
    "vpc_ids",
    {name: vpc.id for name, vpc in vpcs.items()},
)
pulumi.export(
    "attachment_ids",
    {name: attachment.id for name, attachment in attachments.items()},
)
```

Implementation note

For a production deployment, explicitly associate the intended application and workload subnets with their VPC route tables rather than relying on the main route table. The example also uses a shared TGW route table, which provides connectivity rather than isolation.

A production implementation should use dedicated subnet route-table associations and separate TGW route tables for segmentation. Also ensure the chosen subnet CIDRs do not overlap.

Deploy:

```bash
pulumi preview
pulumi up
```

### 4\. AWS Site-to-Site VPN

### 4.1 What is Site-to-Site VPN?

AWS Site-to-Site VPN creates encrypted connectivity between your AWS VPC environment and an external network.

The external network might be:

* An on-premises data center.

* A company office.

* A private server infrastructure.

* Another cloud provider.

* A remote network connected through a compatible VPN appliance.

The connection uses IPsec tunnels.

![Amazon Virtual Private Cloud Connectivity Options](https://images.openai.com/static-rsc-4/gqXiG8doM_NJ7mTaitS80ffYWKeMFnPaRVn0j-9mSvlZcwl8iAps08ZUkYipJaXtmqjegyXnIKJEFzs1Gq7Hul4zIfWFnPpTafaHyiyHFMn0o7oapCF_pUfkR714ek7zpeHcOWRhwAetF6LittQTE_5cRKxjlb3n1TR7-dBnozFrIDn2OwNzqYpRBjNlHugc?purpose=fullsize)

Consider:

```text
On-premises network
192.168.0.0/16
        |
        |
Customer Gateway
        |
   Internet
        |
AWS VPN Connection
        |
Virtual Private Gateway
        |
AWS VPC
10.0.0.0/16
```

Two important AWS components are involved.

### Customer Gateway (CGW)

Represents your external VPN device or router.

It contains information about the external device, including its public IP address and routing configuration.

### Virtual Private Gateway (VGW)

An AWS-managed VPN endpoint attached to a VPC.

It terminates Site-to-Site VPN connections for that VPC.

Alternatively, you can connect the VPN to a Transit Gateway.

### 4.2 VPN connection architecture

AWS Site-to-Site VPN provides two IPsec tunnels for redundancy.

This is important because you should not rely on only one tunnel for production connectivity.

You can configure:

* Static routing.

* Dynamic routing using BGP.

### Static routing

You manually specify the remote network CIDRs.

Example:

```text
On-premises: 192.168.0.0/16
AWS VPC:     10.0.0.0/16
```

The AWS VPN configuration needs to know that `192.168.0.0/16` is reachable through the VPN.

### Dynamic routing using BGP

BGP (Border Gateway Protocol) allows AWS and your external router to exchange network routes dynamically.

Instead of manually maintaining all remote network routes, the routers advertise their reachable prefixes.

For production environments, BGP is generally preferable when supported by your network infrastructure.

### 4.3 Creating a VPN using AWS CLI

First, create a Customer Gateway:

```bash
aws ec2 create-customer-gateway \
  --type ipsec.1 \
  --public-ip 203.0.113.10 \
  --bgp-asn 65000 \
  --region eu-central-1
```

The IP address above is an example documentation address, not a usable public VPN endpoint.

Create a Virtual Private Gateway:

```bash
aws ec2 create-vpn-gateway \
  --type ipsec.1 \
  --amazon-side-asn 64512 \
  --region eu-central-1
```

Attach it to your VPC:

```bash
aws ec2 attach-vpn-gateway \
  --vpn-gateway-id vgw-12345678 \
  --vpc-id vpc-aaaaaaaa
```

Create a VPN connection:

```bash
aws ec2 create-vpn-connection \
  --type ipsec.1 \
  --customer-gateway-id cgw-12345678 \
  --vpn-gateway-id vgw-12345678 \
  --options '{"StaticRoutesOnly":false}' \
  --region eu-central-1
```

The response includes the VPN configuration containing information needed to configure your external VPN device.

For BGP-based routing, you must also configure route propagation on the appropriate VPC route tables.

### 4.4 Site-to-Site VPN with Transit Gateway

For organizations with multiple VPCs, connecting VPN directly to each VPC is not always desirable.

Instead, attach the VPN to a Transit Gateway:

![AWS Transit Gateway et Site-to-Site VPN AWS - Amazon Virtual Private Cloud Connectivity Options](https://images.openai.com/static-rsc-4/3D4qYpwMjNJ012YNnZ_ixREJ9t_PmchgPcQde9CZQVdXNtd8h3PZ7WWd2YJ8YcGShXr6AsKUXp5vZ16UnkX-P3O6xm_smlW2PuTo_7GxakmXJ-xF8t0E1TqfwobbZIbfkSnExsaeEP-rQWv-IKCNYVU5dCpLEY_SGwSeDa5JcCFgMlYSGUNnezbQXbBz8FZN?purpose=fullsize)

```text
                  On-premises
                 192.168.0.0/16
                       |
                       |
                 Site-to-Site VPN
                       |
                       |
                Transit Gateway
                  /    |    \
                 /     |     \
              VPC-A  VPC-B  VPC-C
```

Now the Transit Gateway can distribute connectivity to multiple VPCs through its routing tables.

This is a common enterprise hybrid-network architecture.

### 5\. AWS Direct Connect

### 5.1 What is Direct Connect?

AWS Direct Connect provides dedicated network connectivity between your infrastructure and AWS.

Unlike Site-to-Site VPN, Direct Connect does not depend on an ordinary public internet path for the dedicated connection.

![AWS Direct Connect - Amazon Virtual Private Cloud の接続オプション](https://images.openai.com/static-rsc-4/aPAmhuGdMusCzFJVUSTUlYlNIAIoEWv56Y2Lrj_YqV4XHCuslGpbeVPxMr1p80R0W9_PPH6FSIei39GEbVKF3HcDblTrq0LK7Lh5ElM6ooTJuCBVMKOCAhcdXa3XvyNzGlnYUy_JaTsW7GX-uSoQL8jTJqOuWzuKJzcJ2_dYnkv_jspQ6Y__iu1EOWWz3k_x?purpose=fullsize)

It is particularly useful when an organization needs:

* Consistent network performance.

* Higher bandwidth.

* Predictable connectivity.

* Reduced dependence on internet-based connectivity.

* Private access to AWS resources.

Direct Connect is not an encrypted VPN by default. If encryption is required, use an appropriate additional encryption mechanism, such as IPsec VPN over Direct Connect or MACsec where supported.

### 5.2 How Direct Connect works

The architecture involves several components.

| Component               | Purpose                                                       |
| ----------------------- | ------------------------------------------------------------- |
| Direct Connect Location | Physical connectivity location                                |
| Connection              | Dedicated physical network connection                         |
| Customer Router         | Your organization's network equipment                         |
| Virtual Interface       | Logical interface configured over a Direct Connect connection |
| Direct Connect Gateway  | Allows connectivity to supported AWS gateways across Regions  |
| Transit VIF             | Connects a Direct Connect Gateway to a Transit Gateway        |

### Virtual Interfaces

There are three important types:

1\. Private Virtual Interface

Provides connectivity to a Virtual Private Gateway associated with a VPC, typically through a Direct Connect Gateway when needed.

2\. Public Virtual Interface

Provides connectivity to supported AWS public service endpoints over public IP addressing.

3\. Transit Virtual Interface

Connects to a Direct Connect Gateway, which can associate with Transit Gateways.

For multi-VPC architectures, Transit VIF + Direct Connect Gateway + Transit Gateway is a particularly useful design.

### 5.3 Direct Connect architecture

```text
          Company Data Center
                 |
                 |
           Customer Router
                 |
                 |
          Direct Connect
                 |
                 |
         Transit Virtual Interface
                 |
                 |
        Direct Connect Gateway
                 |
                 |
           Transit Gateway
             /    |    \
            /     |     \
         VPC-A   VPC-B   VPC-C
```

Direct Connect Gateway is not itself a router that replaces Transit Gateway. It provides the association between Direct Connect and supported AWS gateway resources.

### 5.4 Direct Connect vs Site-to-Site VPN

| Feature      | Site-to-Site VPN                                | Direct Connect                            |
| ------------ | ----------------------------------------------- | ----------------------------------------- |
| Connectivity | Internet-based IPsec tunnels                    | Dedicated network connection              |
| Encryption   | IPsec                                           | Not encrypted by default                  |
| Setup        | Relatively quick                                | Requires physical/provider coordination   |
| Performance  | Internet-path dependent                         | More predictable                          |
| Bandwidth    | Depends on VPN configuration and service limits | Depends on connection capacity            |
| Redundancy   | Two VPN tunnels per connection                  | Requires deliberate redundant connections |
| Cost         | VPN and data transfer charges                   | Port, provider and data transfer charges  |
| Best use     | Hybrid connectivity and backup                  | Enterprise-grade private connectivity     |

A common production architecture uses both.

Direct Connect provides primary connectivity, while Site-to-Site VPN provides backup connectivity.

### 6\. Hybrid Connectivity Between AWS and On-Premises Networks

Hybrid networking means connecting AWS infrastructure to infrastructure outside AWS.

This is particularly useful for organizations that:

* Have existing data centers.

* Run legacy applications.

* Need gradual migration to AWS.

* Maintain local databases.

* Require private communication between cloud and office networks.

### 6.1 Hybrid architecture with VPN

![AWS Direct Connect vs VPN: Which One Should You Choose?](https://images.openai.com/static-rsc-4/mzdydw9-s7eXQvFf6ZEcgK2c5K9dlL66Wjk41IIaXR6JFPVm8SsfkagvpYNIiDpRbyqBDKk8aHJRnrr5s6DgLdy_UPv9etF93BNltetSsF210O7GBow6tU53MVGZbUs0nxgUZZFaQRzjcaCoroos8pF2We08P0qDlILLhqpL3HyH8Xe7F4Gkr8KRV5BPv6Kr?purpose=fullsize)

Example:

```text
On-premises Network
192.168.0.0/16
        |
        |
   VPN Router
        |
        |
   IPsec VPN
        |
        |
 Transit Gateway
    /       \
   /         \
VPC-A       VPC-B
10.0.0.0/16 10.1.0.0/16
```

The on-premises router advertises `192.168.0.0/16` using BGP.

The AWS network advertises its reachable VPC prefixes back to the on-premises router.

The routing configuration allows both sides to communicate.

### 6.2 Hybrid architecture with Direct Connect

For larger organizations:

```text
             Data Center
                  |
                  |
            Core Router
                  |
                  |
            Direct Connect
                  |
                  |
          Direct Connect Gateway
                  |
                  |
             Transit GW
             /       \
            /         \
          VPC-A       VPC-B
```

This architecture provides a more predictable network path than ordinary internet-based VPN connectivity.

### 6.3 Hybrid networking considerations

Several components deserve special attention.

IP address planning

On-premises and AWS networks should use non-overlapping CIDR ranges whenever possible.

BGP routing

Dynamic routing helps maintain routes when network paths change.

DNS resolution

An on-premises server may need to resolve private AWS hostnames, and AWS workloads may need to resolve internal company domains.

Route 53 Resolver inbound and outbound endpoints can support these requirements.

High availability

Use redundant connectivity paths, VPN tunnels, Direct Connect connections, routers, and appropriate Availability Zones.

Security

Network connectivity does not automatically grant application access. Security Groups, Network ACLs, firewalls, and application authentication remain necessary.

Monitoring

Monitor VPN tunnel state, BGP sessions, packet loss, latency, throughput, and route changes.

### 7\. Implementing VPC Peering and VPN with Pulumi

We have already seen the TGW implementation. Let's look at the other networking resources you will commonly manage through Infrastructure as Code.

### 7.1 VPC Peering with Pulumi Python

Suppose you already have two VPC resources:

```python
import pulumi_aws as aws

vpc_a = aws.ec2.Vpc(
    "application-vpc",
    cidr_block="10.0.0.0/16",
)

vpc_b = aws.ec2.Vpc(
    "database-vpc",
    cidr_block="10.1.0.0/16",
)
```

Create a peering connection:

```python
peering = aws.ec2.VpcPeeringConnection(
    "application-database-peering",
    vpc_id=vpc_a.id,
    peer_vpc_id=vpc_b.id,
    auto_accept=True,
    tags={
        "Name": "application-database-peering",
    },
)
```

Configure routing:

```python
route_a = aws.ec2.Route(
    "application-to-database",
    route_table_id=route_table_a.id,
    destination_cidr_block="10.1.0.0/16",
    vpc_peering_connection_id=peering.id,
)

route_b = aws.ec2.Route(
    "database-to-application",
    route_table_id=route_table_b.id,
    destination_cidr_block="10.0.0.0/16",
    vpc_peering_connection_id=peering.id,
)
```

Here, `route_table_a` and `route_table_b` represent route tables created for the corresponding VPCs.

For cross-account peering, use the appropriate accepter-side configuration and AWS provider credentials for the peer account. `auto_accept=True` is suitable only when the connection can be accepted by the same AWS account.

### 7.2 Site-to-Site VPN with Pulumi Python

Let's create a VPN connection using a Virtual Private Gateway.

Assume that you already have a VPC and know the public IP of your on-premises VPN router.

```python
import pulumi_aws as aws

# External VPN router
customer_gateway = aws.ec2.CustomerGateway(
    "office-customer-gateway",
    type="ipsec.1",
    ip_address="203.0.113.10",
    bgp_asn=65000,
    tags={
        "Name": "office-customer-gateway",
    },
)

# AWS VPN endpoint
vpn_gateway = aws.ec2.VpnGateway(
    "main-vpn-gateway",
    vpc_id=vpc.id,
    amazon_side_asn=64512,
    tags={
        "Name": "main-vpn-gateway",
    },
)

# VPN connection
vpn = aws.ec2.VpnConnection(
    "office-vpn",
    type="ipsec.1",
    customer_gateway_id=customer_gateway.id,
    vpn_gateway_id=vpn_gateway.id,
    static_routes_only=False,
    tags={
        "Name": "office-vpn",
    },
)

pulumi.export("vpn_id", vpn.id)
pulumi.export("vpn_gateway_id", vpn_gateway.id)
```

This example creates a BGP-based VPN connection.

For production, you must also configure the external router using the downloaded VPN configuration, configure route propagation on VPC route tables, and verify both tunnels and BGP sessions.

For a TGW-based VPN, use `transit_gateway_id` instead of `vpn_gateway_id` in the VPN connection resource and configure the corresponding TGW route-table association and propagation.

Important: Creating a VPN resource does not configure your on-premises router. That side requires its own configuration.

### 7.3 Direct Connect with Pulumi

Direct Connect is different from the other resources because physical connectivity must already exist or be provisioned through an AWS Direct Connect partner.

Pulumi can manage the logical AWS resources.

For example, after obtaining a supported Direct Connect connection ID:

```python
import pulumi_aws as aws

dx_gateway = aws.directconnect.Gateway(
    "production-dx-gateway",
    name="production-dx-gateway",
    amazon_side_asn="64512",
)

transit_vif = aws.directconnect.TransitVirtualInterface(
    "production-transit-vif",
    connection_id="dxcon-12345678",
    dx_gateway_id=dx_gateway.id,
    name="production-transit-vif",
    vlan=100,
    address_family="ipv4",
    bgp_asn=65000,
)

pulumi.export("dx_gateway_id", dx_gateway.id)
pulumi.export("transit_vif_id", transit_vif.id)
```

This is a configuration skeleton, not a complete Direct Connect deployment. The connection must exist, the VLAN must be valid and available, and the customer router must establish the corresponding BGP session. You also need to associate the Direct Connect Gateway with the intended Transit Gateway.

For the relevant Pulumi resources, see the [Transit Virtual Interface documentation](https://www.pulumi.com/registry/packages/aws/api-docs/directconnect/transitvirtualinterface/?utm_source=chatgpt.com).

### 8\. Production SaaS Networking Architecture

Now let's bring these concepts together.

Imagine you're building a multi-tenant SaaS platform.

Your application has:

* Public-facing APIs.

* Background workers.

* Databases.

* Monitoring infrastructure.

* Internal management services.

* Separate environments for development and production.

You want to isolate infrastructure while maintaining controlled communication between services.

### 8.1 Recommended multi-VPC architecture

![What‘s new in Cloud Foundations network module: security groups, Route 53 Resolver, Transit Gateway connect attachment, Direct Connect gateway, combined inspection of north-south and east-west traffic, centralized inspection of ingress traffic, network deployment in non-main regions | 亚马逊AWS官方博客](https://images.openai.com/static-rsc-4/Uy-AKyvJ54RACjvzSI6sIIQ7gfpS6xx6HaOxHoIosumCR4bpJ4LiSxWgx0I1Vwfqour5_gN-OxvoGj7vVw4DcEZljYy7Upy5PjkUM5sNhhvOHHKdFv_80jnBLDT_x-XBgg13vgbdkPwIr8GWGo46FIlwB8yNQ5ZGBdgp4no6TyBUueMYRqIyRYa57E2dmALU?purpose=fullsize)

Consider the following network design:

```text
                    AWS Organization
                           |
                    Network Account
                           |
                    Transit Gateway
                           |
       ┌───────────────────┼────────────────────┐
       |                   |                    |
       |                   |                    |
   Production           Shared              Development
     VPC               Services                 VPC
 10.0.0.0/16          10.2.0.0/16           10.3.0.0/16
       |                   |                    |
   ┌───┴────┐          ┌───┴────┐           ┌───┴────┐
   |        |          |        |           |        |
  ECS     RDS       Monitoring DNS         ECS    Testing
```

We can add a separate inspection VPC:

```text
                Transit Gateway
                      |
                Inspection VPC
                      |
             AWS Network Firewall
                      |
                NAT Gateway
                      |
                  Internet
```

This architecture enables centralized traffic inspection and outbound internet access.

### 8.2 Network segmentation

For a SaaS platform, I recommend separating networks according to their responsibilities.

| VPC             | CIDR        | Responsibility                            |
| --------------- | ----------- | ----------------------------------------- |
| Production      | 10.0.0.0/16 | Production applications                   |
| Database        | 10.1.0.0/16 | Database infrastructure                   |
| Shared services | 10.2.0.0/16 | Monitoring, DNS, internal tools           |
| Development     | 10.3.0.0/16 | Development workloads                     |
| Inspection      | 10.4.0.0/16 | Traffic inspection and centralized egress |
| Management      | 10.5.0.0/16 | Administrative access                     |

The exact separation depends on your security requirements and operational complexity. For smaller SaaS platforms, application and database subnets within one VPC can be sufficient.

### 8.3 Tenant isolation: Should every customer have a separate VPC?

This is an important architectural decision.

There are three common approaches.

Approach A — Shared VPC

All tenants use the same application infrastructure.

```text
Shared VPC
    |
   ECS
    |
Multi-tenant application
    |
 PostgreSQL
    |
tenant_id separates customer data
```

Advantages:

* Lower infrastructure costs.

* Easier deployment and maintenance.

* Efficient resource utilization.

Disadvantages:

* Requires strong application-level tenant isolation.

* Shared network infrastructure.

* More complex noisy-neighbor management.

Approach B — Dedicated VPC per tenant

Each customer gets an independent VPC.

```text
Transit Gateway
   |
   ├── Tenant A VPC
   |
   ├── Tenant B VPC
   |
   └── Tenant C VPC
```

Advantages:

* Strong network isolation.

* Independent routing and security policies.

* Useful for enterprise customers with private connectivity requirements.

Disadvantages:

* Higher operational complexity.

* Additional networking costs.

* CIDR allocation and route management become challenging.

Approach C — Hybrid multi-tenant architecture

This is often a practical SaaS architecture.

```text
              SaaS Platform
                    |
              Transit Gateway
                    |
        ┌───────────┴────────────┐
        |                        |
    Shared VPC               Dedicated VPCs
        |                        |
   Standard tenants        Enterprise tenants
        |                        |
  Shared application       Dedicated services
  infrastructure           and databases
```

Standard customers use shared infrastructure, while enterprise customers can receive dedicated network environments.

### 8.4 Cross-account networking

For production SaaS platforms, consider using AWS Organizations and separate AWS accounts.

Example:

```text
AWS Organization
│
├── Network Account
│   └── Transit Gateway
│
├── Production Account
│   ├── Production VPC
│   └── Database VPC
│
├── Development Account
│   └── Development VPC
│
└── Shared Services Account
    └── Monitoring VPC
```

You can share a Transit Gateway with other AWS accounts using AWS Resource Access Manager (AWS RAM).

The network account owns the Transit Gateway, while authorized accounts create their own VPC attachments.

This centralizes network governance without requiring all infrastructure to reside in one AWS account.

### 8.5 Cross-region networking

Suppose your SaaS application operates in:

* Frankfurt: `eu-central-1`

* Virginia: `us-east-1`

Each Region has its own Transit Gateway.

```text
       Frankfurt Region
          eu-central-1
               |
           TGW-EU
               |
               |
        TGW Peering
               |
               |
           TGW-US
               |
       Virginia Region
          us-east-1
```

Transit Gateway Peering allows communication between Transit Gateways in different Regions.

Important considerations:

* TGW peering does not provide automatic transitive routing through the peer gateway.

* You need routes on both Transit Gateway route tables.

* You need routes in the participating VPC route tables.

* CIDR ranges must be planned carefully.

* Cross-Region data transfer charges apply.

* Cross-Region latency affects application design.

For multi-Region SaaS platforms, use regional application deployments and avoid making every application request depend on cross-Region communication.

### 9\. Troubleshooting Multi-VPC Connectivity

When two VPCs cannot communicate, don't immediately assume the Transit Gateway or peering connection is broken.

Check each layer independently.

| Layer              | What to verify                                              |
| ------------------ | ----------------------------------------------------------- |
| VPC attachment     | Is it available and correctly attached?                     |
| VPC route table    | Does the destination CIDR point to the correct target?      |
| TGW route table    | Is the destination route present?                           |
| TGW association    | Is the attachment associated with the intended route table? |
| TGW propagation    | Is route propagation configured where required?             |
| Security Group     | Are the source and destination rules correct?               |
| Network ACL        | Are inbound and outbound traffic permitted?                 |
| DNS                | Can the destination hostname resolve?                       |
| VPN                | Are both tunnels and BGP sessions operational?              |
| On-premises router | Are routes advertised and accepted?                         |

### Useful AWS CLI commands

Inspect Transit Gateways:

```bash
aws ec2 describe-transit-gateways
```

Inspect attachments:

```bash
aws ec2 describe-transit-gateway-attachments
```

Inspect TGW route tables:

```bash
aws ec2 describe-transit-gateway-route-tables
```

Inspect routes:

```bash
aws ec2 search-transit-gateway-routes \
  --transit-gateway-route-table-id tgw-rtb-12345678 \
  --filters Name=state,Values=active
```

Inspect VPN tunnels:

```bash
aws ec2 describe-vpn-connections \
  --vpn-connection-ids vpn-12345678
```

Inspect VPN telemetry:

```bash
aws ec2 describe-vpn-connections \
  --vpn-connection-ids vpn-12345678 \
  --query 'VpnConnections[].VgwTelemetry'
```

Inspect peering:

```bash
aws ec2 describe-vpc-peering-connections
```

Inspect Direct Connect virtual interfaces:

```bash
aws directconnect describe-virtual-interfaces
```

### 10\. Important architecture decisions

Here is a practical comparison to help choose the right networking technology.

| Requirement                                | Recommended technology               |
| ------------------------------------------ | ------------------------------------ |
| Two VPCs need private communication        | VPC Peering                          |
| Several VPCs need centralized connectivity | Transit Gateway                      |
| Cross-account VPC networking               | Transit Gateway + AWS RAM            |
| Cross-Region VPC connectivity              | TGW Peering                          |
| Connect an office to AWS                   | Site-to-Site VPN                     |
| Dedicated enterprise connectivity          | Direct Connect                       |
| Encrypted connectivity over internet       | Site-to-Site VPN                     |
| Centralized network inspection             | Transit Gateway + Inspection VPC     |
| Multi-tenant SaaS isolation                | Shared and dedicated VPC combination |
| Multi-account network governance           | AWS Organizations + RAM + TGW        |

### VPC Peering vs Transit Gateway

![Considerations for a Hub and Spoke Model When Deploying Infrastructure in the Cloud | Info-Tech Research Group](https://images.openai.com/static-rsc-4/s7XQN8UKVXRK-RdNJ2QZPHKtm_htW_V_2_wMh8UlaqiB_nUVnEwbrzvINsQMdC9r_8EY_V1834GgTZTuM-kFeN0kXe0TnZ1g07x5uXxBxEhsRhEMJdInbyGZwho4k23CTmpWPsfku4usVov9Yi70WdIQ-wgDlGr2GAANJBHivuuI_85nEYIiWJBfLwpiErKq?purpose=fullsize)

![AWS — Transit Gateway Overview. Introduction to AWS Transit Gateway —… | by Ashish Patel | Awesome Cloud | Medium](https://images.openai.com/static-rsc-4/52g0mSGDVUGfOpeaI0DnSIspvfNc7qxTi-wz-QGmwzeRbA4t57Ie3H9_OReXJ2v-VHkF1MW-8xbFcI1173GiZrpTEk9hscJnIPijK-JOY-tYo31TL8es-H2DdxFO0vuMXve3aGVMwp3lJZh7sGnQkr-bs3NxqAF1Ykh0BFa8LlPkqdhlncUdftmqGciMAFW0?purpose=fullsize)

![AWS Transit Gateway (TGW) Explained](https://images.openai.com/static-rsc-4/8UugfNUeNvUAo30S4tdnyW4r7eEJcYrPoJdr0nFWvxf4QVJHsPrtaQEg1kfZ5lxaP2RnRBrjWCszKCcdrALfnCBQS9N-UOCyy8xSKDQAqUAcg_PADLnHwGpfoV161j7ZpS7KzjzcVdzHWeQ22bDxoWnMKeYUElzGncJwZ90OPtTqZOsh3U8GFdsqB_O6DLr9?purpose=fullsize)

![Configuraciones de emparejamiento de VPC con rutas a una VPC completa - Amazon Virtual Private Cloud](https://images.openai.com/static-rsc-4/-NYnR2ppHtV02I5_pqK-xP6UNMoW-TzNpsDypPAkAGPmTgjK0HH09ycreM_VjivFnpjTB4lbCTF-Onavf1R13BTMDKsN6inyD8tKvaXHKR5jj5a9-gq3ixecw9Gly_tVLgM7Fb99fUzwQlNiQYg_i0lBbvlWDED0BRM09tcW4LNZh3kFA3wIh7oleNpwikb1?purpose=fullsize)

![Field Notes: How to Scale Your Networks on Amazon Web Services | AWS Architecture Blog](https://images.openai.com/static-rsc-4/8yOm1AgGb4iryK94mAxD85kjpjnCFoqpJlYj1vi03uhqMq7ShpaRnvm029U_C-HlkYzGRJpkEFi9OOcaUCAPo7dev2nN0GNV-OoZtjejk7wGdJFXOWsTSOjJ677Iq8Wl2mWnFV8-XXeDqJAuxVl2yP6MFZYZKzUo4DNTwSzDK9TYVfVnTJKbSZWlcHs8FglH?purpose=fullsize)

![Field Notes: How to Scale Your Networks on Amazon Web Services | AWS Architecture Blog](https://images.openai.com/static-rsc-4/ftB1bIaJtoi4C2-pJvwQ7alUZcdL3sliTFhbpu2cgvjJ0pNKWN_FD4KqcffU9Qy6Y2PYARslDcfVUU147VpBGogdhEWF9GTp8Bb2YKon3DN7wvf2AzX4p0OH4RpgRkwmlDYf3T4iQHTxg5-1agKC343U8uOn7SYNnk0wbxkdrYvr6wUG_5EqQJTZMRu3gjKQ?purpose=fullsize)

![AWS — Difference between VPC Peering and Transit Gateway | by Ashish Patel | Awesome Cloud | Medium](https://images.openai.com/static-rsc-4/y3VRrOqvZ8o3uOzwqTNU0-hfZnTZDdr8VIH1-Y-olzKPpV1HVtG_vpOOmKm_uuxn1CLGf-ei2eRqi_KcQS727Ga54p83qb5kBB2Kd6AhJ1ajDfT-jeZjwCqfdsNpyxH-ZGNbAHb9y9Ua8iBO_bBaAzeEm4zuY-2gMC0jzbm121y_mJsLDBX8FCymJroM0VyO?purpose=fullsize)

![What is VPC Peering? | Kentik](https://images.openai.com/static-rsc-4/5G1iGjOXD5STQnaPKCsMEqpjhl6yym2LUp6YDbq77U80M27l1WAVRNOfqW0yUAMaFEqfA_mPgROZPvVfLIgKmkWB_i8HLrC_pgwL3JaaOKr1JcaM2leLGyYgA2gQioU0RwLeAdCU3wp7ZOi_RD-4_C3s-52zsw_ouGVhScl39cKNRbqrRx-pAtL-DjvQDgTk?purpose=fullsize)

![Automate Networking foundation in multi-account environments | Networking & Content Delivery](https://images.openai.com/static-rsc-4/ui_z17187928enrdvhhOEeNbJ0qXZ_4dwZSjQycloxVyovGXdtxTgZhUfH-GClLr-StxROLdQvDMSfonv0Gk038s9EOTAGGX9pZtS6lbBtLMAOl_9SLYtj1AtwgURCmrYbWEpK1uJN1VSJ1Lu7kBeNIT3Sf7aDfst9EET5p5DL0mFsjubfuxr2FDSr_MyW8z?purpose=fullsize)

| Feature                | VPC Peering                         | Transit Gateway                               |
| ---------------------- | ----------------------------------- | --------------------------------------------- |
| Architecture           | Point-to-point                      | Hub-and-spoke                                 |
| Transitive routing     | No                                  | Yes                                           |
| Multiple VPCs          | Individual connections              | Centralized attachments                       |
| Cross-account          | Yes                                 | Yes                                           |
| Cross-Region           | Yes                                 | Via TGW peering                               |
| Network segmentation   | Individual route tables             | Multiple TGW route tables                     |
| Operational complexity | Grows with connections              | Centralized management                        |
| Cost                   | No hourly peering connection charge | Hourly attachment and data processing charges |

For larger multi-VPC environments, Transit Gateway is generally the better choice. AWS Documentation +1

### 11\. Pulumi production architecture recommendations

When implementing these architectures with Pulumi, I recommend organizing your projects into reusable components.

For example:

```text
infrastructure/
│
├── networking/
│   ├── __main__.py
│   ├── config.py
│   └── components/
│       ├── vpc.py
│       ├── transit_gateway.py
│       ├── vpc_attachment.py
│       ├── vpn.py
│       └── routing.py
│
├── environments/
│   ├── development/
│   ├── staging/
│   └── production/
│
└── shared/
    ├── tags.py
    └── networking_config.py
```

Useful Pulumi concepts:

* Components: Create reusable VPC and Transit Gateway components.

* Stacks: Separate development, staging and production.

* Configuration: Store CIDRs, Region names and account IDs.

* Stack references: Share network outputs between infrastructure projects.

* Secrets: Protect credentials and sensitive configuration.

* Imports: Bring existing AWS networking resources under Pulumi management.

For example, you could build a reusable component:

```python
class NetworkComponent(pulumi.ComponentResource):
    def __init__(
        self,
        name,
        cidr,
        opts=None,
    ):
        super().__init__(
            "custom:network:VPC",
            name,
            None,
            opts,
        )

        self.vpc = aws.ec2.Vpc(
            f"{name}-vpc",
            cidr_block=cidr,
            enable_dns_support=True,
            enable_dns_hostnames=True,
            opts=pulumi.ResourceOptions(
                parent=self,
            ),
        )

        self.register_outputs({
            "vpc_id": self.vpc.id,
        })
```

You can extend this component to provision subnets, route tables, gateways and security boundaries.

For a more complete reference architecture, Pulumi provides an official [AWS hub-and-spoke networking example](https://www.pulumi.com/dev/examples/aws-py-hub-and-spoke-network/?utm_source=chatgpt.com). Pulumi Examples +1

Implementation correction: In the earlier three-VPC TGW example, the `MainRouteTableAssociation` approach should not be used to associate multiple subnets with a custom route table. Use `aws.ec2.RouteTableAssociation` with `subnet_id` and `route_table_id` for each intended workload subnet. Create separate workload subnets and explicitly associate them with the appropriate route table.

### 12\. Key takeaways

### What you should understand after Module 6

* VPC Peering: Direct connectivity between two VPCs, without transitive routing.

* Transit Gateway: Centralized routing between multiple VPCs and external networks.

* TGW Route Tables: Control how traffic is forwarded between attachments using association and propagation.

* Site-to-Site VPN: Encrypted IPsec connectivity between AWS and external networks.

* Direct Connect: Dedicated network connectivity for enterprise environments.

* Hybrid Networking: Integrates AWS with on-premises infrastructure.

* Production SaaS Networking: Uses network segmentation, centralized routing, account isolation and controlled connectivity.

* Pulumi: Allows repeatable, version-controlled deployment of networking infrastructure.

### Recommended AWS documentation

These are useful references for deeper technical understanding:

* [VPC Peering](https://docs.aws.amazon.com/vpc/latest/peering/what-is-vpc-peering.html?utm_source=chatgpt.com)

* [AWS Transit Gateway](https://docs.aws.amazon.com/vpc/latest/tgw/what-is-transit-gateway.html?utm_source=chatgpt.com)

* [AWS Site-to-Site VPN](https://docs.aws.amazon.com/vpn/latest/s2svpn/VPC_VPN.html?utm_source=chatgpt.com)

* [AWS Direct Connect](https://docs.aws.amazon.com/directconnect/latest/UserGuide/Welcome.html?utm_source=chatgpt.com)

* [AWS VPC Connectivity Options](https://docs.aws.amazon.com/whitepapers/latest/aws-vpc-connectivity-options/introduction.html?utm_source=chatgpt.com)

* [Pulumi AWS Provider Reference](https://www.pulumi.com/registry/packages/aws/?utm_source=chatgpt.com)

Next module: Module 7 — VPC Monitoring and Troubleshooting

We will cover VPC Flow Logs, CloudWatch, Reachability Analyzer, Network Access Analyzer, traffic analysis, connectivity debugging, and practical AWS CLI and Pulumi Python implementations.
