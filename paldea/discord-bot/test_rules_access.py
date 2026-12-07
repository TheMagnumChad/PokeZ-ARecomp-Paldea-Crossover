from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from ticket_worker import RulesAccess
from rules_access import CHECKMARK


class RulesAccessTests(unittest.IsolatedAsyncioTestCase):
    async def test_grants_once_per_membership(self):
        access = RulesAccess(10, 20, 30)
        access.acceptances = Path(self.enterContext(TemporaryDirectory()))
        access.role = object()
        member = SimpleNamespace(id=40, bot=False, joined_at="first", roles=[], add_roles=AsyncMock())
        await access.grant(member)
        await access.grant(member)
        member.add_roles.assert_awaited_once_with(access.role, reason="Accepted server rules with a checkmark")
        member.joined_at = "rejoined"
        await access.grant(member)
        self.assertEqual(member.add_roles.await_count, 2)

    async def test_only_accepts_the_unicode_checkmark_on_the_rules_message(self):
        access = RulesAccess(10, 20, 30)
        access.guild = SimpleNamespace(id=1)
        access.grant_safely = AsyncMock()
        payload = dict(guild_id=1, channel_id=10, message_id=20, user_id=40, member=None)
        await access.on_reaction(SimpleNamespace(**payload, emoji=SimpleNamespace(id=2, name=CHECKMARK)))
        await access.on_reaction(SimpleNamespace(**{**payload, "message_id": 21}, emoji=SimpleNamespace(id=None, name=CHECKMARK)))
        access.grant_safely.assert_not_awaited()
        await access.on_reaction(SimpleNamespace(**payload, emoji=SimpleNamespace(id=None, name=CHECKMARK)))
        access.grant_safely.assert_awaited_once_with(40, None)
