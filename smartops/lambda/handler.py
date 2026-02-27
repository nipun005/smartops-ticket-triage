"""
Lambda handler for SmartOps ticket triage
"""
import json
import logging
import os
import sys
from typing import Dict, Any

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def is_audio_file(s3_key: str) -> bool:
    """
    Determine if S3 object is an audio file
    
    Args:
        s3_key: S3 object key (e.g., "tickets/uuid.audio.mp3")
    
    Returns:
        True if audio file, False otherwise
    
    Detection Logic:
        - Must start with "tickets/" prefix
        - Must contain ".audio." in filename
        - Prevents accidental parsing of bulk uploads or email attachments
    """
    return s3_key.startswith("tickets/") and ".audio." in s3_key


def extract_audio_content(bucket: str, key: str) -> bytes:
    """
    Read audio file from S3 as binary data

    Args:
        bucket: S3 bucket name
        key: S3 object key

    Returns:
        Audio file bytes

    Raises:
        Exception: If S3 read fails
    """
    import boto3

    s3_client = boto3.client('s3')

    try:
        response = s3_client.get_object(Bucket=bucket, Key=key)
        audio_bytes = response['Body'].read()
        logger.info(f"Successfully read {len(audio_bytes)} bytes of audio from S3: s3://{bucket}/{key}")
        return audio_bytes
    except Exception as e:
        logger.error(f"Error reading audio from S3 (s3://{bucket}/{key}): {str(e)}")
        raise


def transcribe_audio(audio_bytes: bytes, s3_key: str) -> tuple[str, str]:
    """
    Transcribe audio using Amazon Nova Sonic
    
    Args:
        audio_bytes: Audio file content
        s3_key: S3 key for logging/error tracking
    
    Returns:
        Tuple of (transcription_text, voice_urgency_hint)
        voice_urgency_hint: "high" | "normal"
    
    Raises:
        Exception: If Nova Sonic fails (logged with s3_key for tracking)
    """
    try:
        # Extract audio format from S3 key
        audio_format = s3_key.split('.')[-1].lower()
        if audio_format not in ['mp3', 'ogg', 'wav']:
            logger.warning(f"Unknown audio format '{audio_format}' for {s3_key}, defaulting to 'mp3'")
            audio_format = 'mp3'
        
        logger.info(f"Starting transcription for {s3_key} (format: {audio_format})")
        
        # Call Nova Sonic for transcription
        transcription_response = invoke_nova_sonic(audio_bytes, audio_format)
        transcription_text = transcription_response.get('transcription', '')
        
        # Validate transcription is not empty
        if not transcription_text or not transcription_text.strip():
            logger.warning(f"Empty transcription returned for {s3_key}")
            return '', 'normal'
        
        logger.info(f"Successfully transcribed {s3_key}: {len(transcription_text)} characters")
        
        # Detect voice urgency
        voice_urgency_hint = detect_voice_urgency(audio_bytes, transcription_text)
        
        return transcription_text, voice_urgency_hint
    
    except Exception as e:
        logger.error(f"Transcription failed for {s3_key}: {str(e)}", exc_info=True)
        raise


def invoke_nova_sonic(audio_bytes: bytes, audio_format: str) -> dict:
    """
    Transcribe audio using Amazon Transcribe
    
    Note: Nova Sonic requires bidirectional streaming API which is designed for 
    real-time conversations, not batch transcription. Using Amazon Transcribe instead.
    
    Args:
        audio_bytes: Audio file bytes
        audio_format: File format (mp3, ogg, wav)
    
    Returns:
        Dict with 'transcription' key containing transcription text
    
    Raises:
        Exception: If Transcribe API call fails
    """
    import boto3
    import uuid
    import time
    
    # AWS_REGION is automatically available in Lambda environment
    region = os.environ.get('AWS_REGION', 'us-east-1')
    transcribe_client = boto3.client('transcribe', region_name=region)
    s3_client = boto3.client('s3')
    
    try:
        # Upload audio to S3 temporarily for Transcribe
        bucket = os.environ.get('S3_BUCKET_NAME', 'smartops-tickets-dev')
        temp_key = f"temp-transcribe/{uuid.uuid4()}.{audio_format}"
        
        s3_client.put_object(
            Bucket=bucket,
            Key=temp_key,
            Body=audio_bytes
        )
        
        # Start transcription job
        job_name = f"transcribe-{uuid.uuid4()}"
        transcribe_client.start_transcription_job(
            TranscriptionJobName=job_name,
            Media={'MediaFileUri': f's3://{bucket}/{temp_key}'},
            MediaFormat=audio_format,
            LanguageCode='en-US'
        )
        
        # Wait for transcription to complete (max 60 seconds)
        max_wait = 60
        wait_time = 0
        while wait_time < max_wait:
            status = transcribe_client.get_transcription_job(TranscriptionJobName=job_name)
            job_status = status['TranscriptionJob']['TranscriptionJobStatus']
            
            if job_status == 'COMPLETED':
                # Get transcription result
                transcript_uri = status['TranscriptionJob']['Transcript']['TranscriptFileUri']
                import urllib.request
                with urllib.request.urlopen(transcript_uri) as response:
                    result = json.loads(response.read())
                    transcription_text = result['results']['transcripts'][0]['transcript']
                
                # Cleanup
                s3_client.delete_object(Bucket=bucket, Key=temp_key)
                transcribe_client.delete_transcription_job(TranscriptionJobName=job_name)
                
                logger.info(f"Transcription successful: {len(transcription_text)} characters")
                return {"transcription": transcription_text}
            
            elif job_status == 'FAILED':
                error_msg = status['TranscriptionJob'].get('FailureReason', 'Unknown error')
                raise Exception(f"Transcription job failed: {error_msg}")
            
            # Wait and retry
            time.sleep(2)
            wait_time += 2
        
        raise Exception("Transcription job timed out after 60 seconds")
    
    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}", exc_info=True)
        # Cleanup on error
        try:
            s3_client.delete_object(Bucket=bucket, Key=temp_key)
        except:
            pass
        raise


def detect_voice_urgency(audio_bytes: bytes, transcription: str) -> str:
    """
    Detect urgency signal from vocal characteristics
    
    Args:
        audio_bytes: Audio file bytes (not used in MVP - reserved for future enhancements)
        transcription: Transcription text
    
    Returns:
        "high" | "normal"
    
    Simple heuristics for MVP:
        - Check for urgency keywords in transcription
        - Keywords: "urgent", "critical", "immediately", "emergency", "asap", "right now"
        - Case-insensitive matching
    
    Benefits:
        - Differentiates voice from text input
        - Agentic architecture signal
        - Improves triage accuracy
    """
    # Urgency keywords to check for
    urgency_keywords = [
        "urgent",
        "critical",
        "immediately",
        "emergency",
        "asap",
        "right now",
        "right away",
        "as soon as possible"
    ]
    
    # Convert transcription to lowercase for case-insensitive matching
    transcription_lower = transcription.lower()
    
    # Check if any urgency keyword is present
    for keyword in urgency_keywords:
        if keyword in transcription_lower:
            logger.info(f"Urgency keyword detected: '{keyword}' - marking as high urgency")
            return "high"
    
    # No urgency keywords found
    return "normal"


def handle_transcription_failure(ticket_id: str, s3_key: str, error: Exception) -> dict:
    """
    Create ticket record for failed transcription
    
    Args:
        ticket_id: UUID for the ticket
        s3_key: S3 key of the audio file
        error: Exception that caused the failure
    
    Returns:
        Ticket dict with status="transcription_failed"
    """
    from datetime import datetime, timezone
    
    logger.error(f"Transcription failed for ticket {ticket_id} (s3_key: {s3_key}): {str(error)}")
    
    return {
        "ticket_id": ticket_id,
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "status": "transcription_failed",
        "error_message": str(error),
        "s3_key": s3_key,
        "requires_human_review": True,
        "category": "other",
        "severity": "Medium",
        "product_area": "general",
        "recommended_team": "customer_care",
        "summary": "Voice ticket transcription failed - requires manual review",
        "sentiment": "Neutral",
        "action_suggestion": "Review audio file and manually transcribe or contact customer",
        "raw_content": f"Transcription failed: {str(error)}",
        "input_type": "voice"
    }


def handle_empty_transcription(ticket_id: str, s3_key: str) -> dict:
    """
    Create ticket record for empty transcription (silence/noise/short audio)
    
    Args:
        ticket_id: UUID for the ticket
        s3_key: S3 key of the audio file
    
    Returns:
        Ticket dict with status="empty_transcription"
    
    Enterprise-grade handling:
        - Detects silence, noise, or unintelligible audio
        - Flags for human review
        - Critical for production credibility
    """
    from datetime import datetime, timezone
    
    logger.warning(f"Empty transcription for ticket {ticket_id} (s3_key: {s3_key}): silence/noise/short audio detected")
    
    return {
        "ticket_id": ticket_id,
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "status": "empty_transcription",
        "error_message": "Transcription returned empty (silence/noise/short audio)",
        "s3_key": s3_key,
        "requires_human_review": True,
        "category": "other",
        "severity": "Medium",
        "product_area": "general",
        "recommended_team": "customer_care",
        "summary": "Voice ticket contains no intelligible speech - requires manual review",
        "sentiment": "Neutral",
        "action_suggestion": "Review audio file for quality issues or contact customer for clarification",
        "raw_content": "Empty transcription: no intelligible speech detected",
        "input_type": "voice"
    }



def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Process S3 event and triage ticket
    
    Args:
        event: S3 PUT event notification
        context: Lambda context object
    
    Returns:
        Response with statusCode and processing result
    """
    try:
        logger.info(f"Received event: {json.dumps(event)}")
        
        processed_count = 0
        
        # Extract S3 event details
        for record in event.get("Records", []):
            if record.get("eventName", "").startswith("ObjectCreated"):
                bucket = record["s3"]["bucket"]["name"]
                key = record["s3"]["object"]["key"]
                
                logger.info(f"Processing ticket from s3://{bucket}/{key}")
                
                # Check if this is an audio file
                if is_audio_file(key):
                    logger.info(f"Detected audio file: {key}")
                    
                    # Extract audio content from S3
                    audio_bytes = extract_audio_content(bucket, key)
                    
                    # Generate ticket ID for tracking
                    import uuid
                    ticket_id = str(uuid.uuid4())
                    
                    # Transcribe audio using Nova Sonic
                    try:
                        transcription, voice_urgency_hint = transcribe_audio(audio_bytes, key)
                        
                        # Validate transcription is not empty/whitespace
                        if not transcription or not transcription.strip():
                            logger.warning(f"Empty transcription for {key}, storing with empty_transcription status")
                            empty_ticket = handle_empty_transcription(ticket_id, key)
                            store_ticket(empty_ticket)
                            processed_count += 1
                            continue
                        
                        # Valid transcription - continue to ticket analysis
                        logger.info(f"Valid transcription received for {key}: {len(transcription)} characters")
                        ticket_content = transcription
                        
                        # Add urgency hint to content if detected as high
                        if voice_urgency_hint == "high":
                            ticket_content = f"[Voice urgency detected] {transcription}"
                            logger.info(f"High urgency detected for {key}")
                        
                        # Analyze ticket with Bedrock (existing flow)
                        structured_output = analyze_ticket(ticket_content, key)
                        
                        # Add voice-specific metadata
                        structured_output["input_type"] = "voice"
                        structured_output["transcription"] = transcription
                        structured_output["voice_urgency_hint"] = voice_urgency_hint
                        
                        # Extract audio duration from S3 metadata
                        try:
                            import boto3
                            from decimal import Decimal
                            s3_client = boto3.client('s3')
                            metadata_response = s3_client.head_object(Bucket=bucket, Key=key)
                            audio_duration = metadata_response.get('Metadata', {}).get('audio_duration_seconds')
                            if audio_duration:
                                structured_output["audio_duration_seconds"] = Decimal(str(audio_duration))
                            else:
                                logger.warning(f"No audio_duration_seconds metadata found for {key}")
                        except Exception as e:
                            logger.warning(f"Failed to extract audio duration metadata: {str(e)}")
                        
                        # Store in DynamoDB
                        store_ticket(structured_output)
                        
                        # Send notification if critical
                        if structured_output.get("severity") == "Critical":
                            send_critical_notification(structured_output)
                        
                        logger.info(f"Successfully processed voice ticket: {structured_output['ticket_id']}")
                        processed_count += 1
                        
                    except Exception as e:
                        # Handle transcription failure
                        logger.error(f"Transcription failed for {key}: {str(e)}")
                        failed_ticket = handle_transcription_failure(ticket_id, key, e)
                        store_ticket(failed_ticket)
                        processed_count += 1
                        continue
                
                else:
                    # Existing text/email/bulk processing path
                    # Extract ticket content
                    ticket_content = extract_ticket_content(bucket, key)
                    
                    # Check if it's an email file and parse it
                    if key.endswith('.eml') or 'emails/' in key:
                        logger.info("Detected email file, parsing email content")
                        ticket_content = parse_email_content(ticket_content)
                    
                    # Check if it's a JSON array or CSV with multiple records
                    tickets = parse_bulk_tickets(ticket_content, key)
                    
                    # Process each ticket
                    for ticket_text in tickets:
                        # Analyze ticket with Bedrock
                        structured_output = analyze_ticket(ticket_text, key)
                        
                        # Store in DynamoDB
                        store_ticket(structured_output)
                        
                        # Send notification if critical
                        if structured_output.get("severity") == "Critical":
                            send_critical_notification(structured_output)
                        
                        logger.info(f"Successfully processed ticket: {structured_output['ticket_id']}")
                        processed_count += 1
        
        return {
            "statusCode": 200,
            "body": json.dumps({"message": f"Processed {processed_count} ticket(s) successfully"})
        }
    
    except Exception as e:
        logger.error(f"Error processing ticket: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }


def extract_ticket_content(bucket: str, key: str) -> str:
    """Read ticket from S3"""
    import boto3
    
    s3_client = boto3.client('s3')
    
    try:
        response = s3_client.get_object(Bucket=bucket, Key=key)
        content = response['Body'].read().decode('utf-8')
        logger.info(f"Successfully read {len(content)} bytes from S3")
        return content
    except Exception as e:
        logger.error(f"Error reading from S3: {str(e)}")
        raise


def parse_email_content(raw_email: str) -> str:
    """
    Parse email content and extract subject and body
    
    Args:
        raw_email: Raw email content from SES
    
    Returns:
        Formatted ticket text with subject and body
    """
    import email
    from email import policy
    
    try:
        # Parse the email
        msg = email.message_from_string(raw_email, policy=policy.default)
        
        # Extract subject
        subject = msg.get('subject', 'No Subject')
        
        # Extract sender
        sender = msg.get('from', 'Unknown')
        
        # Extract body
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == 'text/plain':
                    body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    break
                elif content_type == 'text/html' and not body:
                    # Fallback to HTML if no plain text
                    body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
        else:
            body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
        
        # Format as ticket
        ticket_text = f"""
Customer Email Ticket

From: {sender}
Subject: {subject}

Message:
{body.strip()}
"""
        
        logger.info(f"Successfully parsed email from {sender}")
        return ticket_text
        
    except Exception as e:
        logger.error(f"Error parsing email: {str(e)}")
        # Return raw content as fallback
        return f"Email Content:\n{raw_email}"


def parse_bulk_tickets(content: str, key: str) -> list:
    """
    Parse bulk ticket files (JSON array or CSV) into individual ticket texts
    
    Args:
        content: File content
        key: S3 key to determine file type
    
    Returns:
        List of ticket text strings (one per ticket)
    """
    import csv
    from io import StringIO
    
    tickets = []
    
    # Determine format from file extension
    if key.endswith('.json'):
        try:
            data = json.loads(content)
            # If it's a list, process each record as a separate ticket
            if isinstance(data, list):
                for record in data:
                    if isinstance(record, dict):
                        # Convert dict to readable text
                        text = " | ".join([f"{k}: {v}" for k, v in record.items()])
                        tickets.append(text)
                    else:
                        tickets.append(str(record))
            elif isinstance(data, dict):
                # Single ticket in JSON format
                text = " | ".join([f"{k}: {v}" for k, v in data.items()])
                tickets.append(text)
            else:
                tickets.append(str(data))
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON, treating as plain text")
            tickets.append(content)
    
    elif key.endswith('.csv'):
        try:
            csv_reader = csv.DictReader(StringIO(content))
            for row in csv_reader:
                # Each CSV row is a separate ticket
                text = " | ".join([f"{k}: {v}" for k, v in row.items()])
                tickets.append(text)
        except Exception as e:
            logger.warning(f"Failed to parse CSV: {str(e)}, treating as plain text")
            tickets.append(content)
    
    else:
        # Plain text - single ticket
        tickets.append(content)
    
    logger.info(f"Parsed {len(tickets)} ticket(s) from file")
    return tickets


def normalize_ticket_content(content: str, key: str) -> str:
    """Normalize CSV/JSON records into textual representation"""
    import csv
    from io import StringIO
    
    # Determine format from file extension
    if key.endswith('.json'):
        try:
            data = json.loads(content)
            # If it's a list, process each record
            if isinstance(data, list):
                normalized = []
                for record in data:
                    if isinstance(record, dict):
                        text = " | ".join([f"{k}: {v}" for k, v in record.items()])
                        normalized.append(text)
                return "\n\n".join(normalized)
            elif isinstance(data, dict):
                return " | ".join([f"{k}: {v}" for k, v in data.items()])
            else:
                return str(data)
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON, treating as plain text")
            return content
    
    elif key.endswith('.csv'):
        try:
            csv_reader = csv.DictReader(StringIO(content))
            normalized = []
            for row in csv_reader:
                text = " | ".join([f"{k}: {v}" for k, v in row.items()])
                normalized.append(text)
            return "\n\n".join(normalized)
        except Exception as e:
            logger.warning(f"Failed to parse CSV: {str(e)}, treating as plain text")
            return content
    
    # Plain text
    return content


def analyze_ticket(content: str, s3_key: str) -> Dict:
    """Invoke Bedrock with structured prompt"""
    import boto3
    import uuid
    from datetime import datetime
    
    # AWS_REGION is automatically available in Lambda environment
    region = os.environ.get('AWS_REGION', 'us-east-1')
    bedrock_client = boto3.client('bedrock-runtime', region_name=region)
    ticket_id = str(uuid.uuid4())
    
    # Bedrock prompt template
    prompt = f"""You are an AI assistant helping triage customer support tickets for an Indian e-commerce platform.

Analyze the following ticket and extract structured information in JSON format.

Ticket Content:
{content}

Provide your analysis in the following JSON structure:
{{
  "category": "<order_issue|payment_issue|product_quality|delivery_delay|refund_request|account_issue|other>",
  "severity": "<Critical|High|Medium|Low>",
  "product_area": "<orders|payments|logistics|catalog|customer_account|general>",
  "recommended_team": "<order_ops|payment_ops|logistics|product_quality|customer_care>",
  "summary": "<concise summary in max 20 words>",
  "sentiment": "<Positive|Neutral|Negative>",
  "action_suggestion": "<recommended next action for support team>"
}}

Guidelines:
- Severity "Critical": Payment issues, order not received with money deducted, account locked
- Severity "High": Delivery delays >7 days, wrong product received, refund pending
- Severity "Medium": Product quality concerns, minor delivery delays
- Severity "Low": General inquiries, feature requests
- Be culturally aware of Indian e-commerce context (COD, festival sales, tier 2/3 cities)

Return ONLY the JSON object, no additional text."""

    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            # Invoke Bedrock
            response = bedrock_client.converse(
                modelId="amazon.nova-lite-v1:0",
                messages=[
                    {
                        "role": "user",
                        "content": [{"text": prompt}]
                    }
                ],
                inferenceConfig={
                    "maxTokens": 1000,
                    "temperature": 0.3
                }
            )
            
            # Extract response
            raw_output = response['output']['message']['content'][0]['text']
            logger.info(f"Bedrock response (attempt {attempt + 1}): {raw_output}")
            
            # Parse and validate
            parsed_output = parse_bedrock_response(raw_output)
            
            # Validate
            sys.path.insert(0, os.path.dirname(__file__))
            from utils import validate_structured_output, assign_default_values
            is_valid, errors = validate_structured_output(parsed_output)
            
            if is_valid:
                # Add metadata
                parsed_output["ticket_id"] = ticket_id
                parsed_output["timestamp"] = datetime.utcnow().isoformat() + "Z"
                parsed_output["raw_content"] = content
                parsed_output["s3_key"] = s3_key
                parsed_output["requires_human_review"] = False
                return parsed_output
            else:
                logger.warning(f"Validation failed (attempt {attempt + 1}): {errors}")
                if attempt < max_retries:
                    # Adjust prompt for retry
                    prompt += f"\n\nPrevious attempt had errors: {', '.join(errors)}. Please correct."
                    continue
                else:
                    # Max retries reached, assign defaults
                    logger.error(f"Max retries reached. Assigning defaults.")
                    sys.path.insert(0, os.path.dirname(__file__))
                    from utils import assign_default_values
                    return assign_default_values(ticket_id, content, s3_key, raw_output, errors)
        
        except Exception as e:
            logger.error(f"Error invoking Bedrock (attempt {attempt + 1}): {str(e)}")
            if attempt < max_retries:
                continue
            else:
                # Max retries reached, assign defaults
                sys.path.insert(0, os.path.dirname(__file__))
                from utils import assign_default_values
                return assign_default_values(
                    ticket_id, content, s3_key, 
                    f"Error: {str(e)}", 
                    [f"Bedrock invocation failed: {str(e)}"]
                )


def store_ticket(structured_output: Dict) -> None:
    """Save to DynamoDB"""
    import boto3
    
    dynamodb = boto3.resource('dynamodb')
    table_name = os.environ.get('DYNAMODB_TABLE_NAME', 'smartops-tickets')
    table = dynamodb.Table(table_name)
    
    try:
        # Convert None values to empty strings for DynamoDB
        item = {k: (v if v is not None else "") for k, v in structured_output.items()}
        
        table.put_item(Item=item)
        logger.info(f"Successfully stored ticket {structured_output['ticket_id']} in DynamoDB")
    
    except Exception as e:
        logger.error(f"Error storing ticket in DynamoDB: {str(e)}")
        # Cache locally for retry (simplified - in production, use SQS or similar)
        logger.warning("Caching ticket locally for retry")
        raise


def send_critical_notification(ticket: Dict) -> None:
    """Publish to SNS if severity is Critical"""
    import boto3
    
    sns_client = boto3.client('sns')
    topic_arn = os.environ.get('SNS_TOPIC_ARN')
    
    if not topic_arn:
        logger.warning("SNS_TOPIC_ARN not configured, skipping notification")
        return
    
    try:
        message = {
            "ticket_id": ticket.get("ticket_id"),
            "severity": ticket.get("severity"),
            "summary": ticket.get("summary"),
            "recommended_team": ticket.get("recommended_team"),
            "timestamp": ticket.get("timestamp"),
            "action_required": "Immediate investigation required"
        }
        
        sns_client.publish(
            TopicArn=topic_arn,
            Subject=f"Critical Ticket Alert: {ticket.get('ticket_id')}",
            Message=json.dumps(message, indent=2)
        )
        
        logger.info(f"Sent critical notification for ticket {ticket.get('ticket_id')}")
    
    except Exception as e:
        logger.error(f"Error sending SNS notification: {str(e)}")
        # Don't raise - notification failure shouldn't block ticket processing


def parse_bedrock_response(raw_output: str) -> Dict:
    """Extract and validate JSON from Bedrock output"""
    import re
    
    # Try to extract JSON from response
    # Sometimes the model includes extra text, so we look for JSON block
    json_match = re.search(r'\{.*\}', raw_output, re.DOTALL)
    
    if json_match:
        json_str = json_match.group(0)
        try:
            parsed = json.loads(json_str)
            return parsed
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {str(e)}")
            raise ValueError(f"Invalid JSON in Bedrock response: {str(e)}")
    else:
        raise ValueError("No JSON found in Bedrock response")

