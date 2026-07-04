import time
import serial
import os
import glob
import re
import datetime
from rpi_ws281x import Adafruit_NeoPixel, Color

try:
    from mfrc522_i2c import MFRC522
except ImportError:
    print("[!] ERROR: mfrc522-i2c library not found!")
    exit(1)

# ==============================================================================
# CONFIGURATION
# ==============================================================================
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

# LED Config
LED_COUNT = 24
LED_PIN = 18
LED_FREQ_HZ = 800000
LED_DMA = 10
LED_BRIGHTNESS = 255
LED_INVERT = False
LED_CHANNEL = 0

# I2C Config
I2C_BUS = 1
I2C_ADDRESS = 0x28

# OBSIDIAN VAULT CONFIG
# This is where Syncthing will drop the markdown files on the Pi!
VAULT_DIR = "/home/pi/dnd_vault"

# ==============================================================================
# OBSIDIAN PARSER LOGIC
# ==============================================================================
def find_statblock_by_uid(uid_str):
    """Searches the vault for a markdown file containing the matching UID."""
    if not os.path.exists(VAULT_DIR):
        os.makedirs(VAULT_DIR)
        
    md_files = glob.glob(os.path.join(VAULT_DIR, "**/*.md"), recursive=True)
    
    for filepath in md_files:
        basename = os.path.basename(filepath)
        if basename in ["NFC_Ledger.md", "Scan_History.md"]:
            continue
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                # By just checking if the UID string is anywhere in the file, 
                # we automatically support single strings, YAML lists, and inline arrays!
                if uid_str in content:
                    return filepath, content
        except Exception as e:
            print(f"[!] Error reading {filepath}: {e}")
            
    return None, None

def parse_statblock(content, filepath):
    name = os.path.basename(filepath).replace(".md", "")
    desc = "No description provided."
    
    # 1. Try to find the name
    name_match = re.search(r'^name:\s*"?([^"\n]+)"?$', content, re.MULTILINE)
    if name_match:
        name = name_match.group(1).strip()
    else:
        h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if h1_match:
            name = h1_match.group(1).strip()
            
    # 2. Try to find public_description
    desc_match = re.search(r'^public_description:\s*"?([^"\n]+)"?$', content, re.MULTILINE)
    if desc_match:
        desc = desc_match.group(1).strip()
    else:
        # Fallback: Look for Obsidian callout description
        callout_match = re.search(r'^>\s*\[!.*?\]\s*Description.*?\n>\s*(.+)$', content, re.MULTILINE | re.IGNORECASE)
        if callout_match:
            desc = callout_match.group(1).strip()
        
    # Build payload (No dashes!)
    lines = [
        name.upper(),
        desc
    ]
    return lines

def update_nfc_ledger(uid_str):
    """Appends an unassigned UID to the Master NFC Ledger."""
    ledger_dir = os.path.join(VAULT_DIR, "Unknown_Scans")
    if not os.path.exists(ledger_dir):
        try:
            os.makedirs(ledger_dir)
            os.chmod(ledger_dir, 0o777)
        except:
            pass
            
    filepath = os.path.join(ledger_dir, "NFC_Ledger.md")
    
    # Check if file exists to add header if new
    is_new = not os.path.exists(filepath)
    
    try:
        # Check if UID is already in the ledger
        if not is_new:
            with open(filepath, 'r', encoding='utf-8') as f:
                if uid_str in f.read():
                    return # Already in ledger
                    
        with open(filepath, 'a', encoding='utf-8') as f:
            if is_new:
                f.write("# Master NFC Ledger\n\n")
                f.write("| Physical Object | UID | Assigned Statblock |\n")
                f.write("|---|---|---|\n")
            f.write(f"| *New Scan* | `{uid_str}` | *Unassigned* |\n")
            
        os.chmod(filepath, 0o666) # Ensure Syncthing can sync it
        print(f"[+] Added UID to Master Ledger: {uid_str}")
    except Exception as e:
        print(f"[!] Failed to update NFC Ledger: {e}")

def log_scan(uid_str):
    """Appends the scanned UID to the Scan_History.md ledger."""
    capture_dir = os.path.join(VAULT_DIR, "Unknown_Scans")
    if not os.path.exists(capture_dir):
        try:
            os.makedirs(capture_dir)
            os.chmod(capture_dir, 0o777)
        except:
            pass
            
    filepath = os.path.join(capture_dir, "Scan_History.md")
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Check if file exists to add header if new
    is_new = not os.path.exists(filepath)
    
    try:
        with open(filepath, 'a', encoding='utf-8') as f:
            if is_new:
                f.write("# NFC Scan History Ledger\n\n")
            f.write(f"- **{timestamp}** - Scanned UID: `{uid_str}`\n")
        os.chmod(filepath, 0o666) # Ensure Syncthing can sync it
    except Exception as e:
        print(f"[!] Failed to write to scan ledger: {e}")

# ==============================================================================
# INITIALIZATION
# ==============================================================================
print("[*] Initializing D&D Obsidian Brain (V1.0)")

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
except Exception as e:
    print(f"[!] Serial error: {e}"); exit(1)

strip = Adafruit_NeoPixel(LED_COUNT, LED_PIN, LED_FREQ_HZ, LED_DMA, LED_INVERT, LED_BRIGHTNESS, LED_CHANNEL)
strip.begin()

def color_wipe(color):
    for i in range(strip.numPixels()):
        strip.setPixelColor(i, color)
    strip.show()
color_wipe(Color(0, 0, 0))

try:
    reader = MFRC522(Bus=I2C_BUS, Address=I2C_ADDRESS)
except Exception as e:
    print(f"[!] NFC error: {e}"); exit(1)

# Ensure Vault Dir Exists
if not os.path.exists(VAULT_DIR):
    os.makedirs(VAULT_DIR)

# ==============================================================================
# SCAN HISTORY & ANIMATIONS
# ==============================================================================
scan_history_names = []

def add_to_history(name):
    """Adds a name to the scan history, maintaining unique items and a max length of 5."""
    if name in scan_history_names:
        scan_history_names.remove(name)
    scan_history_names.append(name)
    if len(scan_history_names) > 5:
        scan_history_names.pop(0)

def send_splash_screen():
    """Sends the splash/waiting screen along with the last 5 scans to the CYD."""
    history_str = "\n\n   --- Scan History ---\n"
    if not scan_history_names:
        history_str += "   No recent scans."
    else:
        for i, name in enumerate(reversed(scan_history_names)):
            history_str += f"   {i+1}. {name}\n"
            
    payload = f"D&D Campaign Vault|   Awaiting scan...\n{history_str}\n"
    ser.write(payload.encode('utf-8'))

def run_loading_animation():
    """Runs a smooth 1-1.2 second loading ring (blue at 80% brightness) followed by a gentle pulse."""
    # 80% brightness blue color
    blue_color = Color(0, 0, 204)
    
    # 1. Smooth loading bar filling ring in ~1.1s (24 steps, ~45ms per step)
    for i in range(LED_COUNT):
        strip.setPixelColor(i, blue_color)
        strip.show()
        time.sleep(1.1 / LED_COUNT)
        
    # 2. Gently pulse once (fade down, fade up, fade out)
    # Fade down to ~20%
    for b in range(204, 50, -10):
        for i in range(LED_COUNT):
            strip.setPixelColor(i, Color(0, 0, b))
        strip.show()
        time.sleep(0.015)
        
    # Fade up to 100%
    for b in range(50, 256, 10):
        for i in range(LED_COUNT):
            strip.setPixelColor(i, Color(0, 0, b))
        strip.show()
        time.sleep(0.015)
        
    # Fade down to 0%
    for b in range(255, -1, -15):
        for i in range(LED_COUNT):
            strip.setPixelColor(i, Color(0, 0, max(0, b)))
        strip.show()
        time.sleep(0.015)
        
    # Ensure all LEDs off
    color_wipe(Color(0, 0, 0))

# ==============================================================================
# MAIN LOOP
# ==============================================================================
print(f"[*] Monitoring Vault: {VAULT_DIR}")
print("[*] Waiting for NFC Tags...")

# Send initial splash screen instead of plain text
send_splash_screen()

last_uid_str = ""
card_present = False
no_card_start_time = None
is_idle = False

try:
    while True:
        # 1. Listen for CYD Hardware Button (BOOT button or rotary encoder switch)
        if ser.in_waiting > 0:
            incoming = ser.readline().decode('utf-8', errors='ignore').strip()
            if incoming == "CLICK":
                print("\n[!] CYD Reset/Click Button Pressed!")
                last_uid_str = ""
                send_splash_screen()
                is_idle = True
                no_card_start_time = None
                card_present = False
                
        # 2. Check NFC Scanner
        scan_result = reader.scan()
        
        # Check if a card is physically present
        if scan_result and len(scan_result) >= 2 and scan_result[1]:
            card_present = True
            no_card_start_time = None
            is_idle = False
            
            # Now extract the true Unique Serial Number!
            id_result = reader.identify()
            
            uid_str = ""
            if id_result and len(id_result) >= 2 and id_result[1]:
                uid = id_result[1]
                if isinstance(uid, list):
                    uid_str = ":".join([f"{x:02X}" for x in uid])
                else:
                    uid_str = str(uid)
            
            if uid_str != "" and uid_str != last_uid_str:
                print(f"\n[+] Scanned UID: {uid_str}")
                log_scan(uid_str)
                
                # 1. Search Obsidian Vault for this UID
                filepath, content = find_statblock_by_uid(uid_str)
                
                if filepath:
                    print(f"    -> Found matching statblock: {os.path.basename(filepath)}")
                    lines = parse_statblock(content, filepath)
                    entity_name = lines[0]
                else:
                    print(f"    -> Unknown Miniature! Adding to Ledger.")
                    update_nfc_ledger(uid_str)
                    entity_name = f"Unknown ({uid_str.split(':')[-1]})"
                    lines = [
                        "UNKNOWN MINIATURE",
                        "-------------------",
                        f"UID: {uid_str}",
                        "Status: Added to Ledger",
                        "1. Open NFC_Ledger.md",
                        "2. Describe the physical mini",
                        "3. Copy UID to a monster!"
                    ]
                
                # Add to history
                add_to_history(entity_name)
                
                # Send Data to CYD (so screen updates immediately)
                payload = "|".join(lines) + "\n"
                ser.write(payload.encode('utf-8'))
                
                # Run the beautiful loading ring animation (approx 1.8s)
                run_loading_animation()
                
                # Save state so we don't scan this exact same card again until it's removed
                last_uid_str = uid_str
                
        else:
            # No card detected
            if card_present or no_card_start_time is None:
                card_present = False
                no_card_start_time = time.time()
                
            if not is_idle and (time.time() - no_card_start_time >= 15.0):
                print("\n[*] 15 seconds of inactivity. Resetting scanner state and showing splash screen.")
                is_idle = True
                last_uid_str = ""
                send_splash_screen()
                
        time.sleep(0.1)

except KeyboardInterrupt:
    color_wipe(Color(0, 0, 0))
    ser.close()
