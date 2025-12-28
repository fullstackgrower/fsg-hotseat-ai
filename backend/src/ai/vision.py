"""Vision analysis wrapper using MediaPipe."""

import asyncio
import logging
import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class HeadPose:
    """Head pose angles."""

    pitch: float  # Up/down
    yaw: float  # Left/right
    roll: float  # Tilt


@dataclass
class GazeAnalysis:
    """Eye gaze analysis result."""

    is_looking_at_camera: bool
    deviation_degrees: float
    iris_positions: Optional[dict] = None


@dataclass
class PostureAnalysis:
    """Body posture analysis result."""

    is_slouching: bool
    shoulder_alignment: float  # Degrees from horizontal
    lean_angle: float  # Forward/backward lean


@dataclass
class HandAnalysis:
    """Hand visibility and gesture analysis."""

    visibility: str  # "none", "left", "right", "both"
    movement_intensity: str  # "low", "medium", "high"
    gesture_detected: Optional[str] = None


@dataclass
class VisionAnalysisResult:
    """Complete vision analysis result."""

    eye_contact: bool
    gaze_deviation_degrees: float
    head_pose: HeadPose
    hand_visibility: str
    hand_movement_intensity: str
    posture_notes: Optional[str] = None
    confidence: float = 0.0


class VisionAnalyzer:
    """
    Vision analysis service using MediaPipe.

    Analyzes video frames for:
    - Eye contact (gaze direction)
    - Head pose
    - Hand visibility and gestures
    - Body posture
    """

    def __init__(self):
        self._face_mesh = None
        self._pose = None
        self._hands = None
        self._initialized = False
        self._previous_hand_positions = None

    @property
    def is_available(self) -> bool:
        """Check if MediaPipe is available."""
        try:
            import mediapipe
            return True
        except ImportError:
            return False

    async def initialize(self) -> bool:
        """Initialize MediaPipe models."""
        if self._initialized:
            return True

        try:
            import mediapipe as mp

            # Initialize in thread pool to avoid blocking
            loop = asyncio.get_event_loop()

            def init_models():
                face_mesh = mp.solutions.face_mesh.FaceMesh(
                    static_image_mode=True,
                    max_num_faces=1,
                    refine_landmarks=True,  # Enable iris landmarks
                    min_detection_confidence=0.5,
                )
                pose = mp.solutions.pose.Pose(
                    static_image_mode=True,
                    min_detection_confidence=0.5,
                )
                hands = mp.solutions.hands.Hands(
                    static_image_mode=True,
                    max_num_hands=2,
                    min_detection_confidence=0.5,
                )
                return face_mesh, pose, hands

            self._face_mesh, self._pose, self._hands = await loop.run_in_executor(
                None, init_models
            )
            self._initialized = True
            logger.info("MediaPipe models initialized")
            return True

        except ImportError:
            logger.error("mediapipe not installed. Install with: pip install mediapipe")
            return False
        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe: {e}")
            return False

    async def analyze_frame(
        self,
        image: np.ndarray,
        include_hands: bool = True,
        include_posture: bool = True,
    ) -> VisionAnalysisResult:
        """
        Analyze a video frame.

        Args:
            image: RGB image as numpy array (H, W, 3)
            include_hands: Whether to analyze hands
            include_posture: Whether to analyze posture

        Returns:
            VisionAnalysisResult with analysis data
        """
        if not self._initialized:
            await self.initialize()

        if not self._face_mesh:
            return self._fallback_result()

        try:
            loop = asyncio.get_event_loop()

            # Run all analyses in parallel
            gaze_future = loop.run_in_executor(None, self._analyze_gaze, image)

            tasks = [gaze_future]

            if include_hands and self._hands:
                hand_future = loop.run_in_executor(None, self._analyze_hands, image)
                tasks.append(hand_future)

            if include_posture and self._pose:
                posture_future = loop.run_in_executor(None, self._analyze_posture, image)
                tasks.append(posture_future)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Extract results
            gaze = results[0] if not isinstance(results[0], Exception) else GazeAnalysis(False, 45.0)
            head_pose = self._last_head_pose if hasattr(self, '_last_head_pose') else HeadPose(0, 0, 0)

            hands = HandAnalysis("none", "low")
            posture_notes = None

            result_idx = 1
            if include_hands and len(results) > result_idx:
                if not isinstance(results[result_idx], Exception):
                    hands = results[result_idx]
                result_idx += 1

            if include_posture and len(results) > result_idx:
                if not isinstance(results[result_idx], Exception):
                    posture = results[result_idx]
                    if posture.is_slouching:
                        posture_notes = f"Slight slouching detected (lean: {posture.lean_angle:.1f}°)"

            return VisionAnalysisResult(
                eye_contact=gaze.is_looking_at_camera,
                gaze_deviation_degrees=gaze.deviation_degrees,
                head_pose=head_pose,
                hand_visibility=hands.visibility,
                hand_movement_intensity=hands.movement_intensity,
                posture_notes=posture_notes,
                confidence=0.9,
            )

        except Exception as e:
            logger.error(f"Vision analysis failed: {e}")
            return self._fallback_result()

    def _analyze_gaze(self, image: np.ndarray) -> GazeAnalysis:
        """Analyze eye gaze direction."""
        import cv2

        # Convert to RGB if needed
        if image.shape[2] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
        elif len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)

        results = self._face_mesh.process(image)

        if not results.multi_face_landmarks:
            return GazeAnalysis(False, 45.0)

        landmarks = results.multi_face_landmarks[0].landmark
        h, w = image.shape[:2]

        # Iris landmark indices
        LEFT_IRIS = [469, 470, 471, 472]
        RIGHT_IRIS = [474, 475, 476, 477]
        LEFT_EYE = [33, 133]  # Inner and outer corners
        RIGHT_EYE = [362, 263]

        try:
            # Calculate iris centers
            left_iris_center = np.mean([[landmarks[i].x, landmarks[i].y] for i in LEFT_IRIS], axis=0)
            right_iris_center = np.mean([[landmarks[i].x, landmarks[i].y] for i in RIGHT_IRIS], axis=0)

            # Calculate eye centers
            left_eye_center = np.mean([[landmarks[i].x, landmarks[i].y] for i in LEFT_EYE], axis=0)
            right_eye_center = np.mean([[landmarks[i].x, landmarks[i].y] for i in RIGHT_EYE], axis=0)

            # Calculate relative iris position within eye
            left_offset = left_iris_center - left_eye_center
            right_offset = right_iris_center - right_eye_center

            # Average offset indicates gaze direction
            avg_offset = (left_offset + right_offset) / 2

            # Convert to degrees (approximate)
            deviation_degrees = np.linalg.norm(avg_offset) * 100  # Scale factor

            # Looking at camera if deviation is small
            is_looking = deviation_degrees < 10.0

            # Calculate head pose for storage
            self._last_head_pose = self._calculate_head_pose(landmarks, w, h)

            return GazeAnalysis(
                is_looking_at_camera=is_looking,
                deviation_degrees=float(deviation_degrees),
                iris_positions={
                    "left": left_iris_center.tolist(),
                    "right": right_iris_center.tolist(),
                }
            )

        except Exception as e:
            logger.debug(f"Gaze analysis error: {e}")
            return GazeAnalysis(False, 45.0)

    def _calculate_head_pose(self, landmarks, width: int, height: int) -> HeadPose:
        """Calculate head pose from face landmarks."""
        # Simplified head pose using nose and eye positions
        nose_tip = landmarks[1]
        left_eye = landmarks[33]
        right_eye = landmarks[263]

        # Calculate angles
        eye_center_x = (left_eye.x + right_eye.x) / 2
        eye_center_y = (left_eye.y + right_eye.y) / 2

        # Yaw (left/right)
        yaw = (nose_tip.x - eye_center_x) * 100

        # Pitch (up/down)
        pitch = (nose_tip.y - eye_center_y) * 100

        # Roll (tilt)
        roll = math.degrees(math.atan2(right_eye.y - left_eye.y, right_eye.x - left_eye.x))

        return HeadPose(pitch=float(pitch), yaw=float(yaw), roll=float(roll))

    def _analyze_hands(self, image: np.ndarray) -> HandAnalysis:
        """Analyze hand visibility and movement."""
        results = self._hands.process(image)

        if not results.multi_hand_landmarks:
            self._previous_hand_positions = None
            return HandAnalysis("none", "low")

        num_hands = len(results.multi_hand_landmarks)

        # Determine visibility
        handedness = [h.classification[0].label for h in results.multi_handedness]
        if num_hands == 2:
            visibility = "both"
        elif "Left" in handedness:
            visibility = "left"
        else:
            visibility = "right"

        # Calculate movement intensity
        current_positions = []
        for hand_landmarks in results.multi_hand_landmarks:
            wrist = hand_landmarks.landmark[0]
            current_positions.append((wrist.x, wrist.y))

        movement = "low"
        if self._previous_hand_positions:
            total_movement = 0
            for curr, prev in zip(current_positions, self._previous_hand_positions):
                total_movement += math.sqrt((curr[0] - prev[0])**2 + (curr[1] - prev[1])**2)

            if total_movement > 0.1:
                movement = "high"
            elif total_movement > 0.03:
                movement = "medium"

        self._previous_hand_positions = current_positions

        return HandAnalysis(visibility=visibility, movement_intensity=movement)

    def _analyze_posture(self, image: np.ndarray) -> PostureAnalysis:
        """Analyze body posture."""
        results = self._pose.process(image)

        if not results.pose_landmarks:
            return PostureAnalysis(False, 0.0, 0.0)

        landmarks = results.pose_landmarks.landmark

        # Shoulder alignment (landmarks 11, 12)
        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]

        shoulder_angle = math.degrees(math.atan2(
            right_shoulder.y - left_shoulder.y,
            right_shoulder.x - left_shoulder.x
        ))

        # Lean detection using nose and hip midpoint (simplified)
        nose = landmarks[0]
        left_hip = landmarks[23]
        right_hip = landmarks[24]

        hip_center_x = (left_hip.x + right_hip.x) / 2
        lean_angle = (nose.x - hip_center_x) * 50  # Scale factor

        # Slouching detection
        is_slouching = abs(shoulder_angle) > 5 or abs(lean_angle) > 10

        return PostureAnalysis(
            is_slouching=is_slouching,
            shoulder_alignment=float(shoulder_angle),
            lean_angle=float(lean_angle),
        )

    def _fallback_result(self) -> VisionAnalysisResult:
        """Return fallback result when analysis unavailable."""
        return VisionAnalysisResult(
            eye_contact=True,
            gaze_deviation_degrees=0.0,
            head_pose=HeadPose(0, 0, 0),
            hand_visibility="none",
            hand_movement_intensity="low",
            confidence=0.0,
        )

    async def shutdown(self) -> None:
        """Release MediaPipe resources."""
        if self._face_mesh:
            self._face_mesh.close()
        if self._pose:
            self._pose.close()
        if self._hands:
            self._hands.close()

        self._face_mesh = None
        self._pose = None
        self._hands = None
        self._initialized = False
        logger.info("MediaPipe models released")


# Global instance
vision = VisionAnalyzer()
