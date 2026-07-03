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
# MAIN LOOP
# ==============================================================================
print(f"[*] Monitoring Vault: {VAULT_DIR}")
print("[*] Waiting for NFC Tags...")
ser.write(b"Brain connected! Waiting for scan...\n")

last_uid_str = ""
empty_read_count = 0

try:
    while True:
        # 1. Listen for CYD Hardware Button (BOOT button)
        if ser.in_waiting > 0:
            incoming = ser.readline().decode('utf-8', errors='ignore').strip()
            if incoming == "CLICK":
                print("\n[!] CYD Reset Button Pressed!")
                last_uid_str = ""
                ser.write(b"Waiting for Scan...\n")
                
        # 2. Check NFC Scanner
        scan_result = reader.scan()
        
        # Check if a card is physically present
        if scan_result and len(scan_result) >= 2 and scan_result[1]:
            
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
                empty_read_count = 0 # Reset the drop counter!
                print(f"\n[+] Scanned UID: {uid_str}")
                log_scan(uid_str)
                
                # 1. Search Obsidian Vault for this UID
                filepath, content = find_statblock_by_uid(uid_str)
                
                if filepath:
                    print(f"    -> Found matching statblock: {os.path.basename(filepath)}")
                    color_wipe(Color(0, 255, 0)) # Green for success
                    
                    lines = parse_statblock(content, filepath)
                    
                else:
                    print(f"    -> Unknown Miniature! Adding to Ledger.")
                    color_wipe(Color(0, 0, 255)) # Blue for Capture Mode
                    update_nfc_ledger(uid_str)
                    
                    lines = [
                        "UNKNOWN MINIATURE",
                        "-------------------",
                        f"UID: {uid_str}",
                        "Status: Added to Ledger",
                        "1. Open NFC_Ledger.md",
                        "2. Describe the physical mini",
                        "3. Copy UID to a monster!"
                    ]
                
                # Send Data to CYD
                payload = "|".join(lines) + "\n"
                ser.write(payload.encode('utf-8'))
                
                # Save state so we don't scan this exact same card again until it's removed
                last_uid_str = uid_str
                
                time.sleep(1)
                color_wipe(Color(0, 0, 0))
                
        time.sleep(0.1)

except KeyboardInterrupt:
    color_wipe(Color(0, 0, 0))
    ser.close()
