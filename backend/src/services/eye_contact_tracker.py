"""Eye contact tracking service using MediaPipe Face Mesh."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Try to import MediaPipe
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
    logger.warning("MediaPipe not available - eye contact tracking disabled")


@dataclass
class EyeContactFrame:
    """Eye contact analysis for a single frame."""

    frame_number: int
    timestamp: float
    is_looking_at_camera: bool
    gaze_direction: tuple[float, float]  # (horizontal, vertical) deviation
    confidence: float
    confidence: float
    eyes_detected: bool
    # Facial expression data
    smile_score: float = 0.0        # 0.0 - 1.0 (joy)
    nervous_score: float = 0.0      # 0.0 - 1.0 (lip biting, etc)
    engagement_score: float = 0.0   # 0.0 - 1.0 (brow raise, etc)
    blendshapes: Optional[dict] = None



@dataclass
class EyeContactSummary:
    """Summary of eye contact across a session."""

    total_frames: int
    frames_with_eye_contact: int
    eye_contact_percentage: float
    average_gaze_deviation: float
    consistency_score: float  # How stable the gaze was
    looking_away_instances: int
    recommendations: list[str]
    # Facial expression metrics
    smile_percentage: float = 0.0
    nervous_habits_score: float = 0.0  # 0-10 scale
    engagement_score: float = 0.0      # 0-10 scale



# Face mesh landmark indices (same as legacy API)
class FaceLandmark:
    """Face mesh landmark indices for MediaPipe Tasks API."""
    # Eye landmarks for gaze calculation
    LEFT_EYE_INNER = 133
    LEFT_EYE_OUTER = 33
    RIGHT_EYE_INNER = 362
    RIGHT_EYE_OUTER = 263
    # Iris centers (with refine_landmarks)
    LEFT_IRIS_CENTER = 468
    RIGHT_IRIS_CENTER = 473
    # Additional eye landmarks
    LEFT_EYE_UPPER = 159
    RIGHT_EYE_UPPER = 386
    # Nose
    NOSE_TIP = 1


def _get_models_dir() -> Path:
    """Get the path to the models directory."""
    current_dir = Path(__file__).parent
    models_dir = current_dir.parent.parent / "models"
    if models_dir.exists():
        return models_dir
    backend_dir = current_dir.parent.parent
    return backend_dir / "models"


class EyeContactTracker:
    """Tracks eye contact using MediaPipe Face Landmarker."""

    def __init__(self, camera_threshold: float = 0.35, min_confidence: float = 0.4):
        """Initialize eye contact tracker.

        Args:
            camera_threshold: Maximum deviation from center to count as eye contact.
            min_confidence: Minimum confidence for face detection/tracking.
        """
        self._face_landmarker = None
        self._initialized = False
        self.camera_threshold = camera_threshold
        self.min_confidence = min_confidence

        if MEDIAPIPE_AVAILABLE:
            self._initialize()

    def _initialize(self) -> None:
        """Initialize MediaPipe Face Landmarker."""
        try:
            models_dir = _get_models_dir()
            face_model = models_dir / "face_landmarker.task"

            if not face_model.exists():
                logger.error(f"Face model not found at {face_model}")
                return

            options = vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(face_model)),
                running_mode=vision.RunningMode.IMAGE,
                num_faces=1,
                min_face_detection_confidence=self.min_confidence,
                min_face_presence_confidence=self.min_confidence,
                min_tracking_confidence=self.min_confidence,
                output_face_blendshapes=True,
                output_facial_transformation_matrixes=False,
            )
            self._face_landmarker = vision.FaceLandmarker.create_from_options(options)
            self._initialized = True
            logger.info(f"Eye contact tracker initialized (threshold={self.camera_threshold}, conf={self.min_confidence})")
        except Exception as e:
            logger.error(f"Failed to initialize eye contact tracker: {e}")
            self._initialized = False

    def update_settings(self, camera_threshold: float, min_confidence: float) -> None:
        """Update tracker settings and re-initialize if needed."""
        self.camera_threshold = camera_threshold
        
        # Only re-initialize if confidence changed
        if abs(self.min_confidence - min_confidence) > 0.01:
            self.min_confidence = min_confidence
            if self._face_landmarker:
                self._face_landmarker.close()
            if MEDIAPIPE_AVAILABLE:
                self._initialize()

    @property
    def is_available(self) -> bool:
        """Check if eye contact tracking is available."""
        return MEDIAPIPE_AVAILABLE and self._initialized
    
    async def analyze_frame(
        self, image_path: str, frame_number: int = 0, timestamp: float = 0.0
    ) -> EyeContactFrame:
        """Analyze eye contact in a single frame.

        Args:
            image_path: Path to the image file
            frame_number: Frame sequence number
            timestamp: Frame timestamp in seconds

        Returns:
            EyeContactFrame with gaze analysis
        """
        if not self.is_available:
            logger.warning(f"Eye contact tracker not available for frame {frame_number}")
            return self._create_fallback_frame(frame_number, timestamp)

        try:
            # Load image using MediaPipe Image
            logger.debug(f"Analyzing frame {frame_number}: {image_path}")
            mp_image = mp.Image.create_from_file(image_path)
            image_shape = (mp_image.height, mp_image.width)
            logger.debug(f"Frame {frame_number} size: {image_shape}")

            result = self._face_landmarker.detect(mp_image)

            if not result.face_landmarks:
                logger.debug(f"Frame {frame_number}: No face landmarks detected")
                return EyeContactFrame(
                    frame_number=frame_number,
                    timestamp=timestamp,
                    is_looking_at_camera=False,
                    gaze_direction=(0.0, 0.0),
                    confidence=0.0,
                    eyes_detected=False,
                    smile_score=0.0,
                    nervous_score=0.0,
                    engagement_score=0.0,
                    blendshapes={},
                )

            landmarks = result.face_landmarks[0]  # First face
            blendshapes = result.face_blendshapes[0] if result.face_blendshapes else None

            # Calculate gaze direction
            gaze = self._calculate_gaze(landmarks, image_shape)

            # Determine if looking at camera
            is_looking = self._is_looking_at_camera(gaze)

            # Analyze facial expressions
            smile, nervous, engagement = self._analyze_expressions(blendshapes)

            # Calculate confidence based on landmark visibility
            confidence = self._calculate_confidence(landmarks)

            return EyeContactFrame(
                frame_number=frame_number,
                timestamp=timestamp,
                is_looking_at_camera=is_looking,
                gaze_direction=gaze,
                confidence=confidence,
                eyes_detected=True,
                smile_score=smile,
                nervous_score=nervous,
                engagement_score=engagement,
                blendshapes=self._extract_key_blendshapes(blendshapes),
            )

        except Exception as e:
            logger.error(f"Eye contact analysis failed: {e}")
            return self._create_fallback_frame(frame_number, timestamp)

    def _calculate_gaze(
        self, landmarks, image_shape: tuple
    ) -> tuple[float, float]:
        """Calculate gaze direction from face landmarks.

        Returns:
            Tuple of (horizontal, vertical) deviation from center.
            Negative = left/up, Positive = right/down
        """
        height, width = image_shape[:2]

        try:
            # Get iris centers (if available)
            left_iris = landmarks[FaceLandmark.LEFT_IRIS_CENTER]
            right_iris = landmarks[FaceLandmark.RIGHT_IRIS_CENTER]

            # Average iris position
            iris_x = (left_iris.x + right_iris.x) / 2
            iris_y = (left_iris.y + right_iris.y) / 2

            # Get eye corners for reference
            left_eye_inner = landmarks[FaceLandmark.LEFT_EYE_INNER]
            left_eye_outer = landmarks[FaceLandmark.LEFT_EYE_OUTER]
            right_eye_inner = landmarks[FaceLandmark.RIGHT_EYE_INNER]
            right_eye_outer = landmarks[FaceLandmark.RIGHT_EYE_OUTER]

            # Calculate eye center
            eye_center_x = (
                left_eye_inner.x + left_eye_outer.x + right_eye_inner.x + right_eye_outer.x
            ) / 4
            eye_center_y = (
                left_eye_inner.y + left_eye_outer.y + right_eye_inner.y + right_eye_outer.y
            ) / 4

            # Calculate horizontal deviation (iris relative to eye center)
            eye_width = abs(left_eye_outer.x - right_eye_outer.x)
            h_deviation = (iris_x - eye_center_x) / max(eye_width, 0.01) * 2

            # Calculate vertical deviation
            left_eye_upper = landmarks[FaceLandmark.LEFT_EYE_UPPER]
            right_eye_upper = landmarks[FaceLandmark.RIGHT_EYE_UPPER]
            eye_height = abs(
                (left_eye_inner.y + right_eye_inner.y) / 2
                - (left_eye_upper.y + right_eye_upper.y) / 2
            )
            v_deviation = (iris_y - eye_center_y) / max(eye_height, 0.01) * 2

            return (float(h_deviation), float(v_deviation))

        except (IndexError, AttributeError):
            # Fallback: estimate from head pose using nose position
            nose_tip = landmarks[FaceLandmark.NOSE_TIP]
            face_center = 0.5  # Assume face should be centered

            h_deviation = (nose_tip.x - face_center) * 2
            v_deviation = (nose_tip.y - face_center) * 2

            return (float(h_deviation), float(v_deviation))

    def _is_looking_at_camera(self, gaze: tuple[float, float]) -> bool:
        """Determine if the person is looking at the camera."""
        h_dev, v_dev = gaze
        total_deviation = (h_dev ** 2 + v_dev ** 2) ** 0.5
        return total_deviation < self.camera_threshold

    def _calculate_confidence(self, landmarks) -> float:
        """Calculate confidence score based on landmark detection quality."""
        # Check visibility/presence of key eye landmarks
        key_indices = [
            FaceLandmark.LEFT_EYE_INNER,
            FaceLandmark.LEFT_EYE_OUTER,
            FaceLandmark.RIGHT_EYE_INNER,
            FaceLandmark.RIGHT_EYE_OUTER,
        ]

        try:
            # In Tasks API, landmarks have presence and visibility
            visibilities = []
            for idx in key_indices:
                lm = landmarks[idx]
                # Try visibility first, fall back to presence
                if hasattr(lm, "visibility") and lm.visibility is not None:
                    visibilities.append(lm.visibility)
                elif hasattr(lm, "presence") and lm.presence is not None:
                    visibilities.append(lm.presence)
                else:
                    # Landmark exists, assume visible
                    visibilities.append(0.8)

            if visibilities:
                return sum(visibilities) / len(visibilities)
        except (IndexError, AttributeError):
            pass

        return 0.5

    def _analyze_expressions(self, blendshapes) -> tuple[float, float, float]:
        """Analyze facial expressions from blendshapes.

        Returns:
            Tuple of (smile_score, nervous_score, engagement_score)
        """
        if not blendshapes:
            return 0.0, 0.0, 0.0

        scores = {category.category_name: category.score for category in blendshapes}

        # 1. Smile Detection (Joy)
        # Combine mouthSmileLeft and mouthSmileRight
        smile_score = (scores.get('mouthSmileLeft', 0) + scores.get('mouthSmileRight', 0)) / 2

        # 2. Nervousness (Lip biting, compression, twitching)
        # Combine mouthPress, mouthPucker, mouthRoll
        nervous_score = (
            scores.get('mouthPressLeft', 0) +
            scores.get('mouthPressRight', 0) +
            scores.get('mouthPucker', 0) +
            scores.get('mouthRollUpper', 0) * 0.5 +
            scores.get('mouthRollLower', 0) * 0.5
        ) / 3
        # Cap at 1.0
        nervous_score = min(1.0, nervous_score)

        # 3. Engagement (Brow raise)
        # Combine browOuterUp and browInnerUp
        engagement_score = (
            scores.get('browOuterUpLeft', 0) +
            scores.get('browOuterUpRight', 0) +
            scores.get('browInnerUp', 0)
        ) / 3
        engagement_score = min(1.0, engagement_score)

        return smile_score, nervous_score, engagement_score

    def _extract_key_blendshapes(self, blendshapes) -> dict:
        """Extract key blendshapes for debug/storage."""
        if not blendshapes:
            return {}
        
        target_shapes = [
            'mouthSmileLeft', 'mouthSmileRight',
            'mouthPressLeft', 'mouthPressRight',
            'browOuterUpLeft', 'browOuterUpRight',
            'eyeBlinkLeft', 'eyeBlinkRight'
        ]
        
        return {
            category.category_name: category.score
            for category in blendshapes
            if category.category_name in target_shapes
        }

    def _create_fallback_frame(
        self, frame_number: int, timestamp: float
    ) -> EyeContactFrame:
        """Create a fallback frame when analysis fails."""
        return EyeContactFrame(
            frame_number=frame_number,
            timestamp=timestamp,
            is_looking_at_camera=True,  # Assume looking at camera
            gaze_direction=(0.0, 0.0),
            confidence=0.0,
            eyes_detected=False,
            smile_score=0.0,
            nervous_score=0.0,
            engagement_score=0.0,
            blendshapes={},
        )

    async def analyze_session(
        self, snapshot_paths: list[str]
    ) -> EyeContactSummary:
        """Analyze eye contact across all session snapshots.

        Args:
            snapshot_paths: List of paths to snapshot images

        Returns:
            EyeContactSummary with aggregated analysis
        """
        logger.info(f"Analyzing eye contact for {len(snapshot_paths)} snapshots")

        if not snapshot_paths:
            logger.warning("No snapshot paths provided for eye contact analysis")
            return self._create_empty_summary()

        frames: list[EyeContactFrame] = []

        for idx, path in enumerate(snapshot_paths):
            frame = await self.analyze_frame(path, idx, idx * 5.0)
            frames.append(frame)

        # Log summary before returning
        detected = sum(1 for f in frames if f.eyes_detected)
        looking = sum(1 for f in frames if f.is_looking_at_camera)
        logger.info(f"Eye contact analysis complete: {detected}/{len(frames)} frames with eyes detected, {looking} looking at camera")

        return self._summarize_frames(frames)

    def _summarize_frames(self, frames: list[EyeContactFrame]) -> EyeContactSummary:
        """Summarize eye contact frames."""
        if not frames:
            return self._create_empty_summary()

        detected_frames = [f for f in frames if f.eyes_detected]

        if not detected_frames:
            return EyeContactSummary(
                total_frames=len(frames),
                frames_with_eye_contact=0,
                eye_contact_percentage=0.0,
                average_gaze_deviation=0.0,
                consistency_score=0.0,
                looking_away_instances=0,
                recommendations=[
                    "Eye tracking was not available. Ensure your face is clearly visible to the camera."
                ],
            )

        # Calculate eye contact stats
        contact_frames = sum(1 for f in detected_frames if f.is_looking_at_camera)
        contact_pct = (contact_frames / len(detected_frames)) * 100

        # Calculate expression metrics
        # Threshold for "smiling"
        smile_frames = sum(1 for f in detected_frames if f.smile_score > 0.4)
        smile_pct = (smile_frames / len(detected_frames)) * 100

        # Nervous habits score (average intensity * 10)
        avg_nervous = sum(f.nervous_score for f in detected_frames) / len(detected_frames)
        nervous_score = min(10.0, avg_nervous * 100 / 3)  # Normalize roughly to 0-10

        # Engagement score
        avg_engagement = sum(f.engagement_score for f in detected_frames) / len(detected_frames)
        engagement_score = min(10.0, avg_engagement * 100 / 2)

        # Calculate average deviation
        deviations = [
            (f.gaze_direction[0] ** 2 + f.gaze_direction[1] ** 2) ** 0.5
            for f in detected_frames
        ]
        avg_deviation = sum(deviations) / len(deviations)

        # Calculate consistency (low variance = high consistency)
        if len(deviations) > 1:
            mean_dev = avg_deviation
            variance = sum((d - mean_dev) ** 2 for d in deviations) / len(deviations)
            std_dev = variance ** 0.5
            consistency = max(0.0, 1.0 - std_dev * 2)
        else:
            consistency = 1.0

        # Count looking away instances (transitions from looking to not looking)
        looking_away_instances = 0
        prev_looking = True
        for f in detected_frames:
            if prev_looking and not f.is_looking_at_camera:
                looking_away_instances += 1
            prev_looking = f.is_looking_at_camera

        # Generate recommendations
        recommendations = self._generate_recommendations(
            contact_pct, avg_deviation, looking_away_instances, len(detected_frames),
            smile_pct, nervous_score
        )

        return EyeContactSummary(
            total_frames=len(frames),
            frames_with_eye_contact=contact_frames,
            eye_contact_percentage=contact_pct,
            average_gaze_deviation=avg_deviation,
            consistency_score=consistency,
            looking_away_instances=looking_away_instances,
            recommendations=recommendations,
            smile_percentage=smile_pct,
            nervous_habits_score=nervous_score,
            engagement_score=engagement_score,
        )

    def _generate_recommendations(
        self,
        contact_pct: float,
        avg_deviation: float,
        looking_away_instances: int,
        total_detected: int,
        smile_pct: float,
        nervous_score: float,
    ) -> list[str]:
        """Generate eye contact recommendations."""
        recommendations = []

        if contact_pct < 50:
            recommendations.append(
                f"Your eye contact was only {contact_pct:.0f}% of the time. "
                "Try to look directly at the camera more often to build connection."
            )
        elif contact_pct < 70:
            recommendations.append(
                "Good eye contact overall, but there's room for improvement. "
                "Practice maintaining focus on the camera lens."
            )
        else:
            recommendations.append(
                f"Excellent eye contact at {contact_pct:.0f}%! "
                "This helps build rapport with the interviewer."
            )

        if looking_away_instances > total_detected * 0.3:
            recommendations.append(
                "You looked away frequently during the interview. "
                "While some movement is natural, try to maintain steadier eye contact."
            )

        if avg_deviation > 0.2:
            recommendations.append(
                "Your gaze tended to wander. Position yourself so the camera "
                "is at eye level and practice looking at the lens."
            )

        if smile_pct < 15:
            recommendations.append(
                "Try to smile more often to appear warmer and more approachable. "
                "A genuine smile helps build rapport."
            )
        
        if nervous_score > 4:
            recommendations.append(
                "We detected some potential nervous habits (like lip compressing). "
                "Take deep breaths and focus on relaxing your facial muscles."
            )

        return recommendations

    def _create_empty_summary(self) -> EyeContactSummary:
        """Create an empty summary when no analysis is possible."""
        return EyeContactSummary(
            total_frames=0,
            frames_with_eye_contact=0,
            eye_contact_percentage=0.0,
            average_gaze_deviation=0.0,
            consistency_score=0.0,
            looking_away_instances=0,
            recommendations=[
                "Eye contact tracking was not available for this session. "
                "Enable video capture for eye contact feedback."
            ],
            smile_percentage=0.0,
            nervous_habits_score=0.0,
            engagement_score=0.0,
        )

    def close(self) -> None:
        """Clean up MediaPipe resources."""
        if self._face_landmarker:
            self._face_landmarker.close()
