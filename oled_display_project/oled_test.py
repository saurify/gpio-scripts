import time

from luma.core.interface.serial import i2c

#from luma.oled.device import ssd1306
from luma.oled.device import sh1106

from luma.core.render import canvas

# Initialize I2C interface on Raspberry Pi
serial = i2c(port=1, address=0x3C)

# Create OLED device

#device = ssd1306(serial)
device = sh1106(serial)

# Display text
while True:
    with canvas(device) as draw:
        draw.text((10, 10), "TEST", fill="white")
    time.sleep(1)
