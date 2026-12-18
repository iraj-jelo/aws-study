### Module 8 — Production VPC Architecture

AWS Networking · Beginner–Intermediate to Advanced · Pulumi Python · Multi-Account · SaaS Networking

![Architecture overview - Landing Zone Accelerator on AWS](https://images.openai.com/static-rsc-4/Qs47lfHRf8SR-ayy_wQFtT_HJxuZos8NpH_HQHj5oGLcihzXw2Ev7fyEZvzz8HObF3i9-5BpJBxyNbEvY5_9OyXC4BpaJudPyE5xa5H_MWdAPSMC4f2GcJ_ivm7VhGnSZoom4lsCjMdN-CCTh60UqefhM7NqxD-98PXuRjUOlcfeHT7ugyZafhY6jfk8mvVE?purpose=fullsize)

### 1\. Introduction

So far, we have explored the individual building blocks of AWS networking:

* VPCs, CIDR ranges, subnets and Availability Zones.

* Internet Gateways, NAT Gateways and route tables.

* Security Groups and Network ACLs.

* DNS, DHCP and Route 53 Resolver.

* Gateway Endpoints, Interface Endpoints and PrivateLink.

* VPC Peering, Transit Gateway, VPN and Direct Connect.

* VPC Flow Logs, Reachability Analyzer and network monitoring.

Now we will combine these concepts to design production networking architectures.

A production VPC is not simply a VPC containing public and private subnets. It is part of a larger networking environment involving multiple AWS accounts, applications, security boundaries, shared services, internet connectivity and operational requirements.

Our primary objectives are:

* Availability: Applications must continue operating when an Availability Zone becomes unavailable.

* Isolation: Applications and tenants must not access unauthorized networks.

* Scalability: Networking should accommodate growing applications and infrastructure.

* Security: Ingress, egress and internal communication must be controlled.

* Manageability: Networking should be centrally governed and automated.

* Cost efficiency: Avoid unnecessary NAT, Transit Gateway and data-transfer expenses.

### 2\. Designing Multi-AZ Production VPCs

### 2.1 Why Multi-AZ architecture matters

An AWS Region contains multiple Availability Zones (AZs).

An Availability Zone consists of one or more physically separate data centers with independent infrastructure.

If an application runs entirely inside one AZ, an infrastructure failure affecting that AZ can make the application unavailable.

Production workloads should distribute their resources across multiple AZs.

![Use a City Planning Analogy to Visualize and Create your Cloud Architecture | AWS Architecture Blog](https://images.openai.com/static-rsc-4/M2aAEnIKN_XfGoya6gOFnDIiwPwBD1wnl2ECVO4Sti1lu8F8RYCejc9JiptTbciAkb7qAeyNVWTN69NDr1IVvupNouZbXa4PbvnU2wbz-x-XsyvAnzF_5TKRYj7n3qFKYi4nKLQDlBpd7LD_ta8fjIG76N6j89kmhYdGWRw3KzorrWxsQ4D-giKXa1FIgYZN?purpose=fullsize)

Consider a production VPC:

```text
VPC: 10.0.0.0/16
Region: eu-central-1

Availability Zone A
├── Public Subnet       10.0.1.0/24
├── Private App Subnet  10.0.11.0/24
└── Private DB Subnet   10.0.21.0/24

Availability Zone B
├── Public Subnet       10.0.2.0/24
├── Private App Subnet  10.0.12.0/24
└── Private DB Subnet   10.0.22.0/24

Availability Zone C
├── Public Subnet       10.0.3.0/24
├── Private App Subnet  10.0.13.0/24
└── Private DB Subnet   10.0.23.0/24
```

This design provides:

* Three independent AZ deployment locations.

* Separate network segments for public, application and database resources.

* Space for horizontal scaling.

* Better resilience against AZ failures.

You should generally deploy production workloads across at least two AZs. Three AZs are useful where supported and justified by availability requirements and cost.

### 2.2 Subnet responsibilities

A production VPC commonly contains three subnet categories.

| Subnet              | Resources                                      | Internet exposure                         |
| ------------------- | ---------------------------------------------- | ----------------------------------------- |
| Public              | ALB, NAT Gateway, public-facing infrastructure | Direct routing through IGW                |
| Private application | ECS, EC2, internal services                    | Usually outbound through NAT or endpoints |
| Private database    | RDS, database infrastructure                   | No direct internet route                  |

The distinction is important.

For example, consider an application running in ECS Fargate:

```text
Internet
   |
   v
Internet Gateway
   |
   v
Public Application Load Balancer
   |
   v
Private ECS Tasks
   |
   v
Private RDS Database
```

The application tasks do not need public IP addresses.

The ALB receives public traffic and forwards authorized requests to the private application.

### 2.3 High availability and NAT Gateways

A common production design deploys one NAT Gateway per AZ.

![AWS Global Load Balancing and High Availability Architecture | Daniel López Azaña Portfolio](https://images.openai.com/static-rsc-4/l0u84SbKT41qOucs-CagjhTIj4vK1mms2TkjpUPBnP5TBKLIEizCntbAyLJCwJUKl6CMhoc4HQREGq7N4Okr3KioSOmeeQvyPVD0CG74-DMv2vTPJ0uUGTj4LLTC3SUYBmV3vRx06YX_FSoBFw-0IrjJFfmHCMjrmah_OqrN1Rpa1zE5VzkrMKCDMZb-L8VE?purpose=fullsize)

For example:

```text
AZ-A
├── Public Subnet A
│   └── NAT Gateway A
└── Private Subnet A
    └── Route: 0.0.0.0/0 -> NAT Gateway A

AZ-B
├── Public Subnet B
│   └── NAT Gateway B
└── Private Subnet B
    └── Route: 0.0.0.0/0 -> NAT Gateway B
```

Why deploy one NAT Gateway per AZ?

Suppose AZ-A fails.

If private resources in AZ-B depend on the NAT Gateway in AZ-A, they may lose outbound internet connectivity.

With a NAT Gateway in each AZ, private resources can use their local AZ's NAT Gateway.

Production recommendation: Prefer AZ-local NAT routing for workloads requiring resilient outbound internet access. A single shared NAT Gateway can be an intentional cost-saving choice for non-production environments.

### 3\. Multi-Account AWS Networking

### 3.1 Why use multiple AWS accounts?

For small applications, deploying everything into one AWS account may be sufficient.

However, production organizations often separate infrastructure into multiple accounts.

Reasons include:

* Security isolation.

* Different teams and responsibilities.

* Independent billing and cost allocation.

* Reduced blast radius.

* Regulatory and compliance boundaries.

* Different deployment and operational lifecycles.

AWS Organizations allows you to manage multiple AWS accounts under one organization.

A possible structure:

![AWS Organizations in Production: Structure, SCP Evaluation, and Landing Zone Gotchas | Rafael Gross](https://images.openai.com/static-rsc-4/exKMfJHIfRTMyVPT5oi0pMRAUwBvpqEXdDQsJ5KqXdYxc3H_mqB4UH5SFZN4Dx8bNy4rSbbTkSEbwgy-9zwRef-1mecXWuxcevc0zD_LDxWaFSlxaDWzwh2NbHlxuHhN_P5B1-JNC37UHJp5n4Cd_v3ph0UVW3LGCfcYhc07YcbxhkCrUbqznLXVeQPEWdYm?purpose=fullsize)

```text
AWS Organization
│
├── Management Account
│
├── Security OU
│   ├── Security Account
│   └── Log Archive Account
│
├── Infrastructure OU
│   ├── Network Account
│   └── Shared Services Account
│
├── Production OU
│   ├── Production Account
│   └── Production Data Account
│
└── Development OU
    ├── Development Account
    └── Testing Account
```

The important architectural decision is that networking infrastructure can be separated from application infrastructure.

### Network account

Responsible for:

* Central Transit Gateway.

* Centralized network inspection.

* Shared ingress and egress.

* DNS Resolver endpoints.

* Shared network connectivity.

### Production account

Responsible for:

* Production VPCs.

* ECS/EKS workloads.

* Application Load Balancers.

* RDS databases.

* Application-specific security groups.

### Development account

Responsible for:

* Development VPCs.

* Testing infrastructure.

* CI/CD environments.

* Temporary application deployments.

This separation prevents application teams from having unrestricted control over the organization's network infrastructure.

### 3.2 AWS Organizations and Control Tower

Two AWS services are particularly relevant:

* AWS Organizations: Organizes AWS accounts, organizational units and Service Control Policies (SCPs).

* AWS Control Tower: Helps establish and govern a multi-account AWS environment.

Control Tower provides a landing-zone approach with account provisioning, governance controls and integration with Organizations.

For production environments, this is often preferable to manually managing a large number of AWS accounts.

### 4\. Hub-and-Spoke Architecture

### 4.1 What is Hub-and-Spoke?

Hub-and-spoke is a networking architecture where multiple VPCs connect to a central networking component.

Instead of connecting every VPC directly to every other VPC, each VPC connects to a central hub.

![Building a Secure and Scalable Enterprise Landing Zone on AWS with DXC’s Multi-Account Strategy | AWS Partner Network (APN) Blog](https://images.openai.com/static-rsc-4/aq1Nfw3kck2yABI9LAp6eSf2vkZ5rob1yZvPrRrZS_Uf171Afe2Mu2WLWm6OQ9rDi5yo_ItdtO_ondnexfaXjlwq9IVOqju6upT9KPFrFzxnnsTy5vSWyBIJTjhZvHF5CoSD7dDeVQ-o-q-NlIqQ4sE0vRY1fqsfasbH33kWqvQ-KiAN_LTgNWXeN7Nz5mbv?purpose=fullsize)

Example:

```text
                  Network Account
                 ┌────────────────┐
                 │ Transit Gateway│
                 └───────┬────────┘
                         |
          ┌──────────────┼──────────────┐
          |              |              |
          v              v              v
     Production       Development    Shared Services
       VPC               VPC             VPC
          |              |               |
       ECS/RDS        Test Apps       DNS/Monitoring
```

Without a central hub, connecting six VPCs with full mesh connectivity requires up to 15 individual VPC peering connections.

The formula is:

Connections = \\frac{n(n-1)}{2}

Where is the number of VPCs.

With a hub-and-spoke model, each VPC needs one attachment to the central hub, assuming a single Transit Gateway and no additional interconnection requirements.

### 4.2 AWS Transit Gateway

AWS Transit Gateway is a central networking service that connects:

* Multiple VPCs.

* VPN connections.

* Direct Connect gateways.

* Other Transit Gateway-connected networks.

It provides centralized routing between connected networks.

### Transit Gateway components

| Component                   | Responsibility                              |
| --------------------------- | ------------------------------------------- |
| Transit Gateway             | Central networking hub                      |
| VPC Attachment              | Connects a VPC to the TGW                   |
| Transit Gateway Route Table | Controls traffic forwarding                 |
| Association                 | Associates an attachment with a route table |
| Propagation                 | Advertises routes into a route table        |

### Route table isolation

One important feature is that Transit Gateway route tables can control which networks communicate.

For example:

```text
Production Route Table
├── Production VPC
├── Shared Services VPC
└── Inspection VPC

Development Route Table
├── Development VPC
└── Shared Services VPC
```

This means development workloads can access shared services without automatically gaining access to production networks.

Important: Transit Gateway attachment alone does not guarantee isolation. You must design route-table associations, propagations, VPC routes and security policies together.

### 4.3 Pulumi Python: Creating a Transit Gateway

Install:

```bash
uv add pulumi pulumi-aws
```

Example:

```python

import pulumi
import pulumi_aws as aws

tgw = aws.ec2transitgateway.TransitGateway(
    "central-tgw",
    description="Central networking hub",
    amazon_side_asn=64512,
    auto_accept_shared_attachments="disable",
    default_route_table_association="disable",
    default_route_table_propagation="disable",
    dns_support="enable",
    vpn_ecmp_support="enable",
    tags={
        "Name": "central-tgw",
        "Environment": "production",
    },
)

pulumi.export("transit_gateway_id", tgw.id)
```

Notice that automatic route-table association and propagation are disabled.

This gives you explicit control over network segmentation.

To attach a VPC:

```python

attachment = aws.ec2transitgateway.VpcAttachment(
    "production-attachment",
    transit_gateway_id=tgw.id,
    vpc_id="vpc-0123456789abcdef0",
    subnet_ids=[
        "subnet-0123456789abcdef0",
        "subnet-0123456789abcdef1",
    ],
    dns_support="enable",
    ipv6_support="disable",
    tags={
        "Name": "production-attachment",
    },
)
```

Use one attachment subnet per participating AZ for a multi-AZ VPC attachment. Choose subnets that have sufficient address capacity and are dedicated to TGW attachment where practical.

For cross-account connectivity, share the Transit Gateway using AWS Resource Access Manager (RAM), then accept and create attachments according to your organization's governance model.

### 5\. Centralized Egress and Ingress

A major production networking decision is determining where internet traffic enters and leaves your AWS environment.

There are two main approaches:

* Decentralized networking: Each application VPC manages its own internet connectivity.

* Centralized networking: A dedicated networking account manages shared internet connectivity and traffic inspection.

### 5.1 Centralized egress architecture

Egress means outbound traffic from your AWS workloads to external destinations.

For example:

* ECS downloading container images.

* EC2 instances installing operating system updates.

* Applications calling external APIs.

* Workloads downloading packages from public repositories.

In a centralized egress architecture, application VPCs send internet-bound traffic through a Transit Gateway to a dedicated egress VPC.

![Creating a single internet exit point from multiple VPCs Using AWS Transit Gateway | Networking & Content Delivery](https://images.openai.com/static-rsc-4/-OJuL3dkMWZi80pWquxiwVrPA-obCuq5ubKTNnfbHOLysTKA-movadU3itOa-5OUGcKP_6SCe7DspHbKXpfyqSezvGp4omWN6odTFqqXm3W58BOJEM_qyHHeKJJCCGZw08apaJ7CUNCdYSwSEi8ZYttFZxQzTcsLTY10s7UPUt8GaKAwpW2wFqhd4zbgOBjV?purpose=fullsize)

```text
                    Internet
                       |
                       |
                 NAT Gateway(s)
                       |
                 Network Firewall
                       |
                  Egress VPC
                       |
                 Transit Gateway
                       |
          ┌────────────┼────────────┐
          |            |            |
          v            v            v
       Prod VPC      Dev VPC     Testing VPC
          |            |            |
        ECS           EC2          ECS
```

The egress VPC contains:

* NAT Gateways.

* Internet Gateway.

* AWS Network Firewall (optional).

* Public subnets.

* Private inspection or routing subnets.

* Transit Gateway attachments.

### Advantages

* Centralized outbound traffic monitoring.

* Centralized IP allowlisting.

* Consistent firewall policies.

* Easier security auditing.

* Reduced duplication of network controls.

For example, an organization may require all external API traffic to originate from a controlled set of Elastic IP addresses.

A centralized egress VPC makes that easier to implement.

### Disadvantages

* Transit Gateway processing costs.

* NAT Gateway processing costs.

* Additional data-transfer charges.

* More complicated routing.

* Potential dependency on shared infrastructure.

You should not automatically centralize egress for every application.

For a small SaaS application with two or three VPCs, individual NAT Gateways may be simpler and cheaper.

### 5.2 Centralized ingress architecture

Ingress means traffic entering your AWS environment from external clients.

A centralized ingress VPC can host shared internet-facing infrastructure.

For example:

```text
                    Internet
                       |
                  Route 53
                       |
                CloudFront / WAF
                       |
               Public Load Balancer
                       |
                 Ingress VPC
                       |
                 Transit Gateway
                       |
             ┌─────────┴─────────┐
             |                   |
             v                   v
        Production VPC       Other VPC
             |                   |
         ECS Services         APIs
```

A centralized ingress design can be useful when:

* Multiple application VPCs share a common entry point.

* Security inspection is mandatory.

* Applications require centralized traffic governance.

* You want to manage a shared API gateway or reverse-proxy layer.

However, centralized ingress is not always the best approach.

For many production SaaS systems, a decentralized ingress architecture is simpler:

```text
                  Internet
                     |
             Route 53 / CloudFront
                     |
          ┌──────────┴──────────┐
          |                     |
          v                     v
      Production VPC        Development VPC
          |                     |
       Public ALB             Test ALB
          |                     |
       Private ECS           Private ECS
```

Each account owns its application entry points, while central security policies can still be managed using AWS Firewall Manager.

AWS Prescriptive Guidance discusses both centralized network services and decentralized ingress approaches. AWS Prescriptive Guidance +1

### 5.3 Centralized traffic inspection

Organizations sometimes require all inter-VPC or internet-bound traffic to pass through inspection infrastructure.

Two important AWS services are:

* AWS Network Firewall: Managed network firewall for filtering and inspecting traffic.

* AWS Gateway Load Balancer: Distributes traffic to virtual security appliances.

A dedicated inspection VPC can inspect:

* Internet-bound traffic.

* Inter-VPC traffic.

* Hybrid connectivity traffic.

* Traffic between sensitive application environments.

![Architecture overview - Guidance for Cross Network Traffic Inspection with AWS Network Firewall](https://images.openai.com/static-rsc-4/201vTX12zCKzov7i4Of9pKKtpDprTviA2paM-aMIcN5aAcAkcOzctMAa4TeWAmD3yZ5y9Mat2GqRLiiI0hctlCQBFk7n0FaUm90K2A9JCmZ2V33XntlZtQR_9OawhRr-YDBM0GjHA4WXv3TSCpl5rMbbu9vaXseWGGyev_5xG9t_MBzwVJmH9r0Lfe8ryXxm?purpose=fullsize)

Important: Symmetric routing

Network appliances often need to see both directions of a network connection.

If outbound traffic passes through a firewall but return traffic bypasses it, stateful inspection may fail.

Transit Gateway appliance mode helps maintain flow symmetry for supported inspection architectures.

The complete design also needs carefully configured Transit Gateway route tables and VPC routing. AWS Prescriptive Guidance +1

### 6\. Shared Networking Services

A mature AWS environment usually contains services that are shared across multiple VPCs and accounts.

Rather than deploying these services repeatedly, you can centralize them.

![How FactSet handles networking for 1000+ AWS accounts | Networking & Content Delivery](https://images.openai.com/static-rsc-4/E5lyiQmbVZBx81nTQ1gxN5eeZxlxsuJ8okod0UcCkYjEXPOXLnHePV1FjnH1U4SuGgMots-owDrGbZshVOGRfrmiKVG3jqoCpx719IDm8T6avVtlDmrZGCMTR7m7EqhK3kQnxOPIPBc5wTCVXB_yZA9Xw2ZwamEvCBFHxlSG8eIVm5vgpEg1Hdq3Ev86gxCl?purpose=fullsize)

### 6.1 Shared Services VPC

A Shared Services VPC may contain:

| Service                   | Purpose                                  |
| ------------------------- | ---------------------------------------- |
| Route 53 Resolver         | Central DNS forwarding                   |
| AD / Directory Services   | Central identity integration             |
| Monitoring infrastructure | Shared observability                     |
| Internal APIs             | Shared application services              |
| CI/CD runners             | Internal deployment infrastructure       |
| Artifact repositories     | Shared package and image distribution    |
| Logging infrastructure    | Centralized network and application logs |

For example, your production and development VPCs may need to resolve the same internal DNS domains.

Instead of configuring independent DNS forwarding infrastructure in every VPC, you can deploy Route 53 Resolver endpoints and forwarding rules centrally.

### 6.2 Route 53 Resolver across accounts

Consider:

```text
                  Shared Services VPC
                  ┌───────────────────┐
                  │ Route 53 Resolver │
                  │ Inbound Endpoint  │
                  │ Outbound Endpoint │
                  └─────────┬─────────┘
                            |
                       Transit Gateway
                            |
              ┌─────────────┴─────────────┐
              |                           |
              v                           v
         Production VPC              Development VPC
              |                           |
        app.internal                dev.internal
```

You can share Resolver rules with other AWS accounts using AWS RAM.

This allows centrally managed DNS forwarding across multiple VPCs.

### 6.3 Shared VPCs

Another useful concept is VPC sharing.

AWS Resource Access Manager allows a VPC owner to share selected subnets with other accounts.

For example:

```text
Networking Account
       |
       v
    Shared VPC
       |
  ┌────┴────┐
  |         |
  v         v
Account A  Account B
  |         |
 EC2       ECS
```

The networking team controls the VPC, while participant accounts deploy resources into shared subnets.

This is useful when:

* Networking must be centrally managed.

* Teams do not need independent VPC configurations.

* Organizations want to reduce duplicated networking resources.

However, VPC sharing is not equivalent to independent network isolation. Resources in the shared VPC still need carefully designed security groups, NACLs and application-level boundaries. AWS Documentation +1

### 6.4 Transit Gateway sharing using AWS RAM

You can also share a Transit Gateway with other accounts.

The networking account creates the Transit Gateway and shares it with the organization.

Workload accounts can then create their own VPC attachments, subject to the network account's acceptance and routing policies.

A typical process:

* Create a Transit Gateway in the networking account.

* Create an AWS RAM resource share.

* Share the Transit Gateway with selected accounts or organizational units.

* Create VPC attachments in workload accounts.

* Accept attachments where required.

* Configure Transit Gateway route-table associations and propagations.

* Configure routes in the VPC route tables.

This separates network ownership from application ownership.

### 7\. Production SaaS Networking Architecture

Now let's apply everything to a real-world SaaS platform.

Consider a SaaS product with:

* Public API.

* Web frontend.

* Background workers.

* PostgreSQL database.

* Redis cache.

* AI-powered services.

* External API integrations.

* Multiple customers (tenants).

A possible technology stack:

| Layer              | AWS service               |
| ------------------ | ------------------------- |
| DNS                | Route 53                  |
| CDN                | CloudFront                |
| Web application    | S3 or ECS                 |
| API entry point    | ALB / API Gateway         |
| Application        | ECS Fargate               |
| Background jobs    | ECS / SQS                 |
| Database           | RDS PostgreSQL            |
| Cache              | ElastiCache               |
| Container registry | ECR                       |
| Secrets            | Secrets Manager           |
| Monitoring         | CloudWatch                |
| Networking         | VPC / NAT / VPC Endpoints |

### 7.1 SaaS network architecture

![AWS Fargate: When You Want Containers Without Managing Servers | by Yaswanth Reddy Arumulla | Mar, 2026 | Medium](https://images.openai.com/static-rsc-4/ARISpTGrRCEGoJwys--Tub7Qsete8_tCafve6N8XYtnW5MGGtiFqLeXxD-8Ed0Yguzm6ty9z2wMqqyF4lCUUn7H0CjcayJWqDEhs-4oVKPJDLaq4-uH4m5mZjb85x1_phthj0hXP5hD_yBGEdcyg6eRh_ISQnWPu6ucEI_rwIAkAqZHtWFHFIPLKbGkRN9XM?purpose=fullsize)

A production deployment might look like this:

```text
                         Internet
                            |
                         Route 53
                            |
                         CloudFront
                            |
                           WAF
                            |
                     Public Application
                     Load Balancer
                            |
             ┌──────────────┴──────────────┐
             |                             |
             v                             v
       Availability Zone A          Availability Zone B
       ┌─────────────────┐          ┌─────────────────┐
       │ Private App     │          │ Private App     │
       │ ECS Fargate     │          │ ECS Fargate     │
       │                 │          │                 │
       │ API Services    │          │ API Services    │
       │ Workers         │          │ Workers         │
       └────────┬────────┘          └────────┬────────┘
                |                            |
                └─────────────┬──────────────┘
                              |
                     Private Data Layer
                              |
                 ┌────────────┴────────────┐
                 |                         |
                 v                         v
             RDS PostgreSQL            Redis Cache
```

The main principle:

Only the required entry points should be publicly reachable.

Your application containers and databases should use private networking.

### 7.2 Tenant network isolation

One of the most important SaaS architecture decisions is tenant isolation.

Suppose your SaaS application has 100 customers.

How do you prevent Customer A from accessing Customer B's data or internal services?

There are three common isolation models.

### Model A — Pool isolation

All tenants share the same application infrastructure.

```text
                 Shared VPC
                     |
                ECS Cluster
                     |
               Shared API
                     |
               Shared Database
                /    |    \
               /     |     \
          Tenant A Tenant B Tenant C
```

Tenant isolation is enforced primarily through:

* Application authorization.

* Tenant-aware API access.

* Database tenant identifiers.

* PostgreSQL Row-Level Security (RLS), where appropriate.

* IAM policies and resource permissions.

Advantages:

* Lower infrastructure costs.

* Easy horizontal scaling.

* Efficient resource utilization.

* Simpler deployment operations.

Disadvantages:

* Greater responsibility for application-level isolation.

* Shared resource contention.

* A vulnerability in tenant authorization can affect multiple customers.

This is commonly suitable for early-stage and cost-conscious SaaS products.

### Model B — Silo isolation

Each tenant receives dedicated infrastructure.

```text
                   SaaS Platform
                         |
             ┌───────────┼───────────┐
             |           |           |
             v           v           v
          Tenant A    Tenant B    Tenant C
             |           |           |
           VPC A       VPC B       VPC C
             |           |           |
           ECS A       ECS B       ECS C
             |           |           |
           RDS A       RDS B       RDS C
```

Advantages:

* Stronger infrastructure isolation.

* Independent scaling.

* Easier customer-specific network policies.

* Better separation for some compliance requirements.

Disadvantages:

* Higher costs.

* More VPCs and networking resources.

* More complicated provisioning.

* Increased operational overhead.

This model is suitable for enterprise customers with dedicated infrastructure requirements.

### Model C — Bridge isolation

Bridge isolation combines shared and dedicated infrastructure.

For example:

```text
                  SaaS Platform
                       |
                Shared Services VPC
                       |
             ┌─────────┴──────────┐
             |                    |
             v                    v
       Standard Tenants      Enterprise Tenants
             |                    |
        Shared ECS          Dedicated VPC
        Shared API          Dedicated ECS
                             Dedicated RDS
```

Some components are shared, while sensitive customer workloads receive dedicated infrastructure.

This is often a practical compromise for growing SaaS companies.

AWS describes pool, silo and bridge isolation as major SaaS architectural models. SaaS Architecture Fundamentals +2

### 7.3 Choosing the right isolation level

| Requirement                                      | Recommended starting point                |
| ------------------------------------------------ | ----------------------------------------- |
| Small SaaS with many customers                   | Pool                                      |
| Enterprise customers with dedicated requirements | Silo                                      |
| Mixed customer requirements                      | Bridge                                    |
| Customer-specific private network integration    | Dedicated VPC or PrivateLink-based design |
| Strict account-level isolation                   | Separate AWS accounts                     |

An important distinction:

A dedicated VPC is not automatically a complete tenant security boundary.

You must also control IAM permissions, application authorization, database access, routing and service-to-service communication.

For example, an ECS task running in a tenant-specific VPC must not automatically receive permissions to access another tenant's S3 bucket or database.

### 7.4 PrivateLink for SaaS customers

Suppose an enterprise customer wants to access your SaaS API privately without sending traffic through the public internet.

AWS PrivateLink can help.

![Enabling New SaaS Strategies with AWS PrivateLink | AWS Partner Network (APN) Blog](https://images.openai.com/static-rsc-4/MFvFI6VIr1ddHLJX6HO9VWT3rGql9qpFebr0hq4KnczMXxqyfqqT-LfQtHd88wJyAllGNLHnegMD7_rC92ydhsGKotkmJ7DyUDSOjmOTNJ-_Jqs81yP4vFnYereHfXz-UP1EXx7oyqGMCAWIkBhg_lHNmizu-WFXm1nW8RDYBNyzQHAmxJbC6SnPge8gT-qy?purpose=fullsize)

Provider side:

```text
SaaS Provider VPC
       |
       v
Network Load Balancer
       |
       v
PrivateLink Endpoint Service
```

Customer side:

```text
Customer VPC
       |
       v
Interface VPC Endpoint
       |
       v
PrivateLink Endpoint Service
       |
       v
SaaS Application
```

Benefits:

* Private connectivity.

* No need for direct VPC peering.

* No need for overlapping-free CIDR routing between provider and consumer VPCs.

* Service-level connectivity rather than broad network connectivity.

* Better control over customer access.

This is particularly valuable for B2B SaaS products offering private API integrations.

### 8\. Pulumi Python — Reusable Production VPC Components

Now let's turn the architecture into reusable Infrastructure as Code.

Instead of creating every subnet, route table and NAT Gateway manually in every project, we can build a reusable Pulumi component.

The goal is to create something like:

```text
Production Infrastructure
│
├── VPC Component
│   ├── VPC
│   ├── Internet Gateway
│   ├── Public Subnets
│   ├── Private Application Subnets
│   ├── Private Route Tables
│   ├── NAT Gateways
│   └── Elastic IPs
│
├── Security Component
│   ├── ALB Security Group
│   ├── ECS Security Group
│   └── RDS Security Group
│
└── Application Infrastructure
    ├── ALB
    ├── ECS Cluster
    └── RDS
```

We will focus on the networking component.

### 8.1 Project structure

A reusable Pulumi project can have this structure:

```text
production-infrastructure/
│
├── Pulumi.yaml
├── Pulumi.production.yaml
├── __main__.py
│
├── components/
│   ├── __init__.py
│   ├── vpc.py
│   └── security.py
│
└── requirements.txt
```

The `vpc.py` module will contain our reusable VPC component.

### 8.2 Implementing the VPC component

Our component will create:

* One VPC.

* One Internet Gateway.

* Public subnets in multiple AZs.

* Private application subnets in multiple AZs.

* One public route table.

* One private route table per AZ.

* One NAT Gateway per AZ.

* Elastic IPs for NAT Gateways.

```python

# components/vpc.py

import pulumi
import pulumi_aws as aws

class ProductionVpc(pulumi.ComponentResource):

    def __init__(
        self,
        name: str,
        cidr_block: str,
        availability_zones: list[str],
        public_cidrs: list[str],
        private_cidrs: list[str],
        opts: pulumi.ResourceOptions | None = None,
    ):
        super().__init__(
            "custom:network:ProductionVpc",
            name,
            None,
            opts,
        )

        if not (
            len(availability_zones)
            == len(public_cidrs)
            == len(private_cidrs)
        ):
            raise ValueError(
                "AZ and subnet CIDR lists must have equal lengths"
            )

        if len(availability_zones) < 2:
            raise ValueError(
                "Production VPC requires at least two AZs"
            )

        self.vpc = aws.ec2.Vpc(
            f"{name}-vpc",
            cidr_block=cidr_block,
            enable_dns_support=True,
            enable_dns_hostnames=True,
            tags={"Name": name},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.igw = aws.ec2.InternetGateway(
            f"{name}-igw",
            vpc_id=self.vpc.id,
            opts=pulumi.ResourceOptions(parent=self),
        )

        public_rt = aws.ec2.RouteTable(
            f"{name}-public-rt",
            vpc_id=self.vpc.id,
            routes=[
                {
                    "cidr_block": "0.0.0.0/0",
                    "gateway_id": self.igw.id,
                }
            ],
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.public_subnets = []
        self.private_subnets = []
        self.nat_gateways = []

        for index, az in enumerate(availability_zones):

            # Public subnet
            public_subnet = aws.ec2.Subnet(
                f"{name}-public-{index}",
                vpc_id=self.vpc.id,
                cidr_block=public_cidrs[index],
                availability_zone=az,
                map_public_ip_on_launch=True,
                opts=pulumi.ResourceOptions(parent=self),
            )

            aws.ec2.RouteTableAssociation(
                f"{name}-public-assoc-{index}",
                subnet_id=public_subnet.id,
                route_table_id=public_rt.id,
                opts=pulumi.ResourceOptions(parent=self),
            )

            # Elastic IP for NAT
            eip = aws.ec2.Eip(
                f"{name}-nat-eip-{index}",
                domain="vpc",
                opts=pulumi.ResourceOptions(parent=self),
            )

            # NAT Gateway
            nat = aws.ec2.NatGateway(
                f"{name}-nat-{index}",
                subnet_id=public_subnet.id,
                allocation_id=eip.id,
                opts=pulumi.ResourceOptions(
                    parent=self,
                    depends_on=[self.igw],
                ),
            )

            # Private subnet
            private_subnet = aws.ec2.Subnet(
                f"{name}-private-{index}",
                vpc_id=self.vpc.id,
                cidr_block=private_cidrs[index],
                availability_zone=az,
                opts=pulumi.ResourceOptions(parent=self),
            )

            # Private route table
            private_rt = aws.ec2.RouteTable(
                f"{name}-private-rt-{index}",
                vpc_id=self.vpc.id,
                routes=[
                    {
                        "cidr_block": "0.0.0.0/0",
                        "nat_gateway_id": nat.id,
                    }
                ],
                opts=pulumi.ResourceOptions(parent=self),
            )

            aws.ec2.RouteTableAssociation(
                f"{name}-private-assoc-{index}",
                subnet_id=private_subnet.id,
                route_table_id=private_rt.id,
                opts=pulumi.ResourceOptions(parent=self),
            )

            self.public_subnets.append(public_subnet)
            self.private_subnets.append(private_subnet)
            self.nat_gateways.append(nat)

        self.register_outputs({
            "vpc_id": self.vpc.id,
            "public_subnet_ids": [
                subnet.id for subnet in self.public_subnets
            ],
            "private_subnet_ids": [
                subnet.id for subnet in self.private_subnets
            ],
            "nat_gateway_ids": [
                nat.id for nat in self.nat_gateways
            ],
        })
```

This component gives every AZ its own NAT Gateway and private route table.

The example intentionally focuses on IPv4. A production extension should also address IPv6, network ACLs, security groups, VPC Flow Logs, endpoint policies and subnet capacity planning.

### 8.3 Using the component

In `__main__.py`:

```python

import pulumi
from components.vpc import ProductionVpc

network = ProductionVpc(
    name="saas-production",
    cidr_block="10.0.0.0/16",

    availability_zones=[
        "eu-central-1a",
        "eu-central-1b",
    ],

    public_cidrs=[
        "10.0.1.0/24",
        "10.0.2.0/24",
    ],

    private_cidrs=[
        "10.0.11.0/24",
        "10.0.12.0/24",
    ],
)

pulumi.export("vpc_id", network.vpc.id)

pulumi.export(
    "public_subnets",
    [s.id for s in network.public_subnets],
)

pulumi.export(
    "private_subnets",
    [s.id for s in network.private_subnets],
)
```

Deploy:

```bash
pulumi preview
pulumi up
```

### 8.4 Pulumi configuration

Instead of hardcoding CIDR ranges, make them configurable.

`Pulumi.production.yaml`:

```yaml
config:
  aws:region: eu-central-1

  production-infrastructure:cidr:
    10.0.0.0/16

  production-infrastructure:azs:
    - eu-central-1a
    - eu-central-1b

  production-infrastructure:publicCidrs:
    - 10.0.1.0/24
    - 10.0.2.0/24

  production-infrastructure:privateCidrs:
    - 10.0.11.0/24
    - 10.0.12.0/24
```

This allows you to reuse the same component across development, staging and production stacks.

For example:

```text
Pulumi Project
│
├── development
│   └── VPC: 10.10.0.0/16
│
├── staging
│   └── VPC: 10.20.0.0/16
│
└── production
    └── VPC: 10.0.0.0/16
```

Use separate AWS accounts for stronger environment isolation where appropriate.

### 8.5 Extending the component for multi-account networking

The next level is to separate the network account from workload accounts.

For example:

```text
Pulumi Organization
│
├── Network Project
│   └── Network Account
│       ├── Transit Gateway
│       ├── Egress VPC
│       ├── Inspection VPC
│       └── Shared Services VPC
│
├── Production Project
│   └── Production Account
│       ├── Production VPC
│       ├── ECS
│       └── RDS
│
└── Development Project
    └── Development Account
        ├── Development VPC
        └── ECS
```

Pulumi supports multiple AWS providers, allowing infrastructure to be deployed into different accounts.

For example:

```python

import pulumi
import pulumi_aws as aws

network_provider = aws.Provider(
    "network-provider",
    region="eu-central-1",
    profile="network-account",
)

production_provider = aws.Provider(
    "production-provider",
    region="eu-central-1",
    profile="production-account",
)

network_vpc = aws.ec2.Vpc(
    "network-vpc",
    cidr_block="10.100.0.0/16",
    opts=pulumi.ResourceOptions(
        provider=network_provider,
    ),
)

production_vpc = aws.ec2.Vpc(
    "production-vpc",
    cidr_block="10.0.0.0/16",
    opts=pulumi.ResourceOptions(
        provider=production_provider,
    ),
)
```

These providers can be extended with explicit IAM roles and cross-account credential assumptions.

For a real organization, prefer role-based credentials and short-lived sessions over storing long-lived access keys in configuration.

Important: Creating VPCs in different accounts does not connect them. You must still implement Transit Gateway sharing, attachments, acceptance, routing and security policies.

### 9\. Cost Optimization

Production networking can become surprisingly expensive.

Some AWS networking resources have hourly charges, some charge for data processing, and some incur both.

### 9.1 NAT Gateway costs

NAT Gateway costs generally include:

* Hourly availability charges.

* Data processing charges per GB.

* Applicable data transfer charges.

Consider a three-AZ architecture:

```text
AZ-A -> NAT Gateway A
AZ-B -> NAT Gateway B
AZ-C -> NAT Gateway C
```

This is more resilient but costs more than using one NAT Gateway.

For production workloads, the availability trade-off is often justified.

For development environments, a single NAT Gateway may be reasonable.

### 9.2 VPC Endpoints to reduce NAT traffic

Suppose ECS tasks download container images from ECR and access S3.

Without appropriate VPC endpoints, some AWS service traffic might use NAT Gateway connectivity.

You can reduce this dependency by using:

* S3 Gateway Endpoint.

* DynamoDB Gateway Endpoint.

* ECR API Interface Endpoint.

* ECR Docker Registry Interface Endpoint.

* CloudWatch Logs Interface Endpoint.

* Secrets Manager Interface Endpoint.

* STS Interface Endpoint, when required by your architecture.

![ECS FargateでVPCエンドポイントを使用する](https://images.openai.com/static-rsc-4/hem6F8VbnoZWVmGZ5LY009QOeAyelu-kdyQKRd9CAVabAo9J8RKaoRv9zL5aA1DRTQ5BMvKclpOb-nbPH441mHJofFOgzNaFzCWUUKUBYZ4DEBr4CEWZEnWQd-cx4KbaU_Of-pPxO3da_QDYDPec8h7UmEsyG8etNjw0MvBQIgboAZ12QraBpg-Vefg6G6-a?purpose=fullsize)

Gateway endpoints for S3 and DynamoDB do not have endpoint-hour charges.

Interface endpoints have hourly and data-processing charges, so creating every possible endpoint is not automatically cheaper.

Evaluate actual traffic volume and NAT costs.

### 9.3 Cost optimization comparison

| Resource            | Optimization                                                |
| ------------------- | ----------------------------------------------------------- |
| NAT Gateway         | Use VPC endpoints for suitable AWS services                 |
| Transit Gateway     | Avoid unnecessary attachments and cross-AZ data paths       |
| VPC Peering         | Use direct peering for a small number of simple connections |
| Interface Endpoints | Deploy only where usage justifies the cost                  |
| Public IPv4         | Avoid unnecessary public IPv4 addresses                     |
| Flow Logs           | Use appropriate retention and log destinations              |
| Data transfer       | Keep communicating workloads geographically close           |
| Network Firewall    | Apply inspection where security requirements justify it     |

### 9.4 Cost versus availability

Consider three approaches:

| Architecture           | Cost     | Resilience                              |
| ---------------------- | -------- | --------------------------------------- |
| One NAT Gateway        | Lower    | Lower                                   |
| NAT per AZ             | Higher   | Better AZ isolation                     |
| Centralized egress VPC | Variable | Depends on redundant design and routing |

The best solution depends on workload criticality, data volume, number of VPCs and availability requirements.

A centralized egress architecture can reduce duplicated infrastructure but can also introduce Transit Gateway processing costs and cross-AZ data transfer.

Always calculate the complete traffic path, not just the hourly NAT price.

### 10\. Production Best Practices

Here are the most important principles to apply when designing real-world AWS networking.

### 10.1 Network design

* Use at least two AZs for production workloads.

* Allocate CIDR ranges carefully.

* Avoid overlapping VPC address spaces.

* Reserve IP capacity for future scaling.

* Separate public, application and database subnets.

* Use dedicated subnet space for specialized networking components where appropriate.

* Consider IPv6 from the beginning if your application requires it.

### 10.2 Security

* Keep application and database resources private.

* Use least-privilege Security Group rules.

* Avoid unrestricted inbound access.

* Use VPC endpoints for suitable AWS service access.

* Use centralized inspection when required.

* Enable VPC Flow Logs.

* Review unintended network paths using Network Access Analyzer.

* Separate networking permissions from application deployment permissions.

### 10.3 Multi-account architecture

* Use AWS Organizations.

* Separate networking, security and workload accounts.

* Share Transit Gateway through AWS RAM.

* Use explicit Transit Gateway route-table associations and propagations.

* Centralize DNS where appropriate.

* Use AWS IPAM to manage address allocation at scale.

### 10.4 Infrastructure as Code

* Use reusable Pulumi components.

* Keep environment-specific configuration outside reusable components.

* Separate network infrastructure from application infrastructure.

* Use explicit resource dependencies.

* Protect critical networking resources against accidental deletion.

* Review `pulumi preview` before deployment.

* Keep infrastructure state protected and backed up.

* Avoid hardcoding credentials and sensitive values.

### 10.5 Monitoring

* Enable VPC Flow Logs.

* Monitor NAT Gateway metrics.

* Monitor Transit Gateway traffic.

* Use CloudWatch alarms for important networking metrics.

* Use Reachability Analyzer for connectivity analysis.

* Use Network Access Analyzer to identify unintended access.

* Centralize logs in a dedicated logging account.

### 11\. Final Production Architecture

Let's combine the concepts into one architecture that could support a growing SaaS company.

![Varsity Yearbooks Overcomes Market Challenges with SaaS and CleanSlate | AWS Partner Network (APN) Blog](https://images.openai.com/static-rsc-4/628J-BilOj5I9XU1KkujmpM3y-PGLp_iZN6g5nEyEFvWg5BTUtcK72gE1pOB5fkOHeLv78KocZ5gCsLqj1DdoMakUCu2cE6i-22AYVf1griyGlomXHkxzxWFdNGmnER7pSbUBrf_7D2M5DJA8wgUBdP6ZCnHFB0AAWeJazSOZXlSh8ohhp8yFCP7RBwLrNX9?purpose=fullsize)

The resulting architecture has four major layers:

| Layer                     | Responsibility                                                          |
| ------------------------- | ----------------------------------------------------------------------- |
| Network account           | Transit Gateway, centralized egress, inspection and shared connectivity |
| Production account        | Production applications, databases and customer workloads               |
| Development account       | Development and testing environments                                    |
| Security/logging accounts | Centralized security monitoring, audit and log retention                |

### Recommended traffic flow

Inbound traffic:

```text
Customer
   |
CloudFront + WAF
   |
Application Load Balancer
   |
Private ECS Services
   |
RDS / Redis
```

Outbound traffic:

```text
Private ECS Services
   |
VPC Endpoints (AWS services)
   |
NAT Gateway / Central Egress
   |
Internet
```

Internal network traffic:

```text
Production VPC
      |
      v
Transit Gateway
      |
      v
Inspection / Routing Policies
      |
      v
Shared Services VPC
```

Not every flow needs to traverse the inspection VPC. Route traffic according to the security requirements and intended connectivity boundaries.

### 12\. Architecture Decision Reference

Use this table when deciding which AWS networking service to use.

| Requirement                   | Recommended service               |
| ----------------------------- | --------------------------------- |
| Isolated virtual network      | VPC                               |
| Network segmentation          | Subnets                           |
| Internet connectivity         | Internet Gateway                  |
| Private outbound internet     | NAT Gateway                       |
| Resource-level firewall       | Security Groups                   |
| Subnet-level filtering        | Network ACL                       |
| Private AWS service access    | VPC Endpoints                     |
| Private service sharing       | PrivateLink                       |
| Two-VPC connectivity          | VPC Peering                       |
| Many-VPC connectivity         | Transit Gateway                   |
| Centralized network routing   | Transit Gateway                   |
| Hybrid connectivity           | Site-to-Site VPN / Direct Connect |
| DNS management                | Route 53                          |
| Centralized DNS forwarding    | Route 53 Resolver                 |
| Network traffic inspection    | AWS Network Firewall              |
| Network flow monitoring       | VPC Flow Logs                     |
| Network reachability analysis | Reachability Analyzer             |
| Network access auditing       | Network Access Analyzer           |
| IP address management         | AWS VPC IPAM                      |

### 13\. Further AWS Documentation

These are useful references for continuing with production networking.

* [Amazon VPC User Guide](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html?utm_source=chatgpt.com) — VPC fundamentals and configuration.

* [AWS Security Reference Architecture](https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/welcome.html?utm_source=chatgpt.com) — Multi-account security and network architecture.

* [AWS Networking Best Practices](https://aws.github.io/aws-networking-best-practices/?utm_source=chatgpt.com) — AWS networking design recommendations.

* [Secure Outbound Network Traffic](https://docs.aws.amazon.com/prescriptive-guidance/latest/secure-outbound-network-traffic/overview.html?utm_source=chatgpt.com) — Egress architecture and traffic inspection.

* [SaaS Architecture Fundamentals](https://docs.aws.amazon.com/whitepapers/latest/saas-architecture-fundamentals/saas-architecture-fundamentals.html?utm_source=chatgpt.com) — Multi-tenant architecture and tenant isolation.

* [Pulumi AWS Provider](https://www.pulumi.com/registry/packages/aws/?utm_source=chatgpt.com) — Pulumi Python AWS resources and components.

### Final takeaways

The most important lessons from this module are:

* Design production VPCs around multiple Availability Zones.

* Separate networking ownership from application ownership when operating multiple AWS accounts.

* Use Transit Gateway for scalable hub-and-spoke connectivity.

* Centralize egress and traffic inspection when governance and security requirements justify the additional complexity.

* Use Shared Services VPCs for common infrastructure such as DNS and monitoring.

* Choose pool, silo or bridge isolation according to SaaS customer requirements.

* Use PrivateLink when customers need private access to your SaaS services.

* Build reusable Pulumi components instead of repeatedly writing infrastructure definitions.

* Evaluate NAT, Transit Gateway, endpoint and data-transfer costs together.

* Treat network security, observability and IP address management as fundamental parts of production architecture.

Module 8 completed

My recommendation for your next practical step: Take the production SaaS architecture in this module and implement it incrementally using Pulumi Python, starting with a multi-AZ VPC, ECS Fargate, ALB, private RDS and VPC endpoints. Once that foundation works, introduce a separate networking account and Transit Gateway.

This will give you a practical foundation for designing and operating real AWS networking environments.
