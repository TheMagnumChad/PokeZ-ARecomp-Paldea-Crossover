# Zero Area

Zero Area posts user-requested Pokémon Legends Paldea announcements, development blogs, and teasers to Discord. Claude and Codex use the same command from the local project checkout in T3 Code. Each post uses the Zero Area bot account and returns a link to the published message.

## Connect Discord once

1. Create a **Zero Area** application at the [Discord Developer Portal](https://discord.com/developers/applications). Open **Bot**, set its display name to **Zero Area**, and generate the bot token. Keep the token private.
2. Under **Installation** configure **Guild Install** with the `bot` scope. Use the installation link to add Zero Area to your server. Give it **View Channel**, **Send Messages**, and **Embed Links** in the destination channels. Leave privileged intents off. Use channel overrides if the bot should only see the designated channels.
3. Enable **Developer Mode** in Discord and use **Copy Channel ID** on each destination. Copy [channels.example.json](channels.example.json) to `D:/Games/Paldea/discord-bot/channels.json` and replace its placeholders. You can reuse one channel for multiple post types. Keep the bot token in `D:/Games/Paldea/discord-bot/bot-token.txt`, accessible to your Windows account. Keep these local files out of the project checkout and OneDrive.
4. Run the connection check below. It verifies the bot's identity and access to the configured channels. Sending permissions can be confirmed with the first authorized Discord post.

## Post from T3 Code

Ask either agent to draft or preview a post. When you ask to publish it, the agent can send the approved text and give you the message link. Agents should use public-facing copy and describe development evidence accurately, including the distinction between a local fixture and verified gameplay.

From the project root, using an installed Python 3 interpreter:

```powershell
python -B discord-bot/zero_area.py check
python -B discord-bot/zero_area.py preview dev-blog --title 'Development update' --body-file 'D:/Games/Paldea/discord-bot/drafts/update.md'
python -B discord-bot/zero_area.py publish dev-blog --title 'Development update' --body-file 'D:/Games/Paldea/discord-bot/drafts/update.md'
```

Use `announcement`, `dev-blog`, or `teaser`. The title and Markdown body support up to 256 and 4,096 UTF-16 units respectively. Posts suppress mention notifications. Preview works offline and can run before Discord setup. If a send cannot be confirmed, inspect the destination before retrying. Discord deduplicates identical sends to the same channel for a short window.

Claude and Codex can use the publishing command whenever their T3 Code session can access this Windows workspace and the private D: configuration. Publishing works independently of the ticket worker.

## Private support tickets

In **#create-ticket**, members select **Create ticket**. Zero Area opens a private thread named `ticket-<display name>`, adds the requester, and replies with a link visible only to that requester. Each member can have one active ticket at a time in the destination channel. The Support Team can find private tickets under that channel's thread list and archive resolved tickets from Discord.

1. Copy [tickets.example.json](tickets.example.json) to `D:/Games/Paldea/discord-bot/tickets.json`. Set the panel's `channel_id`, the `support_role_id`, `ticket_channel_id` for **#tickets-open**, and `closed_channel_id` for **#tickets-closed**. Omit `ticket_channel_id` to create threads in the panel channel.
2. In the panel channel, give Zero Area **View Channel**, **Read Message History**, and **Send Messages**. In the destination, give Zero Area **View Channel**, **Create Private Threads**, and **Send Messages in Threads**. Give the Support Team **View Channel**, **Manage Threads**, and **Send Messages in Threads** there. Allow members (`@everyone` in the default setup) to view both channels and to send messages in threads in the destination. You can keep regular messages in both channels disabled for members.
3. For the **Close ticket** button, also allow Zero Area **Manage Threads** in **#tickets-open**. In **#tickets-closed**, deny **View Channel** for `@everyone`, allow Zero Area **View Channel** and **Send Messages**, and allow Support Team **View Channel** and **Read Message History**.
4. Install the ticket worker's dependency and check Discord permissions from the project root. Run the worker once to put the button live. The worker reuses its panel after a restart. Keep one worker running while members should be able to open tickets.

```powershell
$env:PIP_CACHE_DIR = 'D:/Games/Paldea/discord-bot/pip-cache'
python -B -m pip install --only-binary=:all: --target 'D:/Games/Paldea/discord-bot/dependencies' 'discord.py==2.6.4'
python -B discord-bot/ticket_worker.py --check
python -B discord-bot/ticket_worker.py
```

The local PC must be online with the worker running for the button to respond.

The requester or a moderator can select **Close ticket**. Zero Area adds a link to the original in **#tickets-closed**, then locks and archives the private thread under **#tickets-open**. The original conversation stays intact.

For playtest-only support, set `audience_role_id` in `tickets.json` to the quoted **Playtester** role ID. Give that role access to the panel and open-ticket channel, including permission to send messages in threads. Keep closed records restricted to staff. By default, the worker checks the rules-gated **Member** role when rules access is configured.

## Rules reaction and server access

The same worker grants **Member** when someone reacts with ✅ to Zero Area's rules post. Set `channel_id`, `message_id`, and `member_role_id` as quoted IDs in `D:/Games/Paldea/discord-bot/rules-access.json`. The bot's highest role must be above **Member**. New members should be able to view **#welcome** and **#rules**, and **Member** should allow access to the public channels and the ticket panel.

The worker checks existing reactions when it connects. An acceptance is recorded once per server membership. Removing the reaction leaves the role in place. Staff can remove the role without the worker granting it again for that membership.

Discord Rich Presence can be added later as a separate launcher or game integration if requested.

## Offline checks

Install the ticket worker dependency before running the full suite.

```powershell
python -B -m unittest discover -s discord-bot -v
```
