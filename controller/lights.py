import serial
import pygame

arduino = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
import time
time.sleep(2)  # Wait for Arduino to reset

# --- Pygame Setup ---
pygame.init()
screen = pygame.display.set_mode((300, 200))
pygame.display.set_caption("Arduino LED Controller")
font = pygame.font.SysFont(None, 36)

# Colors
WHITE = (255, 255, 255)
GRAY = (200, 200, 200)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLACK = (0, 0, 0)

# Button class
class Button:
    def __init__(self, rect, color, text):
        self.rect = pygame.Rect(rect)
        self.color = color
        self.text = text
        self.text_surf = font.render(text, True, BLACK)
        self.text_rect = self.text_surf.get_rect(center=self.rect.center)

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)
        screen.blit(self.text_surf, self.text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

# Create buttons
led_on_button = Button((50, 50, 80, 50), GREEN, "LED ON")
led_off_button = Button((170, 50, 80, 50), RED, "LED OFF")

running = True
while running:
    screen.fill(WHITE)

    # Draw buttons
    led_on_button.draw(screen)
    led_off_button.draw(screen)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_w:
                arduino.write(b'w')
            elif event.key == pygame.K_s:
                arduino.write(b's')
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if led_on_button.is_clicked(event.pos):
                arduino.write(b'w')
            elif led_off_button.is_clicked(event.pos):
                arduino.write(b's')

    pygame.display.flip()

pygame.quit()