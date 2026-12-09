### To build the AWS Emulator image

In an empty directory, create a file named `Dockerfile` with the following content.

```Dockerfile
FROM public.ecr.aws/amazonlinux/amazonlinux:2023-minimal
ADD https://downloads.aws.com/aws-emulator/packages/aws-emulator/LTS/latest/aws-emulator-x86_64.rpm /tmp/aws-emulator.rpm
RUN rpm -i /tmp/aws-emulator.rpm && rm /tmp/aws-emulator.rpm \
    && mkdir -p /home/emulator && chown 1000 /home/emulator
USER 1000
ENV HOME=/home/emulator EMULATOR_BIND_ADDRESS=0.0.0.0
ENTRYPOINT ["aws-emulator"]
```

Build the image:

```bash
docker build -t aws-emulator .
```

### To run AWS Emulator in a container

Create the directory that the container shares with your machine. On Linux, if you skip this step, Docker makes the directory owned by root, and your SDK can’t read it.

```bash
mkdir -p ~/.aws/emulator
```

Start the container:

```bash
docker run -d --rm --memory=2g --memory-swap=2g -p 127.0.0.1:9297:9297 --name=aws-emulator -e HOME=/c/Users/C1 -e
   EMULATOR_TELEMETRY=off -v /c/Users/C1/.aws/emulator:/c/Users/C1/.aws/emulator aws-emulator -p 9297 -b 127.0.0.1
```

### To point your SDK at a local emulator.

Start the emulator. For more information, see Getting started with AWS Emulator.

In the shell where you run your code, set the following environment variables. If you use a port other than `9297`, replace `9297` in each value.

```bash
export AWS_ENDPOINT_URL=https://127.0.0.1:9297
export AWS_SHARED_CREDENTIALS_FILE=~/.aws/emulator/9297/emulator_credentials
export AWS_CONFIG_FILE=~/.aws/emulator/9297/config
export AWS_CA_BUNDLE=~/.aws/emulator/9297/ca.pem
export AWS_EC2_METADATA_DISABLED=true
export AWS_DISABLE_HOST_PREFIX_INJECTION=true
export AWS_REGION=us-east-1
export AWS_DEFAULT_REGION=us-east-1
```


To check AWS working:

```bash
aws s3api create-bucket --bucket amzn-s3-demo-bucket
aws s3api list-buckets --query 'Buckets[].Name'
aws sts get-caller-identity
```

or

```python
import os

import boto3

os.environ["AWS_ENDPOINT_URL"] = "https://127.0.0.1:9297"
os.environ["AWS_SHARED_CREDENTIALS_FILE"] = "~/.aws/emulator/9297/emulator_credentials"
os.environ["AWS_CONFIG_FILE"] = "~/.aws/emulator/9297/config"
os.environ["AWS_CA_BUNDLE"] = "~/.aws/emulator/9297/ca.pem"
os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
os.environ["AWS_DISABLE_HOST_PREFIX_INJECTION"] = "true"
os.environ["AWS_REGION"] = "us-east-1"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


s3 = boto3.client("s3")
print(s3.list_buckets()["Buckets"])
```


---

References:

- [Getting started with Docker](https://docs.aws.amazon.com/emulator/latest/userguide/getting-started-docker.html)
- [Pointing your AWS SDK at AWS Emulator](https://docs.aws.amazon.com/emulator/latest/userguide/point-sdk-to-emulator.html#point-sdk-env)