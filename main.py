import asyncio
import glob
import os
import zipfile
from pyrogram import Client
from pyrogram.errors import (
    FloodWait,
    PeerIdInvalid,
    UserIsBlocked,
    UserPrivacyRestricted,
)

API_ID = 36234377
API_HASH = "5e199e2ae89cc1c42a6a4853951ff98f"

TARGET_CHAT_ID = -1003822192992
SESSIONS_ZIP = "sessions.zip"
EXTRACT_DIR = "extracted_sessions"

BATCH_SIZE = 6
DELAY_BETWEEN_USERS = 2
DELAY_BETWEEN_BATCHES = 15

MESSAGE_TEXT = (
    "گروپکەمان سوتا جۆینی ئەم گرووپە بن\n\n"
    "https://t.me/+w5IBvo14bUQ4MmQy"
)


def prepare_session() -> tuple[str, str]:
    os.makedirs(EXTRACT_DIR, exist_ok=True)

    if os.path.exists(SESSIONS_ZIP):
        with zipfile.ZipFile(SESSIONS_ZIP, "r") as zf:
            zf.extractall(EXTRACT_DIR)

    session_files = glob.glob(
        os.path.join(EXTRACT_DIR, "**", "*.session"), recursive=True
    )
    if not session_files:
        raise FileNotFoundError(
            "هیچ فایلێکی .session لە ناو sessions.zip نەدۆزرایەوە!"
        )

    session_path = session_files[0]
    workdir = os.path.dirname(session_path)
    session_name = os.path.splitext(os.path.basename(session_path))[0]
    return session_name, workdir


session_name, workdir = prepare_session()
app = Client(
    name=session_name,
    api_id=API_ID,
    api_hash=API_HASH,
    workdir=workdir,
)


async def send_by_id(user_id: int) -> bool:
    while True:
        try:
            await app.send_message(chat_id=int(user_id), text=MESSAGE_TEXT)
            print(f"[+] نێردرا بۆ ID: {user_id}")
            return True
        except FloodWait as e:
            print(f"[!] FloodWait بۆ {e.value} چرکە...")
            await asyncio.sleep(e.value + 2)
        except (UserIsBlocked, PeerIdInvalid, UserPrivacyRestricted):
            print(f"[-] نەنێردرا بۆ ID: {user_id} (داخراوە یان ڕێگەپێدراو نییە)")
            return False
        except Exception as e:
            print(f"[x] هەڵە لە ID {user_id}: {e}")
            return False


async def main():
    async with app:
        me = await app.get_me()
        print(f"چووە ژوورەوە بە ئەکاونت: {me.first_name} (ID: {me.id})")

        member_ids: list[int] = []
        async for member in app.get_chat_members(TARGET_CHAT_ID):
            user = member.user
            if not user or user.is_bot or user.is_deleted:
                continue
            member_ids.append(int(user.id))

        total = len(member_ids)
        print(f"کۆی گشتی IDـی ئەندامەکان: {total}")

        for i in range(0, total, BATCH_SIZE):
            batch = member_ids[i : i + BATCH_SIZE]
            batch_num = (i // BATCH_SIZE) + 1
            print(f"\n--- دەستەی {batch_num} ({len(batch)} کەس بە ID) ---")

            for uid in batch:
                await send_by_id(uid)
                await asyncio.sleep(DELAY_BETWEEN_USERS)

            if i + BATCH_SIZE < total:
                print(
                    f"[...] وەستان بۆ {DELAY_BETWEEN_BATCHES} چرکە پێش دەستەی دواتر..."
                )
                await asyncio.sleep(DELAY_BETWEEN_BATCHES)

        print("\nتەواو بوو!")


if __name__ == "__main__":
    asyncio.run(main())
            
