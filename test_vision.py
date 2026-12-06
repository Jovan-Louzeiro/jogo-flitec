
import cv2

from vision.camera import Camera
from vision.pose import PoseDetector


def main():

    camera = Camera(camera_index=0)
    detector = PoseDetector()

    try:

        while True:

            frame = camera.read()

            if frame is None:
                print("Erro ao capturar imagem.")
                break

            # Espelhar a imagem para facilitar os testes
            frame = cv2.flip(frame, 1)

            data = detector.process(frame)

            if data:

                position_x = data["position_x"]

                # Desenhar esqueleto
                detector.draw(
                    frame,
                    data["landmarks"]
                )

                # Mostrar posição
                text = f"POSICAO X: {position_x:.2f}"

                cv2.putText(
                    frame,
                    text,
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

                # Marcar a posição horizontal
                height, width, _ = frame.shape

                x_pixel = int(position_x * width)

                cv2.circle(
                    frame,
                    (x_pixel, height - 35),
                    12,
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
                "Space Floor Invaders - Tracking",
                frame
            )

            # ESC encerra o programa
            if cv2.waitKey(1) & 0xFF == 27:
                break

    finally:

        detector.close()
        camera.release()


if __name__ == "__main__":
    main()
