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

# No privileged intents. Commands are slash commands (Discord parses the
# arguments), reports use the "Report message" right-click command (Discord
# sends the reported message with it), and members come from the command
# payloads.
intents = discord.Intents.default()
# Nothing reads DMs sent to the bot, so don't receive them at all.
intents.dm_messages = False

# Commands also work as "@SentinelOne punish ...": Discord shows a bot the text
# of messages that mention it, even without the Message Content intent.
bot = commands.Bot(command_prefix=commands.when_mentioned, intents=intents)

@bot.event
async def on_ready():
    print(f'✅ Logged in as {bot.user.name} (ID: {bot.user.id})')
    print('------')

@bot.event
async def on_command_error(ctx, error):
    # Unwrap to the real error. Slash invocations wrap it twice
    # (HybridCommandError → app_commands.CommandInvokeError → original).
    wrappers = (commands.HybridCommandError, commands.CommandInvokeError, discord.app_commands.CommandInvokeError)
    while isinstance(error, wrappers):
        error = error.original
    if isinstance(error, commands.CommandNotFound):
        return
    user_errors = (
        commands.CheckFailure, commands.UserInputError,
        discord.app_commands.CheckFailure, discord.app_commands.TransformerError,
    )
    if isinstance(error, user_errors):
        message = f"❌ {error}"
    else:
        print(f"[ERROR] command {ctx.command} failed: {error!r}", file=sys.stderr)
        message = "❌ Something went wrong running that command."
    try:
        await ctx.send(message, ephemeral=True)
    except discord.HTTPException:
        pass

async def load_extensions():
    initial_extensions = ['cogs.punish','cogs.points','cogs.reports','cogs.roast']
    for ext in initial_extensions:
        try:
            await bot.load_extension(ext)
            print(f'🔧 Loaded extension: {ext}')
        except Exception as e:
            print(f'❌ Failed to load extension {ext}', file=sys.stderr)
            print(e)

async def setup_hook():
    await load_extensions()
    # Register the slash commands and the "Report message" command with Discord.
    # This replaces the full set each time, so renamed or removed commands go away.
    try:
        synced = await bot.tree.sync()
        print(f'🔁 Synced {len(synced)} application commands')
    except discord.HTTPException as e:
        print(f'❌ Failed to sync application commands: {e}', file=sys.stderr)

bot.setup_hook = setup_hook

async def main():
    await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
