# === config.py ===
import os

# --- Bu joyga o‘zing BOT tokeningni yozasan ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "8460726215:AAFmDWnMEHQ2Y-ZM_I9lFQpHAEni9zuO04g")

# --- Master admin ID (o‘zing yozasan) ---
MASTER_ADMIN_ID = int(os.getenv("MASTER_ADMIN_ID", "7603786128"))

# --- Fayl nomi (buyurtmalar, adminlar saqlanadi) ---
DATA_FILE = "data.json"
