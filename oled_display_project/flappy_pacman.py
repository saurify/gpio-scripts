"""
NOTE: If running from venv : Run it like [ sudo {absolute path to your venv python file} flappy_pacman.py ]
example: sudo /home/pi/Desktop/sample_gpio_programs/oled_display_project/bin/python flappy_pacman.py 
we need sudo for accessing keyboard, and this python path to include the modules in venv
"""

import time
import random
import keyboard
from luma.core.interface.serial import i2c
from luma.oled.device import sh1106
from luma.core.render import canvas
from PIL import ImageFont

# Setup display
serial = i2c(port=1, address=0x3C)
device = sh1106(serial)

# Game settings
gravity = 1.1
lift = -4
frame_delay = 0.030
gap_height = 30

# Game state
game_state = "start"  # could be: "start", "playing", "game_over"
high_score = 0
score = 0

# Pac-Man
y = 32
velocity = 0
pacman_open = True

# Obstacle
pipe_x = 128
pipe_width = 10
gap_y = random.randint(5, 64 - gap_height - 5)

# Font
font = ImageFont.load_default()


def reset_game():
    global y, velocity, pipe_x, gap_y, score
    y = 32
    velocity = 0
    pipe_x = 128
    gap_y = random.randint(10, 36)
    score = 0


def draw_start_screen(draw):
    draw.text((20, 20), "FLAPPY PACMAN", fill="white")
    draw.text((25, 40), "Press SPACE", fill="white")


def draw_game_over(draw):
    draw.text((20, 20), "GAME OVER", fill="white")
    draw.text((10, 40), f"Score: {score}  High: {high_score}", fill="white")
    draw.text((18, 52), "Press SPACE", fill="white")


while True:
    with canvas(device) as draw:
        if game_state == "start":
            draw_start_screen(draw)
            if keyboard.is_pressed("space"):
                reset_game()
                game_state = "playing"

        elif game_state == "playing":
            # Input
            if keyboard.is_pressed("space"):
                velocity = lift

            # Physics
            velocity += gravity
            y += velocity

            if y > 56:
                y = 56
                velocity = 0
            elif y < 0:
                y = 0
                velocity = 0

            # Obstacle
            pipe_x -= 2
            if pipe_x < -pipe_width:
                pipe_x = 128
                gap_y = random.randint(10, 36)
                score += 1

            # Collision
            if 20 + 8 > pipe_x and 20 < pipe_x + pipe_width:
                if y < gap_y or y + 8 > gap_y + gap_height:
                    if score > high_score:
                        high_score = score
                    game_state = "game_over"

            # Toggle mouth
            pacman_open = not pacman_open

            # Score on top-right
            score_text = f"Score: {score}"
            text_bbox = font.getbbox(score_text)
            text_width = text_bbox[2] - text_bbox[0]
            draw.text((128 - text_width - 18, 0), score_text, font=font, fill="white")

            # Draw Pac-Man
            x = 20
            if pacman_open:
                draw.pieslice((x, y, x+8, y+8), start=30, end=330, fill="white")
            else:
                draw.ellipse((x, y, x+8, y+8), fill="white")

            # When pipe goes off screen
            if pipe_x < -pipe_width:
                pipe_x = 128
                gap_y = random.randint(5, 64 - gap_height - 5)
                score += 1

            # Draw top pipe
            draw.rectangle((pipe_x, 0, pipe_x + pipe_width, gap_y), fill="white")

            # Draw bottom pipe only if valid
            bottom_y_start = gap_y + gap_height
            if bottom_y_start < 64:
                draw.rectangle((pipe_x, bottom_y_start, pipe_x + pipe_width, 64), fill="white")

        elif game_state == "game_over":
            draw_game_over(draw)
            if keyboard.is_pressed("space"):
                game_state = "start"

    time.sleep(frame_delay)
