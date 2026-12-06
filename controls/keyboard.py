
import pygame


class KeyboardController:

    def get_input(self):

        keys = pygame.key.get_pressed()

        direction = 0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction -= 1

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction += 1

        shooting = keys[pygame.K_SPACE]

        return {
            "direction": direction,
            "shooting": shooting
        }
