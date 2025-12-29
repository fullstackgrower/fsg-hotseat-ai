"""AI/ML integration modules for Hotseat AI."""

from .llm import LLMService, LLMConfig, LLMResponse, llm
from .model_manager import ModelManager, ModelType, ModelStatus, DownloadProgress, LLMModel, model_manager
from .speech_to_text import SpeechToText, WhisperConfig, TranscriptionResult, stt
from .text_to_speech import TextToSpeech, TTSConfig, TTSResult, tts
from .vision import VisionAnalyzer, VisionAnalysisResult, HeadPose, vision

# Import InterviewQuestion from question_generator for consistency
from src.services.question_generator import InterviewQuestion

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
