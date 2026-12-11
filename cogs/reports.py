import discord
from discord import app_commands
from discord.ext import commands

LOG_CHANNEL_ID = 1406574258573803661

# Reports go through the "Report message" right-click command only. Discord sends
# the full message with it, so the bot can include the text without the
# Message Content intent.
NO_TEXT = "*[No text — attachment, sticker or embed only]*"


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
        self.report_menu = app_commands.ContextMenu(
            name="Report message",
            callback=self.report_message_menu,
        )
        self.report_menu.guild_only = True

    async def cog_load(self):
        self.bot.tree.add_command(self.report_menu)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.report_menu.name, type=self.report_menu.type)

    async def report_message_menu(self, interaction: discord.Interaction, message: discord.Message):
        """Right-click a message → Apps → Report message."""
        if message.author.id == interaction.user.id:
            await interaction.response.send_message("❌ You cannot report your own messages.", ephemeral=True)
            return
        if message.author.bot:
            await interaction.response.send_message("❌ Bot messages can't be reported.", ephemeral=True)
            return
        await interaction.response.send_modal(ReportReasonModal(self, message))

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
        embed.add_field(name="Message content", value=message.content[:1024] if message.content else NO_TEXT, inline=False)
        embed.add_field(name="Report reason", value=reason[:1024], inline=False)
        embed.add_field(name="Message link", value=f"[Jump to message]({_message_link(guild, message)})", inline=False)

        try:
            await log_channel.send(embed=embed)
        except discord.HTTPException as e:
            print(f"[ERROR] Could not post report in log channel: {e}")
            return False
        print(f"[DEBUG] Report from {reporter.id} logged.")
        return True


# Load the cog
async def setup(bot):
    await bot.add_cog(ReportSystem(bot))
