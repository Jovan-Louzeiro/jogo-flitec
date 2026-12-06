
import cv2
import mediapipe as mp
import os


class PoseDetector:

    def __init__(self):

        # Caminho do modelo
        project_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

        model_path = os.path.join(
            project_dir,
            "pose_landmarker_lite.task"
        )

        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Modelo não encontrado: {model_path}"
            )

        # Configuração do MediaPipe Tasks
        BaseOptions = mp.tasks.BaseOptions
        PoseLandmarker = mp.tasks.vision.PoseLandmarker
        PoseLandmarkerOptions = (
            mp.tasks.vision.PoseLandmarkerOptions
        )
        RunningMode = mp.tasks.vision.RunningMode

        options = PoseLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=model_path
            ),
            running_mode=RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5
        )

        self.pose = PoseLandmarker.create_from_options(
            options
        )

        # Conexões para desenhar o esqueleto
        self.connections = [
            (11, 12),
            (11, 13), (13, 15),
            (12, 14), (14, 16),
            (11, 23), (12, 24),
            (23, 24),
            (23, 25), (25, 27),
            (24, 26), (26, 28),
            (27, 29), (29, 31),
            (28, 30), (30, 32),
            (27, 31), (28, 32)
        ]

    def process(self, frame):

        # Converter BGR para RGB
        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # Criar imagem MediaPipe
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        # Detectar pose
        results = self.pose.detect(mp_image)

        if not results.pose_landmarks:
            return None

        landmarks = results.pose_landmarks[0]

        # Pontos dos pés:
        # 29 = calcanhar esquerdo
        # 30 = calcanhar direito
        # 31 = ponta do pé esquerdo
        # 32 = ponta do pé direito

        foot_indices = [29, 30, 31, 32]

        visible_feet = [
            landmarks[index]
            for index in foot_indices
            if (
                landmarks[index].visibility is not None
                and landmarks[index].visibility >= 0.45
            )
        ]

        if not visible_feet:
            return None

        # Centro horizontal dos pés
        position_x = sum(
            point.x for point in visible_feet
        ) / len(visible_feet)

        # Centro vertical dos pés
        position_y = sum(
            point.y for point in visible_feet
        ) / len(visible_feet)

        return {
            "position_x": position_x,
            "position_y": position_y,
            "landmarks": landmarks
        }

    def draw(self, frame, landmarks):

        height, width, _ = frame.shape

        # Desenhar conexões
        for start, end in self.connections:

            point_a = landmarks[start]
            point_b = landmarks[end]

            if (
                point_a.visibility is not None
                and point_b.visibility is not None
                and point_a.visibility >= 0.4
                and point_b.visibility >= 0.4
            ):

                x1 = int(point_a.x * width)
                y1 = int(point_a.y * height)

                x2 = int(point_b.x * width)
                y2 = int(point_b.y * height)

                cv2.line(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

        # Desenhar pontos dos pés
        for index in [29, 30, 31, 32]:

            point = landmarks[index]

            if point.visibility >= 0.4:

                x = int(point.x * width)
                y = int(point.y * height)

                cv2.circle(
                    frame,
                    (x, y),
                    6,
                    (0, 255, 255),
                    -1
                )

    def close(self):

        self.pose.close()
