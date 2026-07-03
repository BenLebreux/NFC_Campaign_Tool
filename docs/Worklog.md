# Worklog

*Rule: AI agents must log all completed actions, code changes, and resolved bugs here. Add new entries to the top. Move old entries to `Archive/Worklog_Archive.md` when necessary.*

### 2026-07-02
- **UI Bug Fix:** Fixed a major issue where the CYD displayed 16-bit parchment colors as corrupted blue/cyan. Switched `TFT_eSprite` from 8-bit to a **4-bit Color Palette** mode. This dropped RAM usage from 134KB to 29KB and perfectly preserved the 16-bit hex codes (while compensating for the BGR hardware inversion using a `#define SWAP_BGR 1` macro).
- **UI Feature:** Wrote a custom `wrapText` utility in `cyd_display.ino` to prevent text from being sliced in half by `TFT_eSPI`'s native word wrapping. Also shifted the text inside the Sprite to give it a 10px margin against the drawn borders.
- **UI Feature:** Upgraded the payload parser so the CYD screen dynamically replaces the "Monster Manual" header with the scanned item's name (and cleanly truncates it with `...` if it exceeds the header's width). Added a basic splash screen to the default CYD state.
- **Content Creation:** Extracted and fully generated 6 distinct Mimic statblocks for the Spectral Dreadnought encounter (Bed, Wardrobe, Chest, Large Chest, Crate, and Tentacle), assigning unique legendary and recharge abilities to each. They are stored in `/DND_Vault/Beastiary/Campaign 1/`.
- **UI Overhaul:** Completely rewrote the C++ graphics pipeline in `cyd_display.ino` to move away from the MS-DOS terminal aesthetic. Defined a Monster Manual theme utilizing parchment background colors (`#F5E5C0`), dark ink text, crimson and gold borders, and Adafruit's `FreeSerif` TrueType-style fonts for an authentic D&D book feel.
- **Hardware Integration:** Programmed the Pi (`main.py`) to intercept `CLICK` serial commands from the CYD's physical BOOT button. When pressed, the Pi resets the active NFC scan state and clears the CYD screen, allowing the user to manually clear a resting scan.
- **Bug Fix:** Removed the timeout debounce logic in `main.py` that caused continuous LED triggering and serial spam when a miniature was left resting on the scanner. The system now remembers the last scanned UID forever until a different card is presented.
- **Backend Feature:** Wrote a Python batch script (`add_uids_to_vault.py`) that successfully injected a blank `nfc_uid: ""` property into all 150 monsters, NPCs, and magic items across the Obsidian vault.
- **Backend Feature:** Wrote a smart fallback parser in `main.py` to gracefully handle statblocks that lack strict YAML `name` or `public_description` properties. It now intelligently extracts names from `# headers` or filenames, and descriptions from Obsidian callouts (`> [!info]`).
- **Backend Feature:** Implemented the `NFC_Ledger.md` Master Ledger system. Instead of the Pi generating hundreds of messy `Unknown_Scan_XXXX.md` files for unassigned miniatures, it now cleanly appends them as rows to a single markdown table in the `Unknown_Scans` folder.
- **Hardware Fix:** Re-implemented the MFRC522 hardware polling loop to use `reader.scan()` and `reader.identify()` instead of `request()`, bypassing library limitations that incorrectly returned `44:00` TagTypes instead of unique 7-byte UIDs.

### 2026-06-30 (Part 1)
- **NFC Integration:** Completely rewrote `hardware_test.py` to poll the physical M5Stack RFID 2 unit over I2C using the `mfrc522-i2c` library. Added UID extraction, hexadecimal string formatting, and a 3-second software cooldown to prevent serial buffer spam when a tag is resting on the scanner.

### 2026-06-29 (Part 3)
- **UI Update:** Changed the CYD screen orientation from Landscape (320x240) to Portrait (240x320) via `tft.setRotation(0)`. Updated the Sprite viewport geometry to 240x280 and shortened the static header width.
- **Hardware Decoding:** Removed all manual software interrupts for the rotary encoder in `cyd_display.ino`. Implemented the `ESP32Encoder` library to utilize the ESP32's built-in Pulse Counter (PCNT) silicon, entirely eliminating hardware bouncing and missed ticks during scroll events.

### 2026-06-29 (Part 2)
- **Bug Fix:** Fixed an issue where fast spinning of the rotary encoder was ignored by the C++ code. The software debounce threshold was originally set to 5ms, which mistakenly categorized fast, valid rotations as "hardware bounce." Reduced the threshold to 1ms to allow high-speed scrolling while still filtering false signals.
- **Bug Fix:** Fixed a silent crash where the CYD screen appeared stuck/blank. The 16-bit 320x200 Sprite required 128KB of contiguous RAM, which failed to allocate on the ESP32 due to memory fragmentation. Reduced the Sprite color depth to 8-bit (64KB), allowing it to allocate perfectly while keeping the UI identical.
- **UI Upgrade:** Completely rewrote the C++ rendering pipeline in `cyd_display.ino`. Implemented Double Buffering using `TFT_eSprite`. The static header is drawn directly to the screen, while the scrolling text is rendered to a 320x200 invisible RAM canvas and pushed to the screen, eliminating all black screen flickering during scroll events.

### 2026-06-29
- **Bug Fix:** Fixed an issue where the test script constantly reset the CYD scroll position back to the top by removing the infinite loop in `hardware_test.py`.
- **Bug Fix:** Added a 5ms software debounce to the `readEncoder` interrupt in `cyd_display.ino` to prevent jittery scrolling when the knob bounces.
- **Decision:** Due to persistent Wi-Fi connectivity and potential hardware issues with the aging Raspberry Pi 3B (v1.2), the project hardware has been officially upgraded to a **Raspberry Pi 4**. All documentation (`Hardware_Ledger.md`) has been updated.

### 2026-06-13 (Part 3)
- **Action:** Added hardware interrupt logic to `cyd_display.ino` to read rotary encoder turns and adjust a `scroll_y` offset.
- **Action:** Updated `hardware_test.py` to send a massive, delimited Goblin statblock payload to simulate overflow text for the scrolling test.

### 2026-06-13 (Part 2)
- **Action:** Added `systemd` autostart configurations to `Software_Version_Control.md` to establish how the Python script launches on boot.
- **Action:** Wrote `pi_brain/hardware_test.py` to test I2C NFC polling, PWM LED control, and PySerial communication on the Raspberry Pi.
- **Action:** Rewrote `cyd_display.ino` to remove Wi-Fi and act as a dumb USB Serial terminal.

### 2026-06-13
- **Action:** Created the ultimate Project "Spine" documentation structure.
- **Action:** Initialized `docs/` folder and populated `Source_of_Truth.md`, `Decision_Log.md`, `Hardware_Ledger.md`, `Software_Version_Control.md`, and `Prototypes_and_Iterations.md`.
- **Action:** Initialized Git repository for the project to enable the "rollback to two iterations ago" feature.
