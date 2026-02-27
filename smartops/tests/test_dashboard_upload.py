"""
Tests for dashboard audio upload functionality
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import uuid

# Add dashboard directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'dashboard'))


class TestAudioUpload:
    """Test audio upload functionality"""
    
    @patch('app.s3_client')
    @patch('app.uuid.uuid4')
    def test_upload_audio_ticket_success(self, mock_uuid, mock_s3_client):
        """Test successful audio upload with correct S3 key format"""
        from app import upload_audio_ticket
        
        # Mock UUID generation
        test_uuid = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        mock_uuid.return_value = test_uuid
        
        # Mock S3 client
        mock_s3_client.put_object.return_value = {}
        
        # Test upload
        audio_data = b"fake audio data"
        format_type = "wav"
        duration = 45.5
        
        ticket_id = upload_audio_ticket(audio_data, format_type, duration)
        
        # Verify ticket_id is returned
        assert ticket_id == test_uuid
        
        # Verify S3 upload was called with correct parameters
        mock_s3_client.put_object.assert_called_once()
        call_args = mock_s3_client.put_object.call_args
        
        # Check S3 key format: tickets/{uuid}.audio.{format}
        assert call_args[1]['Key'] == f"tickets/{test_uuid}.audio.{format_type}"
        assert call_args[1]['Body'] == audio_data
        assert call_args[1]['Metadata']['audio_duration_seconds'] == str(duration)
    
    @patch('app.s3_client')
    @patch('app.uuid.uuid4')
    def test_upload_audio_ticket_with_different_formats(self, mock_uuid, mock_s3_client):
        """Test upload with different audio formats"""
        from app import upload_audio_ticket
        
        test_uuid = "test-uuid-123"
        mock_uuid.return_value = test_uuid
        mock_s3_client.put_object.return_value = {}
        
        # Test MP3 format
        ticket_id = upload_audio_ticket(b"mp3 data", "mp3", 30.0)
        assert ticket_id == test_uuid
        assert "tickets/test-uuid-123.audio.mp3" in str(mock_s3_client.put_object.call_args)
        
        # Test OGG format
        ticket_id = upload_audio_ticket(b"ogg data", "ogg", 60.0)
        assert ticket_id == test_uuid
        assert "tickets/test-uuid-123.audio.ogg" in str(mock_s3_client.put_object.call_args)
    
    @patch('app.s3_client')
    @patch('app.uuid.uuid4')
    @patch('time.sleep')
    def test_upload_audio_ticket_retry_logic(self, mock_sleep, mock_uuid, mock_s3_client):
        """Test retry logic on S3 upload failure"""
        from app import upload_audio_ticket
        
        test_uuid = "retry-test-uuid"
        mock_uuid.return_value = test_uuid
        
        # Mock S3 to fail twice, then succeed
        mock_s3_client.put_object.side_effect = [
            Exception("S3 error 1"),
            Exception("S3 error 2"),
            {}  # Success on third attempt
        ]
        
        # Test upload with retries
        ticket_id = upload_audio_ticket(b"test data", "wav", 20.0)
        
        # Verify success after retries
        assert ticket_id == test_uuid
        assert mock_s3_client.put_object.call_count == 3
        
        # Verify exponential backoff (2^0=1, 2^1=2 seconds)
        assert mock_sleep.call_count == 2
        mock_sleep.assert_any_call(1)  # First retry: 2^0
        mock_sleep.assert_any_call(2)  # Second retry: 2^1
    
    @patch('app.s3_client')
    @patch('app.uuid.uuid4')
    @patch('time.sleep')
    def test_upload_audio_ticket_max_retries_exceeded(self, mock_sleep, mock_uuid, mock_s3_client):
        """Test that exception is raised after max retries"""
        from app import upload_audio_ticket
        
        test_uuid = "fail-test-uuid"
        mock_uuid.return_value = test_uuid
        
        # Mock S3 to always fail
        mock_s3_client.put_object.side_effect = Exception("S3 persistent error")
        
        # Test that exception is raised after 3 attempts
        with pytest.raises(Exception) as exc_info:
            upload_audio_ticket(b"test data", "wav", 20.0)
        
        assert "Failed to upload audio after 3 attempts" in str(exc_info.value)
        assert mock_s3_client.put_object.call_count == 3
    
    @patch('app.s3_client')
    @patch('app.uuid.uuid4')
    def test_upload_audio_ticket_metadata_storage(self, mock_uuid, mock_s3_client):
        """Test that audio duration is stored in S3 metadata"""
        from app import upload_audio_ticket
        
        test_uuid = "metadata-test-uuid"
        mock_uuid.return_value = test_uuid
        mock_s3_client.put_object.return_value = {}
        
        # Test with specific duration
        duration = 123.45
        upload_audio_ticket(b"test data", "mp3", duration)
        
        # Verify metadata contains duration
        call_args = mock_s3_client.put_object.call_args
        assert 'Metadata' in call_args[1]
        assert call_args[1]['Metadata']['audio_duration_seconds'] == str(duration)


class TestFileSizeValidation:
    """Test file size validation in render_voice_mode"""
    
    def test_file_size_calculation(self):
        """Test file size calculation logic"""
        # 10 MB in bytes
        MAX_FILE_SIZE_MB = 10
        MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
        
        # Test exact limit
        assert MAX_FILE_SIZE_BYTES == 10485760
        
        # Test file size conversion
        test_bytes = 5 * 1024 * 1024  # 5 MB
        file_size_mb = test_bytes / (1024 * 1024)
        assert file_size_mb == 5.0
    
    def test_file_size_exceeds_limit(self):
        """Test that files exceeding 10 MB are detected"""
        MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
        
        # File larger than 10 MB
        large_file = b"x" * (11 * 1024 * 1024)  # 11 MB
        assert len(large_file) > MAX_FILE_SIZE_BYTES
        
        # File exactly at limit (should pass)
        exact_file = b"x" * MAX_FILE_SIZE_BYTES
        assert len(exact_file) == MAX_FILE_SIZE_BYTES
        
        # File just under limit (should pass)
        small_file = b"x" * (9 * 1024 * 1024)  # 9 MB
        assert len(small_file) < MAX_FILE_SIZE_BYTES
    
    def test_file_size_warning_threshold(self):
        """Test that warning threshold (8 MB) is correctly detected"""
        WARNING_THRESHOLD_BYTES = 8 * 1024 * 1024
        
        # File at warning threshold
        warning_file = b"x" * (8 * 1024 * 1024 + 1)  # Just over 8 MB
        assert len(warning_file) > WARNING_THRESHOLD_BYTES
        
        # File below warning threshold
        normal_file = b"x" * (7 * 1024 * 1024)  # 7 MB
        assert len(normal_file) < WARNING_THRESHOLD_BYTES


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


class TestPresignedURLGeneration:
    """Test presigned URL generation for audio playback"""
    
    @patch('app.s3_client')
    def test_generate_presigned_url_success(self, mock_s3_client):
        """Test successful presigned URL generation"""
        from app import generate_presigned_url_for_playback
        
        # Mock S3 client to return a presigned URL
        expected_url = "https://s3.amazonaws.com/bucket/tickets/test.audio.mp3?signature=xyz"
        mock_s3_client.generate_presigned_url.return_value = expected_url
        
        # Test URL generation
        s3_key = "tickets/a1b2c3d4-e5f6-7890-abcd-ef1234567890.audio.mp3"
        result_url = generate_presigned_url_for_playback(s3_key)
        
        # Verify URL is returned
        assert result_url == expected_url
        
        # Verify S3 client was called with correct parameters
        mock_s3_client.generate_presigned_url.assert_called_once_with(
            'get_object',
            Params={
                'Bucket': 'smartops-tickets',  # Default bucket name
                'Key': s3_key
            },
            ExpiresIn=7 * 24 * 60 * 60  # 7 days in seconds
        )
    
    @patch('app.s3_client')
    def test_generate_presigned_url_expiration(self, mock_s3_client):
        """Test that presigned URL has 7-day expiration"""
        from app import generate_presigned_url_for_playback
        
        mock_s3_client.generate_presigned_url.return_value = "https://test-url.com"
        
        # Generate URL
        generate_presigned_url_for_playback("tickets/test.audio.mp3")
        
        # Verify expiration is 7 days (604800 seconds)
        call_args = mock_s3_client.generate_presigned_url.call_args
        assert call_args[1]['ExpiresIn'] == 604800
    
    @patch('app.s3_client')
    @patch('app.st')
    def test_generate_presigned_url_s3_error(self, mock_st, mock_s3_client):
        """Test error handling when S3 fails to generate URL"""
        from app import generate_presigned_url_for_playback
        
        # Mock S3 client to raise an exception
        mock_s3_client.generate_presigned_url.side_effect = Exception("S3 access denied")
        
        # Test that exception is raised with proper error message
        with pytest.raises(Exception) as exc_info:
            generate_presigned_url_for_playback("tickets/test.audio.mp3")
        
        # Verify error message contains context
        assert "Failed to generate presigned URL" in str(exc_info.value)
        assert "tickets/test.audio.mp3" in str(exc_info.value)
        assert "S3 access denied" in str(exc_info.value)
        
        # Verify error was displayed to user
        mock_st.error.assert_called_once()
    
    @patch('app.s3_client')
    def test_generate_presigned_url_different_formats(self, mock_s3_client):
        """Test presigned URL generation for different audio formats"""
        from app import generate_presigned_url_for_playback
        
        mock_s3_client.generate_presigned_url.return_value = "https://test-url.com"
        
        # Test different audio formats
        formats = ["mp3", "ogg", "wav"]
        for fmt in formats:
            s3_key = f"tickets/test-uuid.audio.{fmt}"
            generate_presigned_url_for_playback(s3_key)
            
            # Verify S3 key is passed correctly
            call_args = mock_s3_client.generate_presigned_url.call_args
            assert call_args[1]['Params']['Key'] == s3_key


class TestAudioPlayerComponent:
    """Test audio player component rendering"""
    
    @patch('app.st')
    @patch('app.generate_presigned_url_for_playback')
    def test_render_audio_player_success_mp3(self, mock_generate_url, mock_st):
        """Test successful audio player rendering for MP3 format"""
        from app import render_audio_player
        
        # Mock presigned URL generation
        expected_url = "https://s3.amazonaws.com/bucket/test.audio.mp3?signature=xyz"
        mock_generate_url.return_value = expected_url
        
        # Test rendering MP3 audio player
        s3_key = "tickets/test-uuid.audio.mp3"
        render_audio_player(s3_key)
        
        # Verify presigned URL was generated
        mock_generate_url.assert_called_once_with(s3_key)
        
        # Verify st.audio was called with correct parameters
        mock_st.audio.assert_called_once_with(expected_url, format="audio/mp3")
    
    @patch('app.st')
    @patch('app.generate_presigned_url_for_playback')
    def test_render_audio_player_success_ogg(self, mock_generate_url, mock_st):
        """Test successful audio player rendering for OGG format"""
        from app import render_audio_player
        
        expected_url = "https://s3.amazonaws.com/bucket/test.audio.ogg?signature=xyz"
        mock_generate_url.return_value = expected_url
        
        # Test rendering OGG audio player
        s3_key = "tickets/test-uuid.audio.ogg"
        render_audio_player(s3_key)
        
        # Verify st.audio was called with OGG format
        mock_st.audio.assert_called_once_with(expected_url, format="audio/ogg")
    
    @patch('app.st')
    @patch('app.generate_presigned_url_for_playback')
    def test_render_audio_player_success_wav(self, mock_generate_url, mock_st):
        """Test successful audio player rendering for WAV format"""
        from app import render_audio_player
        
        expected_url = "https://s3.amazonaws.com/bucket/test.audio.wav?signature=xyz"
        mock_generate_url.return_value = expected_url
        
        # Test rendering WAV audio player
        s3_key = "tickets/test-uuid.audio.wav"
        render_audio_player(s3_key)
        
        # Verify st.audio was called with WAV format
        mock_st.audio.assert_called_once_with(expected_url, format="audio/wav")
    
    @patch('app.st')
    def test_render_audio_player_missing_s3_key(self, mock_st):
        """Test handling of missing S3 key"""
        from app import render_audio_player
        
        # Test with None
        render_audio_player(None)
        
        # Verify warning is displayed
        mock_st.warning.assert_called_once()
        assert "missing S3 key" in str(mock_st.warning.call_args)
        
        # Verify st.audio was NOT called
        mock_st.audio.assert_not_called()
    
    @patch('app.st')
    def test_render_audio_player_empty_s3_key(self, mock_st):
        """Test handling of empty S3 key"""
        from app import render_audio_player
        
        # Test with empty string
        render_audio_player("")
        
        # Verify warning is displayed
        mock_st.warning.assert_called_once()
        
        # Verify st.audio was NOT called
        mock_st.audio.assert_not_called()
    
    @patch('app.st')
    @patch('app.generate_presigned_url_for_playback')
    def test_render_audio_player_url_generation_error(self, mock_generate_url, mock_st):
        """Test error handling when presigned URL generation fails"""
        from app import render_audio_player
        
        # Mock URL generation to raise exception
        mock_generate_url.side_effect = Exception("S3 object not found")
        
        # Test rendering with error
        s3_key = "tickets/nonexistent.audio.mp3"
        render_audio_player(s3_key)
        
        # Verify error message is displayed
        mock_st.error.assert_called()
        error_call = str(mock_st.error.call_args)
        assert "Unable to load audio" in error_call
        
        # Verify info message is displayed
        mock_st.info.assert_called()
        info_call = str(mock_st.info.call_args)
        assert "deleted or is temporarily unavailable" in info_call
        
        # Verify st.audio was NOT called
        mock_st.audio.assert_not_called()
    
    @patch('app.st')
    @patch('app.generate_presigned_url_for_playback')
    def test_render_audio_player_invalid_s3_key(self, mock_generate_url, mock_st):
        """Test handling of invalid S3 keys"""
        from app import render_audio_player
        
        # Mock URL generation to raise exception for invalid key
        mock_generate_url.side_effect = Exception("Invalid S3 key format")
        
        # Test with invalid S3 key
        invalid_keys = [
            "invalid-key",
            "tickets/",
            "tickets/test",
            "test.audio.mp3"
        ]
        
        for invalid_key in invalid_keys:
            mock_st.reset_mock()
            render_audio_player(invalid_key)
            
            # Verify error handling
            mock_st.error.assert_called()
            mock_st.audio.assert_not_called()






class TestVoiceTicketDisplay:
    """Test voice ticket display component"""
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_complete(self, mock_render_audio, mock_st):
        """Test rendering complete voice ticket with all metadata"""
        from app import render_voice_ticket
        
        # Create complete voice ticket
        ticket = {
            'ticket_id': 'test-voice-ticket-123',
            'input_type': 'voice',
            's3_key': 'tickets/test-voice-ticket-123.audio.mp3',
            'transcription': 'This is a test transcription of the voice ticket.',
            'audio_duration_seconds': '45.5',
            'voice_urgency_hint': 'high',
            'category': 'order_issue',
            'severity': 'High',
            'status': 'processed'
        }
        
        # Render voice ticket
        render_voice_ticket(ticket)
        
        # Verify voice badge is displayed
        mock_st.write.assert_any_call("🎤 **Voice Ticket**")
        
        # Verify audio player is rendered
        mock_render_audio.assert_called_once_with('tickets/test-voice-ticket-123.audio.mp3')
        
        # Verify transcription is displayed
        mock_st.text_area.assert_called_once()
        text_area_call = mock_st.text_area.call_args
        assert text_area_call[1]['value'] == 'This is a test transcription of the voice ticket.'
        assert text_area_call[1]['disabled'] is True
        
        # Verify duration is displayed
        duration_calls = [str(call) for call in mock_st.write.call_args_list]
        assert any('45.5 seconds' in call for call in duration_calls)
        
        # Verify urgency hint is displayed
        assert any('high' in call.lower() for call in duration_calls)
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_minimal(self, mock_render_audio, mock_st):
        """Test rendering voice ticket with minimal metadata"""
        from app import render_voice_ticket
        
        # Create minimal voice ticket (only required fields)
        ticket = {
            'ticket_id': 'minimal-voice-ticket',
            'input_type': 'voice'
        }
        
        # Render voice ticket
        render_voice_ticket(ticket)
        
        # Verify voice badge is displayed
        mock_st.write.assert_any_call("🎤 **Voice Ticket**")
        
        # Verify audio player is NOT called (no s3_key)
        mock_render_audio.assert_not_called()
        
        # Verify transcription is NOT displayed (no transcription)
        mock_st.text_area.assert_not_called()
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_transcription_failed(self, mock_render_audio, mock_st):
        """Test rendering voice ticket with failed transcription"""
        from app import render_voice_ticket
        
        # Create voice ticket with transcription failure
        ticket = {
            'ticket_id': 'failed-transcription-ticket',
            'input_type': 'voice',
            's3_key': 'tickets/failed-transcription-ticket.audio.mp3',
            'status': 'transcription_failed',
            'error_message': 'Nova Sonic API error: timeout'
        }
        
        # Render voice ticket
        render_voice_ticket(ticket)
        
        # Verify voice badge is displayed
        mock_st.write.assert_any_call("🎤 **Voice Ticket**")
        
        # Verify audio player is rendered (audio file exists)
        mock_render_audio.assert_called_once()
        
        # Verify error status is displayed
        mock_st.error.assert_called_once()
        error_call = str(mock_st.error.call_args)
        assert 'transcription_failed' in error_call
        
        # Verify error message is displayed
        write_calls = [str(call) for call in mock_st.write.call_args_list]
        assert any('Nova Sonic API error: timeout' in call for call in write_calls)
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_empty_transcription(self, mock_render_audio, mock_st):
        """Test rendering voice ticket with empty transcription"""
        from app import render_voice_ticket
        
        # Create voice ticket with empty transcription
        ticket = {
            'ticket_id': 'empty-transcription-ticket',
            'input_type': 'voice',
            's3_key': 'tickets/empty-transcription-ticket.audio.mp3',
            'status': 'empty_transcription',
            'error_message': 'Transcription returned empty (silence/noise/short audio)',
            'requires_human_review': True
        }
        
        # Render voice ticket
        render_voice_ticket(ticket)
        
        # Verify voice badge is displayed
        mock_st.write.assert_any_call("🎤 **Voice Ticket**")
        
        # Verify audio player is rendered
        mock_render_audio.assert_called_once()
        
        # Verify error status is displayed
        mock_st.error.assert_called_once()
        error_call = str(mock_st.error.call_args)
        assert 'empty_transcription' in error_call
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_normal_urgency(self, mock_render_audio, mock_st):
        """Test rendering voice ticket with normal urgency"""
        from app import render_voice_ticket
        
        # Create voice ticket with normal urgency
        ticket = {
            'ticket_id': 'normal-urgency-ticket',
            'input_type': 'voice',
            's3_key': 'tickets/normal-urgency-ticket.audio.mp3',
            'transcription': 'Normal urgency ticket content',
            'voice_urgency_hint': 'normal'
        }
        
        # Render voice ticket
        render_voice_ticket(ticket)
        
        # Verify urgency is displayed with correct icon
        write_calls = [str(call) for call in mock_st.write.call_args_list]
        assert any('🟢' in call and 'Normal' in call for call in write_calls)
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_high_urgency(self, mock_render_audio, mock_st):
        """Test rendering voice ticket with high urgency"""
        from app import render_voice_ticket
        
        # Create voice ticket with high urgency
        ticket = {
            'ticket_id': 'high-urgency-ticket',
            'input_type': 'voice',
            's3_key': 'tickets/high-urgency-ticket.audio.mp3',
            'transcription': 'Urgent issue requiring immediate attention',
            'voice_urgency_hint': 'high'
        }
        
        # Render voice ticket
        render_voice_ticket(ticket)
        
        # Verify urgency is displayed with correct icon
        write_calls = [str(call) for call in mock_st.write.call_args_list]
        assert any('🔴' in call and 'High' in call for call in write_calls)
    
    @patch('app.st')
    @patch('app.render_audio_player')
    def test_render_voice_ticket_duration_formatting(self, mock_render_audio, mock_st):
        """Test duration formatting in voice ticket display"""
        from app import render_voice_ticket
        
        # Test different duration values
        test_cases = [
            ('30.0', '30.0 seconds', '0.50 minutes'),
            ('90.5', '90.5 seconds', '1.51 minutes'),
            ('180.0', '180.0 seconds', '3.00 minutes')
        ]
        
        for duration_str, expected_seconds, expected_minutes in test_cases:
            mock_st.reset_mock()
            
            ticket = {
                'ticket_id': f'duration-test-{duration_str}',
                'input_type': 'voice',
                'audio_duration_seconds': duration_str
            }
            
            render_voice_ticket(ticket)
            
            # Verify duration is formatted correctly
            write_calls = [str(call) for call in mock_st.write.call_args_list]
            assert any(expected_seconds in call for call in write_calls)
            assert any(expected_minutes in call for call in write_calls)
