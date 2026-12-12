import asyncio
import os
import re
import zipfile
from telethon import TelegramClient, events
import yt_dlp
from yt_dlp.networking.impersonate import ImpersonateTarget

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

    target_filename = f"{SESSION_NAME}.session"
    for root, _, files in os.walk(EXTRACT_DIR):
        if target_filename in files:
            full_session_file = os.path.join(root, target_filename)
            return full_session_file[:-8]

    for root, _, files in os.walk(EXTRACT_DIR):
        for fname in files:
            if fname.endswith(".session"):
                full_session_file = os.path.join(root, fname)
                return full_session_file[:-8]

    return os.path.join(EXTRACT_DIR, SESSION_NAME)


SESSION_PATH = prepare_session_path()
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)

PRIVATE_LINK_RE = re.compile(r"https?://t\.me/c/(\d+)/(\d+)")
WEB_URL_RE = re.compile(r"https?://[^\s]+")

# چاوەڕوانی هەڵبژاردنی (1 یان 2) بۆ هەر لینکێکی وێبسایت
pending_web_choices: dict[int, str] = {}

SUBTITLE_EXTS = (".srt", ".vtt", ".ass", ".ssa", ".lrc", ".sub")


def download_web_video(url: str, out_dir: str) -> tuple[str | None, str]:
    ydl_opts = {
        "outtmpl": os.path.join(out_dir, "%(title).80s-%(id)s.%(ext)s"),
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "impersonate": ImpersonateTarget("chrome"),
        "extractor_args": {"generic": {"impersonate": ["chrome"]}},
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
            ),
            "Referer": url,
        },
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = (info.get("title") or "").strip() if isinstance(info, dict) else ""
        filepath = ydl.prepare_filename(info) if isinstance(info, dict) else None

        if filepath and not os.path.exists(filepath):
            base, _ = os.path.splitext(filepath)
            for ext in (".mp4", ".mkv", ".webm", ".mov"):
                if os.path.exists(base + ext):
                    filepath = base + ext
                    break

        if filepath and os.path.exists(filepath):
            return filepath, title
        return None, title


def download_web_subtitles(url: str, out_dir: str) -> tuple[list[str], str]:
    sub_dir = os.path.join(out_dir, f"subs_{abs(hash(url))}")
    os.makedirs(sub_dir, exist_ok=True)

    ydl_opts = {
        "outtmpl": os.path.join(sub_dir, "%(title).80s-%(id)s.%(ext)s"),
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["all"],
        "subtitlesformat": "srt/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "impersonate": ImpersonateTarget("chrome"),
        "extractor_args": {"generic": {"impersonate": ["chrome"]}},
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
            ),
            "Referer": url,
        },
    }

    title = ""
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        if isinstance(info, dict):
            title = (info.get("title") or "").strip()

    found_files: list[str] = []
    for root, _, files in os.walk(sub_dir):
        for fname in files:
            if fname.lower().endswith(SUBTITLE_EXTS):
                found_files.append(os.path.join(root, fname))

    return found_files, title


@client.on(events.NewMessage(chats="me", outgoing=True))
async def handler(event: events.NewMessage.Event):
    text = (event.raw_text or "").strip()
    if not text:
        return

    tg_match = PRIVATE_LINK_RE.search(text)
    if tg_match:
        raw_channel_id = int(tg_match.group(1))
        message_id = int(tg_match.group(2))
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
        return

    # ئەگەر بەکارهێنەر ژمارە 1 یان 2 بنێرێت دوای ناردنی لینکی سایت
    if text in ("1", "2") and event.sender_id in pending_web_choices:
        url = pending_web_choices.pop(event.sender_id)

        if text == "1":
            status_msg = await event.reply("🌐 خەریکم ڤیدیۆکە لە وێبسایتەکەوە دادەبەزێنم...")
            file_path = None
            try:
                file_path, title = await asyncio.to_thread(download_web_video, url, DOWNLOAD_DIR)
                if not file_path or not os.path.exists(file_path):
                    await status_msg.edit("❌ نەتوانرا ڤیدیۆ لەم لینکەوە دابەزێنرێت.")
                    return

                await status_msg.edit("📤 خەریکم ڤیدیۆکە لە Saved Messages ئەپڵۆد دەکەمەوە...")

                caption = title or url
                await client.send_file(
                    "me",
                    file_path,
                    caption=caption,
                    supports_streaming=True,
                )

                await status_msg.edit("✅ ڤیدیۆکە لە وێبسایتەوە دابەزی و ئەپڵۆد کرایەوە.")
            except Exception as exc:
                await status_msg.edit(f"⚠️ هەڵەیەک ڕوویدا لە داگرتنی لینکەکە: `{exc}`")
            finally:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
            return

        if text == "2":
            status_msg = await event.reply("📝 خەریکم لە سایتەکە بەدوای فایلی subtitle دەگەڕێم و دای دەبەزێنم...")
            sub_files: list[str] = []
            try:
                sub_files, title = await asyncio.to_thread(download_web_subtitles, url, DOWNLOAD_DIR)
                if not sub_files:
                    await status_msg.edit("❌ هیچ فایلی subtitle لەم لینکەدا نەدۆزرایەوە.")
                    return

                await status_msg.edit("📤 خەریکم فایلی subtitle لە Saved Messages ئەپڵۆد دەکەمەوە...")

                for sub_path in sub_files:
                    if os.path.exists(sub_path):
                        sub_caption = title or os.path.basename(sub_path)
                        await client.send_file(
                            "me",
                            sub_path,
                            caption=sub_caption,
                        )

                await status_msg.edit("✅ فایلی subtitle بە سەرکەوتوویی دابەزی و نێردرایەوە.")
            except Exception as exc:
                await status_msg.edit(f"⚠️ هەڵەیەک ڕوویدا لە هێنانی subtitle: `{exc}`")
            finally:
                for sub_path in sub_files:
                    if os.path.exists(sub_path):
                        os.remove(sub_path)
                    parent_dir = os.path.dirname(sub_path)
                    if os.path.isdir(parent_dir) and not os.listdir(parent_dir):
                        os.rmdir(parent_dir)
            return

    web_match = WEB_URL_RE.search(text)
    if not web_match:
        return

    url = web_match.group(0).rstrip(".,!?)")
    pending_web_choices[event.sender_id] = url
    await event.reply(
        "کامەیانت دەوێت؟\n"
        "1 - ڤیدیۆ\n"
        "2 - فایلی subtitle"
    )


async def main():
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        print("❌ سێشنەکە چالاک نییە یان لۆگ ئین نەکراوە؛ داوای ڕەقەم ناکرێت.")
        return

    me = await client.get_me()
    print(f"✅ لە Railway بە سەرکەوتوویی چووە ژوورەوە وەک: {me.first_name}")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
    
