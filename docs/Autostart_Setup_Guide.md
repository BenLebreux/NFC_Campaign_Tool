# Raspberry Pi Autostart Setup (`systemd`)

To make the Raspberry Pi act like a true hardware appliance, it needs to automatically run our python code the moment it boots up, without you ever having to SSH in!

We do this by creating a "Service" using Linux's built-in `systemd`.

## Step 1: Push the new code
Before setting up the autostart, ensure your Pi has the latest `main.py` file! From your laptop's terminal, run:
```bash
scp "/home/blebreux/Documents/DND/DND Campaign Notes/Dnd Projects/NFC_Campaign_Tool/pi_brain/main.py" pi@raspberrypi.local:~/pi_brain/
```

## Step 2: Create the Service File
1. SSH into the Raspberry Pi.
2. Open a new file in the system directory using `nano`:
   ```bash
   sudo nano /etc/systemd/system/dnd-brain.service
   ```
3. Paste the following configuration block into the file:
   ```ini
   [Unit]
   Description=DND NFC Brain
   After=network.target

   [Service]
   ExecStart=/usr/bin/python3 /home/pi/pi_brain/main.py
   WorkingDirectory=/home/pi/pi_brain
   StandardOutput=inherit
   StandardError=inherit
   Restart=always
   User=root

   [Install]
   WantedBy=multi-user.target
   ```
   *(Note: The `rpi_ws281x` LED library requires root hardware access to the PWM timers, which is why we must set `User=root`!)*
4. Save and exit (Press `CTRL+O`, `Enter`, then `CTRL+X`).

## Step 3: Enable the Service
Now we just need to tell the Pi to turn the service on forever!

Run these three commands on the Pi:
```bash
# 1. Reload the system daemon to recognize the new file
sudo systemctl daemon-reload

# 2. Enable it to run on boot automatically
sudo systemctl enable dnd-brain.service

# 3. Start it right now without having to reboot!
sudo systemctl start dnd-brain.service
```

## How to check if it's working
If you ever want to see the `print()` statements from the background service (to debug something or check its status), you can view the live logs at any time by running:
```bash
sudo journalctl -u dnd-brain.service -f
```
