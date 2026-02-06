from flask import Flask, request
import webbrowser
from dotenv import load_dotenv
import os
import subprocess
import requests
from pathlib import Path
import time
import logging
from pynput.keyboard import Controller, Key

# ----------------------------
# Paths
# ----------------------------
BASE_DIR = Path(__file__).resolve().parent

# ----------------------------
# Logging
# ----------------------------
LOG_FILE = BASE_DIR / "listener_log.txt"

logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logging.info("--- PC Listener Started ---")
logging.info("PC Listener will run on port 5001")

# ----------------------------
# Env setup
# ----------------------------
load_dotenv(BASE_DIR / "Network_Ip.env")
load_dotenv(BASE_DIR / "Discord.env")
load_dotenv(BASE_DIR / "Discord_Text.env")
load_dotenv(BASE_DIR / "Discord_Keybinds.env")

SECRET_TOKEN = os.getenv("SECRET_TOKEN")
if not SECRET_TOKEN:
    raise RuntimeError("SECRET_TOKEN not set")

# ==================================================
# PC upload auto-cleanup (7 days)
# ==================================================
PC_UPLOAD_DIR = BASE_DIR / "Uploaded_Pi_Files"
PC_UPLOAD_TTL = 7 * 24 * 60 * 60  # 7 days


def cleanup_old_pc_uploads():
    now = time.time()

    if not PC_UPLOAD_DIR.exists():
        return

    try:
        for path in PC_UPLOAD_DIR.iterdir():
            if not path.is_file():
                continue

            age = now - path.stat().st_mtime
            if age > PC_UPLOAD_TTL:
                path.unlink()
                logging.info(f"[CLEANUP] Deleted old upload: {path.name}")

    except Exception as e:
        logging.warning(f"[CLEANUP] Failed: {e}")


# ----------------------------
# Discord Keybind Helpers
# ----------------------------
keyboard = Controller()


def normalize_voice_key(name: str) -> str:
    return (
        "DISCORD_VOICE_"
        + "".join(c if c.isalnum() else "_" for c in name.upper())
        .replace("__", "_")
        .strip("_")
    )


def press_ctrl_shift(letter: str):
    with keyboard.pressed(Key.ctrl):
        with keyboard.pressed(Key.shift):
            keyboard.press(letter.lower())
            keyboard.release(letter.lower())


def normalize_text_channel_key(name: str) -> str:
    """
    'staff-chat' → DISCORD_TEXT_STAFF_CHAT
    """
    return (
        "DISCORD_TEXT_"
        + "".join(c if c.isalnum() else "_" for c in name.upper())
        .replace("__", "_")
        .strip("_")
    )


# ----------------------------
# Flask
# ----------------------------
app = Flask(__name__)


# ----------------------------
# Health
# ----------------------------
@app.route("/health")
def health():
    return "OK", 200


# ----------------------------
# Open normal URLs
# ----------------------------
@app.route("/open")
def open_site():
    token = request.args.get("token")
    url = request.args.get("url")

    if token != SECRET_TOKEN:
        return "Unauthorized", 401

    if not url:
        return "No URL provided", 400

    webbrowser.open(url)
    logging.info(f"[OPEN] {url}")
    return "OK", 200


# ----------------------------
# Launch Steam game
# ----------------------------
@app.route("/launch_steam")
def launch_steam():
    token = request.args.get("token")
    appid = request.args.get("appid")

    if token != SECRET_TOKEN:
        return "Unauthorized", 401

    if not appid:
        return "Missing appid", 400

    os.startfile(f"steam://run/{appid}")
    logging.info(f"[STEAM] Launched {appid}")
    return "OK", 200


# ----------------------------
# Launch Bambu Studio
# ----------------------------
@app.route("/launch_bambu")
def launch_bambu():
    token = request.args.get("token")
    if token != SECRET_TOKEN:
        return "Unauthorized", 401

    bambu_path = os.getenv(
        "BAMBU_PATH",
        r"C:\Program Files\Bambu Studio\bambu-studio.exe",
    )

    subprocess.Popen([bambu_path], shell=False)
    logging.info("[BAMBU] Launched")
    return "OK", 200


# ==================================================
# 🔽 DOWNLOAD FROM PI
# ==================================================
@app.route("/download_file", methods=["POST"])
def download_file():
    cleanup_old_pc_uploads()

    token = request.args.get("token")
    data = request.get_json(silent=True) or {}
    filename = data.get("filename")

    if token != SECRET_TOKEN:
        return {"success": False, "error": "Unauthorized"}, 401

    if not filename:
        return {"success": False, "error": "Missing filename"}, 400

    # Where files go on PC (portable, repo-relative)
    DEST_DIR = PC_UPLOAD_DIR
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    dest = DEST_DIR / filename

    # URL to Pi-hosted file
    pi_ip = os.getenv("PI_IP")
    if not pi_ip:
        return {"success": False, "error": "PI_IP not set"}, 500

    url = f"http://{pi_ip}:5000/uploads/{filename}"
    logging.info(f"[DOWNLOAD] Fetching {url}")

    try:
        r = requests.get(url, stream=True, timeout=15)
        r.raise_for_status()

        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        logging.info(f"[DOWNLOAD] Saved to {dest}")
        return {"success": True}

    except Exception as e:
        logging.exception(f"[DOWNLOAD] Failed: {e}")
        return {"success": False, "error": str(e)}, 500


# ==================================================
# 🎧 DISCORD – VOICE / ACTIONS
# ==================================================
@app.route("/discord/join", methods=["POST"])
def discord_join():
    data = request.get_json(silent=True) or {}
    token = request.args.get("token") or data.get("token")

    if token != SECRET_TOKEN:
        return {"success": False, "error": "Unauthorized"}, 401

    channel_name = data.get("channel_name")
    if not channel_name:
        return {"success": False, "error": "Missing channel_name"}, 400

    env_key = normalize_voice_key(channel_name)
    key = os.getenv(env_key)

    if not key:
        logging.error(f"[DISCORD] No keybind for {env_key}")
        return {"success": False, "error": "Channel not configured"}, 500

    logging.info(f"[DISCORD] Join → {channel_name} (Ctrl+Shift+{key})")
    press_ctrl_shift(key)
    return {"success": True}


@app.route("/discord/leave", methods=["POST"])
def discord_leave():
    data = request.get_json(silent=True) or {}
    token = request.args.get("token") or data.get("token")

    if token != SECRET_TOKEN:
        return {"success": False, "error": "Unauthorized"}, 401

    env_key = normalize_voice_key("Disconnect from voice")
    key = os.getenv(env_key)

    if not key:
        logging.error(f"[DISCORD] No keybind for {env_key}")
        return {"success": False, "error": "Disconnect key not configured"}, 500

    logging.info("[DISCORD] Leave voice")
    press_ctrl_shift(key)
    return {"success": True}


@app.route("/discord/screen_share", methods=["POST"])
def discord_screen_share():
    data = request.get_json(silent=True) or {}
    token = request.args.get("token") or data.get("token")

    if token != SECRET_TOKEN:
        return {"success": False, "error": "Unauthorized"}, 401

    key = os.getenv("DISCORD_VOICE_SCREEN_SHARE")
    if not key:
        logging.error("[DISCORD] Screen share key not configured")
        return {"success": False, "error": "Screen share key not configured"}, 500

    logging.info("[DISCORD] Toggle screen share")
    press_ctrl_shift(key)
    return {"success": True}


@app.route("/discord/voice_action", methods=["POST"])
def discord_voice_action():
    data = request.get_json(silent=True) or {}
    token = request.args.get("token") or data.get("token")
    action = data.get("action")

    if token != SECRET_TOKEN:
        return {"success": False, "error": "Unauthorized"}, 401

    if action == "mute":
        key = os.getenv("DISCORD_VOICE_MUTE")
    elif action == "deafen":
        key = os.getenv("DISCORD_VOICE_DEAFEN")
    else:
        return {"success": False, "error": "Invalid action"}, 400

    if not key:
        logging.error(f"[DISCORD] Voice key not configured for {action}")
        return {"success": False, "error": "Keybind not configured"}, 500

    logging.info(f"[DISCORD] Voice action → {action} (Ctrl+Shift+{key})")
    press_ctrl_shift(key)
    return {"success": True, "action": action}


# ==================================================
# 💬 DISCORD – OPEN TEXT CHANNEL (deep link)
# ==================================================
@app.route("/discord/text/open", methods=["POST"])
def discord_text_open():
    data = request.get_json(silent=True) or {}
    token = request.args.get("token") or data.get("token")
    channel_name = data.get("channel_name")

    if token != SECRET_TOKEN:
        return {"success": False, "error": "Unauthorized"}, 401

    if not channel_name:
        return {"success": False, "error": "Missing channel_name"}, 400

    env_key = normalize_text_channel_key(channel_name)
    channel_id = os.getenv(env_key)
    guild_id = os.getenv("DISCORD_GUILD_ID")

    if not channel_id or not guild_id:
        logging.error(f"[DISCORD TEXT] Missing env for {env_key} or DISCORD_GUILD_ID")
        return {"success": False, "error": "Channel not configured"}, 404

    logging.info(f"[DISCORD TEXT] Open → {channel_name}")
    webbrowser.open(f"discord://discord.com/channels/{guild_id}/{channel_id}")
    time.sleep(1.2)

    return {"success": True}


# ----------------------------
# Run
# ----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
