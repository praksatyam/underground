import pygame
import math

pygame.init()
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Robot Hinge Simulation")
clock = pygame.time.Clock()

# ------------------------------------------
# Robot parameters
# ------------------------------------------
CENTER = (400, 300)

BEAM_LENGTH = 150
BEAM_WIDTH = 10

PISTON_LENGTH_MIN = 20
PISTON_LENGTH_MAX = 100
PISTON_SPEED = 2

ROTATE_SPEED = 2  # degrees per frame

# Left beam state
left_angle = 180  # pointing left
left_piston_length = PISTON_LENGTH_MIN

# Right beam state
right_angle = 0  # pointing right
right_piston_length = PISTON_LENGTH_MIN

# ------------------------------------------
# Helper: rotate a point around the center
# ------------------------------------------
def rotate_point(origin, angle_deg, length):
    angle_rad = math.radians(angle_deg)
    x = origin[0] + length * math.cos(angle_rad)
    y = origin[1] + length * math.sin(angle_rad)
    return (x, y)

# ------------------------------------------
# Drawing a beam with two pistons
# ------------------------------------------
def draw_beam(angle, piston_len, color):
    # Beam end point
    beam_end = rotate_point(CENTER, angle, BEAM_LENGTH)

    # Draw beam
    pygame.draw.line(screen, color, CENTER, beam_end, BEAM_WIDTH)

    # Pistons (two parallel pistons)
    offset = 10  # offset from beam centerline

    # Base of pistons near the beam end
    base1 = rotate_point(beam_end, angle + 90, offset)
    base2 = rotate_point(beam_end, angle - 90, offset)

    # Pistons extend outward in direction of the beam angle
    tip1 = rotate_point(base1, angle, piston_len)
    tip2 = rotate_point(base2, angle, piston_len)

    pygame.draw.line(screen, (255, 200, 0), base1, tip1, 4)
    pygame.draw.line(screen, (255, 200, 0), base2, tip2, 4)

# ------------------------------------------
# Main Loop
# ------------------------------------------
running = True
while running:
    screen.fill((30, 30, 30))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()

    # ---------------- LEFT BEAM ----------------
    # Rotate left beam
    if keys[pygame.K_a]:
        left_angle += ROTATE_SPEED
    if keys[pygame.K_d]:
        left_angle -= ROTATE_SPEED

    # Extend/retract pistons
    if keys[pygame.K_w]:
        left_piston_length = min(PISTON_LENGTH_MAX, left_piston_length + PISTON_SPEED)
    if keys[pygame.K_s]:
        left_piston_length = max(PISTON_LENGTH_MIN, left_piston_length - PISTON_SPEED)

    # ---------------- RIGHT BEAM ----------------
    # Rotate right beam
    if keys[pygame.K_LEFT]:
        right_angle -= ROTATE_SPEED
    if keys[pygame.K_RIGHT]:
        right_angle += ROTATE_SPEED

    # Extend/retract pistons
    if keys[pygame.K_UP]:
        right_piston_length = min(PISTON_LENGTH_MAX, right_piston_length + PISTON_SPEED)
    if keys[pygame.K_DOWN]:
        right_piston_length = max(PISTON_LENGTH_MIN, right_piston_length - PISTON_SPEED)

    # ---------------- DRAW ROBOT ----------------
    # Draw hinge
    pygame.draw.circle(screen, (200, 200, 255), CENTER, 12)

    # Draw beams
    draw_beam(left_angle, left_piston_length, (0, 150, 255))
    draw_beam(right_angle, right_piston_length, (255, 80, 80))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
