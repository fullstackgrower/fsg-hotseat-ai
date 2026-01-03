"""AI/ML integration modules for HotSeatAI."""

# Import InterviewQuestion from question_generator for consistency
from src.services.question_generator import InterviewQuestion

from .llm import LLMConfig, LLMResponse, LLMService, llm
from .model_manager import (
    DownloadProgress,
    LLMModel,
    ModelManager,
    ModelStatus,
    ModelType,
    model_manager,
)
from .speech_to_text import SpeechToText, TranscriptionResult, WhisperConfig, stt
from .text_to_speech import TextToSpeech, TTSConfig, TTSResult, tts
from .vision import HeadPose, VisionAnalysisResult, VisionAnalyzer, vision

__all__ = [
    # Speech to Text
    "SpeechToText",
    "WhisperConfig",
    "TranscriptionResult",
    "stt",
    # LLM
    "LLMService",
    "LLMConfig",
    "LLMResponse",
    "InterviewQuestion",  # Re-exported from question_generator
    "llm",
    # Text to Speech
    "TextToSpeech",
    "TTSConfig",
    "TTSResult",
    "tts",
    # Vision
    "VisionAnalyzer",
    "VisionAnalysisResult",
    "HeadPose",
    "vision",
    # Model Manager
    "ModelManager",
    "ModelType",
    "ModelStatus",
    "DownloadProgress",
    "LLMModel",
    "model_manager",
]
