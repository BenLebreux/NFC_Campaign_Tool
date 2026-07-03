# Syncthing Setup Guide

Syncthing is an open-source, decentralized syncing tool. It works exactly like Google Drive or Dropbox, except there is no cloud server. Your laptop talks directly to the Raspberry Pi over your Wi-Fi router. 

When you save an Obsidian file on your laptop, it instantly beams the file to the Pi in the background within milliseconds!

## 1. Setup on the Raspberry Pi
1. SSH into your Raspberry Pi.
2. Install Syncthing via the package manager:
   ```bash
   sudo apt update
   sudo apt install syncthing
   ```
3. By default, Syncthing's web interface is only accessible from the Pi itself. We need to open it up so you can access it from your laptop:
   ```bash
   nano ~/.local/state/syncthing/config.xml
   ```
   *(Note: If the file isn't there, run `syncthing` once, let it generate keys for 10 seconds, and then hit `CTRL+C` to stop it, then edit the config again).*
   
   Find the `<gui>` tag and change the listen address from `127.0.0.1:8384` to `0.0.0.0:8384`. Save and exit `nano`.
4. Start Syncthing in the background as a service so it runs forever:
   ```bash
   systemctl --user enable syncthing.service
   systemctl --user start syncthing.service
   ```

## 2. Setup on the Laptop
1. Go to [syncthing.net](https://syncthing.net/downloads/) and download the app for your laptop's OS (Linux/Windows/Mac).
2. Install it and open it. It will open a Web GUI in your browser at `http://127.0.0.1:8384`.

## 3. Pair them together!
1. On your laptop's Syncthing Web GUI, click **"Add Remote Device"**.
2. Open a new tab and go to your Pi's Web GUI: `http://raspberrypi.local:8384`.
3. Copy the "Device ID" from the Pi and paste it into your laptop's Syncthing tab.
4. Once they are paired, click **"Add Folder"** on your laptop. Select your Obsidian D&D Vault folder, and share it with the Raspberry Pi device!
5. On the Pi's web GUI, accept the shared folder and set the folder path to exactly: `/home/pi/dnd_vault`
