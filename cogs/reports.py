import discord
from discord import app_commands
from discord.ext import commands
import asyncio

LOG_CHANNEL_ID = 1406574258573803661

# Without the Message Content intent the bot can't see the text of most
# messages it fetches itself (🆘 reactions, reply reports). The "Report message"
# right-click command is the exception: Discord sends the full message with it.
TEXT_NOT_VISIBLE = "*[Text not visible to the bot — open the message link]*"
MENU_TIP = "Tip: right-click the message → **Apps** → **Report message** to include its text."


def _message_link(guild: discord.Guild, message: discord.Message) -> str:
    return f"https://discord.com/channels/{guild.id}/{message.channel.id}/{message.id}"


class ReportReasonModal(discord.ui.Modal, title="Report message"):
    reason = discord.ui.TextInput(
        label="Why are you reporting this message?",
        style=discord.TextStyle.paragraph,
        max_length=1000,
    )

    def __init__(self, cog: "ReportSystem", message: discord.Message):
        super().__init__(timeout=300)
        self.cog = cog
        self.message = message

    async def on_submit(self, interaction: discord.Interaction):
        logged = await self.cog._log_report(interaction.guild, interaction.user, self.message, self.reason.value)
        if logged:
            reply = "✅ **Thank you for your report!**\nOur moderation team will review it shortly."
        else:
            reply = "❌ **Your report couldn't be delivered.**\nPlease contact a moderator directly."
        await interaction.response.send_message(reply, ephemeral=True)


class ReportSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Users with a report waiting for its DM reason. The reply can't say which
        # report it belongs to, so with two open, one reply was logged under both
        # and the second was lost.
        self.pending_reports = set()
        self.report_menu = app_commands.ContextMenu(
            name="Report message",
            callback=self.report_message_menu,
        )
        self.report_menu.guild_only = True

    async def cog_load(self):
        self.bot.tree.add_command(self.report_menu)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.report_menu.name, type=self.report_menu.type)

    async def _log_report(self, guild, reporter, message, reason) -> bool:
        """Post a report in the moderator log channel. Returns False if it couldn't."""
        log_channel = guild.get_channel(LOG_CHANNEL_ID)
        if not log_channel:
            print(f"[ERROR] Log channel with ID {LOG_CHANNEL_ID} not found.")
            return False

        embed = discord.Embed(
            title="🚨 Message Reported",
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Reported by", value=f"{reporter.mention} ({reporter.id})", inline=True)
        embed.add_field(name="Message author", value=f"{message.author.mention} ({message.author.id})", inline=True)
        embed.add_field(name="Channel", value=f"<#{message.channel.id}>", inline=True)
        embed.add_field(name="Message content", value=message.content[:1024] if message.content else TEXT_NOT_VISIBLE, inline=False)
        embed.add_field(name="Report reason", value=reason[:1024], inline=False)
        embed.add_field(name="Message link", value=f"[Jump to message]({_message_link(guild, message)})", inline=False)

        try:
            await log_channel.send(embed=embed)
        except discord.HTTPException as e:
            print(f"[ERROR] Could not post report in log channel: {e}")
            return False
        print(f"[DEBUG] Report from {reporter.id} logged.")
        return True

    # Right-click → Apps → Report message

    async def report_message_menu(self, interaction: discord.Interaction, message: discord.Message):
        if message.author.id == interaction.user.id:
            await interaction.response.send_message("❌ You cannot report your own messages.", ephemeral=True)
            return
        if message.author.bot:
            await interaction.response.send_message("❌ Bot messages can't be reported.", ephemeral=True)
            return
        await interaction.response.send_modal(ReportReasonModal(self, message))

    # 🆘 reaction and "reply + @mention" reports. These still work, but the bot
    # only sees the message link, not its text, so the DM points to the menu.

    async def _process_report(self, user, message, channel, guild):
        # Don't allow reporting your own messages
        if message.author.id == user.id:
            try:
                await user.send("❌ You cannot report your own messages.")
            except discord.Forbidden:
                pass
            return

        if message.author.bot:
            return

        if user.id in self.pending_reports:
            try:
                await user.send("⏳ Please finish your current report (reply with the reason) before starting another one.")
            except discord.Forbidden:
                pass
            return

        self.pending_reports.add(user.id)
        try:
            await self._collect_report(user, message, channel, guild)
        finally:
            self.pending_reports.discard(user.id)

    async def _collect_report(self, user, message, channel, guild):
        try:
            preview = message.content[:1000] if message.content else f"{TEXT_NOT_VISIBLE}\n{_message_link(guild, message)}"
            await user.send(
                f"🚨 **Report System**\n"
                f"You are reporting a message from **{message.author.display_name}** in **#{channel.name}**.\n\n"
                f"**Message content:**\n"
                f">>> {preview}\n\n"
                f"**Please reply with your reason for reporting this message.**\n"
                f"*You have 60 seconds to respond.*\n\n"
                f"{MENU_TIP}"
            )

            print(f"[DEBUG] DM sent to {user.id}. Waiting for response...")

            # Wait for DM response. DMs to the bot are readable without the
            # Message Content intent.
            def check(m):
                return (
                    m.author.id == user.id and
                    isinstance(m.channel, discord.DMChannel) and
                    len(m.content.strip()) > 0  # Ensure they actually typed something
                )

            try:
                response = await self.bot.wait_for('message', check=check, timeout=60.0)
                logged = await self._log_report(guild, user, message, response.content)
                if logged:
                    await user.send("✅ **Thank you for your report!**\nOur moderation team will review it shortly.")
                else:
                    await user.send("❌ **Your report couldn't be delivered.**\nPlease contact a moderator directly.")

            except asyncio.TimeoutError:
                await user.send("⏰ **Report timed out.**\nYou took too long to respond. Please try again if needed.")
                print(f"[DEBUG] Report timed out for {user.id}")

        except discord.Forbidden:
            try:
                await channel.send(
                    f"{user.mention}, I cannot send you a direct message. "
                    f"Right-click the message → **Apps** → **Report message** instead.",
                    delete_after=10
                )
                print(f"[DEBUG] User {user.id} has DMs disabled.")
            except discord.Forbidden:
                print(f"[DEBUG] Cannot send message in channel {channel.id}")

        except Exception as e:
            print(f"[ERROR] Unexpected error in report system: {e}")
            try:
                await user.send("❌ **An error occurred while processing your report.**\nPlease contact a moderator directly.")
            except:
                pass

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        # Check if it's the SOS emoji (🆘)
        if str(payload.emoji) != '🆘':
            return  # fires for every reaction in the server; don't log here

        print(f"[DEBUG] SOS reaction detected by user {payload.user_id}")

        # Get guild
        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            print("[DEBUG] Guild not found.")
            return

        # Get user who reacted. Discord sends the member with the reaction event,
        # so this works without the Server Members intent (get_member wouldn't).
        user = payload.member
        if not user or user.bot:
            print(f"[DEBUG] User is bot or not found. User: {user}")
            return

        # Get channel
        channel = guild.get_channel(payload.channel_id)
        if not channel:
            print("[DEBUG] Channel not found.")
            return

        # Get message
        try:
            message = await channel.fetch_message(payload.message_id)
        except discord.NotFound:
            print("[DEBUG] Message not found.")
            return
        except discord.Forbidden:
            print("[DEBUG] No permission to fetch message.")
            return

        # Check if the message is a reply to the bot's message
        if message.reference:
            try:
                referenced_message = await channel.fetch_message(message.reference.message_id)
                if referenced_message.author.id == self.bot.user.id:
                    print("[DEBUG] Ignoring SOS reaction on reply to bot message.")
                    return
            except (discord.NotFound, discord.Forbidden):
                pass

        await self._process_report(user, message, channel, guild)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return
        if not message.mentions or self.bot.user not in message.mentions:
            return
        if not message.reference:
            return
        # "@SentinelOne punish ..." sent as a reply is a command, not a report
        ctx = await self.bot.get_context(message)
        if ctx.valid:
            return

        channel = message.channel
        guild = message.guild
        user = message.author

        try:
            original_message = await channel.fetch_message(message.reference.message_id)
        except discord.NotFound:
            return
        except discord.Forbidden:
            return

        await self._process_report(user, original_message, channel, guild)

# Load the cog
async def setup(bot):
    await bot.add_cog(ReportSystem(bot))
