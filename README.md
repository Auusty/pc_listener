## 🔗 Related Repositories

This project is designed to work alongside the Raspberry Pi–hosted control center:

- **Raspberry Pi Flask Control Center**  
  https://github.com/Auusty/Raspberry-Pi-Flask-Control-Center

The Raspberry Pi UI sends authenticated requests to this PC listener to:
- Launch applications
- Control Discord (voice & text)
- Start Steam games
- Open websites
- Receive files from the Pi


# 🖥️ PC Listener for Raspberry Pi Flask Control Center

This project is the **Windows PC companion service** for the Raspberry Pi Flask Control Center.

It runs a lightweight Flask server on your PC that listens for authenticated requests from the Pi and performs local desktop actions such as:

- Launching applications
- Opening URLs
- Controlling Discord (voice + text)
- Receiving file downloads from the Pi
- Acting as a health/status endpoint

The Pi **never directly controls your PC** — all actions go through this listener with a shared secret token.

---

## ✨ Features

### Secure Command Handling
- All endpoints require a shared `SECRET_TOKEN`
- Designed for **local network use only**
- No cloud services or external exposure required

### Desktop Actions
- Open websites in the default browser
- Launch Steam games by AppID
- Launch Bambu Studio

### Discord Integration (Keybind-Based)
- Join / leave voice channels
- Toggle mute / deafen
- Start / stop screen sharing
- Open Discord text channels via deep links

> Discord actions work by triggering **existing Discord keybinds** — no bots, no RPC, no API tokens.

### File Downloads from Pi
- Securely fetch files hosted on the Pi
- Automatically stores them on the PC
- Auto-cleans old files after 7 days

### Health Endpoint
- `/health` route used by the Pi to detect PC availability
- Enables graceful UI behavior when the PC is offline

---

## Project Structure

```
pc_listener/
├── pc_listener.py
├── listener_log.txt
├── Network_Ip.env.example
├── Discord.env.example
├── Discord_Keybinds.env.example
├── Discord_Text.env.example
├── .gitignore
└── README.md
```

---

## Requirements

- Windows 10 / 11
- Python 3.10+
- Discord (desktop app)
- Steam (optional)
- Bambu Studio (optional)

Python packages:
- flask
- python-dotenv
- requests
- pynput

---



### Create your `.env` files
Copy each example file and remove `.example` from the name:

```
Network_Ip.env.example      → Network_Ip.env
Discord.env.example         → Discord.env
Discord_Keybinds.env.example→ Discord_Keybinds.env
Discord_Text.env.example    → Discord_Text.env
```

Fill in your own local values.

---

### Configure Discord Keybinds
In Discord:
```
User Settings → Keybinds
```

Create keybinds that match what you define in `Discord_Keybinds.env`.

---

### Run the listener
```bash
python pc_listener.py
```

The server will start on:
```
http://<PC_IP>:5001
```

---

## API Overview

| Endpoint | Purpose |
|--------|--------|
| /health | PC availability check |
| /open | Open a website |
| /launch_steam | Launch Steam game |
| /launch_bambu | Launch Bambu Studio |
| /download_file | Download file from Pi |
| /discord/join | Join voice channel |
| /discord/leave | Leave voice |
| /discord/screen_share | Toggle screen share |
| /discord/voice_action | Mute / Deafen |
| /discord/text/open | Open text channel |

All endpoints require `token=<SECRET_TOKEN>`.

---

## Security Notes

- Intended for LAN-only use
- Do not expose this service to the internet

---

