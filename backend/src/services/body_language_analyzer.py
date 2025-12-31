"""Body language analyzer using MediaPipe for pose and gesture analysis."""

import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Try to import MediaPipe, but allow graceful fallback
try:
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions
    import numpy as np
    from PIL import Image

    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    logger.warning("MediaPipe not available - body language analysis disabled")


class PostureRating(str, Enum):
    """Posture quality rating."""

    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


class GestureType(str, Enum):
    """Types of detected gestures."""

    OPEN_HANDS = "open_hands"
    CROSSED_ARMS = "crossed_arms"
    HAND_TO_FACE = "hand_to_face"
    LEANING_FORWARD = "leaning_forward"
    LEANING_BACK = "leaning_back"
    NEUTRAL = "neutral"


@dataclass
class PostureAnalysis:
    """Analysis of a single frame's posture."""

    rating: PostureRating
    shoulder_alignment: float  # 0-1, 1 = perfectly level
    head_tilt: float  # Degrees from vertical
    is_slouching: bool
    confidence: float


@dataclass
class GestureAnalysis:
    """Analysis of detected gestures."""

    detected_gestures: list[GestureType] = field(default_factory=list)
    hand_positions: dict = field(default_factory=dict)
    is_gesturing: bool = False
    confidence: float = 0.0


@dataclass
class FrameAnalysis:
    """Complete analysis of a video frame."""

    frame_number: int
    timestamp: float
    posture: PostureAnalysis
    gesture: GestureAnalysis
    face_visible: bool
    body_visible: bool
    analysis_successful: bool
    error_message: Optional[str] = None


@dataclass
class SessionBodyLanguageSummary:
    """Summary of body language across a session."""

    total_frames_analyzed: int
    successful_analyses: int
    average_posture_score: float
    posture_consistency: float  # Standard deviation of posture scores
    common_gestures: list[tuple[GestureType, int]]  # (gesture, count)
    slouching_percentage: float
    recommendations: list[str]
    overall_rating: PostureRating


# Pose landmark indices (MediaPipe Tasks API uses same indices)
class PoseLandmark:
    """Pose landmark indices for MediaPipe Tasks API."""
    NOSE = 0
    LEFT_EYE = 2
    RIGHT_EYE = 5
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16


def _get_models_dir() -> Path:
    """Get the path to the models directory."""
    # Check relative to this file first
    current_dir = Path(__file__).parent
    models_dir = current_dir.parent.parent / "models"
    if models_dir.exists():
        return models_dir
    # Fallback to backend/models
    backend_dir = current_dir.parent.parent
    return backend_dir / "models"


class BodyLanguageAnalyzer:
    """Analyzes body language from video frames using MediaPipe."""

    def __init__(self):
        """Initialize the body language analyzer."""
        self._pose_landmarker = None
        self._hand_landmarker = None
        self._initialized = False

        if MEDIAPIPE_AVAILABLE:
            self._initialize_mediapipe()

    def _initialize_mediapipe(self) -> None:
        """Initialize MediaPipe models using Tasks API."""
        try:
            models_dir = _get_models_dir()
            pose_model = models_dir / "pose_landmarker.task"
            hand_model = models_dir / "hand_landmarker.task"

            if not pose_model.exists():
                logger.error(f"Pose model not found at {pose_model}")
                return

            if not hand_model.exists():
                logger.error(f"Hand model not found at {hand_model}")
                return

            # Initialize Pose Landmarker
            pose_options = vision.PoseLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(pose_model)),
                running_mode=vision.RunningMode.IMAGE,
                num_poses=1,
                min_pose_detection_confidence=0.5,
                min_pose_presence_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            self._pose_landmarker = vision.PoseLandmarker.create_from_options(pose_options)

            # Initialize Hand Landmarker
            hand_options = vision.HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(hand_model)),
                running_mode=vision.RunningMode.IMAGE,
                num_hands=2,
                min_hand_detection_confidence=0.5,
                min_hand_presence_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            self._hand_landmarker = vision.HandLandmarker.create_from_options(hand_options)

            self._initialized = True
            logger.info("MediaPipe Tasks API initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe: {e}")
            self._initialized = False

    @property
    def is_available(self) -> bool:
        """Check if body language analysis is available."""
        return MEDIAPIPE_AVAILABLE and self._initialized

    async def analyze_frame(
        self, image_path: str, frame_number: int = 0, timestamp: float = 0.0
    ) -> FrameAnalysis:
        """Analyze a single video frame.

        Args:
            image_path: Path to the image file
            frame_number: Frame sequence number
            timestamp: Frame timestamp in seconds

        Returns:
            FrameAnalysis with posture and gesture data
        """
        if not self.is_available:
            return self._create_fallback_analysis(
                frame_number, timestamp, "MediaPipe not available"
            )

        try:
            # Load image using MediaPipe Image
            mp_image = mp.Image.create_from_file(image_path)

            # Analyze pose
            pose_result = self._pose_landmarker.detect(mp_image)
            posture = self._analyze_posture(pose_result)

            # Analyze hands/gestures
            hand_result = self._hand_landmarker.detect(mp_image)
            gesture = self._analyze_gestures(hand_result, pose_result)

            # Check visibility
            face_visible = self._check_face_visible(pose_result)
            body_visible = len(pose_result.pose_landmarks) > 0

            return FrameAnalysis(
                frame_number=frame_number,
                timestamp=timestamp,
                posture=posture,
                gesture=gesture,
                face_visible=face_visible,
                body_visible=body_visible,
                analysis_successful=True,
            )

        except Exception as e:
            logger.error(f"Frame analysis failed: {e}")
            return self._create_fallback_analysis(frame_number, timestamp, str(e))

    def _analyze_posture(self, pose_result) -> PostureAnalysis:
        """Analyze posture from pose landmarks."""
        if not pose_result.pose_landmarks:
            return PostureAnalysis(
                rating=PostureRating.FAIR,
                shoulder_alignment=0.5,
                head_tilt=0.0,
                is_slouching=False,
                confidence=0.0,
            )

        landmarks = pose_result.pose_landmarks[0]  # First person

        # Get key landmarks
        left_shoulder = landmarks[PoseLandmark.LEFT_SHOULDER]
        right_shoulder = landmarks[PoseLandmark.RIGHT_SHOULDER]
        nose = landmarks[PoseLandmark.NOSE]

        # Calculate shoulder alignment (how level the shoulders are)
        shoulder_diff = abs(left_shoulder.y - right_shoulder.y)
        shoulder_alignment = max(0.0, 1.0 - shoulder_diff * 5)

        # Calculate head tilt
        shoulder_center_x = (left_shoulder.x + right_shoulder.x) / 2
        head_offset = abs(nose.x - shoulder_center_x)
        head_tilt = head_offset * 45  # Approximate degrees

        # Detect slouching (shoulders forward relative to expected position)
        shoulder_z_avg = (left_shoulder.z + right_shoulder.z) / 2
        is_slouching = shoulder_z_avg > 0.1  # Shoulders forward

        # Calculate overall rating
        posture_score = (shoulder_alignment * 0.5) + ((1 - head_tilt / 30) * 0.3)
        if is_slouching:
            posture_score -= 0.2

        if posture_score >= 0.8:
            rating = PostureRating.EXCELLENT
        elif posture_score >= 0.6:
            rating = PostureRating.GOOD
        elif posture_score >= 0.4:
            rating = PostureRating.FAIR
        else:
            rating = PostureRating.POOR

        # Average confidence of landmarks (visibility is now a float)
        confidence = (left_shoulder.visibility + right_shoulder.visibility + nose.visibility) / 3

        return PostureAnalysis(
            rating=rating,
            shoulder_alignment=shoulder_alignment,
            head_tilt=head_tilt,
            is_slouching=is_slouching,
            confidence=confidence,
        )

    def _analyze_gestures(self, hand_result, pose_result) -> GestureAnalysis:
        """Analyze gestures from hand and pose landmarks."""
        detected_gestures = []
        hand_positions = {}
        is_gesturing = False
        confidence = 0.0

        if hand_result.hand_landmarks:
            is_gesturing = True

            for idx, hand_landmarks in enumerate(hand_result.hand_landmarks):
                # Get hand center position
                center_x = sum(lm.x for lm in hand_landmarks) / len(hand_landmarks)
                center_y = sum(lm.y for lm in hand_landmarks) / len(hand_landmarks)

                hand_positions[f"hand_{idx}"] = {"x": center_x, "y": center_y}

                # Check if hand is near face (hand_to_face gesture)
                if center_y < 0.4:  # Upper portion of frame
                    detected_gestures.append(GestureType.HAND_TO_FACE)

            # Check for open hands gesture
            if len(hand_result.hand_landmarks) >= 2:
                detected_gestures.append(GestureType.OPEN_HANDS)

            confidence = 0.8

        # Check for crossed arms from pose
        if pose_result.pose_landmarks:
            landmarks = pose_result.pose_landmarks[0]
            left_wrist = landmarks[PoseLandmark.LEFT_WRIST]
            right_wrist = landmarks[PoseLandmark.RIGHT_WRIST]
            left_elbow = landmarks[PoseLandmark.LEFT_ELBOW]
            right_elbow = landmarks[PoseLandmark.RIGHT_ELBOW]

            # Only detect crossed arms if wrists are visible with good confidence
            # AND both wrists cross the body midline significantly
            wrists_visible = (left_wrist.visibility > 0.6 and right_wrist.visibility > 0.6)
            elbows_visible = (left_elbow.visibility > 0.5 and right_elbow.visibility > 0.5)

            if wrists_visible and elbows_visible:
                # Crossed arms: left wrist significantly past right wrist (crossed over body)
                # AND elbows are close together (tucked in)
                wrists_crossed = left_wrist.x > right_wrist.x + 0.15
                elbows_close = abs(left_elbow.x - right_elbow.x) < 0.25

                if wrists_crossed and elbows_close:
                    detected_gestures.append(GestureType.CROSSED_ARMS)

            # Leaning detection from shoulder position
            left_shoulder = landmarks[PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks[PoseLandmark.RIGHT_SHOULDER]
            shoulder_z = (left_shoulder.z + right_shoulder.z) / 2

            if shoulder_z < -0.1:
                detected_gestures.append(GestureType.LEANING_FORWARD)
            elif shoulder_z > 0.1:
                detected_gestures.append(GestureType.LEANING_BACK)

        if not detected_gestures:
            detected_gestures.append(GestureType.NEUTRAL)

        return GestureAnalysis(
            detected_gestures=detected_gestures,
            hand_positions=hand_positions,
            is_gesturing=is_gesturing,
            confidence=confidence,
        )

    def _check_face_visible(self, pose_result) -> bool:
        """Check if face is visible in the frame."""
        if not pose_result.pose_landmarks:
            return False

        landmarks = pose_result.pose_landmarks[0]
        nose = landmarks[PoseLandmark.NOSE]
        left_eye = landmarks[PoseLandmark.LEFT_EYE]
        right_eye = landmarks[PoseLandmark.RIGHT_EYE]

        # Face is visible if key landmarks have good visibility
        return (nose.visibility > 0.5 and left_eye.visibility > 0.5 and right_eye.visibility > 0.5)

    def _create_fallback_analysis(
        self, frame_number: int, timestamp: float, error: str
    ) -> FrameAnalysis:
        """Create a fallback analysis when processing fails."""
        return FrameAnalysis(
            frame_number=frame_number,
            timestamp=timestamp,
            posture=PostureAnalysis(
                rating=PostureRating.FAIR,
                shoulder_alignment=0.5,
                head_tilt=0.0,
                is_slouching=False,
                confidence=0.0,
            ),
            gesture=GestureAnalysis(),
            face_visible=False,
            body_visible=False,
            analysis_successful=False,
            error_message=error,
        )

    async def analyze_session(
        self, snapshot_paths: list[str]
    ) -> SessionBodyLanguageSummary:
        """Analyze all snapshots from a session.

        Args:
            snapshot_paths: List of paths to snapshot images

        Returns:
            SessionBodyLanguageSummary with aggregated analysis
        """
        if not snapshot_paths:
            return self._create_empty_summary()

        analyses: list[FrameAnalysis] = []

        for idx, path in enumerate(snapshot_paths):
            analysis = await self.analyze_frame(path, idx, idx * 5.0)  # 5 second intervals
            analyses.append(analysis)

        return self._summarize_analyses(analyses)

    def _summarize_analyses(self, analyses: list[FrameAnalysis]) -> SessionBodyLanguageSummary:
        """Summarize a list of frame analyses."""
        successful = [a for a in analyses if a.analysis_successful]

        if not successful:
            return self._create_empty_summary()

        # Calculate posture metrics
        posture_scores = []
        for a in successful:
            score = (
                (1.0 if a.posture.rating == PostureRating.EXCELLENT else 0.0)
                + (0.75 if a.posture.rating == PostureRating.GOOD else 0.0)
                + (0.5 if a.posture.rating == PostureRating.FAIR else 0.0)
                + (0.25 if a.posture.rating == PostureRating.POOR else 0.0)
            )
            posture_scores.append(score)

        avg_posture = sum(posture_scores) / len(posture_scores) if posture_scores else 0.5

        # Calculate consistency (inverse of standard deviation)
        if len(posture_scores) > 1:
            mean = avg_posture
            variance = sum((s - mean) ** 2 for s in posture_scores) / len(posture_scores)
            std_dev = variance ** 0.5
            consistency = max(0.0, 1.0 - std_dev)
        else:
            consistency = 1.0

        # Count gestures
        gesture_counts: dict[GestureType, int] = {}
        for a in successful:
            for g in a.gesture.detected_gestures:
                gesture_counts[g] = gesture_counts.get(g, 0) + 1

        common_gestures = sorted(gesture_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        # Calculate slouching percentage
        slouching_count = sum(1 for a in successful if a.posture.is_slouching)
        slouching_pct = (slouching_count / len(successful)) * 100 if successful else 0.0

        # Generate recommendations
        recommendations = self._generate_recommendations(
            avg_posture, slouching_pct, common_gestures
        )

        # Overall rating
        if avg_posture >= 0.8:
            overall_rating = PostureRating.EXCELLENT
        elif avg_posture >= 0.6:
            overall_rating = PostureRating.GOOD
        elif avg_posture >= 0.4:
            overall_rating = PostureRating.FAIR
        else:
            overall_rating = PostureRating.POOR

        return SessionBodyLanguageSummary(
            total_frames_analyzed=len(analyses),
            successful_analyses=len(successful),
            average_posture_score=avg_posture,
            posture_consistency=consistency,
            common_gestures=common_gestures,
            slouching_percentage=slouching_pct,
            recommendations=recommendations,
            overall_rating=overall_rating,
        )

    def _generate_recommendations(
        self,
        avg_posture: float,
        slouching_pct: float,
        common_gestures: list[tuple[GestureType, int]],
    ) -> list[str]:
        """Generate recommendations based on analysis."""
        recommendations = []

        if avg_posture < 0.6:
            recommendations.append(
                "Work on maintaining an upright, confident posture throughout the interview."
            )

        if slouching_pct > 30:
            recommendations.append(
                "You showed signs of slouching in over 30% of the session. "
                "Try sitting back in your chair with shoulders back."
            )

        gesture_types = [g for g, _ in common_gestures]

        if GestureType.CROSSED_ARMS in gesture_types:
            recommendations.append(
                "Avoid crossing your arms as it can appear defensive. "
                "Keep your hands visible and relaxed."
            )

        if GestureType.HAND_TO_FACE in gesture_types:
            recommendations.append(
                "Reduce touching your face during the interview. "
                "This can be distracting and may appear nervous."
            )

        if GestureType.OPEN_HANDS in gesture_types:
            recommendations.append(
                "Good use of open hand gestures! This conveys openness and confidence."
            )

        if GestureType.LEANING_FORWARD in gesture_types:
            recommendations.append(
                "Leaning forward shows engagement - this is generally positive, "
                "but ensure you maintain good posture."
            )

        if not recommendations:
            recommendations.append(
                "Your body language was generally positive. "
                "Continue to maintain good posture and natural gestures."
            )

        return recommendations

    def _create_empty_summary(self) -> SessionBodyLanguageSummary:
        """Create an empty summary when no analysis is possible."""
        return SessionBodyLanguageSummary(
            total_frames_analyzed=0,
            successful_analyses=0,
            average_posture_score=0.5,
            posture_consistency=0.0,
            common_gestures=[],
            slouching_percentage=0.0,
            recommendations=[
                "Video analysis was not available for this session. "
                "Enable video capture for body language feedback."
            ],
            overall_rating=PostureRating.FAIR,
        )

    def close(self) -> None:
        """Clean up MediaPipe resources."""
        if self._pose_landmarker:
            self._pose_landmarker.close()
        if self._hand_landmarker:
            self._hand_landmarker.close()
