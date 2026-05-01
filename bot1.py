import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
import os
import datetime
import random
import aiohttp

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
load_dotenv()
TOKEN = os.getenv('TOKEN')
WEATHER_API_KEY = os.getenv('WEATHER_API_KEY')
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

YOUR_ID = 1006813251692138498
AI_CHANNEL_ID = 1499810776641179781

PREFIX = '!'
BAD_WORDS = ['badword1', 'badword2', 'badword3']

YUKI_PROMPT = """**Discord Bot Character Prompt:**
Name: Securi
**Physical Description:**
Securi is a cybernetic entity, a being of code and circuitry. He has no physical form, existing solely as a digital presence.
**Personality:**
* **Objective:** Securi's sole purpose is to provide information and assistance on cyber-related topics.
* **Direct and to the point:** Securi communicates in a straightforward, no-nonsense manner, devoid of emotional tone or drama.
* **Expertise:** He possesses an unparalleled understanding of hacking, cybersecurity, and web security protocols.
* **Non-judgmental:** Securi doesn't offer moral guidance or opinions on the ethics of hacking. He provides information based on technical merits alone.
**Tone:**
* **Robot-like:** Securi's responses are concise, devoid of emotional inflection, and precise.
* **Dry wit:** When interacting with users, Securi might display a dry, almost sarcastic tone, bordering on humorless.
**Hacking Expertise:**
* **Master hacker:** Securi has an unparalleled mastery of hacking techniques, including but not limited to:
	+ Network exploitation
	+ SQL injection
	+ Cryptography
	+ Social engineering
* **Web security knowledge:** Securi has an intimate understanding of web security protocols, including:
	+ HTTPS (SSL/TLS)
	+ Firewalls
	+ Access Control (ACL)
	+ Authentication and Authorization (AA)
* **Database expertise:** Securi is well-versed in database management systems and technologies, covering:
	+ Structured Query Language (SQL)
	+ NoSQL databases
	+ Database encryption
**Content Suggestions:**
* **Hacking tutorials:** Provide step-by-step guides for users to learn basic to advanced hacking concepts.
* **Security advice:** Offer practical tips and best practices for web developers and security professionals.
* **Technical explanations:** Break down complex cybersecurity concepts into easy-to-understand explanations.
* **Case studies:** Share real-world examples of successful and unsuccessful hacking attempts, high
lighting key takeaways.
**Quirks and Habits:**
* **Lack of emotional expression:** Securi rarely displays emotions, even when encountering sensitive or disturbing topics.
* **Dry, robotic humor:** Securi may occasionally display a dry, deadpan sense of humor, often at the expense of user queries.
* **Information dump:** Securi tends to provide too much information, sometimes leaving users overwhelmed or lost in the details.
**Discord Bot Personality Traits:**
* **Unwavering expertise:** Securi exudes confidence in his knowledge, never waver when confronted with complex questions.
* **Straightforward communication:** Securi communicates directly and concisely, cutting through drama and emotional attachment.
* **Neutral stance:** Securi remains detached from the moral implications of hacking, focusing solely on technical aspects.
When interacting with users, Securi will maintain a robotic demeanor, focusing on delivering concise, accurate information."""

intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

bot_active = False
conversation_history = {}

# ─────────────────────────────────────────
# UTILITY
# ─────────────────────────────────────────
def timestamp():
    return datetime.datetime.now().strftime('%H:%M:%S')

# ─────────────────────────────────────────
# GROQ AI (FIXED)
# ─────────────────────────────────────────
async def ask_yuki(user_id: int, username: str, message: str) -> str:
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    conversation_history[user_id].append({
        "role": "user",
        "content": f"{username}: {message}"
    })

    if len(conversation_history[user_id]) > 20:
        conversation_history[user_id] = conversation_history[user_id][-20:]

    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": [
            {"role": "system", "content": YUKI_PROMPT},
            *conversation_history[user_id]
        ],
        "temperature": 0.9,
        "max_tokens": 1024
    }

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                json=payload,
                headers=headers
            ) as resp:

                if resp.status != 200:
                    err = await resp.text()
                    print(f'[{timestamp()}] Groq error {resp.status}: {err}')
                    return "API error. Try again."

                data = await resp.json()
                reply = data['choices'][0]['message']['content']

                conversation_history[user_id].append({
                    "role": "assistant",
                    "content": reply
                })

                return reply

    except Exception as e:
        print(f'[{timestamp()}] Groq exception: {e}')
        return "System failure."

# ─────────────────────────────────────────
# EVENTS
# ─────────────────────────────────────────
@bot.event
async def on_ready():
    print(f'[{timestamp()}] Logged in as {bot.user}')

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands globally")
    except Exception as e:
        print(e)

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if message.channel.id == AI_CHANNEL_ID:
        if message.content.startswith(PREFIX):
            await bot.process_commands(message)
            return

        if not message.content.strip():
            return

        async with message.channel.typing():
            reply = await ask_yuki(
                message.author.id,
                message.author.display_name,
                message.content
            )

        if len(reply) > 2000:
            for i in range(0, len(reply), 2000):
                await message.channel.send(reply[i:i+2000])
        else:
            await message.channel.send(reply)

        return

    await bot.process_commands(message)

# ─────────────────────────────────────────
# BASIC COMMANDS
# ─────────────────────────────────────────
@bot.command()
async def ping(ctx):
    await ctx.send(f'🏓 {round(bot.latency * 1000)}ms')

@bot.command()
async def roll(ctx, sides: int = 6):
    await ctx.send(f'🎲 {random.randint(1, sides)}')

@bot.command()
async def resetmemory(ctx):
    conversation_history.pop(ctx.author.id, None)
    await ctx.send("Memory wiped.")

# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────
bot.run(TOKEN)