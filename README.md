# SmartOps - AI-Powered Ticket Triage System

> An intelligent customer support ticket triage system powered by Amazon Bedrock Nova Lite, built on AWS serverless architecture.

## 🎯 Overview

SmartOps automatically analyzes customer support tickets using AI to categorize, prioritize, and route them to the appropriate teams. It supports both individual ticket submission and bulk processing via CSV/JSON uploads.

## ✨ Features

- **AI-Powered Analysis**: Uses Amazon Bedrock Nova Lite for intelligent ticket classification
- **Dual Input Modes**: Single text input or bulk CSV/JSON upload
- **Real-time Processing**: Automatic S3 → Lambda → DynamoDB pipeline
- **Smart Categorization**: Automatically assigns category, severity, sentiment, and recommended team
- **Critical Alerts**: SNS email notifications for high-priority tickets
- **Interactive Dashboard**: Streamlit-based UI with filtering and export capabilities
- **Email Integration**: Receive tickets via email (SES configuration)

## 🏗️ Architecture

```
Email/Dashboard → S3 Bucket → Lambda (Bedrock AI) → DynamoDB → Dashboard Display
                                    ↓
                              SNS (Critical Alerts)
```

## Quick Demo Steps

### 1. ⭐ Email Integration Demo

**This is the fully automated email-to-ticket processing!**

#### How It Works

Send an email from **any email client** (Gmail, Outlook, Yahoo, etc.) to your configured address:

**To**: `support@yourdomain.com` (replace with your actual SES-configured email) 
- Sent email to support@jobsaddaa.in for live demo..

**Subject**: Order Not Received - Urgent

**Body**:
```
Hi Support Team,

I placed an order (#12345) 15 days ago and paid Rs. 3500 via UPI.
The order status still shows "Processing" and I haven't received any updates.

This is very urgent as it was a gift for someone.

Please help!

Thanks,
Customer Name
```

#### What Happens Automatically (Zero Manual Work!)

1. ✉️ **Email arrives** at SES inbox
2. 📦 **SES automatically saves** it to S3 bucket (`tickets/` folder)
3. ⚡ **S3 event triggers** Lambda function instantly
4. 🤖 **Lambda parses** email (extracts subject, sender, body)
5. 🧠 **Bedrock AI analyzes** the content intelligently
6. 💾 **Structured ticket stored** in DynamoDB
7. 📧 **If critical**, SNS sends alert email to support team

**Total Time**: 15-30 seconds from email sent to ticket ready!

#### See the Magic Happen

1. **Send the email** from your personal email account to "support@jobsaddaa.in"
2. **Wait 15-30 seconds** for processing
3. **Open the dashboard**: 
   - Live Demo: http://34.238.191.126:8501
4. **Click "🔄 Refresh"** button in the dashboard
5. **Boom! Your email is now a fully analyzed ticket!**

#### What You'll See

The AI has automatically extracted and analyzed:

- **Ticket ID**: Auto-generated UUID
- **Category**: `delivery_delay`
- **Severity**: `High`
- **Sentiment**: `Negative`
- **Product Area**: `logistics`
- **Recommended Team**: `logistics`
- **Summary**: "Order #12345 not received after 15 days, payment made via UPI"
- **Action Suggestion**: "Contact logistics partner, provide updated ETA, investigate delay"
- **Original Email**: Full email content preserved
- **Timestamp**: When email was received

#### Why This is Revolutionary

🚀 **Zero Manual Data Entry**
- No copy-pasting from emails
- No manual form filling
- Support team just sends emails!

🤖 **AI Understands Context**
- Extracts order numbers automatically
- Identifies urgency from language
- Understands customer sentiment

⚡ **Fully Automated Pipeline**
- Email → AI Analysis → Database → Dashboard
- No human intervention needed
- Works 24/7 automatically

📊 **Instant Categorization**
- Automatically routes to correct team
- Prioritizes by severity
- Flags critical issues

🔔 **Smart Alerts**
- Critical tickets trigger immediate email alerts
- Support team notified in real-time
- No ticket goes unnoticed

#### Try Different Email Scenarios

**Critical Payment Issue** (triggers SNS alert):
```
Subject: URGENT - Double Payment Charged

I was charged twice for order #67890!
Rs. 10,000 extra deducted from my account.
Transaction IDs: TXN111, TXN222
Need immediate refund!
```

**Product Quality Issue**:
```
Subject: Damaged Product Received

Order #45678 - Received broken item
Package was damaged during delivery
Need replacement ASAP
```

**Account Issue**:
```
Subject: Cannot Access My Account

My account is locked after failed login attempts
Cannot track my orders
Please help unlock
```

Each email will be automatically processed and categorized correctly!

---

### 2. Manual Dashboard Entry (Alternative Method)

**Note**: While email integration is the star feature, you can also manually submit tickets if email isn't configured yet.

#### Access the Dashboard

Open your browser:
- **Live Demo**: http://34.238.191.126:8501

#### Submit a Single Ticket - you should able to see success message after clicking on submit button, and then click on Refresh button, you should able to see your tickets added in dashboard.

**Sample Ticket 1: Critical Payment Issue**
```
URGENT: Payment of Rs. 5000 deducted but order not placed. 
Transaction ID: TXN123456. 
Need immediate refund. This is the third time this has happened!
```

Expected AI Analysis:
- Category: `payment_issue`
- Severity: `Critical`
- Sentiment: `Negative`
- Recommended Team: `payment_ops`
- Action: "Immediate investigation and refund processing required"

**Sample Ticket 2: Delivery Delay**
```
My order #12345 hasn't arrived yet. It's been 10 days since I placed the order.
The tracking shows it's stuck at the local hub. Can you please help?
```

Expected AI Analysis:
- Category: `delivery_delay`
- Severity: `High`
- Sentiment: `Neutral`
- Recommended Team: `logistics`
- Action: "Contact logistics partner and provide updated ETA"

**Sample Ticket 3: Product Quality**
```
Received damaged product. The item was broken when I opened the package.
I need a replacement or refund. Order #67890.
```

Expected AI Analysis:
- Category: `product_quality`
- Severity: `Medium`
- Sentiment: `Negative`
- Recommended Team: `product_quality`
- Action: "Initiate return and replacement process"

---

### 3. Bulk Upload Demo

Create a file `demo_tickets.csv`:

```csv
description
Payment failed but money deducted from account
Product quality issue - received wrong item
Need help with account login - forgot password
Order delivered to wrong address
Refund not received after 7 days of return
```

Upload via dashboard:
1. Select "Bulk Tickets (CSV/JSON)"
2. Click "Browse files"
3. Select `demo_tickets.csv`
4. Click "Process File"
5. Wait 20-30 seconds
6. Click "🔄 Refresh"

All 5 tickets will be analyzed and displayed!

---

### 4. Filter and Search

**Filter by Severity:**
- Select "Critical" to see only urgent tickets
- Select "High" to see high-priority tickets

**Filter by Category:**
- Select "payment_issue" to see payment-related tickets
- Select "delivery_delay" to see logistics issues

---

## 🚀 Quick Start for Local Testing

### Prerequisites

- AWS Account with Bedrock access (Nova Lite model)
- Python 3.11+
- AWS CLI configured
- AWS SAM CLI (for deployment)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/YOUR_USERNAME/smartops.git
cd smartops
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure AWS credentials**
```bash
aws configure
```

### Deployment to AWS

1. **Build the SAM application**
```bash
cd smartops/infrastructure
sam build
```

2. **Deploy to AWS**
```bash
sam deploy --guided
```

Follow the prompts:
- Stack Name: `smartops-dev`
- AWS Region: `us-east-1`
- Environment: `dev`
- Confirm changes: `Y`

3. **Subscribe to SNS notifications**
```bash
aws sns subscribe \
  --topic-arn <TOPIC_ARN_FROM_OUTPUT> \
  --protocol email \
  --notification-endpoint your-email@example.com
```

Check your email and confirm the subscription.

4. **Run the dashboard**

Set environment variables:
```bash
# Windows
set S3_BUCKET_NAME=smartops-tickets-dev
set DYNAMODB_TABLE_NAME=smartops-tickets-dev
set AWS_REGION=us-east-1

# Linux/Mac
export S3_BUCKET_NAME=smartops-tickets-dev
export DYNAMODB_TABLE_NAME=smartops-tickets-dev
export AWS_REGION=us-east-1
```

Start the dashboard:
```bash
streamlit run smartops/dashboard/app.py
```

Access at: `http://localhost:8501`

## 📧 Email Integration (Optional)

To receive tickets via email (e.g., support@yourdomain.com):

1. **Verify your email/domain in SES**
```bash
aws ses verify-email-identity --email-address support@yourdomain.com --region us-east-1
```

2. **Configure DNS MX record**
```
Type: MX
Priority: 10
Value: inbound-smtp.us-east-1.amazonaws.com
```

3. **Create SES receipt rule**
```bash
cd smartops/infrastructure
aws ses create-receipt-rule-set --rule-set-name smartops-email-rules --region us-east-1
aws ses set-active-receipt-rule-set --rule-set-name smartops-email-rules --region us-east-1
aws ses create-receipt-rule --rule-set-name smartops-email-rules --rule file://ses-receipt-rule.json --region us-east-1
```

4. **Add S3 bucket policy for SES**
```bash
aws s3api put-bucket-policy --bucket smartops-tickets-dev --region us-east-1 --policy "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Sid\":\"AllowSESPuts\",\"Effect\":\"Allow\",\"Principal\":{\"Service\":\"ses.amazonaws.com\"},\"Action\":\"s3:PutObject\",\"Resource\":\"arn:aws:s3:::smartops-tickets-dev/*\"}]}"
```

Now emails sent to your configured address will be automatically processed!

## 📁 Project Structure

```
smartops/
├── lambda/                 # Lambda function code
│   ├── handler.py         # Main Lambda handler
│   ├── models.py          # Data models
│   ├── utils.py           # Utility functions
│   └── requirements.txt   # Lambda dependencies
├── dashboard/             # Streamlit dashboard
│   └── app.py            # Dashboard application
├── infrastructure/        # AWS infrastructure
│   ├── template.yaml     # SAM template
│   ├── samconfig.toml    # SAM configuration
│   └── ses-receipt-rule.json  # SES email config
└── tests/                # Test files
```

## 🧪 Testing

Upload a test ticket via the dashboard:

```
My order #12345 hasn't arrived yet. It's been 10 days since I placed the order.
The payment of Rs. 2500 was deducted from my account but I haven't received any updates.
This is very urgent!
```

Expected output:
- Category: `delivery_delay`
- Severity: `High`
- Sentiment: `Negative`
- Recommended Team: `logistics`

## 💰 Cost Estimate

For testing/hackathon usage (<100 tickets):
- **Bedrock (Nova Lite)**: ~$0.01 per 1,000 tokens
- **Lambda**: Free tier covers most usage
- **DynamoDB**: On-demand pricing, minimal cost
- **S3**: Negligible storage costs
- **SNS**: First 1,000 emails free

**Estimated cost for 100 tickets**: < $1

## 🔧 Configuration

Environment variables (set before running dashboard):

```bash
S3_BUCKET_NAME=smartops-tickets-dev
DYNAMODB_TABLE_NAME=smartops-tickets-dev
AWS_REGION=us-east-1
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:ACCOUNT:smartops-critical-alerts-dev
```

## 📊 Monitoring

View Lambda logs:
```bash
aws logs tail /aws/lambda/smartops-triage-dev --follow --region us-east-1
```

Check DynamoDB items:
```bash
aws dynamodb scan --table-name smartops-tickets-dev --region us-east-1 --max-items 10
```

List S3 objects:
```bash
aws s3 ls s3://smartops-tickets-dev/tickets/ --recursive --region us-east-1
```

## 🧹 Cleanup

To remove all AWS resources:

```bash
cd smartops/infrastructure
sam delete --stack-name smartops-dev
```

## 🛠️ Troubleshooting

**Lambda not triggering?**
- Check S3 event notification configuration
- Verify files are uploaded to `tickets/` prefix

**Bedrock access denied?**
- Ensure Nova Lite model is enabled in your AWS region
- Verify IAM permissions for `bedrock:Converse`

**Dashboard not showing tickets?**
- Verify environment variables are set correctly
- Check DynamoDB table has items
- Ensure AWS credentials are configured

**Email not received?**
- Verify MX record is configured correctly
- Check SES receipt rules are active
- Confirm email/domain is verified in SES

## 🙏 Acknowledgments

Built with:
- [Amazon Bedrock](https://aws.amazon.com/bedrock/) - Nova Lite model
- [AWS Lambda](https://aws.amazon.com/lambda/) - Serverless compute
- [Streamlit](https://streamlit.io/) - Dashboard framework
- [AWS SAM](https://aws.amazon.com/serverless/sam/) - Infrastructure as Code

---
