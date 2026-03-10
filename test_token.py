import os
import asyncio
from telegram import Bot
from dotenv import load_dotenv

load_dotenv()

async def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    print(f"Testing token: {token[:10]}...")
    bot = Bot(token)
    try:
        me = await bot.get_me()
        print(f"Success! I am {me.username}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
