import pygame
from wireless_backend import WirelessRobotBackend

pygame.init()
screen = pygame.display.set_mode((400, 200))
pygame.display.set_caption("Robot Control")
clock = pygame.time.Clock()

backend = WirelessRobotBackend("/dev/ttyACM0")

running = True
while running:
    control = 0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                backend.request_encoder()
                print("Encoder data requested")

    keys = pygame.key.get_pressed()

    if keys[pygame.K_w]:
        control |= 0b0001   # forward
    if keys[pygame.K_s]:
        control |= 0b0010   # backward

    backend.set_control(control)

    screen.fill((0, 0, 0))
    pygame.display.flip()
    clock.tick(60)

backend.close()
pygame.quit()
