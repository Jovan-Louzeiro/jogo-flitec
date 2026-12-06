
import cv2

from vision.camera import Camera
from vision.calibration import PerspectiveCalibration


points = []

camera = Camera(camera_index=0)


def mouse_callback(event, x, y, flags, param):

    if event == cv2.EVENT_LBUTTONDOWN:

        if len(points) < 4:

            points.append((x, y))

            print(
                f"Ponto {len(points)} selecionado: "
                f"{x}, {y}"
            )


cv2.namedWindow("Calibracao")
cv2.setMouseCallback(
    "Calibracao",
    mouse_callback
)

print("Selecione os quatro cantos da area de jogo.")
print("Ordem: superior esquerdo, superior direito,")
print("inferior direito e inferior esquerdo.")
print("Pressione R para reiniciar.")
print("Pressione ENTER para confirmar.")


try:

    while True:

        frame = camera.read()

        if frame is None:
            break

        frame = cv2.flip(frame, 1)

        display = frame.copy()

        for index, point in enumerate(points):

            cv2.circle(
                display,
                point,
                7,
                (0, 255, 0),
                -1
            )

            cv2.putText(
                display,
                str(index + 1),
                (point[0] + 10, point[1]),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

        if len(points) == 4:

            import numpy as np

            polygon = np.array(
                points,
                dtype=np.int32
            )

            cv2.polylines(
                display,
                [polygon],
                True,
                (0, 255, 255),
                2
            )

        cv2.imshow("Calibracao", display)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("r"):
            points.clear()
            print("Calibracao reiniciada.")

        elif key == 13 and len(points) == 4:
            break

        elif key == 27:
            points.clear()
            break

    if len(points) == 4:

        calibration = PerspectiveCalibration()

        calibration.set_points(points)

        print("\nCalibracao concluida!")
        print("Pontos:", points)

        with open(
            "calibration_points.txt",
            "w",
            encoding="utf-8"
        ) as file:

            for x, y in points:
                file.write(f"{x},{y}\n")

        print("Pontos salvos em calibration_points.txt")

finally:

    camera.release()
