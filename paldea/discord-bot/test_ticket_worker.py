import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, patch

from ticket_worker import BotError, archive_ticket, discord, load_settings, open_ticket


class TicketTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.state_dir = Path(directory)
        self.enterContext(patch("ticket_worker.PRIVATE_DIR", self.state_dir))
        self.requester = SimpleNamespace(id=101, display_name="Penny Paldea")
        self.thread = SimpleNamespace(
            id=401, name="ticket-Penny Paldea", parent_id=201, owner_id=301,
            type=discord.ChannelType.private_thread, add_user=AsyncMock(),
        )
        guild = SimpleNamespace(me=SimpleNamespace(id=301), active_threads=AsyncMock())
        self.parent = SimpleNamespace(
            id=201, guild=guild, create_thread=AsyncMock(return_value=self.thread),
        )

    async def test_creates_private_thread_and_invites_requester(self):
        (self.state_dir / "ticket-201-101.txt").write_text("401", encoding="utf-8")
        public = SimpleNamespace(**{**vars(self.thread), "type": discord.ChannelType.public_thread})
        foreign = SimpleNamespace(**{**vars(self.thread), "owner_id": 302})
        self.parent.guild.active_threads.return_value = [public, foreign]
        self.assertEqual(await open_ticket(self.parent, self.requester), (self.thread, True))
        self.parent.create_thread.assert_awaited_once_with(
            name="ticket-Penny Paldea", type=discord.ChannelType.private_thread, invitable=False,
            auto_archive_duration=1440,
        )
        self.thread.add_user.assert_awaited_once_with(self.requester)

    async def test_reuses_active_ticket_and_recovers_requester_invite(self):
        (self.state_dir / "ticket-201-101.txt").write_text("401", encoding="utf-8")
        self.requester.display_name = "New name"
        self.parent.guild.active_threads.return_value = [self.thread]
        self.assertEqual(await open_ticket(self.parent, self.requester), (self.thread, False))
        self.parent.create_thread.assert_not_awaited()
        self.thread.add_user.assert_awaited_once_with(self.requester)

    async def test_same_display_name_does_not_share_another_members_ticket(self):
        self.parent.guild.active_threads.return_value = [self.thread]
        self.assertEqual(await open_ticket(self.parent, self.requester), (self.thread, True))
        self.parent.create_thread.assert_awaited_once()

    async def test_numeric_display_name_cannot_claim_a_ticket(self):
        self.thread.name = "ticket-101"
        self.parent.guild.active_threads.return_value = [self.thread]
        self.assertEqual(await open_ticket(self.parent, self.requester), (self.thread, True))
        self.parent.create_thread.assert_awaited_once()

    async def test_close_posts_one_private_record_when_archive_is_retried(self):
        self.thread.jump_url = "https://discord.com/channels/1/401"
        self.thread.edit = AsyncMock()
        self.thread.edit.side_effect = [OSError(), None]
        message = SimpleNamespace(edit=AsyncMock())
        close_view = object()
        order = Mock()
        order.attach_mock(message.edit, "button")
        order.attach_mock(self.thread.edit, "archive")
        closed = SimpleNamespace(
            guild=SimpleNamespace(default_role=object()),
            permissions_for=lambda role: SimpleNamespace(view_channel=False),
            send=AsyncMock(return_value=SimpleNamespace(id=501)),
        )
        with self.assertRaises(OSError):
            await archive_ticket(self.thread, closed, message, close_view)
        await archive_ticket(self.thread, closed, message, close_view)
        closed.send.assert_awaited_once_with(
            "**Closed ticket**\nticket-Penny Paldea\n[View archived thread](https://discord.com/channels/1/401)",
            nonce="401",
        )
        archive = call.archive(archived=True, locked=True, reason="Closed with the Zero Area ticket button")
        self.assertEqual(order.mock_calls, [
            call.button(view=None), archive, call.button(view=close_view),
            call.button(view=None), archive,
        ])

    async def test_close_rejects_a_public_log_channel(self):
        closed = SimpleNamespace(
            guild=SimpleNamespace(default_role=object()),
            permissions_for=lambda role: SimpleNamespace(view_channel=True),
            send=AsyncMock(),
        )
        with self.assertRaises(BotError):
            await archive_ticket(self.thread, closed, None, None)
        closed.send.assert_not_awaited()

    def test_optional_ticket_audience_role(self):
        path = self.state_dir / "tickets.json"
        settings = {"channel_id": "111111111111111111", "support_role_id": "222222222222222222"}
        path.write_text(json.dumps(settings), encoding="utf-8")
        self.assertIsNone(load_settings()[-1])
        settings["audience_role_id"] = "333333333333333333"
        path.write_text(json.dumps(settings), encoding="utf-8")
        self.assertEqual(load_settings()[-1], 333333333333333333)
