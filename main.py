import sys
import discord
from discord.ext import commands
import os
import asyncio
from dotenv import load_dotenv
from keepalive import keep_alive

load_dotenv()
TOKEN = os.getenv('DISCORD_BOT_TOKEN')
if not TOKEN:
    raise ValueError("No DISCORD_BOT_TOKEN found in environment variables.")

keep_alive()  # start flask thread

# Message Content is the only privileged intent the bot needs: prefix commands
# (!punish, !points, ...) and the report system both read message text.
# Reactions and guilds are already part of Intents.default().
# Server Members is not needed: members come from mentions, the reaction event
# payload, or a direct lookup by ID, none of which require it.
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'✅ Logged in as {bot.user.name} (ID: {bot.user.id})')
    print('------')

async def load_extensions():
    initial_extensions = ['cogs.punish','cogs.points','cogs.reports','cogs.roast']
    for ext in initial_extensions:
        try:
            await bot.load_extension(ext)
            print(f'🔧 Loaded extension: {ext}')
        except Exception as e:
            print(f'❌ Failed to load extension {ext}', file=sys.stderr)
            print(e)

async def main():
    await load_extensions()
    await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
