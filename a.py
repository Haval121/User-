import asyncio
import os
import re
import zipfile
from telethon import TelegramClient, events

API_ID = int(os.environ.get("API_ID", "36234377"))
API_HASH = os.environ.get("API_HASH", "5e199e2ae89cc1c42a6a4853951ff98f")

ZIP_PATH = os.environ.get("ZIP_PATH", "sessions.zip")
EXTRACT_DIR = os.environ.get("EXTRACT_DIR", "extracted_sessions")
SESSION_NAME = os.environ.get("SESSION_NAME", "9647821210133")
DOWNLOAD_DIR = "downloads"

os.makedirs(EXTRACT_DIR, exist_ok=True)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def prepare_session_path() -> str:
    if os.path.exists(ZIP_PATH):
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            zf.extractall(EXTRACT_DIR)

    # گەڕان بەدوای فایلی .session لە ناو فۆڵدەری کراوەوە
    target_filename = f"{SESSION_NAME}.session"
    for root, _, files in os.walk(EXTRACT_DIR):
        if target_filename in files:
            full_session_file = os.path.join(root, target_filename)
            return full_session_file[:-8]  # لابردنی پاشگری .session

    for root, _, files in os.walk(EXTRACT_DIR):
        for fname in files:
            if fname.endswith(".session"):
                full_session_file = os.path.join(root, fname)
                return full_session_file[:-8]

    return os.path.join(EXTRACT_DIR, SESSION_NAME)


SESSION_PATH = prepare_session_path()
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)

PRIVATE_LINK_RE = re.compile(r"https?://t\.me/c/(\d+)/(\d+)")


@client.on(events.NewMessage(chats="me", outgoing=True))
async def handler(event: events.NewMessage.Event):
    text = (event.raw_text or "").strip()
    match = PRIVATE_LINK_RE.search(text)
    if not match:
        return

    raw_channel_id = int(match.group(1))
    message_id = int(match.group(2))
    channel_peer = int(f"-100{raw_channel_id}")

    status_msg = await event.reply("⏳ خەریکم پۆستەکە دەهێنم و ڤیدیۆکە دادەبەزێنم...")

    file_path = None
    try:
        target_msg = await client.get_messages(channel_peer, ids=message_id)
        if not target_msg or not target_msg.video:
            await status_msg.edit("❌ هیچ ڤیدیۆیەک لەم لینکەدا نەدۆزرایەوە.")
            return

        file_path = await client.download_media(target_msg, file=DOWNLOAD_DIR)
        if not file_path:
            await status_msg.edit("❌ داگرتنی ڤیدیۆکە سەرکەوتوو نەبوو.")
            return

        await status_msg.edit("📤 خەریکم ڤیدیۆکە لە Saved Messages ئەپڵۆد دەکەمەوە...")

        caption = target_msg.raw_text or ""
        await client.send_file(
            "me",
            file_path,
            caption=caption,
            supports_streaming=True,
        )

        await status_msg.edit("✅ ڤیدیۆکە بە سەرکەوتوویی دابەزی و ئەپڵۆد کرایەوە.")
    except Exception as exc:
        await status_msg.edit(f"⚠️ هەڵەیەک ڕوویدا: `{exc}`")
    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)


async def main():
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        print("❌ سێشنەکە چالاک نییە یان دروست نییە؛ داوای ڕەقەم ناکرێت.")
        return

    me = await client.get_me()
    print(f"✅ لە Railway بە سەرکەوتوویی چووە ژوورەوە وەک: {me.first_name}")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
                             
