
class BodyTrackingController:

    def __init__(self):

        self.position_x = 0.5
        self.detected = False

    def get_input(self):

        if not self.detected:
            return None

        return {
            "position_x": self.position_x,
            "shooting": False
        }

    def update_position(self, position_x):

        self.position_x = max(
            0.0,
            min(1.0, position_x)
        )

        self.detected = True
