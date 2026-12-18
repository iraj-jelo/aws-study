Worked for 1m 21s

### Module 3 — VPC Security

AWS Networking · Beginner–Intermediate · Security Groups, Network ACLs, ECS, EC2, ALB and RDS

![AWS: Stateless vs Stateful packet filtering](https://images.openai.com/static-rsc-4/vdFC3dCgh5ebtcSJ8m63N7X8BKiM4eOp3NHpv8E3PoQGlA6wxY2on9jI3y0EoQw2_VqX7Nj_cfcS6ovY0irXnKwPCC1lCiPJF0G-qfvypdQS15V5Vr7qnMrpkozh8gChuAFGaskc-iCXopd2RXW6JVNby80bsPzH99XiFmztTXQnPu4ueH-ggRbGFY6XIEGU?purpose=fullsize)

### 1\. Introduction

AWS VPC security is primarily built around two networking security mechanisms:

* Security Groups (SGs): Stateful virtual firewalls attached to network interfaces and supported AWS resources.

* Network Access Control Lists (NACLs): Stateless firewalls associated with subnets.

Both mechanisms control network traffic, but they operate at different levels and have different behaviors.

Understanding their differences is essential when deploying:

* EC2 instances.

* ECS services and tasks.

* Application Load Balancers.

* RDS databases.

* EKS clusters.

* Internal microservices.

Consider a typical application architecture:

![Deploying Adminer on ECS to Access a Private RDS Database (Terraform) - DEV Community](https://images.openai.com/static-rsc-4/ymB1EHjL-vVGSdSakELgC2OR6pskF5uRMP5Ka6KboikVUlmcArdHzeWq4kDZqVv4gEq9TiEMSfBtWyMYAcU6uGDN9raP18kyo5CMJzvi312d85FNo9jUOxn8-YNWaAp3vv3BgZDZX-wHIIN71YGxBkNiBpU2x_ZU1VT-VnIeQEERCAsrCBzPwoeZshPcg_DT?purpose=fullsize)

A user accesses an application through an Application Load Balancer (ALB). The ALB forwards requests to an ECS service, which communicates with an RDS database.

We want the following:

* Internet users can access the ALB over HTTPS.

* Only the ALB can access the application containers.

* Only the application containers can access the database.

* The database cannot be accessed directly from the internet.

* Unnecessary outbound traffic is restricted where practical.

This is the foundation of least-privilege network security.

### 2\. Security Groups

### 2.1 What is a Security Group?

A Security Group is a virtual firewall that controls inbound and outbound traffic for supported AWS resources.

Security Groups are associated with Elastic Network Interfaces (ENIs), rather than being traditional firewalls installed inside operating systems.

For example, an EC2 instance might have:

```text
EC2 Instance
    |
    +-- Network Interface (ENI)
            |
            +-- Security Group
                    |
                    +-- Inbound rules
                    +-- Outbound rules
```

A Security Group defines:

* Protocols: TCP, UDP, ICMP, and others.

* Port ranges.

* Source addresses for inbound traffic.

* Destination addresses for outbound traffic.

* References to other Security Groups.

Security Groups support IPv4 and IPv6 rules.

### 2.2 Stateful firewall behavior

Security Groups are stateful.

Stateful means AWS automatically allows response traffic for connections permitted by the Security Group.

Consider an EC2 instance initiating an HTTPS connection to an external server.

![OSI Model: Layer 7 — Stateful & Stateless Firewalls | by Walid Mahmoud | Medium](https://images.openai.com/static-rsc-4/B19pD1hT2yqk73Y0A56LraKPKb4HihCAVHlOGJMYdXD5xKqv0XmwHIlwQTmS0KopDqxDQv-8QF374unudB7COBFOE--qnccmsgLU_uSFbJmb3x7e082XsNucGCtLlN32isni1kqdOc4bwp_4FSQjZkFlAlJsY9uOsMc7Ewv7Wf4zFFdhHCiFLGUTdy4ob2CQ?purpose=fullsize)

Suppose the outbound rule allows:

```text
Protocol: TCP
Destination port: 443
Destination: 0.0.0.0/0
```

The instance initiates:

```text
10.0.11.10:49152 -> 142.250.185.14:443
```

The server responds:

```text
142.250.185.14:443 -> 10.0.11.10:49152
```

The response is automatically permitted by the Security Group because it belongs to an established connection.

You do not need an inbound rule allowing TCP port 49152.

This is an important distinction when compared with Network ACLs.

### Another example: HTTP server

Suppose an EC2 instance hosts an HTTP server.

Inbound rule:

| Protocol | Port | Source    |
| -------- | ---- | --------- |
| TCP      | 80   | 0.0.0.0/0 |

Outbound rules can remain restricted to what the application requires, while responses to permitted inbound connections are automatically allowed.

Security Groups do not maintain explicit allow or deny rules. They only support allow rules.

Anything not explicitly allowed is denied.

### 2.3 Inbound rules

Inbound rules determine which traffic can reach a resource.

Example:

| Type       | Protocol | Port | Source          |
| ---------- | -------- | ---- | --------------- |
| SSH        | TCP      | 22   | 203.0.113.10/32 |
| HTTP       | TCP      | 80   | 0.0.0.0/0       |
| HTTPS      | TCP      | 443  | 0.0.0.0/0       |
| Custom TCP | TCP      | 8000 | 10.0.0.0/16     |

The source can be:

* An IPv4 CIDR range.

* An IPv6 CIDR range.

* Another Security Group.

* A prefix list.

For example:

```text
Source: 203.0.113.10/32
```

Only that specific IPv4 address is allowed.

By contrast:

```text
Source: 0.0.0.0/0
```

Allows traffic from every IPv4 address.

For IPv6, the equivalent unrestricted range is:

```text
::/0
```

Avoid opening administrative ports such as SSH or RDP to the entire internet.

### 2.4 Outbound rules

Outbound rules determine which traffic can leave a resource.

A newly created Security Group has a default outbound rule allowing all IPv4 traffic:

```text
Protocol: All
Destination: 0.0.0.0/0
```

If IPv6 is configured, an IPv6 outbound rule may also be present.

For a production application, you may want to restrict outbound traffic.

For example:

| Protocol | Port | Destination           | Purpose     |
| -------- | ---- | --------------------- | ----------- |
| TCP      | 5432 | Database SG           | PostgreSQL  |
| TCP      | 443  | Approved destinations | HTTPS APIs  |
| UDP      | 53   | DNS resolver          | DNS queries |

One important detail: Security Groups are not traditional connection-tracking firewalls with user-configurable connection states. AWS manages connection tracking automatically.

Also, Security Groups cannot filter traffic based on DNS names directly. For destination restrictions based on AWS services, consider prefix lists or VPC endpoints where appropriate.

### 3\. Network ACLs (NACLs)

### 3.1 What is a Network ACL?

A Network ACL is a firewall associated with a subnet.

Unlike Security Groups, NACLs operate at the subnet boundary.

![Security Groups vs ACLs Explained](https://images.openai.com/static-rsc-4/nZ7IvXNVjY4AJrBIdtnX7JEJ74P906YOqRki0QFdS-LZ0x-IRzF7m4Fj-c5PC7R24twgwo9cScpqa1KR86UYWpy_AxJt8Yf1PGQHC6mKx0BRP5Xg7aBjIY9bygTqmvdFREUv6QsEqD9AM6E4wOAwdQ1Fw7WlJgrq4eqof3WDfyj4tois5WUg5LlQT_cho9V1?purpose=fullsize)

For example:

```text
VPC
 |
 +-- Public Subnet
 |     |
 |     +-- Network ACL
 |            |
 |            +-- ALB
 |            +-- EC2
 |
 +-- Private Subnet
       |
       +-- Network ACL
              |
              +-- ECS Tasks
              +-- RDS
```

Every subnet is associated with exactly one NACL at a time.

A NACL can be associated with multiple subnets.

If you do not explicitly associate a subnet with another NACL, it uses the VPC's default NACL.

### 3.2 Stateless firewall behavior

Network ACLs are stateless.

This means inbound and outbound traffic must be permitted independently.

Suppose an EC2 instance receives an HTTP request.

```text
Client: 203.0.113.10:55000
Server: 10.0.11.10:80
```

The response is:

```text
Server: 10.0.11.10:80
Client: 203.0.113.10:55000
```

A NACL must permit both directions:

* Inbound TCP port 80.

* Outbound TCP ephemeral port 55000.

If the outbound rule does not permit the response destination port, the connection fails.

### 3.3 NACL rules

NACL rules have:

* Rule number.

* Protocol.

* Port range.

* Source or destination CIDR.

* Allow or deny action.

Example inbound rules:

| Rule | Protocol | Port       | Source    | Action |
| ---- | -------- | ---------- | --------- | ------ |
| 100  | TCP      | 80         | 0.0.0.0/0 | Allow  |
| 110  | TCP      | 443        | 0.0.0.0/0 | Allow  |
| 120  | TCP      | 1024–65535 | 0.0.0.0/0 | Allow  |
| 200  | All      | All        | 0.0.0.0/0 | Deny   |

Example outbound rules:

| Rule | Protocol | Port       | Destination | Action |
| ---- | -------- | ---------- | ----------- | ------ |
| 100  | TCP      | 1024–65535 | 0.0.0.0/0   | Allow  |
| 110  | TCP      | 443        | 0.0.0.0/0   | Allow  |
| 200  | All      | All        | 0.0.0.0/0   | Deny   |

NACLs evaluate rules in ascending numerical order. The first matching rule wins.

The final `*` rule is an implicit deny.

Unlike Security Groups, NACLs support explicit deny rules.

Note: The example is illustrative, not a complete production policy. For a real application, rules must reflect both connection directions, traffic sources, and the actual services involved.

### 3.4 Ephemeral ports

Ephemeral ports are temporary source ports dynamically selected by operating systems when initiating network connections.

For example, when a client connects to an HTTPS server:

```text
Client: 10.0.1.10:52341
Server: 10.0.2.20:443
```

Here:

* `52341` is the client's ephemeral port.

* `443` is the server's destination port.

The response travels in the opposite direction:

```text
10.0.2.20:443 -> 10.0.1.10:52341
```

The destination port of the response is the client's original ephemeral port.

### Common ephemeral port ranges

| Operating system   | Typical ephemeral range |
| ------------------ | ----------------------- |
| Linux              | 32768–60999             |
| Windows (modern)   | 49152–65535             |
| Many other systems | Varies                  |

For AWS NACL configurations, `1024–65535` is commonly used as a broad compatibility range.

Why does this matter?

Because NACLs are stateless, they must allow the response traffic to reach the original client's ephemeral port.

For example:

```text
Inbound:
  TCP 443
  Source: 0.0.0.0/0

Outbound:
  TCP 1024-65535
  Destination: 0.0.0.0/0
```

This is a simplified example for a public HTTPS server. Actual NACL rules must account for the direction in which connections are initiated, including connections between subnets.

### Security Groups vs NACLs: ephemeral ports

| Situation                | Security Group        | NACL                                                     |
| ------------------------ | --------------------- | -------------------------------------------------------- |
| Inbound HTTPS request    | Allow TCP 443         | Allow TCP 443                                            |
| HTTPS response           | Automatically allowed | Must explicitly allow destination ephemeral port         |
| Outbound HTTPS request   | Allow TCP 443         | Allow TCP 443                                            |
| HTTPS response to client | Automatically allowed | Must explicitly allow inbound destination ephemeral port |

This distinction is one of the most common causes of networking problems when someone introduces restrictive NACLs.

### 4\. Security Group references

One of the most useful AWS networking features is the ability to reference one Security Group from another.

Instead of allowing traffic from an entire subnet or CIDR range, you can allow traffic from resources associated with a specific Security Group.

Consider:

![The Related Resources Tab for Security Groups Is Now GA — See What’s Using Your SG at a Glance | by Yoshiyuki Watanabe | Medium](https://images.openai.com/static-rsc-4/GUn5j3FHKnXyHKR5F-jPz7Z8j3Reft2ch-Ii_Oo-KSH4f9-b_q43SOU5l6hEGgCwfE9SQZhbZ2F8AW6SxCFX4KNiPvUWhajExImdAoUY81v-V2uRG0oX-Qpm52wAsGHztCvdpo78dWAv1OxLZXXkoz56pVIsV77L-1BZ3qbwDnxeycEZeO7okeDbPtCfSNgD?purpose=fullsize)

```text
Internet
   |
   | HTTPS :443
   v
[ ALB Security Group ]
   |
   | HTTP :8000
   v
[ Application Security Group ]
   |
   | PostgreSQL :5432
   v
[ Database Security Group ]
```

The rules:

ALB Security Group

```text
Inbound:
  TCP 443 from 0.0.0.0/0

Outbound:
  TCP 8000 to Application SG
```

Application Security Group

```text
Inbound:
  TCP 8000 from ALB SG

Outbound:
  TCP 5432 to Database SG
```

Database Security Group

```text
Inbound:
  TCP 5432 from Application SG
```

Notice something important:

We never need to expose port 8000 or 5432 to the internet.

We also do not need to know the individual private IP addresses of the ALB, application tasks, or database.

The relationship is based on Security Group membership.

### 4.1 Why Security Group references are useful

Imagine that you scale an ECS service from two tasks to twenty tasks.

Without Security Group references, you might need to manage changing IP addresses in firewall rules.

With Security Group references:

```text
Application SG
    |
    +-- ECS Task 1
    +-- ECS Task 2
    +-- ECS Task 3
    +-- ...
    +-- ECS Task 20
```

The database rule remains unchanged.

Any supported network interface associated with the referenced Security Group can be permitted by that rule, subject to AWS's Security Group reference and connectivity limitations.

Important limitations:

* A Security Group reference does not automatically establish network connectivity.

* Route tables, NACLs, and other networking controls must still permit traffic.

* Cross-VPC references have specific requirements, including supported peering or Transit Gateway configurations.

* Security Group references are not transitive. Allowing SG-A to SG-B does not automatically allow SG-A to communicate with resources behind SG-B.

### 5\. Security Group vs Network ACL

Let's compare both mechanisms more systematically.

| Feature                  | Security Group                             | Network ACL                                               |
| ------------------------ | ------------------------------------------ | --------------------------------------------------------- |
| Applied to               | Network interfaces/resources               | Subnets                                                   |
| Firewall behavior        | Stateful                                   | Stateless                                                 |
| Default behavior         | Allow rules only; unmatched traffic denied | Default NACL allows all; custom NACLs have explicit rules |
| Allow rules              | Yes                                        | Yes                                                       |
| Deny rules               | No                                         | Yes                                                       |
| Rule evaluation          | All applicable rules are evaluated         | Lowest numbered matching rule wins                        |
| Rule numbering           | No                                         | Yes                                                       |
| Supports SG references   | Yes                                        | No                                                        |
| Ephemeral response ports | Automatically handled                      | Must be explicitly allowed                                |
| Typical purpose          | Resource-level security                    | Subnet-level traffic filtering                            |

### 5.1 How both mechanisms work together

Traffic can be subject to both controls.

![【30分AWSハンズオン(4)】セキュリティグループとネットワークACLの違いを確認してみよう - サーバーワークスエンジニアブログ](https://images.openai.com/static-rsc-4/hEvon9sahhko5YNP4Z3-WpjsN8ZVZWZggLg7nQsg5G9A22c4KEo4Pi67acrUKTsrdasIwNE8aKwQHqOIZhtZJ7hslAm-MqXkGXed0ELsrlC67J6MfFoOd7vtILDSYUqTv215BB_YB0WDwJNMrkKHF6lTG4MCGkNWP3ILUtfnTQ1SFed_oZ_NY4Y92ebOj4aj?purpose=fullsize)

For traffic entering an EC2 instance:

* Traffic reaches the subnet.

* The inbound NACL evaluates the packet.

* The Security Group evaluates whether the traffic is permitted.

* The operating system and application process the connection.

For outbound traffic, the corresponding outbound controls apply.

A useful mental model:

* Security Groups protect individual workloads.

* NACLs provide subnet-level filtering.

* Both must permit traffic for communication to succeed.

For most application architectures, Security Groups should be your primary resource-level security mechanism. NACLs are useful when you need additional subnet-level controls, including explicit deny rules.

### 6\. Least-privilege networking for AWS services

Now let's apply these concepts to common AWS architectures.

### 6.1 EC2

Suppose you have an EC2 instance running a FastAPI application.

```text
Internet
   |
   v
ALB
   |
   v
EC2 (FastAPI :8000)
```

Recommended Security Groups:

| Security Group | Direction | Protocol | Port | Source/Destination    |
| -------------- | --------- | -------- | ---- | --------------------- |
| ALB-SG         | Inbound   | TCP      | 443  | Internet              |
| ALB-SG         | Outbound  | TCP      | 8000 | EC2-SG                |
| EC2-SG         | Inbound   | TCP      | 8000 | ALB-SG                |
| EC2-SG         | Outbound  | TCP      | 443  | Approved destinations |

For administration, prefer AWS Systems Manager Session Manager over exposing SSH to the internet.

The EC2 instance requires an appropriate IAM instance profile and connectivity to the Systems Manager endpoints, either through outbound connectivity or suitable VPC endpoints.

### 6.2 Application Load Balancer

An ALB is typically placed in public subnets when it serves internet-facing traffic.

Its Security Group should allow:

```text
Inbound:
  TCP 443 from 0.0.0.0/0
```

For the application targets:

```text
Outbound:
  TCP 8000 to Application-SG
```

The target Security Group should allow:

```text
Inbound:
  TCP 8000 from ALB-SG
```

If the ALB uses health checks on a different port, that port must also be allowed.

For example:

```text
Application port: 8000
Health check port: 8000
```

Or, if health checks use a separate port, configure the corresponding rules accordingly.

Important: An ALB needs connectivity to its targets and health-check endpoints. The Security Group rules must match the configured target group ports.

### 6.3 ECS

For ECS services using the `awsvpc` network mode (including Fargate), each task receives its own Elastic Network Interface and private IP address.

This makes Security Group design particularly useful.

Example:

```text
Internet
   |
   v
ALB
   |
   v
ECS Service
   |
   +-- Task 1 (10.0.11.10)
   |
   +-- Task 2 (10.0.11.11)
   |
   +-- Task 3 (10.0.11.12)
```

Attach the application Security Group to the ECS tasks.

```text
ECS-SG:
  Inbound:
    TCP 8000 from ALB-SG

  Outbound:
    TCP 5432 to Database-SG
    TCP 443 to approved destinations
```

This allows the ECS service to scale without manually updating IP-based firewall rules.

For ECS services using other network modes, the networking model differs. In particular, bridge-mode EC2 tasks share the container instance's networking boundary rather than receiving an individual task ENI.

### 6.4 RDS

Databases should generally be deployed in private subnets.

Example:

```text
ECS Tasks
    |
    | PostgreSQL :5432
    v
RDS PostgreSQL
```

RDS Security Group:

```text
Inbound:
  TCP 5432 from ECS-SG
```

Avoid:

```text
Inbound:
  TCP 5432 from 0.0.0.0/0
```

The latter exposes the database port to the entire IPv4 internet if the database is publicly reachable.

Remember that RDS network access also depends on its subnet group, public accessibility setting, routing, and other applicable controls.

### 6.5 Complete security architecture

![Accelerate Migration and Modernization with a Reusable Solution to Deploy Container Applications on AWS | AWS Partner Network (APN) Blog](https://images.openai.com/static-rsc-4/wS6JIqqWzwYcnxuuSjNJA0V7i6t9U9ceNDoupl5n09zMpWNhoJCbOwvrUlVW6EIXDDuH77V7i5ZzzdTyKGeMGevvy8xfDgfrM4smklSoCTSLju3Md9jJdIXoRyutPVxmWECr3lcbIjdiJahM0vlJ-RDYb2dEqczagb-EA_GbQhMMz9kgKnZi5hxtkGQ3Ka-Z?purpose=fullsize)

| Component   | Subnet  | Security Group inbound       |
| ----------- | ------- | ---------------------------- |
| ALB         | Public  | HTTPS from internet          |
| ECS Fargate | Private | Application port from ALB-SG |
| RDS         | Private | Database port from ECS-SG    |

This is a clean baseline for a typical three-tier application.

### 7\. Implementing VPC Security with AWS CLI

Let's implement the three-tier Security Group architecture.

Assume these resources already exist:

```text
VPC:       vpc-123456789
ALB SG:    sg-alb
APP SG:    sg-app
DB SG:     sg-db
```

For actual commands, replace these placeholders with your AWS resource IDs.

### 7.1 Create Security Groups

Create the ALB Security Group:

```bash
aws ec2 create-security-group \
  --group-name alb-sg \
  --description "Security group for public ALB" \
  --vpc-id vpc-123456789
```

Create the application Security Group:

```bash
aws ec2 create-security-group \
  --group-name app-sg \
  --description "Security group for application workloads" \
  --vpc-id vpc-123456789
```

Create the database Security Group:

```bash
aws ec2 create-security-group \
  --group-name db-sg \
  --description "Security group for database" \
  --vpc-id vpc-123456789
```

Save the resulting IDs in shell variables:

```bash
ALB_SG="sg-11111111"
APP_SG="sg-22222222"
DB_SG="sg-33333333"
```

### 7.2 Configure ALB Security Group

Allow public HTTPS:

```bash
aws ec2 authorize-security-group-ingress \
  --group-id "$ALB_SG" \
  --protocol tcp \
  --port 443 \
  --cidr 0.0.0.0/0
```

Allow the ALB to communicate with the application:

```bash
aws ec2 authorize-security-group-egress \
  --group-id "$ALB_SG" \
  --protocol tcp \
  --port 8000 \
  --source-group "$APP_SG"
```

### 7.3 Configure application Security Group

Allow requests from the ALB:

```bash
aws ec2 authorize-security-group-ingress \
  --group-id "$APP_SG" \
  --protocol tcp \
  --port 8000 \
  --source-group "$ALB_SG"
```

Allow application connections to PostgreSQL:

```bash
aws ec2 authorize-security-group-egress \
  --group-id "$APP_SG" \
  --protocol tcp \
  --port 5432 \
  --destination-group "$DB_SG"
```

Allow HTTPS outbound connections:

```bash
aws ec2 authorize-security-group-egress \
  --group-id "$APP_SG" \
  --protocol tcp \
  --port 443 \
  --cidr 0.0.0.0/0
```

The HTTPS rule is broad. In a stricter architecture, use appropriate VPC endpoints, managed prefix lists, or controlled egress infrastructure.

### 7.4 Configure database Security Group

Allow PostgreSQL connections only from the application Security Group:

```bash
aws ec2 authorize-security-group-ingress \
  --group-id "$DB_SG" \
  --protocol tcp \
  --port 5432 \
  --source-group "$APP_SG"
```

### 7.5 Remove default outbound permissions

New Security Groups normally have an outbound allow-all rule.

If you want restrictive outbound policies, revoke it before adding your intended rules.

For example:

```bash
aws ec2 revoke-security-group-egress \
  --group-id "$ALB_SG" \
  --protocol -1 \
  --cidr 0.0.0.0/0
```

Repeat for the other groups, then configure the required outbound permissions.

Be careful: revoking the default rule before adding replacement rules can interrupt existing communication.

Also, an empty egress rule set does not block response traffic for connections permitted by the Security Group, because Security Groups are stateful.

### 7.6 Inspect Security Groups

List Security Groups:

```bash
aws ec2 describe-security-groups \
  --filters Name=vpc-id,Values=vpc-123456789
```

Inspect a specific Security Group:

```bash
aws ec2 describe-security-groups \
  --group-ids "$APP_SG"
```

The output contains:

* `IpPermissions`: inbound rules.

* `IpPermissionsEgress`: outbound rules.

### 8\. Implementing Network ACLs with AWS CLI

Let's look at a subnet-level NACL.

First, create one:

```bash
aws ec2 create-network-acl \
  --vpc-id vpc-123456789
```

Suppose the returned ID is:

```bash
NACL_ID="acl-123456789"
```

### 8.1 Configure inbound rules

Allow HTTPS:

```bash
aws ec2 create-network-acl-entry \
  --network-acl-id "$NACL_ID" \
  --rule-number 100 \
  --protocol 6 \
  --port-range From=443,To=443 \
  --cidr-block 0.0.0.0/0 \
  --rule-action allow \
  --ingress
```

Allow inbound ephemeral ports for return traffic to clients:

```bash
aws ec2 create-network-acl-entry \
  --network-acl-id "$NACL_ID" \
  --rule-number 110 \
  --protocol 6 \
  --port-range From=1024,To=65535 \
  --cidr-block 0.0.0.0/0 \
  --rule-action allow \
  --ingress
```

### 8.2 Configure outbound rules

Allow outbound HTTPS:

```bash
aws ec2 create-network-acl-entry \
  --network-acl-id "$NACL_ID" \
  --rule-number 100 \
  --protocol 6 \
  --port-range From=443,To=443 \
  --cidr-block 0.0.0.0/0 \
  --rule-action allow \
  --egress
```

Allow outbound ephemeral ports for responses to inbound HTTPS connections:

```bash
aws ec2 create-network-acl-entry \
  --network-acl-id "$NACL_ID" \
  --rule-number 110 \
  --protocol 6 \
  --port-range From=1024,To=65535 \
  --cidr-block 0.0.0.0/0 \
  --rule-action allow \
  --egress
```

These examples illustrate the port requirements for a basic public HTTPS workload. A production NACL must also account for application-initiated connections, internal subnet traffic, health checks, DNS, and any NAT-related traffic.

### 8.3 Associate NACL with a subnet

First, retrieve the subnet's current association:

```bash
aws ec2 describe-network-acls \
  --network-acl-ids "$NACL_ID"
```

To associate your NACL:

```bash
aws ec2 associate-network-acl \
  --network-acl-id "$NACL_ID" \
  --subnet-id subnet-123456789
```

If the subnet already has a NACL association, use `replace-network-acl-association` with the existing association ID instead.

### 9\. Implementing VPC Security with Pulumi Python

Now let's build the same architecture using Pulumi.

This example assumes you already have a VPC. We will create three Security Groups and their relationships.

### 9.1 Project configuration

```bash
pulumi config set aws:region eu-central-1

pulumi config set vpcId vpc-123456789
```

### 9.2 Security Group implementation

Create `__main__.py`:

```python

import pulumi
import pulumi_aws as aws

config = pulumi.Config()

vpc_id = config.require("vpcId")

# -------------------------------------------------
# 1. ALB Security Group
# -------------------------------------------------

alb_sg = aws.ec2.SecurityGroup(
    "alb-sg",
    name="alb-sg",
    description="Security group for public ALB",
    vpc_id=vpc_id,
    ingress=[
        aws.ec2.SecurityGroupIngressArgs(
            protocol="tcp",
            from_port=443,
            to_port=443,
            cidr_blocks=["0.0.0.0/0"],
            description="Public HTTPS access",
        ),
    ],
    egress=[],
)

# -------------------------------------------------
# 2. Application Security Group
# -------------------------------------------------

app_sg = aws.ec2.SecurityGroup(
    "app-sg",
    name="app-sg",
    description="Security group for ECS or EC2 application",
    vpc_id=vpc_id,
    ingress=[
        aws.ec2.SecurityGroupIngressArgs(
            protocol="tcp",
            from_port=8000,
            to_port=8000,
            security_groups=[alb_sg.id],
            description="Traffic from ALB",
        ),
    ],
    egress=[
        aws.ec2.SecurityGroupEgressArgs(
            protocol="tcp",
            from_port=5432,
            to_port=5432,
            security_groups=[],
            cidr_blocks=[],
            description="Database access configured separately",
        ),
    ],
)

# -------------------------------------------------
# 3. Database Security Group
# -------------------------------------------------

db_sg = aws.ec2.SecurityGroup(
    "db-sg",
    name="db-sg",
    description="Security group for PostgreSQL",
    vpc_id=vpc_id,
    ingress=[
        aws.ec2.SecurityGroupIngressArgs(
            protocol="tcp",
            from_port=5432,
            to_port=5432,
            security_groups=[app_sg.id],
            description="PostgreSQL from application",
        ),
    ],
    egress=[],
)

# -------------------------------------------------
# 4. Explicit outbound rules
# -------------------------------------------------

alb_to_app = aws.ec2.SecurityGroupRule(
    "alb-to-app",
    type="egress",
    security_group_id=alb_sg.id,
    protocol="tcp",
    from_port=8000,
    to_port=8000,
    source_security_group_id=app_sg.id,
)

app_to_db = aws.ec2.SecurityGroupRule(
    "app-to-db",
    type="egress",
    security_group_id=app_sg.id,
    protocol="tcp",
    from_port=5432,
    to_port=5432,
    destination_security_group_id=db_sg.id,
)

# Application outbound HTTPS
app_https = aws.ec2.SecurityGroupRule(
    "app-https",
    type="egress",
    security_group_id=app_sg.id,
    protocol="tcp",
    from_port=443,
    to_port=443,
    cidr_blocks=["0.0.0.0/0"],
)

# -------------------------------------------------
# Outputs
# -------------------------------------------------

pulumi.export("alb_security_group", alb_sg.id)
pulumi.export("app_security_group", app_sg.id)
pulumi.export("db_security_group", db_sg.id)
```

Important implementation correction: To avoid duplicate or conflicting outbound rules, the application Security Group should have `egress=[]` and its database and HTTPS rules should be defined only through the separate `SecurityGroupRule` resources. Likewise, the ALB should have its outbound rule defined only through `alb_to_app`.

The `app_sg` declaration above intentionally illustrates the ingress relationship; remove its embedded egress block when using the separate resources.

Also, the standalone ALB-to-app rule is created after both Security Groups, so Pulumi can resolve the resource references.

### 9.3 Deploy

```bash
pulumi preview
pulumi up
```

Inspect the outputs:

```bash
pulumi stack output
```

The important advantage is that the Security Group relationships are expressed in code, rather than being maintained as manually configured IP addresses.

### 9.4 Reusing Security Groups in ECS and RDS

When creating ECS Fargate services, reference the application Security Group:

```python
service = aws.ecs.Service(
    "application",
    cluster=cluster.arn,
    task_definition=task_definition.arn,
    desired_count=2,
    launch_type="FARGATE",
    network_configuration=aws.ecs.ServiceNetworkConfigurationArgs(
        subnets=private_subnet_ids,
        security_groups=[app_sg.id],
        assign_public_ip=False,
    ),
)
```

For an RDS instance:

```python
database = aws.rds.Instance(
    "postgres",
    engine="postgres",
    instance_class="db.t4g.micro",
    allocated_storage=20,
    db_name="appdb",
    username="appuser",
    password=config.require_secret("dbPassword"),
    db_subnet_group_name=db_subnet_group.name,
    vpc_security_group_ids=[db_sg.id],
    publicly_accessible=False,
    skip_final_snapshot=True,
)
```

The database example is illustrative; production deployments should also configure encryption, backups, deletion protection, appropriate credentials management, and suitable instance sizing.

### 9.5 Pulumi implementation of a Network ACL

Security Groups are usually sufficient for application-level controls, but you may also want subnet-level filtering.

Pulumi provides resources for NACLs and their individual rules.

Example:

```python
import pulumi
import pulumi_aws as aws

config = pulumi.Config()
vpc_id = config.require("vpcId")
subnet_id = config.require("publicSubnetId")

nacl = aws.ec2.NetworkAcl(
    "public-nacl",
    vpc_id=vpc_id,
    tags={
        "Name": "public-nacl",
        "Environment": "development",
    },
)

# Inbound HTTPS
https_in = aws.ec2.NetworkAclRule(
    "https-in",
    network_acl_id=nacl.id,
    rule_number=100,
    egress=False,
    protocol="6",
    rule_action="allow",
    cidr_block="0.0.0.0/0",
    from_port=443,
    to_port=443,
)

# Inbound ephemeral ports
ephemeral_in = aws.ec2.NetworkAclRule(
    "ephemeral-in",
    network_acl_id=nacl.id,
    rule_number=110,
    egress=False,
    protocol="6",
    rule_action="allow",
    cidr_block="0.0.0.0/0",
    from_port=1024,
    to_port=65535,
)

# Outbound HTTPS
https_out = aws.ec2.NetworkAclRule(
    "https-out",
    network_acl_id=nacl.id,
    rule_number=100,
    egress=True,
    protocol="6",
    rule_action="allow",
    cidr_block="0.0.0.0/0",
    from_port=443,
    to_port=443,
)

# Outbound ephemeral ports
ephemeral_out = aws.ec2.NetworkAclRule(
    "ephemeral-out",
    network_acl_id=nacl.id,
    rule_number=110,
    egress=True,
    protocol="6",
    rule_action="allow",
    cidr_block="0.0.0.0/0",
    from_port=1024,
    to_port=65535,
)

association = aws.ec2.NetworkAclAssociation(
    "public-nacl-association",
    network_acl_id=nacl.id,
    subnet_id=subnet_id,
)

pulumi.export("network_acl_id", nacl.id)
```

This is a deliberately simplified NACL policy, not a complete production policy. It permits HTTPS and broad ephemeral-port traffic but does not account for every internal, DNS, application, or management flow.

Pulumi implementation note: The Security Group code in the previous section should use `egress=[]` for `app_sg`, with the standalone `SecurityGroupRule` resources providing all its outbound permissions. This avoids defining the same permissions twice.

### 10\. Troubleshooting VPC Security

Networking failures are not always caused by Security Groups.

A connection can fail because of:

* Security Group rules.

* NACL rules.

* Route tables.

* Missing Internet Gateway or NAT Gateway.

* DNS resolution.

* Application listening ports.

* Operating system firewall rules.

* Incorrect target group health checks.

Consider:

```text
Client
  |
  v
ALB
  |
  X
ECS Task
```

If the ALB cannot reach the ECS task, investigate the following.

### 10.1 Check Security Group rules

```bash
aws ec2 describe-security-groups \
  --group-ids sg-11111111 sg-22222222
```

Verify:

* ALB inbound HTTPS.

* ALB outbound application port.

* ECS inbound application port from ALB-SG.

* ECS outbound permissions.

### 10.2 Check Network ACLs

```bash
aws ec2 describe-network-acls \
  --filters Name=vpc-id,Values=vpc-123456789
```

Check:

* Inbound rules.

* Outbound rules.

* Rule ordering.

* Ephemeral port ranges.

* Subnet associations.

### 10.3 Check network interfaces

```bash
aws ec2 describe-network-interfaces \
  --filters Name=group-id,Values=sg-22222222
```

This helps identify which network interfaces are associated with a Security Group.

For ECS Fargate, this is particularly useful because each task has its own ENI.

### 10.4 VPC Flow Logs

VPC Flow Logs capture information about IP traffic going to and from network interfaces, subnets, or VPCs.

They are useful when investigating connectivity problems.

Example record:

```text
2 123456789012 eni-123456 10.0.11.10
203.0.113.10 49152 443 6 10 5000
ACCEPT OK
```

The key fields include:

| Field      | Meaning            |
| ---------- | ------------------ |
| srcaddr    | Source IP          |
| dstaddr    | Destination IP     |
| srcport    | Source port        |
| dstport    | Destination port   |
| protocol   | IP protocol number |
| action     | ACCEPT or REJECT   |
| log-status | Logging status     |

A `REJECT` record can indicate a security-related filtering issue, but it does not by itself identify which control rejected the traffic.

VPC Flow Logs also have limitations: they do not capture every kind of traffic, and they are not packet captures.

### 10.5 Reachability Analyzer

AWS Reachability Analyzer helps determine whether a network path between supported AWS resources is reachable.

For example:

```text
ALB ENI -> ECS Task ENI
```

It analyzes relevant network configuration, including:

* Security Groups.

* Network ACLs.

* Route tables.

* Gateway and network components.

It can identify configuration components that prevent a path from being reachable.

Unlike packet capture, it performs configuration-based analysis rather than observing actual application packets.

### 11\. Recommended Security Design Patterns

For production AWS environments, these are useful baseline practices.

| Resource            | Recommended network security                        |
| ------------------- | --------------------------------------------------- |
| Internet-facing ALB | HTTPS inbound from intended clients                 |
| Internal ALB        | Inbound from approved internal clients              |
| ECS Fargate         | Inbound only from its ALB or approved service SGs   |
| EC2 application     | Inbound only from approved upstream SGs             |
| RDS                 | Database port only from application SG              |
| Redis / ElastiCache | Cache port only from approved application SGs       |
| Bastion host        | Avoid when Session Manager is sufficient            |
| EKS workloads       | Use appropriate node and pod-level network controls |

Additional considerations:

1\. Avoid unrestricted inbound access

Do not expose database, SSH, Redis, or internal application ports to `0.0.0.0/0`.

2\. Prefer Security Group references

Use Security Group references rather than static IP addresses when expressing relationships between AWS resources.

3\. Minimize outbound permissions

Default allow-all egress is convenient but may not satisfy production security requirements.

4\. Keep administrative access private

Prefer Systems Manager Session Manager, VPN, or other controlled administrative access methods.

5\. Separate application and database security

Do not attach the same Security Group to your entire architecture without a specific reason.

6\. Monitor network traffic

Use VPC Flow Logs and appropriate monitoring and alerting.

7\. Remember IPv6

An IPv4-only firewall policy does not automatically protect IPv6 traffic. Review IPv6 CIDRs and `::/0` rules as well.

### 12\. Module Summary

### What you should understand

Security Groups

* Stateful firewall.

* Attached to network interfaces/resources.

* Allow rules only.

* Automatically permits response traffic.

* Supports references to other Security Groups.

Network ACLs

* Stateless firewall.

* Associated with subnets.

* Supports allow and deny rules.

* Uses numbered rules.

* Requires explicit return-traffic permissions.

* Requires careful ephemeral-port configuration.

### Key architectural pattern

Internet

HTTPS :443

Public subnet

ALB-SG

Inbound: HTTPS from internet

Outbound: application traffic

TCP 8000

Private application subnet

ECS-SG

Inbound: ALB-SG only

Outbound: database and approved services

TCP 5432

Private database subnet

RDS-SG

Inbound: ECS-SG only

No public database access

### Important AWS CLI commands

| Command                          | Purpose                 |
| -------------------------------- | ----------------------- |
| create-security-group            | Create Security Group   |
| authorize-security-group-ingress | Add inbound rule        |
| authorize-security-group-egress  | Add outbound rule       |
| revoke-security-group-ingress    | Remove inbound rule     |
| revoke-security-group-egress     | Remove outbound rule    |
| describe-security-groups         | Inspect Security Groups |
| create-network-acl               | Create NACL             |
| create-network-acl-entry         | Add NACL rule           |
| replace-network-acl-association  | Change subnet NACL      |

### Further reading

Official AWS documentation:

* [Security Groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html?utm_source=chatgpt.com)

* [Network ACLs](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html?utm_source=chatgpt.com)

* [VPC Flow Logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html?utm_source=chatgpt.com)

* [VPC Reachability Analyzer](https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html?utm_source=chatgpt.com)

* [Pulumi AWS Security Group API](https://www.pulumi.com/registry/packages/aws/api-docs/ec2/securitygroup/?utm_source=chatgpt.com)

Pulumi code refinement: For a production implementation, use subnet CIDRs for the two outbound rules in the earlier example, or use the newer `aws.vpc.SecurityGroupEgressRule` resource with `referenced_security_group_id` for Security Group-based egress. The legacy `aws.ec2.SecurityGroupRule` example should not be assumed to support every Security Group reference direction. Keep each rule managed in exactly one place.

Next module: Module 4 — VPC DNS and DHCP

We will cover:

* DNS resolution and DNS hostnames in VPC.

* Amazon-provided DNS resolver and the VPC+2 address.

* DHCP Option Sets.

* Route 53 private hosted zones.

* Route 53 Resolver inbound and outbound endpoints.

* DNS forwarding between VPCs and on-premises networks.

* Private DNS for internal applications and AWS services.

* AWS CLI, Boto3 and Pulumi Python implementations.
