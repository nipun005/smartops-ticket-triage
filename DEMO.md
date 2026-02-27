# SmartOps Demo Guide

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
- **Local**: `http://localhost:8501`
- **EC2**: `http://your-ec2-ip:8501`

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

## Dashboard Features to Showcase

### Single Ticket Mode
- Clean text input interface
- Real-time AI analysis (10-15 seconds)
- Instant feedback on submission

### Bulk Upload Mode
- Support for CSV and JSON formats
- Processes multiple tickets in one go
- Progress indication

### Ticket Dashboard
- Color-coded severity badges:
  - 🔴 Critical
  - 🟠 High
  - 🟡 Medium
  - 🟢 Low
- Expandable ticket cards
- Full ticket details on expand

### Filtering
- Severity filter dropdown
- Category filter dropdown
- Real-time filtering (no page reload)

### Actions
- 🗑️ Delete individual tickets
- 🗑️ Delete all tickets (bulk cleanup)
- 📥 Export ticket as JSON
- 🔄 Refresh to see new tickets

---

## Performance Metrics

- **Email Processing**: 15-30 seconds end-to-end
- **Manual Analysis**: 5-10 seconds per ticket
- **Bulk Processing**: ~2 seconds per ticket
- **Dashboard Load**: < 2 seconds

---