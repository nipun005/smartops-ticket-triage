# SmartOps Architecture

## System Overview

SmartOps is a serverless AI-powered ticket triage system built entirely on AWS services.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────┐              ┌──────────────────┐        │
│  │  Email Client    │              │  Web Dashboard   │        │
│  │  (Gmail, etc.)   │              │   (Streamlit)    │        │
│  └────────┬─────────┘              └────────┬─────────┘        │
│           │                                  │                  │
└───────────┼──────────────────────────────────┼──────────────────┘
            │                                  │
            ▼                                  ▼
┌───────────────────────┐          ┌──────────────────────┐
│   Amazon SES          │          │   Manual Upload      │
│   (Email Receiving)   │          │   (Text/CSV/JSON)    │
└──────────┬────────────┘          └──────────┬───────────┘
           │                                  │
           │                                  │
           └──────────────┬───────────────────┘
                          ▼
                ┌─────────────────────┐
                │     Amazon S3       │
                │  (Ticket Storage)   │
                │  tickets/ folder    │
                └──────────┬──────────┘
                           │
                           │ S3 Event Trigger
                           ▼
                ┌─────────────────────┐
                │   AWS Lambda        │
                │  (Triage Function)  │
                │                     │
                │  1. Read from S3    │
                │  2. Parse email     │
                │  3. Call Bedrock    │
                │  4. Store result    │
                │  5. Send alert      │
                └──────┬──────┬───────┘
                       │      │
           ┌───────────┘      └───────────┐
           ▼                              ▼
┌──────────────────────┐      ┌──────────────────────┐
│  Amazon Bedrock      │      │   Amazon DynamoDB    │
│  (Nova Lite Model)   │      │  (Ticket Database)   │
│                      │      │                      │
│  AI Analysis:        │      │  Stores:             │
│  - Category          │      │  - Structured data   │
│  - Severity          │      │  - AI analysis       │
│  - Sentiment         │      │  - Metadata          │
│  - Team routing      │      │                      │
└──────────────────────┘      └──────────┬───────────┘
                                         │
                                         │
                    ┌────────────────────┼────────────────────┐
                    ▼                    ▼                    ▼
         ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
         │  Web Dashboard   │  │   Amazon SNS     │  │  CloudWatch Logs │
         │  (Read & Display)│  │ (Critical Alerts)│  │   (Monitoring)   │
         └──────────────────┘  └──────────────────┘  └──────────────────┘
```

## Component Details

### 1. Input Layer

**Email (Amazon SES)**
- Receives emails at configured address (e.g., support@domain.com)
- Automatically saves raw email to S3 bucket
- Requires MX record configuration in DNS

**Web Dashboard (Streamlit)**
- Single ticket text input
- Bulk CSV/JSON file upload
- Direct upload to S3 bucket

### 2. Storage Layer

**Amazon S3**
- Stores raw ticket files in `tickets/` prefix
- Triggers Lambda function on new file creation
- Serves as source of truth for original tickets

### 3. Processing Layer

**AWS Lambda Function**
- Triggered automatically by S3 events
- Parses email content (subject, body, sender)
- Handles bulk files (CSV/JSON arrays)
- Invokes Bedrock for AI analysis
- Stores structured results in DynamoDB
- Sends SNS alerts for critical tickets

**Amazon Bedrock (Nova Lite)**
- Analyzes ticket content using AI
- Extracts structured information:
  - Category classification
  - Severity assessment
  - Sentiment analysis
  - Team routing recommendation
  - Action suggestions

### 4. Data Layer

**Amazon DynamoDB**
- NoSQL database for structured tickets
- Primary key: `ticket_id` (UUID)
- Global Secondary Indexes:
  - `severity-timestamp-index` - Query by severity
  - `category-timestamp-index` - Query by category
- Pay-per-request billing mode

### 5. Notification Layer

**Amazon SNS**
- Sends email alerts for critical tickets
- Configurable email subscriptions
- Includes ticket summary and recommended action

### 6. Monitoring Layer

**CloudWatch Logs**
- Lambda execution logs
- Error tracking and debugging
- Performance metrics

## Data Flow

### Single Ticket Flow

1. User submits ticket via dashboard
2. Dashboard uploads to S3 (`tickets/[uuid].txt`)
3. S3 triggers Lambda function
4. Lambda reads file from S3
5. Lambda calls Bedrock for analysis
6. Bedrock returns structured JSON
7. Lambda stores in DynamoDB
8. If critical, Lambda publishes to SNS
9. Dashboard queries DynamoDB and displays ticket

### Email Flow

1. Email sent to support@domain.com
2. SES receives and saves to S3 (`tickets/[message-id]`)
3. S3 triggers Lambda function
4. Lambda parses email (subject, body, sender)
5. Lambda calls Bedrock for analysis
6. Bedrock returns structured JSON
7. Lambda stores in DynamoDB
8. If critical, Lambda publishes to SNS
9. Dashboard queries DynamoDB and displays ticket

### Bulk Upload Flow

1. User uploads CSV/JSON file via dashboard
2. Dashboard uploads to S3 (`tickets/[uuid].csv`)
3. S3 triggers Lambda function
4. Lambda parses file into individual tickets
5. For each ticket:
   - Lambda calls Bedrock for analysis
   - Stores result in DynamoDB
   - Sends SNS alert if critical
6. Dashboard queries DynamoDB and displays all tickets

## Security

- **IAM Roles**: Lambda has minimal required permissions
- **No Hardcoded Credentials**: Uses IAM roles and environment variables
- **S3 Bucket Policy**: Restricts access to Lambda and SES only
- **DynamoDB**: Encrypted at rest
- **SNS**: Email subscription requires confirmation

## Scalability

- **Serverless**: Auto-scales with demand
- **DynamoDB**: On-demand capacity mode
- **Lambda**: Concurrent execution up to account limits
- **S3**: Unlimited storage

## Cost Optimization

- **Lambda**: Pay per invocation (free tier: 1M requests/month)
- **Bedrock**: Pay per token (~$0.01 per 1K tokens)
- **DynamoDB**: On-demand pricing (no idle costs)
- **S3**: Minimal storage costs
- **SNS**: First 1,000 emails free

## Monitoring & Debugging

- **CloudWatch Logs**: All Lambda executions logged
- **CloudWatch Metrics**: Lambda duration, errors, invocations
- **DynamoDB Metrics**: Read/write capacity, throttling
- **S3 Metrics**: Object count, storage size

