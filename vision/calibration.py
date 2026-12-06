
import cv2
import numpy as np


class PerspectiveCalibration:

    def __init__(self, output_width=480, output_height=320):

        self.output_width = output_width
        self.output_height = output_height

        self.source_points = None
        self.transform_matrix = None

    def set_points(self, points):

        if len(points) != 4:
            raise ValueError(
                "A calibração precisa de quatro pontos."
            )

        self.source_points = np.float32(points)

        destination = np.float32([
            [0, 0],
            [self.output_width - 1, 0],
            [self.output_width - 1, self.output_height - 1],
            [0, self.output_height - 1]
        ])

        self.transform_matrix = cv2.getPerspectiveTransform(
            self.source_points,
            destination
        )

    def transform_point(self, x, y):

        if self.transform_matrix is None:
            raise RuntimeError(
                "A área ainda não foi calibrada."
            )

        point = np.float32([[[x, y]]])

        transformed = cv2.perspectiveTransform(
            point,
            self.transform_matrix
        )

        game_x, game_y = transformed[0][0]

        normalized_x = game_x / (self.output_width - 1)
        normalized_y = game_y / (self.output_height - 1)

        return (
            float(normalized_x),
            float(normalized_y)
        )

    def is_inside(self, x, y):

        return (
            0.0 <= x <= 1.0
            and 0.0 <= y <= 1.0
        )
