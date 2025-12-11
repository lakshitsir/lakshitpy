import os
import zipfile
import json
import time
from moviepy.editor import VideoFileClip
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import MessageNotModified

# ============= SECURE ENV VARIABLES =============
BOT_TOKEN = os.getenv("BOT_TOKEN")
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
OWNER_ID = int(os.getenv("OWNER_ID"))

app = Client("PremiumAestheticBot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

# ============= PREMIUM DATABASE =============
PREMIUM_FILE = "premium.json"

if not os.path.exists(PREMIUM_FILE):
    with open(PREMIUM_FILE, "w") as f:
        f.write('{"premium_users": {}}')

def load_premium():
    with open(PREMIUM_FILE, "r") as f:
        return json.load(f)

def save_premium(data):
    with open(PREMIUM_FILE, "w") as f:
        json.dump(data, f, indent=4)

def is_premium(user_id):
    data = load_premium()
    uid = str(user_id)
    if uid not in data["premium_users"]:
        return False
    expiry = data["premium_users"][uid]["expiry"]
    return expiry > int(time.time())

def get_expiry(user_id):
    data = load_premium()
    uid = str(user_id)
    if uid not in data["premium_users"]:
        return None
    return data["premium_users"][uid]["expiry"]

def add_premium(user_id, seconds):
    data = load_premium()
    uid = str(user_id)
    expiry = int(time.time()) + seconds
    data["premium_users"][uid] = {"expiry": expiry}
    save_premium(data)

def remove_premium(user_id):
    data = load_premium()
    uid = str(user_id)
    if uid in data["premium_users"]:
        del data["premium_users"][uid]
    save_premium(data)

# ============= Animated Progress =============
async def anim_progress(current, total, message):
    try:
        percent = (current * 100) / total
        blocks = int(percent // 5)
        bar = "▰" * blocks + "▱" * (20 - blocks)
        await message.edit(f"✨ **Processing…**\n{bar} `{percent:.1f}%`")
    except:
        pass

# ============= /start Command =============
@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply(
        "**🌸 Premium File Manager Bot**\n"
        "Rename • ZIP • Password ZIP • Extract • Compress • Premium System",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📜 Commands Menu", callback_data="cmd_menu")],
            [InlineKeyboardButton("👑 Admin Panel", callback_data="admin_panel")],
        ])
    )

# ============= /cmd Menu =============
@app.on_callback_query(filters.regex("cmd_menu"))
async def cmd_menu(client, query):
    await query.message.edit(
        "**📜 Full Commands Menu**\n\n"
        "**File Tools:**\n"
        "✏️ Rename\n"
        "🗜 ZIP\n"
        "🔒 ZIP (Password)\n"
        "🔓 UnZIP\n"
        "🎥 Compress Video\n\n"
        "**Premium Commands:**\n"
        "/premiumstatus – Check your status\n"
        "/approve @user <seconds>\n"
        "/remove @user\n\n"
        "**Examples:**\n"
        "`/approve @lakshit 60` → 1 min\n"
        "`/approve @lakshit 86400` → 1 day\n"
        "`/approve @lakshit 31536000` → 1 year\n"
        "`/approve @lakshit 9999999999` → lifetime\n",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Back", callback_data="start_back")]
        ])
    )

# Back Button
@app.on_callback_query(filters.regex("start_back"))
async def back_home(client, query):
    await start(client, query.message)

# ============= Admin Panel =============
@app.on_callback_query(filters.regex("admin_panel"))
async def admin_panel(client, query):
    if query.from_user.id != OWNER_ID:
        return await query.answer("🚫 Only owner allowed!", show_alert=True)

    await query.message.edit(
        "**👑 ADMIN PANEL**",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📤 Broadcast (coming soon)", callback_data="none")],
            [InlineKeyboardButton("⬅️ Back", callback_data="cmd_menu")]
        ])
    )

# ============= Premium Status =============
@app.on_message(filters.command("premiumstatus"))
async def premium_status(client, message):
    uid = message.from_user.id

    expiry_ts = get_expiry(uid)
    if expiry_ts is None:
        return await message.reply("❌ You are not premium.")

    if expiry_ts < int(time.time()):
        return await message.reply("❌ Your premium expired.")

    expiry_readable = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(expiry_ts))
    await message.reply(
        f"👤 User: @{message.from_user.username}\n"
        f"⭐ Status: Premium\n"
        f"⏳ Expires: `{expiry_readable}`\n"
        f"🟢 Active"
    )

# ============= Approve Premium =============
@app.on_message(filters.command("approve"))
async def approve_user(client, message):
    if message.from_user.id != OWNER_ID:
        return await message.reply("🚫 Only owner can approve!")

    if len(message.command) < 3:
        return await message.reply("Usage: /approve @username seconds")

    username = message.command[1].replace("@", "")
    seconds = int(message.command[2])
    user = await client.get_users(username)

    add_premium(user.id, seconds)
    expiry = get_expiry(user.id)
    expiry_readable = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(expiry))

    await message.reply(
        f"✅ Approved Premium\n"
        f"User: @{username}\n"
        f"Expires: `{expiry_readable}`"
    )

# ============= Remove Premium =============
@app.on_message(filters.command("remove"))
async def remove_user_cmd(client, message):
    if message.from_user.id != OWNER_ID:
        return await message.reply("🚫 Only owner allowed!")

    if len(message.command) < 2:
        return await message.reply("Usage: /remove @username")

    username = message.command[1].replace("@", "")
    user = await client.get_users(username)

    remove_premium(user.id)
    await message.reply(f"❌ Removed premium from @{username}")

# ============= File Received Handler =============
@app.on_message(filters.document | filters.video | filters.audio)
async def file_received(client, message):
    if not is_premium(message.from_user.id):
        return await message.reply("❌ You are not premium.\nAsk owner to approve you.")

    file = message.document or message.video or message.audio

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Rename", callback_data=f"rename|{file.file_id}")],
        [
            InlineKeyboardButton("🗜 ZIP", callback_data=f"zip|{file.file_id}"),
            InlineKeyboardButton("🔒 ZIP+Pass", callback_data=f"zippass|{file.file_id}")
        ],
        [
            InlineKeyboardButton("🔓 UnZIP", callback_data=f"unzip|{file.file_id}"),
            InlineKeyboardButton("🎥 Compress", callback_data=f"vcompress|{file.file_id}")
        ]
    ])

    await message.reply(f"📄 `{file.file_name}`\nChoose:", reply_markup=keyboard)

# ============= Button Actions =============
@app.on_callback_query()
async def button_handler(client, query):

    try:
        action, file_id = query.data.split("|")
    except:
        return

    if not is_premium(query.from_user.id):
        return await query.answer("❌ Premium expired!", show_alert=True)

    status = await query.message.reply("📥 Downloading…")
    file_path = await client.download_media(file_id, progress=anim_progress, progress_args=(status,))

    # ---------------- RENAME ----------------
    if action == "rename":
        await status.edit("✏️ Send new filename:")

        @app.on_message(filters.text & filters.reply)
        async def rename_now(client, msg):
            new = msg.text
            new_path = f"./downloads/{new}"
            os.rename(file_path, new_path)
            await msg.reply_document(new_path, caption=f"Renamed to `{new}`")
            os.remove(new_path)

    # ---------------- ZIP ----------------
    elif action == "zip":
        out = file_path + ".zip"
        with zipfile.ZipFile(out, "w") as z:
            z.write(file_path, os.path.basename(file_path))
        await query.message.reply_document(out, caption="🗜 ZIP Ready")
        os.remove(out)
        os.remove(file_path)

    # ---------------- ZIP PASSWORD ----------------
    elif action == "zippass":
        await status.edit("🔑 Send ZIP Password:")

        @app.on_message(filters.text & filters.reply)
        async def zip_pass(client, msg):
            pwd = msg.text
            out = file_path + ".zip"
            with zipfile.ZipFile(out, "w") as z:
                z.setpassword(pwd.encode())
                z.write(file_path, os.path.basename(file_path))
            await msg.reply_document(out, caption=f"🔒 ZIP Password: `{pwd}`")
            os.remove(out)
            os.remove(file_path)

    # ---------------- UNZIP ----------------
    elif action == "unzip":
        await status.edit("🔑 Send Password (0 if no password):")

        @app.on_message(filters.text & filters.reply)
        async def unzip_now(client, msg):
            pwd = msg.text
            extract_dir = "./unzipped/"
            os.makedirs(extract_dir, exist_ok=True)
            try:
                with zipfile.ZipFile(file_path) as z:
                    if pwd == "0":
                        z.extractall(extract_dir)
                    else:
                        z.extractall(extract_dir, pwd=pwd.encode())
            except:
                return await msg.reply("❌ Wrong Password!")
            for f in os.listdir(extract_dir):
                await msg.reply_document(extract_dir + f)

    # ---------------- VIDEO COMPRESS ----------------
    elif action == "vcompress":
        await status.edit("🎥 Compressing…")
        out = file_path + "_compressed.mp4"
        clip = VideoFileClip(file_path)
        clip.write_videofile(out, bitrate="400k")
        await query.message.reply_video(out, caption="✨ Video Compressed")
        os.remove(out)
        os.remove(file_path)

app.run()