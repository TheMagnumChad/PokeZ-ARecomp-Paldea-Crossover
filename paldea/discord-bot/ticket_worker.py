"""Run Zero Area's private-ticket button on Discord."""

import argparse
import asyncio
from contextlib import nullcontext
import json
import logging
import msvcrt
import sys

from zero_area import BotError, PRIVATE_DIR, is_discord_id, load_token

sys.path.insert(0, str(PRIVATE_DIR / "dependencies"))
import discord
from rules_access import RulesAccess


BUTTON_ID = "zero-area:create-ticket:v1"
CLOSE_BUTTON_ID = "zero-area:close-ticket:v1"
PANEL_TEXT = "Need help? Select **Create ticket** to open a private thread with the support team."
LOG = logging.getLogger("zero_area.tickets")


def load_settings():
    settings = json.loads((PRIVATE_DIR / "tickets.json").read_text(encoding="utf-8-sig"))
    keys = ("channel_id", "support_role_id")
    if not isinstance(settings, dict) or not all(is_discord_id(settings.get(key)) for key in keys):
        raise BotError("tickets.json requires quoted channel_id and support_role_id values.")
    ticket_channel_id = settings.get("ticket_channel_id", settings["channel_id"])
    if not is_discord_id(ticket_channel_id):
        raise BotError("ticket_channel_id must be a quoted Discord text channel ID.")
    closed_channel_id = settings.get("closed_channel_id")
    if closed_channel_id is not None and (
        not is_discord_id(closed_channel_id) or closed_channel_id in (settings["channel_id"], ticket_channel_id)
    ):
        raise BotError("closed_channel_id must be a quoted ID for a separate text channel.")
    audience_role_id = settings.get("audience_role_id")
    if audience_role_id is not None and not is_discord_id(audience_role_id):
        raise BotError("audience_role_id must be a quoted Discord role ID.")
    return (
        int(settings["channel_id"]), int(settings["support_role_id"]), int(ticket_channel_id),
        int(closed_channel_id) if closed_channel_id else None,
        int(audience_role_id) if audience_role_id else None,
    )


def missing_permissions(channel, subject, names):
    permissions = channel.permissions_for(subject)
    return [name.replace("_", " ").title() for name in names if not getattr(permissions, name)]


def read_id(path):
    return int(path.read_text(encoding="utf-8")) if path.exists() else None


def save_id(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(str(value), encoding="utf-8")
    temp.replace(path)


def owner_record(parent_id, user_id):
    return PRIVATE_DIR / f"ticket-{parent_id}-{user_id}.txt"


async def open_ticket(parent, requester):
    name = f"ticket-{requester.display_name}"
    state = owner_record(parent.id, requester.id)
    saved_id = read_id(state)
    threads = await parent.guild.active_threads() if saved_id is not None else ()
    existing = next(
        (thread for thread in threads if thread.parent_id == parent.id
         and thread.type == discord.ChannelType.private_thread
         and thread.owner_id == parent.guild.me.id and thread.id == saved_id),
        None,
    )
    thread = existing or await parent.create_thread(
        name=name, type=discord.ChannelType.private_thread, invitable=False,
        auto_archive_duration=1440,
    )
    if thread.id != saved_id:
        try:
            save_id(state, thread.id)
        except OSError:
            if existing is None:
                await thread.delete()
            raise
    # This also recovers a thread when Discord created it but the first invite failed.
    await thread.add_user(requester)
    return thread, existing is None


def closed_ticket_message(name, jump_url):
    title = discord.utils.escape_mentions(discord.utils.escape_markdown(name, ignore_links=False))
    return f"**Closed ticket**\n{title}\n[View archived thread]({jump_url})"


async def archive_ticket(thread, closed_channel, message, close_view):
    if closed_channel.permissions_for(closed_channel.guild.default_role).view_channel:
        raise BotError("The closed ticket channel must be private.")
    state = PRIVATE_DIR / f"closed-ticket-{thread.id}.txt"
    # Post before locking so a failed record can be retried from inside the ticket.
    if read_id(state) is None:
        record = await closed_channel.send(
            closed_ticket_message(thread.name, thread.jump_url),
            nonce=str(thread.id),
        )
        save_id(state, record.id)
    # Discord may reject message edits once the thread is archived.
    await message.edit(view=None)
    try:
        await thread.edit(archived=True, locked=True, reason="Closed with the Zero Area ticket button")
    except (discord.HTTPException, OSError):
        try:
            await message.edit(view=close_view)
        except (discord.HTTPException, OSError) as error:
            LOG.warning("Could not restore the ticket's close button: %s", error)
        raise


class TicketButton(discord.ui.View):
    def __init__(self, client):
        super().__init__(timeout=None)
        self.client = client

    @discord.ui.button(label="Create ticket", style=discord.ButtonStyle.primary, custom_id=BUTTON_ID)
    async def create_ticket(self, interaction, button):
        parent = self.client.parent
        ticket_parent = self.client.ticket_parent
        if (
            parent is None or interaction.channel_id != parent.id or interaction.message is None
            or interaction.message.id != self.client.panel_id
        ):
            await interaction.response.send_message("This ticket button is inactive.", ephemeral=True)
            return

        if missing_permissions(ticket_parent, interaction.user, ("view_channel", "send_messages_in_threads")):
            await interaction.response.send_message(
                "You need permission to send messages in threads to open a ticket.", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            async with self.client.ticket_lock:
                thread, created = await open_ticket(ticket_parent, interaction.user)
        except discord.HTTPException as error:
            LOG.warning("Ticket creation failed (Discord HTTP %s, code %s).", error.status, error.code)
            await interaction.followup.send("I couldn't open your ticket. Please try again.", ephemeral=True)
            return
        except (OSError, ValueError):
            LOG.exception("Could not save or read the ticket owner record.")
            await interaction.followup.send("I couldn't open your ticket. Please contact the support team.", ephemeral=True)
            return
        if created:
            try:
                await thread.send(
                    "Describe what you need help with and the support team can reply here.",
                    view=self.client.close_view if self.client.closed_channel_id else None,
                )
            except discord.HTTPException as error:
                LOG.warning("Ticket opened but its welcome message failed (Discord HTTP %s).", error.status)
        await interaction.followup.send(f"Your support ticket is here: {thread.mention}", ephemeral=True)


class CloseTicketButton(discord.ui.View):
    def __init__(self, client):
        super().__init__(timeout=None)
        self.client = client

    @discord.ui.button(label="Close ticket", style=discord.ButtonStyle.danger, custom_id=CLOSE_BUTTON_ID)
    async def close_ticket(self, interaction, button):
        thread = interaction.channel
        parent = self.client.ticket_parent
        if (
            parent is None or not isinstance(thread, discord.Thread)
            or thread.type != discord.ChannelType.private_thread or thread.parent_id != parent.id
            or thread.owner_id != self.client.user.id or interaction.message is None
            or interaction.message.author.id != self.client.user.id
        ):
            await interaction.response.send_message("This close button is inactive.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            async with self.client.ticket_lock:
                requester_id = interaction.user.id
                if (
                    not interaction.permissions.manage_threads
                    and read_id(owner_record(parent.id, requester_id)) != thread.id
                ):
                    await interaction.followup.send(
                        "Only the requester or a moderator can close this ticket.", ephemeral=True
                    )
                    return
                closed_channel = await self.client.fetch_channel(self.client.closed_channel_id)
                await archive_ticket(thread, closed_channel, interaction.message, self)
        except (discord.HTTPException, BotError, OSError, ValueError) as error:
            LOG.warning("Ticket close failed: %s", error)
            await interaction.followup.send(
                "I couldn't finish closing this ticket. Please try again or contact the support team.",
                ephemeral=True,
            )
            return
        await interaction.followup.send("This ticket has been closed.", ephemeral=True)


class TicketClient(discord.Client):
    def __init__(
        self, channel_id, support_role_id, ticket_channel_id, closed_channel_id, audience_role_id,
        check_only, rules=None,
    ):
        super().__init__(
            intents=discord.Intents(guilds=True, guild_reactions=rules is not None),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.channel_id = channel_id
        self.support_role_id = support_role_id
        self.ticket_channel_id = ticket_channel_id
        self.closed_channel_id = closed_channel_id
        self.audience_role_id = audience_role_id
        self.ticket_lock = asyncio.Lock()
        self.check_only = check_only
        self.parent = None
        self.ticket_parent = None
        self.panel_id = None
        self.startup_checked = False
        self.startup_failed = False
        self.rules = rules
        self.rules_ready = False

    async def setup_hook(self):
        self.view = TicketButton(self)
        self.add_view(self.view)
        if self.closed_channel_id:
            self.close_view = CloseTicketButton(self)
            self.add_view(self.close_view)

    async def on_ready(self):
        if self.startup_checked:
            if self.rules_ready:
                await self.rules.reconcile()
            return
        self.startup_checked = True
        try:
            parent = await self.fetch_channel(self.channel_id)
            if not isinstance(parent, discord.TextChannel) or parent.is_news():
                raise BotError("The ticket panel needs a standard server text channel.")
            ticket_parent = parent
            if self.ticket_channel_id != self.channel_id:
                ticket_parent = await self.fetch_channel(self.ticket_channel_id)
                if (
                    not isinstance(ticket_parent, discord.TextChannel) or ticket_parent.is_news()
                    or ticket_parent.guild.id != parent.guild.id
                ):
                    raise BotError("The ticket destination needs a standard text channel in the panel's server.")
            support = parent.guild.get_role(self.support_role_id)
            if support is None or support.is_default():
                raise BotError("The configured Support Team role was not found in the ticket channel's server.")
            audience = parent.guild.default_role
            if self.rules:
                await self.rules.prepare(self, parent.guild)
                audience = self.rules.role
            if self.audience_role_id:
                audience = parent.guild.get_role(self.audience_role_id)
                if audience is None or audience.is_default():
                    raise BotError("The configured ticket audience role was not found in the ticket server.")
            requirements = [
                (parent, "Zero Area", parent.guild.me, ("view_channel", "send_messages", "read_message_history")),
                (parent, audience.name, audience, ("view_channel",)),
                (ticket_parent, "Zero Area", parent.guild.me, ("view_channel", "create_private_threads", "send_messages_in_threads")),
                (ticket_parent, "Support Team", support, ("view_channel", "manage_threads", "send_messages_in_threads")),
                (ticket_parent, audience.name, audience, ("view_channel", "send_messages_in_threads")),
            ]
            if self.closed_channel_id:
                closed = await self.fetch_channel(self.closed_channel_id)
                if (
                    not isinstance(closed, discord.TextChannel) or closed.is_news()
                    or closed.guild.id != parent.guild.id
                ):
                    raise BotError("The closed ticket log needs a standard text channel in the panel's server.")
                if closed.permissions_for(parent.guild.default_role).view_channel:
                    raise BotError(f"#{closed.name}: deny View Channel for @everyone.")
                requirements.extend((
                    (ticket_parent, "Zero Area", parent.guild.me, ("manage_threads",)),
                    (closed, "Zero Area", parent.guild.me, ("view_channel", "send_messages")),
                    (closed, "Support Team", support, ("view_channel", "read_message_history")),
                ))
            errors = []
            for channel, label, subject, permissions in requirements:
                missing = missing_permissions(channel, subject, permissions)
                if missing:
                    errors.append(f"#{channel.name}: {label} needs {', '.join(missing)}")
            if errors:
                raise BotError(". ".join(errors) + ".")
            LOG.info("Permissions verified for the panel in #%s and ticket threads in #%s.", parent.name, ticket_parent.name)
            LOG.info("Ticket audience role: %s.", audience.name)
            if self.closed_channel_id:
                LOG.info("Closed ticket records will be posted in #%s.", closed.name)
            if self.check_only:
                await self.close()
                return
            panel = await self.get_panel(parent)
            self.panel_id = panel.id
            self.ticket_parent = ticket_parent
            self.parent = parent
            LOG.info("Ticket button active at %s", panel.jump_url)
            if self.rules:
                await self.rules.start()
                self.rules_ready = True
                LOG.info("Rules reaction access is active.")
                await self.rules.reconcile()
        except (discord.HTTPException, BotError, OSError, ValueError) as error:
            self.startup_failed = True
            LOG.error("Ticket worker could not start. %s", error)
            await self.close()

    async def on_raw_reaction_add(self, payload):
        if self.rules_ready:
            await self.rules.on_reaction(payload)

    async def get_panel(self, parent):
        state = PRIVATE_DIR / f"ticket-panel-{parent.id}.txt"
        if state.exists():
            try:
                message = await parent.fetch_message(int(state.read_text(encoding="utf-8").strip()))
            except discord.NotFound:
                pass
            else:
                if self.is_panel(message):
                    return message

        async for message in parent.history(limit=25):
            if self.is_panel(message):
                break
        else:
            message = await parent.send(PANEL_TEXT, view=self.view)
        save_id(state, message.id)
        return message

    def is_panel(self, message):
        return message.author.id == self.user.id and any(
            getattr(component, "custom_id", None) == BUTTON_ID
            for row in message.components for component in row.children
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check permissions without posting a panel")
    args = parser.parse_args()
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        token = load_token()
        client = TicketClient(*load_settings(), check_only=args.check, rules=RulesAccess.load())
        worker_lock = PRIVATE_DIR / "ticket-worker.lock"
        with nullcontext() if args.check else worker_lock.open("a+b") as lease:
            if lease is not None:
                lease.seek(0)
                try:
                    msvcrt.locking(lease.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError:
                    raise BotError("A Zero Area ticket worker already holds the local lock.") from None
            client.run(token, root_logger=True)
        return int(client.startup_failed or not client.startup_checked)
    except (BotError, OSError, ValueError, discord.LoginFailure) as error:
        print(f"Zero Area: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
