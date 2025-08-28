import time
import threading
from pydub import AudioSegment
from pydub.playback import play
import numpy as np
from gpiozero import LED

# Config
LED_PIN = 17
CHUNK_MS = 100  # how often to analyze the sound (ms)
THRESHOLD_MULTIPLIER = 1.1  # how loud something must be relative to average to count as a "beat"

# Initialize LED
led = LED(LED_PIN)

def analyze_and_blink(audio):
    samples = audio.get_array_of_samples()
    samples = np.array(samples)
    
    if audio.channels == 2:
        samples = samples.reshape((-1, 2))
        samples = samples.mean(axis=1)  # convert to mono

    sample_rate = audio.frame_rate
    chunk_size = int(sample_rate * (CHUNK_MS / 1000.0))
    num_chunks = len(samples) // chunk_size

    rms_values = []
    for i in range(num_chunks):
        chunk = samples[i * chunk_size : (i + 1) * chunk_size]
        rms = np.sqrt(np.mean(chunk**2))
        rms_values.append(rms)

    avg_rms = np.mean(rms_values)

    for rms in rms_values:
        if rms > THRESHOLD_MULTIPLIER * avg_rms:
            led.on()
        else:
            led.off()
        time.sleep(CHUNK_MS / 1000.0)

    led.off()

def play_music_and_blink(audio_path):
    audio = AudioSegment.from_file(audio_path)

    # Start blinking in a separate thread
    blink_thread = threading.Thread(target=analyze_and_blink, args=(audio,))
    blink_thread.start()

    # Play audio
    play(audio)

    blink_thread.join()

if __name__ == "__main__":
    try:
        play_music_and_blink("song.mp3")  # Replace with your file
    except KeyboardInterrupt:
        print("Interrupted.")
    finally:
        led.off()
