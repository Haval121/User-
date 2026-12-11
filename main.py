import os
import re
import requests
from pyrogram import Client, filters

# زانیارییەکانی بۆت و تێلێگرام (لە Environment Variables دەخوێنرێنەوە ئەگەر هەبن)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9236530543:AAF7uJMFh2MvPgofp8LuqDxj57JCwQ9mHXA")
APP_ID = int(os.getenv("APP_ID", "36234377"))
API_HASH = os.getenv("API_HASH", "5e199e2ae89cc1c42a6a4853951ff98f")

app = Client(
    "my_bot",
    api_id=APP_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def download_video_from_page(url: str):
    """
    هەوڵ دەدات لینکی ڤیدیۆ لە پەڕەکەدا بدۆزێتەوە و دایبەزێنێت.
    """
    filename = None
    try:
        response = requests.get(url, headers=HEADERS, timeout=20)
        if response.status_code != 200:
            return None

        html_content = response.text

        # گەڕان بۆ لینکی ڕاستەوخۆی mp4 یان url لەناو کۆدی پەڕەکە
        video_url_match = re.search(r'src=["\']([^"\']+\.mp4[^"\']*)["\']', html_content)
        if not video_url_match:
            video_url_match = re.search(r'"url"\s*:\s*"([^"]+)"', html_content)

        if not video_url_match:
            return None

        video_url = video_url_match.group(1).replace("\\/", "/")

        # ئەگەر لینکەکە بە // دەستی پێکردبوو، https: بۆ زیاد بکە
        if video_url.startswith("//"):
            video_url = "https:" + video_url

        video_response = requests.get(video_url, headers=HEADERS, stream=True, timeout=60)
        if video_response.status_code != 200:
            return None

        filename = f"video_{os.urandom(8).hex()}.mp4"
        with open(filename, "wb") as f:
            for chunk in video_response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        return filename

    except Exception as e:
        print(f"Error: {e}")
        if filename and os.path.exists(filename):
            os.remove(filename)
        return None


@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply_text("سڵاو! تکایە لینکی پەڕەی ڤیدیۆکە بنێرە.")


@app.on_message(filters.regex(r"https?://[^\s]+"))
async def handle_link(client, message):
    url = message.text.strip()
    wait_msg = await message.reply_text("چاوەڕوان بە...")
    video_file = download_video_from_page(url)

    if video_file:
        try:
            await message.reply_video(video_file)
        finally:
            if os.path.exists(video_file):
                os.remove(video_file)
        await wait_msg.delete()
    else:
        await wait_msg.edit_text("نەتوانرا ڤیدیۆکە بدۆزرێتەوە یان داببەزێنرێت.")


if __name__ == "__main__":
    app.run()
    
