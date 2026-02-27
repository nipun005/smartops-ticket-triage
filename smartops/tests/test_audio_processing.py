"""
Tests for audio processing functions in Lambda handler
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add lambda directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lambda'))

from handler import (
    is_audio_file,
    detect_voice_urgency,
    handle_transcription_failure,
    handle_empty_transcription
)


class TestAudioDetection:
    """Test audio file detection logic"""
    
    def test_is_audio_file_with_valid_audio_key(self):
        """Test that valid audio files are detected correctly"""
        assert is_audio_file("tickets/uuid-123.audio.mp3") is True
        assert is_audio_file("tickets/uuid-456.audio.ogg") is True
        assert is_audio_file("tickets/uuid-789.audio.wav") is True
    
    def test_is_audio_file_with_invalid_prefix(self):
        """Test that files without tickets/ prefix are rejected"""
        assert is_audio_file("audio/uuid-123.audio.mp3") is False
        assert is_audio_file("emails/uuid-123.audio.mp3") is False
        assert is_audio_file("uuid-123.audio.mp3") is False
    
    def test_is_audio_file_without_audio_marker(self):
        """Test that files without .audio. marker are rejected"""
        assert is_audio_file("tickets/uuid-123.mp3") is False
        assert is_audio_file("tickets/uuid-123.txt") is False
        assert is_audio_file("tickets/uuid-123.json") is False
    
    def test_is_audio_file_with_text_files(self):
        """Test that text files are not detected as audio"""
        assert is_audio_file("tickets/ticket-123.txt") is False
        assert is_audio_file("tickets/ticket-123.json") is False
        assert is_audio_file("tickets/ticket-123.csv") is False


class TestVoiceUrgencyDetection:
    """Test voice urgency detection logic"""
    
    def test_detect_high_urgency_with_keywords(self):
        """Test that urgency keywords are detected"""
        assert detect_voice_urgency(b"", "This is urgent please help") == "high"
        assert detect_voice_urgency(b"", "Critical issue with my order") == "high"
        assert detect_voice_urgency(b"", "I need this fixed immediately") == "high"
        assert detect_voice_urgency(b"", "Emergency! My payment failed") == "high"
        assert detect_voice_urgency(b"", "Please resolve this ASAP") == "high"
    
    def test_detect_normal_urgency_without_keywords(self):
        """Test that normal urgency is returned without keywords"""
        assert detect_voice_urgency(b"", "I have a question about my order") == "normal"
        assert detect_voice_urgency(b"", "Can you help me with this?") == "normal"
        assert detect_voice_urgency(b"", "My package is delayed") == "normal"
    
    def test_detect_urgency_case_insensitive(self):
        """Test that urgency detection is case-insensitive"""
        assert detect_voice_urgency(b"", "URGENT HELP NEEDED") == "high"
        assert detect_voice_urgency(b"", "This is CRITICAL") == "high"
        assert detect_voice_urgency(b"", "Immediately fix this") == "high"


class TestErrorHandling:
    """Test error handling functions"""
    
    def test_handle_transcription_failure(self):
        """Test that transcription failure creates proper ticket record"""
        ticket_id = "test-123"
        s3_key = "tickets/test.audio.mp3"
        error = Exception("Nova Sonic API failed")
        
        result = handle_transcription_failure(ticket_id, s3_key, error)
        
        assert result["ticket_id"] == ticket_id
        assert result["status"] == "transcription_failed"
        assert result["s3_key"] == s3_key
        assert result["requires_human_review"] is True
        assert result["category"] == "other"
        assert result["severity"] == "Medium"
        assert "Nova Sonic API failed" in result["error_message"]
        assert result["input_type"] == "voice"
    
    def test_handle_empty_transcription(self):
        """Test that empty transcription creates proper ticket record"""
        ticket_id = "test-456"
        s3_key = "tickets/test.audio.mp3"
        
        result = handle_empty_transcription(ticket_id, s3_key)
        
        assert result["ticket_id"] == ticket_id
        assert result["status"] == "empty_transcription"
        assert result["s3_key"] == s3_key
        assert result["requires_human_review"] is True
        assert result["category"] == "other"
        assert result["severity"] == "Medium"
        assert "empty" in result["error_message"].lower()
        assert result["input_type"] == "voice"


class TestAudioContentExtraction:
    """Test audio content extraction from S3"""
    
    @patch('boto3.client')
    def test_extract_audio_content_success(self, mock_boto3_client):
        """Test successful audio extraction from S3"""
        from handler import extract_audio_content
        
        # Mock S3 client
        mock_s3_client = MagicMock()
        mock_boto3_client.return_value = mock_s3_client
        
        # Mock S3 response
        mock_body = MagicMock()
        mock_body.read.return_value = b"fake audio data"
        mock_s3_client.get_object.return_value = {'Body': mock_body}
        
        # Test extraction
        result = extract_audio_content("test-bucket", "tickets/test.audio.mp3")
        
        assert result == b"fake audio data"
        mock_s3_client.get_object.assert_called_once_with(
            Bucket="test-bucket",
            Key="tickets/test.audio.mp3"
        )
    
    @patch('boto3.client')
    def test_extract_audio_content_failure(self, mock_boto3_client):
        """Test that S3 read errors are properly raised"""
        from handler import extract_audio_content
        
        # Mock S3 client to raise error
        mock_s3_client = MagicMock()
        mock_boto3_client.return_value = mock_s3_client
        mock_s3_client.get_object.side_effect = Exception("S3 read failed")
        
        # Test that exception is raised
        with pytest.raises(Exception) as exc_info:
            extract_audio_content("test-bucket", "tickets/test.audio.mp3")
        
        assert "S3 read failed" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
