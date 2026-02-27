"""
Streamlit Dashboard for SmartOps Ticket Triage System
"""
import streamlit as st
import boto3
import json
import os
import time
from datetime import datetime
import pandas as pd
from audio_recorder_streamlit import audio_recorder
import uuid

# Page config
st.set_page_config(
    page_title="SmartOps - Ticket Triage",
    page_icon="🎫",
    layout="wide"
)

# Environment variables
S3_BUCKET = os.environ.get('S3_BUCKET_NAME', 'smartops-tickets')
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE_NAME', 'smartops-tickets')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')

# Initialize AWS clients
s3_client = boto3.client('s3', region_name=AWS_REGION)
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)


def main():
    """Main dashboard application"""
    st.title("🎫 SmartOps - AI-Powered Ticket Triage")
    st.markdown("---")
    
    # Sidebar for submission mode
    st.sidebar.header("Ticket Submission")
    submission_mode = st.sidebar.radio(
        "Select Mode:",
        ["Single Ticket (Text)", "Bulk Tickets (CSV/JSON)"]
    )
    
    # Main content area
    if submission_mode == "Single Ticket (Text)":
        render_text_mode()
    else:
        render_bulk_mode()
    
    st.markdown("---")
    
    # Ticket viewing section
    st.header("📋 Ticket Dashboard")
    render_ticket_dashboard()


def render_text_mode():
    """Render text input mode UI"""
    st.subheader("Submit Single Ticket")
    
    ticket_text = st.text_area(
        "Enter ticket content:",
        height=200,
        placeholder="Paste customer support ticket here..."
    )
    
    if st.button("Submit Ticket", type="primary"):
        if ticket_text.strip():
            try:
                ticket_id = upload_ticket(ticket_text, "text")
                st.success(f"✅ Ticket submitted successfully! ID: {ticket_id}")
            except Exception as e:
                st.error(f"❌ Error submitting ticket: {str(e)}")
        else:
            st.warning("⚠️ Please enter ticket content")


def render_voice_mode():
    """Render voice recording mode UI with duration enforcement"""
    st.subheader("🎤 Record Voice Ticket")
    
    # Maximum recording duration (3 minutes = 180 seconds)
    MAX_DURATION_SECONDS = 180
    WARNING_THRESHOLD_SECONDS = 150  # Show warning at 2.5 minutes
    
    # Duration enforcement notice
    st.info(f"📝 Record your ticket description (maximum {MAX_DURATION_SECONDS // 60} minutes). Click the microphone to start/stop recording.")
    
    # Display timer and duration limits prominently
    col1, col2 = st.columns([1, 1])
    with col1:
        st.metric("⏱️ Max Duration", f"{MAX_DURATION_SECONDS // 60} minutes")
    with col2:
        st.metric("⚠️ Warning at", f"{WARNING_THRESHOLD_SECONDS // 60}.5 minutes")
    
    # Recording instructions
    with st.expander("ℹ️ Recording Tips"):
        st.markdown(f"""
        - Speak clearly and at a normal pace
        - Describe the issue in detail
        - Mention any relevant order numbers, dates, or product names
        - **Keep recordings under {MAX_DURATION_SECONDS // 60} minutes** (enforced for optimal processing)
        - You'll see a warning when approaching the time limit
        """)
    
    # Audio recorder component
    # Configuration meets requirements 9.1-9.4:
    # - Sample rate: 16 kHz minimum (configured)
    # - Mono recording: Browser microphone input defaults to mono
    # - Format: WAV (uncompressed) - Nova Sonic handles it directly
    # - Bitrate: N/A for WAV (requirement applies to MP3/OGG compressed formats)
    audio_bytes = audio_recorder(
        text="Click to record",
        recording_color="#e74c3c",
        neutral_color="#3498db",
        icon_name="microphone",
        icon_size="3x",
        pause_threshold=2.0,
        sample_rate=16000  # 16 kHz minimum for good transcription quality
    )
    
    # Add visual recording indicator
    if audio_bytes is None:
        st.markdown("""
        <div style="text-align: center; padding: 10px; margin-top: -10px;">
            <p style="color: #3498db; font-size: 14px;">
                🎙️ <b>Ready to record</b> - Click the microphone above
            </p>
            <p style="color: #95a5a6; font-size: 12px; margin-top: -10px;">
                Note: Recording may take 1-2 seconds to start after clicking
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    # Microphone permission help - prominently displayed
    st.info("💡 **First time recording?** Make sure to allow microphone access when your browser prompts you.")
    
    # Display recording status and playback
    if audio_bytes:
        st.success("✅ Recording captured!")
        
        # Calculate approximate duration based on audio data
        # For 16kHz mono WAV: bytes = sample_rate * duration * 2 (16-bit = 2 bytes per sample) + header
        # Rough estimate: (bytes - 44 header) / (16000 * 2)
        estimated_duration = max(0, (len(audio_bytes) - 44)) / (16000 * 2)
        
        # Display duration
        st.write(f"**Recording Duration:** {estimated_duration:.1f} seconds ({estimated_duration / 60:.2f} minutes)")
        
        # Duration enforcement - check if recording exceeds maximum
        if estimated_duration > MAX_DURATION_SECONDS:
            st.error(f"❌ Recording exceeds maximum duration of {MAX_DURATION_SECONDS // 60} minutes ({MAX_DURATION_SECONDS} seconds).")
            st.error(f"Your recording is {estimated_duration:.1f} seconds. Please record a shorter message.")
            st.warning("⚠️ Recordings longer than 3 minutes cannot be processed due to system constraints.")
            
            # Only show record again button
            if st.button("🔄 Record Again", type="primary"):
                st.rerun()
            return  # Prevent submission
        
        # Warning if approaching max duration
        elif estimated_duration > WARNING_THRESHOLD_SECONDS:
            st.warning(f"⚠️ Recording is approaching maximum duration ({estimated_duration:.1f}s / {MAX_DURATION_SECONDS}s)")
            st.info("Consider keeping your message concise for faster processing.")
        
        # Show audio playback preview
        st.write("**Preview your recording:**")
        st.audio(audio_bytes, format="audio/wav")
        
        # File size validation - prevent upload if too large
        MAX_FILE_SIZE_MB = 10
        MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
        file_size_mb = len(audio_bytes) / (1024 * 1024)
        
        if len(audio_bytes) > MAX_FILE_SIZE_BYTES:
            st.error(f"❌ Recording file size exceeds maximum of {MAX_FILE_SIZE_MB} MB.")
            st.error(f"Your recording is {file_size_mb:.2f} MB. Please record a shorter message.")
            st.warning("⚠️ Large audio files cannot be uploaded due to system constraints.")
            
            # Only show record again button
            if st.button("🔄 Record Again", type="primary", key="record_again_filesize"):
                st.rerun()
            return  # Prevent submission
        
        # Warning if approaching file size limit (8 MB threshold)
        elif len(audio_bytes) > 8 * 1024 * 1024:
            st.warning(f"⚠️ Recording file size is large ({file_size_mb:.2f} MB / {MAX_FILE_SIZE_MB} MB limit)")
            st.info("Consider recording a shorter message for faster upload.")
        
        # Submit button (only shown if duration and file size are acceptable)
        col1, col2 = st.columns([1, 3])
        with col1:
            if st.button("Submit Voice Ticket", type="primary"):
                try:
                    with st.spinner("Uploading audio..."):
                        ticket_id = upload_audio_ticket(audio_bytes, "wav", estimated_duration)
                        st.success(f"✅ Voice ticket submitted successfully! ID: {ticket_id}")
                        st.info("⏳ Your voice ticket is being transcribed and analyzed. Refresh the dashboard to see results.")
                except Exception as e:
                    st.error(f"❌ Error submitting voice ticket: {str(e)}")
        
        with col2:
            if st.button("🔄 Record Again"):
                st.rerun()
    else:
        st.info("🎙️ Click the microphone button above to start recording")
        
        # Microphone permission help - more prominent
        st.warning("⚠️ **Microphone not working?**")
        st.markdown("""
        **If you can't record or don't see a permission prompt:**
        
        1. **Check browser permissions:** Look for a microphone icon 🎤 in your browser's address bar
        2. **Allow access:** Click the icon and select "Allow" for microphone access
        3. **Refresh the page:** After granting permission, refresh and try again
        4. **Browser settings:** If blocked, go to your browser settings → Privacy → Microphone → Allow this site
        
        **Supported browsers:** Chrome, Firefox, Edge, Safari (latest versions)
        
        **Still having issues?** Your browser may have blocked microphone access. Check your system settings to ensure the browser has microphone permissions.
        """)


def upload_audio_ticket(audio_data: bytes, format: str, duration_seconds: float) -> str:
    """
    Upload audio file to S3 bucket
    
    Args:
        audio_data: Audio bytes from recorder
        format: File extension (wav, mp3, ogg)
        duration_seconds: Estimated audio duration
    
    Returns:
        ticket_id (UUID)
    """
    ticket_id = str(uuid.uuid4())
    s3_key = f"tickets/{ticket_id}.audio.{format}"
    
    # Upload to S3 with retry logic
    max_retries = 3
    for attempt in range(max_retries):
        try:
            s3_client.put_object(
                Bucket=S3_BUCKET,
                Key=s3_key,
                Body=audio_data,
                Metadata={
                    'audio_duration_seconds': str(duration_seconds)
                }
            )
            return ticket_id
        except Exception as e:
            if attempt == max_retries - 1:
                raise Exception(f"Failed to upload audio after {max_retries} attempts: {str(e)}")
            # Exponential backoff
            time.sleep(2 ** attempt)
    
    return ticket_id


def render_bulk_mode():
    """Render bulk file upload mode UI"""
    st.subheader("Upload Bulk Tickets")
    
    uploaded_file = st.file_uploader(
        "Choose a CSV or JSON file",
        type=["csv", "json"],
        help="Upload a file containing multiple tickets"
    )
    
    if uploaded_file is not None:
        st.info(f"📁 File: {uploaded_file.name} ({uploaded_file.size} bytes)")
        
        if st.button("Process File", type="primary"):
            try:
                content = uploaded_file.read().decode('utf-8')
                ticket_id = upload_ticket(content, uploaded_file.name.split('.')[-1])
                st.success(f"✅ File uploaded successfully! Processing ticket ID: {ticket_id}")
                st.info("⏳ Tickets are being processed. Refresh the dashboard to see results.")
            except Exception as e:
                st.error(f"❌ Error uploading file: {str(e)}")


def upload_ticket(content: str, format_type: str) -> str:
    """Upload ticket to S3 bucket"""
    ticket_id = str(uuid.uuid4())
    
    # Determine file extension
    if format_type == "text":
        ext = "txt"
    elif format_type == "json":
        ext = "json"
    elif format_type == "csv":
        ext = "csv"
    else:
        ext = "txt"
    
    s3_key = f"tickets/{ticket_id}.{ext}"
    
    # Upload to S3
    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=s3_key,
        Body=content.encode('utf-8')
    )
    
    return ticket_id


def generate_presigned_url_for_playback(s3_key: str) -> str:
    """
    Generate presigned URL dynamically for audio playback
    
    Args:
        s3_key: S3 object key from ticket record (e.g., "tickets/uuid.audio.mp3")
    
    Returns:
        Presigned URL with 7-day expiration
    
    Raises:
        Exception: If S3 error occurs during URL generation
    """
    try:
        # Generate presigned URL with 7-day expiration
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': S3_BUCKET,
                'Key': s3_key
            },
            ExpiresIn=7 * 24 * 60 * 60  # 7 days in seconds
        )
        return presigned_url
    except Exception as e:
        # Log error and raise with context
        error_msg = f"Failed to generate presigned URL for {s3_key}: {str(e)}"
        st.error(f"❌ {error_msg}")
        raise Exception(error_msg)


def render_audio_player(s3_key: str) -> None:
    """
    Render audio playback control using Streamlit
    
    Args:
        s3_key: S3 key for audio file (e.g., "tickets/uuid.audio.mp3")
    
    Displays:
        - Audio player with playback controls
        - Error message if S3 key is missing or invalid
    
    Requirements: 6.4, 8.6
    """
    # Handle missing or invalid S3 keys
    if not s3_key:
        st.warning("⚠️ Audio file not available (missing S3 key)")
        return
    
    try:
        # Generate presigned URL on-demand
        presigned_url = generate_presigned_url_for_playback(s3_key)
        
        # Determine audio format from S3 key
        audio_format = "audio/wav"  # Default
        if s3_key.endswith('.mp3'):
            audio_format = "audio/mp3"
        elif s3_key.endswith('.ogg'):
            audio_format = "audio/ogg"
        
        # Use st.audio() for playback control
        st.audio(presigned_url, format=audio_format)
        
    except Exception as e:
        # Handle errors gracefully (e.g., S3 object not found, permission issues)
        st.error(f"❌ Unable to load audio: {str(e)}")
        st.info("💡 The audio file may have been deleted or is temporarily unavailable.")


def render_voice_ticket(ticket: dict) -> None:
    """
    Render voice ticket in dashboard with special UI elements
    
    Displays:
    - Voice badge/icon (🎤)
    - Transcription text
    - Audio playback control (dynamically generated presigned URL)
    - Standard ticket fields (category, severity, etc.)
    
    Args:
        ticket: Ticket dict from DynamoDB
    
    Requirements: 6.1, 6.2, 6.3, 6.4
    """
    st.write("🎤 **Voice Ticket**")
    
    # Display audio player if S3 key is available
    if ticket.get('s3_key'):
        st.write("**Audio Recording:**")
        render_audio_player(ticket.get('s3_key'))
    
    # Display transcription as ticket content
    if ticket.get('transcription'):
        st.write("**Transcription:**")
        st.text_area(
            "Transcribed content",
            value=ticket.get('transcription'),
            height=100,
            disabled=True,
            key=f"transcription_{ticket.get('ticket_id')}"
        )
    
    # Display voice-specific metadata
    if ticket.get('audio_duration_seconds'):
        duration = float(ticket.get('audio_duration_seconds'))
        st.write(f"**Duration:** {duration:.1f} seconds ({duration / 60:.2f} minutes)")
    
    if ticket.get('voice_urgency_hint'):
        urgency_icon = "🔴" if ticket.get('voice_urgency_hint') == 'high' else "🟢"
        st.write(f"**Voice Urgency:** {urgency_icon} {ticket.get('voice_urgency_hint').capitalize()}")
    
    # Handle failed transcription tickets
    if ticket.get('status') in ['transcription_failed', 'empty_transcription']:
        st.error(f"⚠️ **Status:** {ticket.get('status')}")
        if ticket.get('error_message'):
            st.write(f"**Error:** {ticket.get('error_message')}")


def render_ticket_dashboard():
    """Render ticket table view with filtering"""
    # Filters
    col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
    
    with col1:
        severity_filter = st.selectbox(
            "Filter by Severity:",
            ["All", "Critical", "High", "Medium", "Low"]
        )
    
    with col2:
        category_filter = st.selectbox(
            "Filter by Category:",
            ["All", "order_issue", "payment_issue", "product_quality", 
             "delivery_delay", "refund_request", "account_issue", "other"]
        )
    
    with col3:
        if st.button("🔄 Refresh"):
            st.rerun()
    
    # Fetch tickets
    tickets = list_tickets(severity_filter, category_filter)
    
    with col4:
        if tickets and st.button("🗑️ Delete All", type="secondary"):
            if delete_all_tickets():
                st.success("✅ All tickets deleted!")
                st.rerun()
            else:
                st.error("❌ Error deleting tickets")
    
    if tickets:
        # Convert to DataFrame
        df = pd.DataFrame(tickets)
        
        # Display count
        st.metric("Total Tickets", len(tickets))
        
        # Display table
        for ticket in tickets:
            with st.expander(f"🎫 {ticket.get('ticket_id', 'N/A')} - {render_severity_badge(ticket.get('severity', 'N/A'))}"):
                # Check if this is a voice ticket
                if ticket.get('input_type') == 'voice':
                    render_voice_ticket(ticket)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Category:** {ticket.get('category', 'N/A')}")
                    st.write(f"**Product Area:** {ticket.get('product_area', 'N/A')}")
                    st.write(f"**Sentiment:** {ticket.get('sentiment', 'N/A')}")
                
                with col2:
                    st.write(f"**Recommended Team:** {ticket.get('recommended_team', 'N/A')}")
                    st.write(f"**Timestamp:** {ticket.get('timestamp', 'N/A')}")
                    if ticket.get('requires_human_review'):
                        st.warning("⚠️ Requires Human Review")
                
                st.write(f"**Summary:** {ticket.get('summary', 'N/A')}")
                st.write(f"**Action:** {ticket.get('action_suggestion', 'N/A')}")
                
                # Action buttons
                btn_col1, btn_col2 = st.columns([1, 5])
                with btn_col1:
                    if st.button(f"🗑️ Delete", key=f"delete_{ticket.get('ticket_id')}"):
                        if delete_ticket(ticket.get('ticket_id')):
                            st.success("✅ Ticket deleted!")
                            st.rerun()
                        else:
                            st.error("❌ Error deleting ticket")
                
                with btn_col2:
                    if st.button(f"📥 Export JSON", key=f"export_{ticket.get('ticket_id')}"):
                        st.json(ticket)
    else:
        st.info("No tickets found. Submit a ticket to get started!")


def list_tickets(severity_filter: str = "All", category_filter: str = "All"):
    """Query tickets from DynamoDB with optional filters"""
    try:
        table = dynamodb.Table(DYNAMODB_TABLE)
        
        # Scan table (in production, use Query with indexes)
        response = table.scan()
        tickets = response.get('Items', [])
        
        # Apply filters
        if severity_filter != "All":
            tickets = [t for t in tickets if t.get('severity') == severity_filter]
        
        if category_filter != "All":
            tickets = [t for t in tickets if t.get('category') == category_filter]
        
        # Sort by timestamp (newest first)
        tickets.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        
        return tickets
    
    except Exception as e:
        st.error(f"Error fetching tickets: {str(e)}")
        return []


def render_severity_badge(severity: str) -> str:
    """Display color-coded severity indicator"""
    colors = {
        "Critical": "🔴",
        "High": "🟠",
        "Medium": "🟡",
        "Low": "🟢"
    }
    return f"{colors.get(severity, '⚪')} {severity}"


def delete_ticket(ticket_id: str) -> bool:
    """Delete a single ticket from DynamoDB"""
    try:
        table = dynamodb.Table(DYNAMODB_TABLE)
        table.delete_item(
            Key={'ticket_id': ticket_id}
        )
        return True
    except Exception as e:
        st.error(f"Error deleting ticket: {str(e)}")
        return False


def delete_all_tickets() -> bool:
    """Delete all tickets from DynamoDB"""
    try:
        table = dynamodb.Table(DYNAMODB_TABLE)
        
        # Scan to get all items
        response = table.scan()
        tickets = response.get('Items', [])
        
        # Delete each ticket
        for ticket in tickets:
            table.delete_item(
                Key={'ticket_id': ticket.get('ticket_id')}
            )
        
        return True
    except Exception as e:
        st.error(f"Error deleting all tickets: {str(e)}")
        return False


if __name__ == "__main__":
    main()

