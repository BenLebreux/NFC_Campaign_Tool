# USB-C Gadget Mode Setup (Ethernet over USB)

By enabling "Gadget Mode" on your Raspberry Pi 4, you can plug it directly into your laptop via a standard USB-C cable. The laptop will provide power to the Pi, and the Pi will trick your laptop into thinking an Ethernet cable has just been connected!

This completely eliminates the "Headless Wi-Fi" problem when taking the Pi to a new location.

## Modifying the Boot Files
To enable this hardware feature, we need to modify two core system files. **You must be SSH'd into the Pi to do this.**

### 1. Enable the `dwc2` overlay in `config.txt`
1. Open the boot config file:
   ```bash
   sudo nano /boot/firmware/config.txt
   ```
2. Scroll to the very bottom of the file using your arrow keys.
3. Add this exact line to the bottom:
   ```ini
   dtoverlay=dwc2
   ```
4. Save and exit (`CTRL+O`, `Enter`, `CTRL+X`).

### 2. Load the `g_ether` module in `cmdline.txt`
1. Open the command line boot file (this file is extremely sensitive, be careful not to delete anything!):
   ```bash
   sudo nano /boot/firmware/cmdline.txt
   ```
2. This entire file is just one long, wrapping line of text. **Do not press enter to make a new line!**
3. Find the word `rootwait`.
4. Immediately after `rootwait`, press space and type:
   ```
   modules-load=dwc2,g_ether
   ```
   *(For example, it should look like: `... rootwait modules-load=dwc2,g_ether quiet ...`)*
5. Save and exit (`CTRL+O`, `Enter`, `CTRL+X`).

## 3. Reboot and Test
1. Turn off the Pi using `sudo poweroff`.
2. Unplug the Pi from the wall outlet.
3. Plug a USB-C cable directly from your laptop into the USB-C power port on the Raspberry Pi. 
4. The Pi will boot up using your laptop's battery. After about 30 seconds, your laptop will silently assign it an IP address over the USB cord!
5. Open your laptop terminal and run:
   ```bash
   ssh pi@raspberrypi.local
   ```

You are in! Now you can run `sudo nmtui` to connect the Pi to whatever local Wi-Fi network you are currently visiting so that Syncthing can function!
