
import cv2

from vision.camera import Camera
from vision.pose import PoseDetector
from vision.calibration import PerspectiveCalibration


def load_calibration():

    points = []

    with open(
        "calibration_points.txt",
        "r",
        encoding="utf-8"
    ) as file:

        for line in file:

            x, y = map(int, line.strip().split(","))
            points.append((x, y))

    calibration = PerspectiveCalibration()
    calibration.set_points(points)

    return calibration


def main():

    camera = Camera()
    detector = PoseDetector()
    calibration = load_calibration()

    try:

        while True:

            frame = camera.read()

            if frame is None:
                break

            frame = cv2.flip(frame, 1)

            height, width, _ = frame.shape

            data = detector.process(frame)

            if data:

                landmarks = data["landmarks"]

                detector.draw(frame, landmarks)

                # Coordenadas dos pés em pixels
                x_pixel = int(data["position_x"] * width)
                y_pixel = int(data["position_y"] * height)

                # Converter para coordenadas do jogo
                game_x, game_y = calibration.transform_point(
                    x_pixel,
                    y_pixel
                )

                inside = calibration.is_inside(
                    game_x,
                    game_y
                )

                if inside:

                    color = (0, 255, 0)

                    message = (
                        f"X: {game_x:.2f} "
                        f"Y: {game_y:.2f}"
                    )

                else:

                    color = (0, 0, 255)
                    message = "FORA DA AREA DE JOGO"

                cv2.putText(
                    frame,
                    message,
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    color,
                    2
                )

                cv2.circle(
                    frame,
                    (x_pixel, y_pixel),
                    10,
                    (0, 255, 255),
                    -1
                )

            else:

                cv2.putText(
                    frame,
                    "JOGADOR NAO DETECTADO",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            cv2.imshow(
                "Space Floor - Calibrated Tracking",
                frame
            )

            if cv2.waitKey(1) & 0xFF == 27:
                break

    finally:

        detector.close()
        camera.release()


if __name__ == "__main__":
    main()
