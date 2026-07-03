# 🔌 Hardware Ledger (v2 Architecture)

*Rule: Keep this file strictly updated if pins change, power sources change, or new hardware is added.*

## 🔗 The Core Link (USB Serial)
- **Connection:** Raspberry Pi USB-A Port ⟷ Micro-USB Port on ESP32 CYD.
- **Power:** The Pi supplies stable 5V power to the CYD.
- **Data:** Establishes a high-speed, two-way serial pipeline (typically `/dev/ttyUSB0` on the Pi).

### 4. Cooling Fan (5V DC)
- **Power (Red):** Pin 1 or Pin 17 (3.3V power - spins slower & quieter since the two 5V pins are taken)
- **Ground (Black):** Pin 14 or Pin 20

---

## 🧠 The Brain: Raspberry Pi 4
- **OS:** Headless Raspberry Pi OS Lite (on a 4GB microSD card).
- **Core Function:** Handles all complex logic (I2C scanning, Obsidian queries, PWM LED control).

### GPIO Pinouts (40-Pin Header)
*Note: Pin numbers refer to physical board pins, not GPIO numbers.*

| Component | Pin Function | Pi Physical Pin | Pi GPIO |
| :--- | :--- | :--- | :--- |
| **M5Stack RFID 2 (I2C)** | 5V Power (Red) | Pin 4 | - |
| | GND (Black) | Pin 9 | - |
| | SDA (White) | Pin 3 | GPIO 2 |
| | SCL (Yellow) | Pin 5 | GPIO 3 |
| **WS2812B LED Ring** | 5V Power (Red) | Pin 2 | - |
| | GND (Black/White) | Pin 6 | - |
| | DIN (Green) | Pin 12 | GPIO 18 (PWM0) |

*(Software Note: Onboard Pi audio must likely be disabled in `raspi-config` to prevent PWM conflicts with the LEDs.)*

---

## 📺 The Face: ESP32 CYD (Cheap Yellow Display)
- **Model:** ESP32-2432S028
- **Core Function:** A "dumb terminal" displaying text sent via Serial, handling local scrolling via hardware interrupts.

### Breakout Connections
The Rotary Encoder connects directly to the CYD `CN1` (middle-right) port exclusively. 
*(Note: 2.54mm breakaway headers can be soldered directly into the plated through-holes next to the JST sockets.)*

| Component | Pin Function | CYD CN1 Pin | CYD GPIO | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Rotary Encoder** | VCC (+) | Pin 1 | 3.3V | |
| | GND | Pin 4 | GND | |
| | DT | Pin 2 | GPIO 27 | |
| | CLK | Pin 3 | GPIO 22 | |
| | SW (Button) | *Disconnected* | *Disconnected* | Prevents GPIO 21 backlight flicker. |
