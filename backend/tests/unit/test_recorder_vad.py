"""
Unit tests for VoiceActivityDetector (Silero VAD wrapper).
"""
import numpy as np
import pytest

from app.audio.exceptions import VADError
from app.audio.vad import VoiceActivityDetector


class TestVoiceActivityDetector:

    def _make_vad(self, mocker, speech_timestamps=None):
        mock_model = mocker.MagicMock()
        timestamps = speech_timestamps if speech_timestamps is not None else []
        mock_get_ts = mocker.MagicMock(return_value=timestamps)
        mock_utils = (mock_get_ts, None, None, None, None)
        mocker.patch("torch.hub.load", return_value=(mock_model, mock_utils))
        mocker.patch("app.audio.vad.get_settings", return_value=mocker.MagicMock(sample_rate=16000))
        return VoiceActivityDetector()

    def test_detect_speech_present(self, mocker, real_wav_file):
        vad = self._make_vad(mocker, speech_timestamps=[{"start": 0, "end": 16000}])
        result = vad.detect(real_wav_file)

        assert result["speech_detected"] is True
        assert len(result["segments"]) == 1
        assert result["segments"][0]["start"] == pytest.approx(0.0)
        assert result["segments"][0]["end"] == pytest.approx(1.0)

    def test_detect_no_speech(self, mocker, silent_wav_file):
        vad = self._make_vad(mocker, speech_timestamps=[])
        result = vad.detect(silent_wav_file)

        assert result["speech_detected"] is False
        assert result["segments"] == []

    def test_detect_multiple_segments(self, mocker, real_wav_file):
        vad = self._make_vad(
            mocker,
            speech_timestamps=[
                {"start": 0, "end": 8000},
                {"start": 12000, "end": 16000},
            ],
        )
        result = vad.detect(real_wav_file)

        assert result["speech_detected"] is True
        assert len(result["segments"]) == 2

    def test_detect_failure_raises_vad_error(self, mocker, real_wav_file):
        mock_model = mocker.MagicMock()
        mock_get_ts = mocker.MagicMock(side_effect=RuntimeError("Model crash"))
        mock_utils = (mock_get_ts, None, None, None, None)
        mocker.patch("torch.hub.load", return_value=(mock_model, mock_utils))
        mocker.patch("app.audio.vad.get_settings", return_value=mocker.MagicMock(sample_rate=16000))

        vad = VoiceActivityDetector()
        with pytest.raises(VADError, match="Failed to process VAD"):
            vad.detect(real_wav_file)

    def test_init_failure_raises_vad_error(self, mocker):
        mocker.patch("torch.hub.load", side_effect=RuntimeError("Download failed"))
        mocker.patch("app.audio.vad.get_settings", return_value=mocker.MagicMock(sample_rate=16000))

        with pytest.raises(VADError, match="Failed to load VAD model"):
            VoiceActivityDetector()

    def test_detect_chunk_threshold(self, mocker):
        vad = self._make_vad(mocker)
        vad.model.return_value = mocker.MagicMock(item=lambda: 0.8)
        assert vad.detect_chunk(np.zeros(512, dtype=np.float32), threshold=0.5) is True

        vad.model.return_value = mocker.MagicMock(item=lambda: 0.2)
        assert vad.detect_chunk(np.zeros(512, dtype=np.float32), threshold=0.5) is False
