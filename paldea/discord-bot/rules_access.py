"""Grant the basic Member role when someone accepts the Discord rules."""

import asyncio
import json
import logging

import discord

from zero_area import BotError, PRIVATE_DIR, is_discord_id


CHECKMARK = "\N{WHITE HEAVY CHECK MARK}"
LOG = logging.getLogger("zero_area.rules")


class RulesAccess:
    def __init__(self, channel_id, message_id, role_id):
        self.channel_id = channel_id
        self.message_id = message_id
        self.role_id = role_id
        self.lock = asyncio.Lock()

    @classmethod
    def load(cls):
        path = PRIVATE_DIR / "rules-access.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        keys = ("channel_id", "message_id", "member_role_id")
        if not isinstance(data, dict) or not all(is_discord_id(data.get(key)) for key in keys):
            raise BotError("rules-access.json requires quoted channel, message and Member role IDs.")
        return cls(*(int(data[key]) for key in keys))

    async def prepare(self, client, guild):
        role = guild.get_role(self.role_id)
        if role is None or role.name != "Member" or not role.is_assignable():
            raise BotError("Zero Area's role must be above the Member role to grant access.")
        elevated = (
            "administrator", "manage_guild", "manage_roles", "manage_channels", "manage_messages",
            "manage_threads", "kick_members", "ban_members", "moderate_members",
        )
        if any(getattr(role.permissions, name) for name in elevated):
            raise BotError("The self-assigned Member role must have basic permissions only.")
        channel = await client.fetch_channel(self.channel_id)
        if not isinstance(channel, discord.TextChannel) or channel.guild.id != guild.id:
            raise BotError("The rules channel must be a text channel in the ticket server.")
        message = await channel.fetch_message(self.message_id)
        if message.author.id != client.user.id:
            raise BotError("The rules message must have been posted by Zero Area.")
        self.message = message
        self.role = role
        self.guild = guild
        self.acceptances = PRIVATE_DIR / f"rules-acceptances-{message.id}"
        LOG.info("Rules reaction verified for message %s and role %s.", message.id, role.name)

    async def grant(self, member):
        if member.bot:
            return
        joined = str(member.joined_at)
        async with self.lock:
            receipt = self.acceptances / f"{member.id}.txt"
            if receipt.exists() and receipt.read_text(encoding="utf-8") == joined:
                return
            if self.role not in member.roles:
                await member.add_roles(self.role, reason="Accepted server rules with a checkmark")
            receipt.write_text(joined, encoding="utf-8")

    async def grant_safely(self, user_id, member=None):
        try:
            await self.grant(member or await self.guild.fetch_member(user_id))
        except discord.NotFound:
            pass
        except (discord.HTTPException, OSError) as error:
            LOG.warning("Could not grant Member for a rules reaction: %s", error)

    async def start(self):
        self.acceptances.mkdir(exist_ok=True)
        await self.message.add_reaction(CHECKMARK)

    async def reconcile(self):
        try:
            message = await self.message.channel.fetch_message(self.message_id)
            for reaction in message.reactions:
                if str(reaction.emoji) == CHECKMARK:
                    async for user in reaction.users():
                        if not user.bot:
                            await self.grant_safely(user.id)
        except discord.HTTPException as error:
            LOG.warning("Could not reconcile existing rules reactions: %s", error)

    async def on_reaction(self, payload):
        if (
            payload.guild_id == self.guild.id and payload.channel_id == self.channel_id
            and payload.message_id == self.message_id and payload.emoji.id is None
            and payload.emoji.name == CHECKMARK
        ):
            await self.grant_safely(payload.user_id, payload.member)
