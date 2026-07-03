import time
import serial
from rpi_ws281x import Adafruit_NeoPixel, Color

try:
    from mfrc522_i2c import MFRC522
except ImportError:
    print("[!] ERROR: mfrc522-i2c library not found!")
    print("[!] Please run: sudo pip3 install mfrc522-i2c --break-system-packages")
    exit(1)

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# 1. USB Serial Config (Connecting to ESP32 CYD)
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

# 2. WS2812B LED Config
LED_COUNT      = 24      # Number of LED pixels.
LED_PIN        = 18      # GPIO pin connected to the pixels (18 uses PWM!).
LED_FREQ_HZ    = 800000  # LED signal frequency in hertz (usually 800khz)
LED_DMA        = 10      # DMA channel to use for generating signal (try 10)
LED_BRIGHTNESS = 255     # Set to 0 for darkest and 255 for brightest
LED_INVERT     = False   # True to invert the signal (when using NPN transistor level shift)
LED_CHANNEL    = 0       # set to '1' for GPIOs 13, 19, 41, 45 or 53

# 3. I2C NFC Scanner Config (M5Stack RFID 2 Unit / WS1850S)
I2C_BUS = 1
I2C_ADDRESS = 0x28

# ==============================================================================
# INITIALIZATION
# ==============================================================================
print("[*] Initializing D&D Statblock Scanner (V2 Hardware Test)")

# Init Serial
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"[*] Serial connection established on {SERIAL_PORT}")
except Exception as e:
    print(f"[!] Failed to open serial port {SERIAL_PORT}: {e}")
    print("[!] Ensure the CYD is plugged in via USB.")
    exit(1)

# Init LEDs
strip = Adafruit_NeoPixel(LED_COUNT, LED_PIN, LED_FREQ_HZ, LED_DMA, LED_INVERT, LED_BRIGHTNESS, LED_CHANNEL)
strip.begin()
print("[*] WS2812B LEDs Initialized on GPIO 18")

def color_wipe(strip, color):
    """Wipe color across display instantly."""
    for i in range(strip.numPixels()):
        strip.setPixelColor(i, color)
    strip.show()

# Turn off LEDs initially
color_wipe(strip, Color(0, 0, 0))

# Init I2C NFC Scanner
try:
    reader = MFRC522(Bus=I2C_BUS, Address=I2C_ADDRESS)
    print(f"[*] I2C NFC Scanner Initialized at 0x{I2C_ADDRESS:02X}")
except Exception as e:
    print(f"[!] Failed to initialize NFC scanner: {e}")
    print("[!] Check your wiring to Pi Pins 3 (SDA), 5 (SCL), 4 (5V), 9 (GND).")
    exit(1)


# ==============================================================================
# MAIN LOOP
# ==============================================================================
print("\n[*] Ready! Waiting for NFC Tags...")
ser.write(b"Brain connected! Waiting for scan...\n")

last_uid_str = ""
last_scan_time = 0
COOLDOWN_SECONDS = 3

try:
    while True:
        # 1. Ask scanner if a card is nearby
        # scan() returns a tuple, e.g., (2, [], None) when no card is present
        scan_result = reader.scan()
        
        # 2. If a card is found, extract its UID
        # We check if the second item in the tuple (the UID list) is not empty
        if scan_result and len(scan_result) >= 2 and scan_result[1]:
            uid = scan_result[1]
            
            # We convert it to a standard HEX string "04:EA:81:4A"
            # (We ignore the last byte as it is usually a checksum)
            if isinstance(uid, list):
                uid_hex = [f"{x:02X}" for x in uid[:-1]] if len(uid) == 5 else [f"{x:02X}" for x in uid]
                uid_str = ":".join(uid_hex)
            else:
                uid_str = str(uid)
            
            now = time.time()
            
            # Check Cooldown (Don't spam if they hold the card on the reader)
            if uid_str != last_uid_str or (now - last_scan_time) > COOLDOWN_SECONDS:
                print(f"\n[+] NFC Tag Detected! UID: {uid_str}")
                
                # Visual Feedback (Green)
                color_wipe(strip, Color(0, 255, 0))
                
                # Prepare massive statblock payload
                statblock_lines = [
                    f"NFC TAG DETECTED!",
                    f"UID: {uid_str}",
                    "-------------------",
                    "Armor Class: 15",
                    "Hit Points: 7 (2d6)",
                    "Speed: 30 ft.",
                    "-------------------",
                    "This is a live hardware test.",
                    "Obsidian Markdown parsing will",
                    "be implemented in the next phase!"
                ]
                
                compressed_statblock = "|".join(statblock_lines)
                payload = f"{compressed_statblock}\n"
                
                # Send Data to CYD
                ser.write(payload.encode('utf-8'))
                print(f"    -> Sent UID payload to CYD.")
                
                # Save state for cooldown
                last_uid_str = uid_str
                last_scan_time = now
                
                # Turn LEDs off after 1 second
                time.sleep(1)
                color_wipe(strip, Color(0, 0, 0))
                
        # Small sleep to prevent maxing out the Pi's CPU while looping
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n[*] Shutting down...")
    color_wipe(strip, Color(0, 0, 0))
    ser.close()
