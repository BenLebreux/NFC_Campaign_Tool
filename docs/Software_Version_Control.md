# Software Version Control & Architecture

*Rule: Update this document if the software stack (libraries, OS, language) changes.*

## 🧠 Version Control Rules & Rollback Guide

**IMPORTANT AI DIRECTIVE:** 
After making any significant changes or completing a conversation, you MUST commit the codebase to the local Git repository. 
- Use the command: `git add . && git commit -m "Your descriptive message"`

### How to Rollback
If a recent change breaks the system, you can rollback the project.
- **View History:** `git log --oneline`
- **Rollback 1 Iteration (temporary check):** `git checkout HEAD~1`
- **Rollback 2 Iterations (temporary check):** `git checkout HEAD~2`
- **Permanent Rollback (Hard Reset):** `git reset --hard HEAD~2` (WARNING: This deletes the last two commits entirely).

---

## 🛠 Software Architecture Breakdown

### 1. Raspberry Pi (The Brain) - Linux & Python
- **OS:** Raspberry Pi OS Lite (Trixie / Debian 13) - Headless.
- **Environment:** Python virtual environment (`venv`).
- **Dependencies:** `mfrc522-i2c` (NFC scanner polling over I2C), `rpi_ws281x` (LED ring PWM control), `pyserial` (CYD communication).
- **Autostart:** Uses a `systemd` service (`statblock-scanner.service`) to automatically run `hardware_test.py` as root on boot.
- **Logic Pipeline:**
  1. **Listen:** A Python script monitors the M5Stack RFID 2 scanner via I2C.
  2. **Query:** Uses tag ID to query the local Obsidian markdown relational database.
  3. **Format:** Parses statblock text into delimited strings (e.g., `NAME|AC|HP|ACTIONS\n`).
  4. **Transmit:** Uses `pyserial` to send the string over `/dev/ttyUSB0` to the CYD.
  5. **Feedback:** Manages WS2812B LEDs via hardware PWM.

### 2. ESP32 CYD (The Face) - C++ & PlatformIO/Arduino
- **Environment:** C++ (compiled via Arduino IDE or PlatformIO).
- **Dependencies:** `TFT_eSPI`, `ESP32Encoder`.
- **Logic Pipeline:**
  1. **Catch:** The `loop()` uses `Serial.available()` and `Serial.readStringUntil('\n')` to catch text from the Pi.
  2. **Parse & Store:** Splits the string based on delimiters.
  3. **Scroll:** Monitors the Rotary Encoder via hardware interrupts to adjust a `cursor_y` variable and redraw the TFT screen.
