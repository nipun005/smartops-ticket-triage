# SES Email Receiving Setup

This guide explains how to configure AWS SES to receive emails and trigger the SmartOps ticket triage system.

## Prerequisites

1. AWS CLI configured with appropriate credentials
2. Domain with DNS access (e.g., yourdomain.com)
3. SAM stack deployed (smartops-dev)

## Setup Steps

### 1. Verify Email/Domain

```bash
# Verify email address
aws ses verify-email-identity --email-address support@yourdomain.com --region us-east-1

# Verify domain (optional but recommended)
aws ses verify-domain-identity --domain yourdomain.com --region us-east-1
```

Check your email inbox and click the verification link.

### 2. Configure DNS Records

Add these records to your domain's DNS:

**MX Record** (for receiving emails):
```
Type: MX
Name: @
Priority: 10
Value: inbound-smtp.us-east-1.amazonaws.com
TTL: 3600
```

**TXT Record** (for domain verification - if verifying domain):
```
Type: TXT
Name: _amazonses
Value: [token from verify-domain-identity command]
TTL: 3600
```

### 3. Create SES Receipt Rule Set

```bash
# Create rule set
aws ses create-receipt-rule-set --rule-set-name smartops-email-rules --region us-east-1

# Set as active
aws ses set-active-receipt-rule-set --rule-set-name smartops-email-rules --region us-east-1
```

### 4. Add S3 Bucket Policy

Get your AWS account ID:
```bash
aws sts get-caller-identity --query Account --output text
```

Add policy (replace YOUR_ACCOUNT_ID):
```bash
aws s3api put-bucket-policy --bucket smartops-tickets-dev --region us-east-1 --policy "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Sid\":\"AllowSESPuts\",\"Effect\":\"Allow\",\"Principal\":{\"Service\":\"ses.amazonaws.com\"},\"Action\":\"s3:PutObject\",\"Resource\":\"arn:aws:s3:::smartops-tickets-dev/*\",\"Condition\":{\"StringEquals\":{\"AWS:SourceAccount\":\"YOUR_ACCOUNT_ID\"}}}]}"
```

### 5. Create Receipt Rule

```bash
cd smartops/infrastructure
aws ses create-receipt-rule --rule-set-name smartops-email-rules --rule file://ses-receipt-rule.json --region us-east-1
```

### 6. Verify Configuration

```bash
# Check active rule set
aws ses describe-active-receipt-rule-set --region us-east-1

# Check S3 notification
aws s3api get-bucket-notification-configuration --bucket smartops-tickets-dev --region us-east-1

# Check verified identities
aws ses list-verified-email-addresses --region us-east-1
```

## Testing

Send a test email to `support@yourdomain.com` and verify:

1. Email appears in S3:
```bash
aws s3 ls s3://smartops-tickets-dev/tickets/ --recursive --region us-east-1
```

2. Lambda was triggered:
```bash
aws logs tail /aws/lambda/smartops-triage-dev --since 5m --region us-east-1
```

3. Ticket appears in DynamoDB:
```bash
aws dynamodb scan --table-name smartops-tickets-dev --region us-east-1 --max-items 5
```

## Troubleshooting

### Email not received in S3
- Verify MX record: `nslookup -type=mx yourdomain.com`
- Check SES receipt rules are active
- Verify email/domain is verified in SES

### Lambda not triggered
- Check S3 notification configuration
- Verify Lambda has permission to be invoked by S3

### Ticket not in DynamoDB
- Check Lambda logs for errors
- Verify Lambda has DynamoDB write permissions
- Check Bedrock permissions

## Configuration Files

- `ses-receipt-rule.json` - SES receipt rule configuration
- `template.yaml` - SAM template with S3 notification setup
- `samconfig.toml` - SAM deployment configuration
