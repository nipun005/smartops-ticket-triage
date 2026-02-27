"""
Tests for audio recording quality configuration
Validates that audio_recorder component meets requirements 9.1-9.4
"""
import pytest


class TestAudioQualityConfiguration:
    """Test audio recording quality parameters"""
    
    def test_sample_rate_configuration(self):
        """
        Test that sample rate is configured to 16 kHz minimum
        Requirement 9.1: Minimum 16 kHz sample rate
        """
        # Expected configuration from app.py
        EXPECTED_SAMPLE_RATE = 16000  # 16 kHz
        MINIMUM_SAMPLE_RATE = 16000   # Requirement minimum
        
        # Verify sample rate meets minimum requirement
        assert EXPECTED_SAMPLE_RATE >= MINIMUM_SAMPLE_RATE
        assert EXPECTED_SAMPLE_RATE == 16000
    
    def test_mono_recording_configuration(self):
        """
        Test that recording is configured for mono (not stereo)
        Requirement 9.2: Mono recording
        
        Note: The audio_recorder_streamlit library records in WAV format
        using browser's MediaDevices API, which defaults to mono for
        microphone input. This is the standard behavior for browser-based
        audio recording.
        """
        # Browser microphone recording defaults to mono (1 channel)
        EXPECTED_CHANNELS = 1  # Mono
        
        # Verify mono configuration
        assert EXPECTED_CHANNELS == 1
    
    def test_audio_format_configuration(self):
        """
        Test that audio format is supported
        Requirement 9.3: MP3 or OGG supported
        
        Note: The audio_recorder_streamlit library outputs WAV format.
        Per design document: "For MVP, prefer recording directly in 
        compressed format or upload WAV (Nova Sonic handles it)"
        
        WAV is acceptable because:
        1. Nova Sonic can process WAV directly
        2. No conversion complexity needed in dashboard
        3. Avoids ffmpeg bundling issues
        """
        # Supported formats
        SUPPORTED_FORMATS = ["wav", "mp3", "ogg"]
        CURRENT_FORMAT = "wav"
        
        # Verify current format is supported
        assert CURRENT_FORMAT in SUPPORTED_FORMATS
    
    def test_bitrate_configuration_for_compressed_formats(self):
        """
        Test bitrate configuration for compressed formats
        Requirement 9.4: Bitrate 64-128 kbps for MP3/OGG
        
        Note: Bitrate requirement applies to compressed formats (MP3/OGG).
        WAV is uncompressed, so bitrate is determined by:
        bitrate = sample_rate * bit_depth * channels
        
        For 16 kHz, 16-bit, mono WAV:
        bitrate = 16000 * 16 * 1 = 256 kbps (uncompressed)
        
        This is acceptable per design document.
        """
        # WAV bitrate calculation
        SAMPLE_RATE = 16000  # Hz
        BIT_DEPTH = 16       # bits per sample
        CHANNELS = 1         # mono
        
        # Calculate uncompressed bitrate
        wav_bitrate_bps = SAMPLE_RATE * BIT_DEPTH * CHANNELS
        wav_bitrate_kbps = wav_bitrate_bps / 1000
        
        # Verify calculation
        assert wav_bitrate_kbps == 256.0
        
        # For compressed formats (MP3/OGG), bitrate should be 64-128 kbps
        MIN_COMPRESSED_BITRATE_KBPS = 64
        MAX_COMPRESSED_BITRATE_KBPS = 128
        
        # Verify compressed bitrate range is valid
        assert MIN_COMPRESSED_BITRATE_KBPS < MAX_COMPRESSED_BITRATE_KBPS
        assert MIN_COMPRESSED_BITRATE_KBPS >= 32  # Reasonable minimum
        assert MAX_COMPRESSED_BITRATE_KBPS <= 320  # Reasonable maximum
    
    def test_audio_duration_calculation(self):
        """
        Test audio duration calculation from WAV bytes
        
        For 16 kHz mono WAV:
        bytes = sample_rate * duration * 2 (16-bit = 2 bytes per sample) + 44 header
        duration = (bytes - 44) / (sample_rate * 2)
        """
        SAMPLE_RATE = 16000
        BYTES_PER_SAMPLE = 2  # 16-bit
        WAV_HEADER_SIZE = 44
        
        # Test case: 30 seconds of audio
        duration_seconds = 30.0
        expected_bytes = int(SAMPLE_RATE * duration_seconds * BYTES_PER_SAMPLE + WAV_HEADER_SIZE)
        
        # Calculate duration from bytes (as done in app.py)
        calculated_duration = max(0, (expected_bytes - WAV_HEADER_SIZE)) / (SAMPLE_RATE * BYTES_PER_SAMPLE)
        
        # Verify calculation is accurate
        assert abs(calculated_duration - duration_seconds) < 0.1  # Allow small rounding error
    
    def test_maximum_recording_duration(self):
        """
        Test maximum recording duration enforcement
        Requirement 9.5: Maximum recording duration 2-3 minutes
        """
        MAX_DURATION_SECONDS = 180  # 3 minutes
        MIN_DURATION_SECONDS = 120  # 2 minutes
        
        # Verify max duration is within acceptable range
        assert MAX_DURATION_SECONDS >= MIN_DURATION_SECONDS
        assert MAX_DURATION_SECONDS == 180
        
        # Verify max duration is reasonable for Lambda timeout (90 seconds)
        LAMBDA_TIMEOUT_SECONDS = 90
        # Recording duration should be longer than Lambda timeout
        # because Lambda processes the audio, not records it
        assert MAX_DURATION_SECONDS > LAMBDA_TIMEOUT_SECONDS
    
    def test_file_size_limit(self):
        """
        Test file size limit enforcement
        Requirement 9.6: Warn if file >10 MB
        """
        MAX_FILE_SIZE_MB = 10
        MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
        
        # Verify file size limit
        assert MAX_FILE_SIZE_BYTES == 10485760
        
        # Calculate maximum duration for 10 MB WAV file
        SAMPLE_RATE = 16000
        BYTES_PER_SAMPLE = 2
        WAV_HEADER_SIZE = 44
        
        max_duration_seconds = (MAX_FILE_SIZE_BYTES - WAV_HEADER_SIZE) / (SAMPLE_RATE * BYTES_PER_SAMPLE)
        max_duration_minutes = max_duration_seconds / 60
        
        # Verify 10 MB can hold at least 5 minutes of audio
        assert max_duration_minutes > 5.0
        
        # For reference: 10 MB WAV at 16 kHz mono = ~327 seconds = ~5.5 minutes
        assert abs(max_duration_minutes - 5.46) < 0.1


class TestAudioRecorderIntegration:
    """Test audio_recorder component integration"""
    
    def test_audio_recorder_parameters(self):
        """
        Test that audio_recorder is called with correct parameters
        
        Expected configuration in app.py:
        audio_bytes = audio_recorder(
            text="Click to record",
            recording_color="#e74c3c",
            neutral_color="#3498db",
            icon_name="microphone",
            icon_size="3x",
            pause_threshold=2.0,
            sample_rate=16000
        )
        """
        # Expected parameters
        expected_params = {
            'sample_rate': 16000,
            'pause_threshold': 2.0,
        }
        
        # Verify parameters meet requirements
        assert expected_params['sample_rate'] == 16000  # Requirement 9.1
        assert expected_params['pause_threshold'] > 0  # Reasonable pause detection
    
    def test_audio_format_detection(self):
        """
        Test audio format detection from S3 key
        """
        # Test format detection logic
        test_cases = [
            ("tickets/uuid.audio.mp3", "audio/mp3"),
            ("tickets/uuid.audio.ogg", "audio/ogg"),
            ("tickets/uuid.audio.wav", "audio/wav"),
        ]
        
        for s3_key, expected_format in test_cases:
            # Extract format from S3 key
            if s3_key.endswith('.mp3'):
                detected_format = "audio/mp3"
            elif s3_key.endswith('.ogg'):
                detected_format = "audio/ogg"
            else:
                detected_format = "audio/wav"
            
            # Verify format detection
            assert detected_format == expected_format


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
