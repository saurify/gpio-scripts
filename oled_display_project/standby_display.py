import time
import requests
import logging
import asyncio
import glob
from datetime import datetime
from pyinspirationquotes import get_inspiration
from luma.core.interface.serial import i2c
from luma.oled.device import sh1106
from luma.core.render import canvas
from PIL import Image, ImageDraw, ImageFont


logging.basicConfig(level=logging.INFO)

# OLED setup
serial = i2c(port=1, address=0x3C)
device = sh1106(serial)

# Load a larger, clearer font
font = ImageFont.truetype(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size=12
)

# Wagholi coordinates
LATITUDE = 18.5481
LONGITUDE = 73.9552
LOCATION_NAME = "Wagholi"

# Open-Meteo current weather endpoint
WEATHER_URL = (
    f"https://api.open-meteo.com/v1/forecast?"
    f"latitude={LATITUDE}&longitude={LONGITUDE}"
    "&current_weather=true"
)

SCROLL_SPEED = 0.00001     # seconds between scroll steps
DISPLAY_TIME = 10        # seconds to show static content


def read_ds18b20_temp():
    try:
        base_dir = '/sys/bus/w1/devices/'
        device_folder = glob.glob(base_dir + '28-*')[0]  # Get first sensor
        device_file = device_folder + '/w1_slave'
        with open(device_file, 'r') as f:
            lines = f.readlines()

        if lines[0].strip()[-3:] != 'YES':
            raise RuntimeError("CRC check failed")

        equals_pos = lines[1].find('t=')
        if equals_pos != -1:
            temp_string = lines[1][equals_pos + 2:]
            temp_c = float(temp_string) / 1000.0
            return temp_c
        else:
            raise RuntimeError("Temperature not found in sensor data")
    except Exception as e:
        logging.warning(f"DS18B20 read failed: {e}")
        return None


def fetch_weather():
    local_temp = read_ds18b20_temp()
    if local_temp is not None:
        logging.info(f"Using local sensor: {local_temp:.2f}°C")
        return local_temp, "Room Temprature"

    try:
        resp = requests.get(WEATHER_URL, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        cw = data.get("current_weather", {})
        temp = cw.get("temperature")
        code = cw.get("weathercode", 0)
        desc = weather_description(code)
        logging.info(f"Weather (API): {temp}°C, {desc}")
        return temp, desc
    except Exception as e:
        logging.warning(f"Weather fetch failed: {e}")
        return None, None


def weather_description(code):
    mapping = {
        0: "Clear",
        1: "Mostly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        51: "Light drizzle",
        61: "Rain",
        80: "Showers",
        95: "Storm",
    }
    return mapping.get(code, "Unknown")

def weather_icon(desc):
    d = desc.lower()
    if "clear" in d:
        return "☀"
    if "partly" in d or "mostly" in d:
        return "☀☁"
    if "cloud" in d:
        return "☁"
    if "overcast" in d:
        return "☁☁"
    if "fog" in d:
        return "≡"
    if "drizzle" in d or "rain" in d:
        return "☂"
    if "storm" in d:
        return "⚡"
    if "local" in d:
        return "⚙"
    return "?"

def draw_time_date(draw):
    now = datetime.now()
    draw.text((2, 2), now.strftime("%H:%M"), font=font, fill="white")
    draw.text((2, 18), now.strftime("%a, %d %b"), font=font, fill="white")

def draw_weather(draw, temp, desc):
    if temp is None:
        draw.text((2, 34), "Weather: N/A", font=font, fill="white")
        return
    icon = weather_icon(desc)
    draw.text((2, 34), f"{LOCATION_NAME}: {icon} {temp:.1f}°C", font=font, fill="white")
    draw.text((2, 48), desc, font=font, fill="white")

def scroll_text(text, y):
    padding = 20
    text += "     "
    disp_w, disp_h = device.width, device.height
    scroll_h = 16
    crop_left = 2  # pixels to skip from left

    text_width = int(font.getlength(text))
    full_width = text_width + padding + disp_w
    offscreen = Image.new("1", (full_width, scroll_h))
    draw_off = ImageDraw.Draw(offscreen)
    draw_off.text((padding, 0), text, font=font, fill=255)

    for x in range(full_width - disp_w):
        frame = Image.new("1", (disp_w, disp_h))
        frame_draw = ImageDraw.Draw(frame)

        # Crop from offscreen buffer and paste
        region = offscreen.crop((x + crop_left, 0, x + disp_w, scroll_h))
        frame.paste(region, (0, y))

        # Render manually instead of using canvas
        device.display(frame)

        time.sleep(SCROLL_SPEED)


async def main():
    while True:
        temp, desc = fetch_weather()
        with canvas(device) as draw:
            draw_time_date(draw)
            draw_weather(draw, temp, desc)
        time.sleep(DISPLAY_TIME)

        quote = get_inspiration()
        scroll_text(quote, y=20)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Exiting cleanly.")
