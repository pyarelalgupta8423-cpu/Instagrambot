import logging
from aiogram import Bot, Dispatcher, executor, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
from pymongo import MongoClient
import requests

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
MONGO_URI = os.getenv("MONGO_URI")
SMM_API = os.getenv("SMM_API")
SMM_KEY = os.getenv("SMM_KEY")
SERVICE_ID = os.getenv("SERVICE_ID")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

client = MongoClient(MONGO_URI)
db = client["insta_bot"]

users = db.users
channels = db.channels
tasks = db.tasks

# Start Button

def main_menu():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("🎁 Earn Credits", callback_data="earn"),
        InlineKeyboardButton("👥 Refer Friends", callback_data="refer"),
        InlineKeyboardButton("🚀 Get Followers", callback_data="followers"),
        InlineKeyboardButton("💰 Buy Credits", callback_data="buy"),
        InlineKeyboardButton("📊 My Account", callback_data="account"),
        InlineKeyboardButton("📜 Tasks", callback_data="tasks"),
    )
    return keyboard


# Force Join Check

async def check_force_join(user_id):
    for channel in channels.find():
        try:
            member = await bot.get_chat_member(channel["channel_id"], user_id)
            if member.status in ["left", "kicked"]:
                return False
        except:
            return False
    return True


@dp.message_handler(commands=["start"])
async def start(message: types.Message):

    user = users.find_one({"user_id": message.from_user.id})

    if not user:
        users.insert_one({
            "user_id": message.from_user.id,
            "credits": 20,
            "referrals": 0
        })

    if not await check_force_join(message.from_user.id):

        keyboard = InlineKeyboardMarkup()

        for ch in channels.find():
            keyboard.add(
                InlineKeyboardButton(
                    "📢 Join Channel",
                    url=ch["channel_link"]
                )
            )

        keyboard.add(
            InlineKeyboardButton(
                "✅ Verify Join",
                callback_data="verify"
            )
        )

        await message.reply(
            "⚠️ Join all channels to use bot",
            reply_markup=keyboard
        )

        return

    await message.reply(
        "👋 Welcome To InstaBoost Bot\n\n💰 1 Credit = 1 Follower",
        reply_markup=main_menu()
    )


@dp.callback_query_handler(lambda c: c.data == "verify")
async def verify(callback: types.CallbackQuery):

    if await check_force_join(callback.from_user.id):

        await callback.message.edit_text(
            "✅ Verified Successfully",
            reply_markup=main_menu()
        )

    else:

        await callback.answer("Join All Channels", show_alert=True)


# My Account

@dp.callback_query_handler(lambda c: c.data == "account")
async def account(callback: types.CallbackQuery):

    user = users.find_one({"user_id": callback.from_user.id})

    text = f"""
👤 Your Account

💰 Credits: {user['credits']}
👥 Referrals: {user['referrals']}
"""

    await callback.message.edit_text(text, reply_markup=main_menu())


# Referral

@dp.callback_query_handler(lambda c: c.data == "refer")
async def refer(callback: types.CallbackQuery):

    link = f"https://t.me/{(await bot.get_me()).username}?start={callback.from_user.id}"

    text = f"""
👥 Your Referral Link

{link}

🎁 Get 30 Credits Per Referral
"""

    await callback.message.edit_text(text, reply_markup=main_menu())


# Buy Credits

@dp.callback_query_handler(lambda c: c.data == "buy")
async def buy(callback: types.CallbackQuery):

    text = f"""
💰 Buy Credits

Contact Admin To Buy Credits
"""

    await bot.send_message(
        ADMIN_ID,
        f"New Buy Request\nUser: {callback.from_user.id}"
    )

    await callback.message.edit_text(text, reply_markup=main_menu())


# Get Followers

@dp.callback_query_handler(lambda c: c.data == "followers")
async def followers(callback: types.CallbackQuery):

    await callback.message.edit_text(
        "Send Instagram Username",
    )

    @dp.message_handler()
    async def username(message: types.Message):

        user = users.find_one({"user_id": message.from_user.id})

        if user["credits"] < 1:
            await message.reply("Not Enough Credits")
            return

        data = {
            "key": SMM_KEY,
            "action": "add",
            "service": SERVICE_ID,
            "link": f"https://instagram.com/{message.text}",
            "quantity": user["credits"]
        }

        requests.post(SMM_API, data=data)

        users.update_one(
            {"user_id": message.from_user.id},
            {"$set": {"credits": 0}}
        )

        await message.reply("Followers Started 🚀")


# Admin Broadcast

@dp.message_handler(commands=["broadcast"])
async def broadcast(message: types.Message):

    if message.from_user.id != ADMIN_ID:
        return

    await message.reply("Send Message")

    @dp.message_handler()
    async def send_all(msg: types.Message):

        for user in users.find():
            try:
                await bot.send_message(
                    user["user_id"],
                    msg.text
                )
            except:
                pass

        await msg.reply("Broadcast Sent")


if __name__ == "__main__":
    executor.start_polling(dp)
