#!/bin/bash

export PULUMI_CONFIG_PASSPHRASE=123456


pulumi stack new study-module4

echo "🔧 Configure the localstack profile in aws cli (~/.aws/config)..."
aws configure set aws_access_key_id test --profile localstack
aws configure set aws_secret_access_key test --profile localstack
aws configure set region us-east-1 --profile localstack

# echo "👓 pulumi preview ..."
# pulumi preview

echo "🔨 pulumi up..."
pulumi up
