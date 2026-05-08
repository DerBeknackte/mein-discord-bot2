import datetime
from asyncio import tasks

import random
import discord
import logging
import asyncio
from asyncio import tasks

from datetime import datetime
from discord import member
from discord.ext import commands, tasks
from dotenv import load_dotenv
import os
import os
load_dotenv()
token = os.getenv("DISCORD_TOKEN")

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)

# CHANNELS IDS
WELCOME_CHANNEL_ID = 1500405186860941312
DISCORD_RULES_ID = 1500405270747021382
IC_RULES_CHANNEL_ID = 1500415300112486530
ANKUENDIGUNG_CHANNEL_ID = 1500416035826700409
CHANGELOG_CHANNEL_ID = 1500416150733852772

# ROLLEN IDS
EINWOHNER_ROLE_ID = 1500395937866977320

GUILD_ID = 1500388628055199755
TICKETCHANNEL_ID = 1500461574471815168

SUPPORT_ROLE_ID = 1500395893051097088
HIGHTEAM_ROLE_ID = 1500465606154256628

SUPPORT_CATEGORY_ID = 1500691133838135316
HIGHTEAM_CATEGORY_ID = 1500691296463884393
UNTERSTÜTZER_CATEGORY_ID = 1500691431218745414
TEAMBEWERBUNG_CATEGORY_ID = 1500691583257940109
FRAKTIONS_CATEGORY_ID = 1500691702497677382
CREATOR_CATEGORY_ID = 1500691824673554574
RÜCKERSTATTUNG_CATEGORY_ID = 1500691949642973296

#<--------------------------------------------------------------------------------------------------------------------->

CATEGORY_MAP = {
    "Support": SUPPORT_CATEGORY_ID,
    "Highteam": HIGHTEAM_CATEGORY_ID,
    "Unterstützer": UNTERSTÜTZER_CATEGORY_ID,
    "Teambewerbung": TEAMBEWERBUNG_CATEGORY_ID,
    "Fraktions": FRAKTIONS_CATEGORY_ID,
    "Creator": CREATOR_CATEGORY_ID,
    "Rückerstattung": RÜCKERSTATTUNG_CATEGORY_ID,
}

EMOJI_MAP = {
    "Support": "🛠️",
    "Highteam": "📍",
    "Unterstützer": "💸",
    "Teambewerbung": "🗒️",
    "Fraktions": "🏬",
    "Creator": "🎥",
    "Rückerstattung": "💰",
}

TICKET_ROLE_MAP = {
    "Support": [1500395893051097088, 1500465606154256628],
    "Highteam": [1500465606154256628],
    "Unterstützer": [1500393171019108403, 1500393170070933636],
    "Teambewerbung": [
        1500393178359140362,
        1500393179122241546,
        1500393173803995269,
        1500393173158199416,
        1500393171019108403,
        1500393170070933636,
    ],
    "Fraktions": [
        1500395498568417310,
        1500395044178366474,
        1500393173803995269,
        1500393173158199416,
    ],
    "Creator": [
        1500393170070933636,
        1500393171019108403,
        1500393173158199416,
        1500393173803995269,
    ],
    "Rückerstattung": [
        1500393170070933636,
        1500393171019108403,
        1500393173158199416,
    ],
}


def get_ticket_type_from_channel(channel: discord.TextChannel):
    if channel.category_id is None:
        return "Support"

    for ticket_type, category_id in CATEGORY_MAP.items():
        if channel.category_id == category_id:
            return ticket_type

    return "Support"


def get_allowed_role_ids_from_channel(channel: discord.TextChannel):
    ticket_type = get_ticket_type_from_channel(channel)
    return TICKET_ROLE_MAP.get(ticket_type, [SUPPORT_ROLE_ID])


class DeleteTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Ticket löschen",
        emoji="🗑️",
        style=discord.ButtonStyle.danger,
        custom_id="delete_ticket_button"
    )
    async def delete_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        guild = interaction.guild
        channel = interaction.channel

        allowed_role_ids = get_allowed_role_ids_from_channel(channel)

        allowed_roles = [
            guild.get_role(role_id)
            for role_id in allowed_role_ids
            if guild.get_role(role_id)
        ]

        is_allowed = any(role in interaction.user.roles for role in allowed_roles)

        if not is_allowed and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message(
                "Du darfst dieses Ticket nicht löschen.",
                ephemeral=True
            )

        await interaction.response.send_message(
            "Ticket wird gelöscht...",
            ephemeral=True
        )

        await channel.delete()


class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Ticket schließen",
        emoji="🔒",
        style=discord.ButtonStyle.red,
        custom_id="close_ticket_button"
    )
    async def close_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        guild = interaction.guild
        channel = interaction.channel

        allowed_role_ids = get_allowed_role_ids_from_channel(channel)

        allowed_roles = [
            guild.get_role(role_id)
            for role_id in allowed_role_ids
            if guild.get_role(role_id)
        ]

        is_team = any(role in interaction.user.roles for role in allowed_roles)

        if not is_team and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message(
                "Nur berechtigte Teamrollen können dieses Ticket schließen.",
                ephemeral=True
            )

        if not channel.name.startswith("closed-"):
            await channel.edit(name=f"closed-{channel.name}")

        for role in allowed_roles:
            await channel.set_permissions(
                role,
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True,
            )

        embed = discord.Embed(
            title="🔒 Ticket geschlossen",
            description=(
                f"Das Ticket wurde von {interaction.user.mention} geschlossen.\n\n"
                "Berechtigte Teamrollen können das Ticket jetzt löschen."
            ),
            color=discord.Color.red()
        )

        await interaction.response.send_message(
            embed=embed,
            view=DeleteTicketView()
        )


class TicketModal(discord.ui.Modal):
    def __init__(self, ticket_type: str):
        super().__init__(title=f"{ticket_type} Ticket")
        self.ticket_type = ticket_type

        self.note = discord.ui.TextInput(
            label="Notiz / Anliegen",
            placeholder="Beschreibe dein Anliegen...",
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=1000
        )

        self.add_item(self.note)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user
        ticket_type = self.ticket_type

        category_id = CATEGORY_MAP.get(ticket_type)
        category = discord.utils.get(guild.categories, id=category_id)

        if category is None:
            return await interaction.response.send_message(
                "Kategorie nicht gefunden. Prüf die Kategorie-ID.",
                ephemeral=True
            )

        allowed_role_ids = TICKET_ROLE_MAP.get(ticket_type, [SUPPORT_ROLE_ID])

        allowed_roles = [
            guild.get_role(role_id)
            for role_id in allowed_role_ids
            if guild.get_role(role_id)
        ]

        if not allowed_roles:
            return await interaction.response.send_message(
                "Keine gültige Rolle für dieses Ticket gefunden.",
                ephemeral=True
            )

        emoji = EMOJI_MAP.get(ticket_type, "🎫")
        ticket_name = f"{emoji}-{user.name}".lower().replace(" ", "-")

        for channel in guild.text_channels:
            if channel.name == ticket_name or channel.name == f"closed-{ticket_name}":
                return await interaction.response.send_message(
                    f"Du hast bereits ein Ticket: {channel.mention}",
                    ephemeral=True
                )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                read_message_history=True
            )
        }

        for role in allowed_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True
            )

        channel = await guild.create_text_channel(
            name=ticket_name,
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(
            title=f"🎫 {ticket_type} Ticket",
            description=(
                f"{user.mention}, willkommen in deinem Ticket.\n\n"
                f"**Anliegen:**\n```{self.note.value}```\n\n"
                "Ein Teammitglied wird sich bald melden."
            ),
            color=discord.Color.dark_blue()
        )

        embed.set_footer(text="Ticket-System")

        ping_roles = allowed_roles[:2]
        ping_text = " ".join(role.mention for role in ping_roles)

        await channel.send(
            content=f"{user.mention} {ping_text}",
            embed=embed,
            view=CloseTicketView()
        )

        await interaction.response.send_message(
            f"Dein **{ticket_type}** Ticket wurde erstellt: {channel.mention}",
            ephemeral=True
        )


class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Support",
                emoji="🛠️",
                description="Wenn du ein Anliegen hast"
            ),
            discord.SelectOption(
                label="Highteam",
                emoji="📍",
                description="Wenn du ein Anliegen ans Highteam hast"
            ),
            discord.SelectOption(
                label="Unterstützer",
                emoji="💸",
                description="Falls du dir etwas kaufen möchtest"
            ),
            discord.SelectOption(
                label="Teambewerbung",
                emoji="🗒️",
                description="Wenn du dich im Team bewerben willst"
            ),
            discord.SelectOption(
                label="Fraktions",
                emoji="🏬",
                description="Wenn du ein Fraktions-Anliegen hast"
            ),
            discord.SelectOption(
                label="Creator",
                emoji="🎥",
                description="Wenn du ein Creator-Anliegen hast"
            ),
            discord.SelectOption(
                label="Rückerstattung",
                emoji="💰",
                description="Wenn du eine Rückerstattung beantragen willst"
            ),
        ]

        super().__init__(
            placeholder="Wähle eine Kategorie aus...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="ticket_select_menu"
        )

    async def callback(self, interaction: discord.Interaction):
        ticket_type = self.values[0]
        await interaction.response.send_modal(TicketModal(ticket_type))


class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())


@bot.tree.command(
    name="stratusticket",
    description="Sendet das Ticket-System",
    guild=discord.Object(id=GUILD_ID)
)
async def stratusticket(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        return await interaction.response.send_message(
            "Du brauchst Administrator-Rechte.",
            ephemeral=True
        )

    channel = interaction.client.get_channel(TICKETCHANNEL_ID)

    if channel is None:
        try:
            channel = await interaction.client.fetch_channel(TICKETCHANNEL_ID)
        except Exception:
            return await interaction.response.send_message(
                "Ticket-Channel nicht gefunden. ID prüfen.",
                ephemeral=True
            )

    embed = discord.Embed(
        title="🎫 Ticket-Erstellen",
        description=(
            "Willkommen im Support Bereich von Stratus Roleplay. \n\n"
            "**Bitte wähle einen der Gründe im Dropdown-Menü aus."
            "Sobald du ein Ticket eröffnet hast, kannst du eine kurze Notiz hinzufügen.**\nㅤ"
        ),
        color=0xfdb5fd
    )

    embed.set_thumbnail(
        url="https://cdn.discordapp.com/attachments/1500461574471815168/1500705126430670898/5a4553aa-12ca-4f65-bff6-e7c4efa8b1f0.png?ex=69f9680f&is=69f8168f&hm=504b44361136ecc232bd45043e9c70be2c591b426e5064c1a67b8ce819b2065b&"
    )

    embed.set_image(
        url="https://cdn.discordapp.com/attachments/1500405186860941312/1500427138812346449/standard_1.gif?ex=69f8652a&is=69f713aa&hm=9a71f19fc3873bfdb264ddefc8068738a4f4db2db9f6ff3c6b7f215528cb582e&"
    )

    embed.set_footer(text="Stratus Roleplay")

    async for message in channel.history(limit=20):
        if message.author == interaction.client.user:
            if message.embeds and message.embeds[0].title == "🎫 Ticket-Erstellen":
                await message.delete()

    await channel.send(embed=embed, view=TicketView())

    await interaction.response.send_message(
        f"Ticket-System wurde in {channel.mention} gesendet.",
        ephemeral=True
    )

#<--------------------------------------------------------------------------------------------------------------------->

BOOST_CHANNEL_ID = 1500405365085311048


@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    if before.premium_since is None and after.premium_since is not None:

        channel = bot.get_channel(BOOST_CHANNEL_ID)

        if channel is None:
            print("Boost Channel nicht gefunden")
            return

        embed = discord.Embed(
            title="🚀 Server Boost!",
            description=(
                f"> {after.mention} hat den Server geboostet!\n\n"
                "> Danke für deinen Support ❤️"
            ),
            color=discord.Color.pink()
        )

        embed.set_thumbnail(url=after.display_avatar.url)
        embed.set_footer(text="Stratus Roleplay")

        await channel.send(embed=embed)

#<--------------------------------------------------------------------------------------------------------------------->

MEMBER_COUNT_CHANNEL_ID = 1500404801798672564


async def update_member_count(guild):
    channel = guild.get_channel(MEMBER_COUNT_CHANNEL_ID)

    if channel is None:
        print("Channel nicht gefunden")
        return

    count = guild.member_count

    try:
        await channel.edit(name=f"👥・Mitglieder: {count}")
    except Exception as e:
        print("Fehler beim Channel Update:", e)


@bot.event
async def on_member_join(member: discord.Member):
    await update_member_count(member.guild)

    role = member.guild.get_role(1500395937866977320)
    print("Rolle:", role)

    if role:
        try:
            await member.add_roles(role, reason="Auto-Rolle beim Join")
            print(f"✅ Rolle gegeben: {role.name}")
        except Exception as e:
            print(f"❌ Fehler beim Rollen geben: {e}")

    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    print("Welcome Channel:", channel)

    if channel is None:
        return

    embed = discord.Embed(
        description=(
            "### `👋` Hey \n\n"
            f"> ### **{member.mention} Willkommen auf Stratus Roleplay**\n \n"
            f"──────────────────────────────────────────────────\n\n"
            f"> **Erste Schritte**\n"
            f"> `🚨` **Lies unsere DC Regeln:** <#{DISCORD_RULES_ID}>\n"
            f"> `📘` **IC Regelwerk:** <#{IC_RULES_CHANNEL_ID}>\n"
            f"> `🎉` **Ankündigungen:** <#{ANKUENDIGUNG_CHANNEL_ID}>\n"
            f"> `📰` **Changelog:** <#{CHANGELOG_CHANNEL_ID}>\n\n"
            f"──────────────────────────────────────────────────\n\n"
            f"> `🔘` Benutzer: {member}\n"
            f"> `👥` Du bist das **{member.guild.member_count}. Mitglied**\n"
            f"> `📅` Beigetreten: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        ),
        color=discord.Color.pink()
    )

    embed.set_footer(text="Stratus Roleplay")
    embed.set_image(
        url="https://cdn.discordapp.com/attachments/1500405186860941312/1500427138812346449/standard_1.gif?ex=69f8652a&is=69f713aa&hm=9a71f19fc3873bfdb264ddefc8068738a4f4db2db9f6ff3c6b7f215528cb582e&"
    )

    await channel.send(embed=embed)


@bot.event
async def on_member_remove(member: discord.Member):
    await update_member_count(member.guild)


@bot.command()
async def testjoin(ctx):
    await on_member_join(ctx.author)


@bot.event
async def on_ready():
    bot.add_view(TicketView())
    bot.add_view(CloseTicketView())
    bot.add_view(DeleteTicketView())
    bot.add_view(VerifyView())

    guild_obj = discord.Object(id=GUILD_ID)
    guild = bot.get_guild(GUILD_ID)

    if guild:
        await update_member_count(guild)

    try:
        synced = await bot.tree.sync(guild=guild_obj)
        print(f"{len(synced)} Commands synchronisiert.")
    except Exception as e:
        print(f"Fehler beim Sync: {e}")

    print(f"Eingeloggt als {bot.user}")

#<--------------------------------------------------------------------------------------------------------------------->

@bot.tree.command(
    name="sponsorliste",
    description="Sendet die Sponsorenliste",
    guild=discord.Object(id=GUILD_ID)
)
async def sponsorliste(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        return await interaction.response.send_message(
            "Du brauchst Administrator-Rechte.",
            ephemeral=True
        )

    channel = interaction.client.get_channel(1500883674483261550)

    if channel is None:
        try:
            channel = await interaction.client.fetch_channel(1500883674483261550)
        except Exception:
            return await interaction.response.send_message(
                "Sponsor-Channel nicht gefunden. ID prüfen.",
                ephemeral=True
            )

    embed = discord.Embed(
        title="Sponsorliste",
        description=(
            "> Mein Papa = 200€,\n"
        ),
        color=0xfdb5fd
    )
    embed.set_image(url="https://cdn.discordapp.com/attachments/1500405186860941312/1500427138812346449/standard_1.gif?ex=69f8652a&is=69f713aa&hm=9a71f19fc3873bfdb264ddefc8068738a4f4db2db9f6ff3c6b7f215528cb582e&")
    embed.set_footer(text=f"Stratus Roleplay | {datetime.now().strftime('%d.%m.%Y %H:%M')}")

    async for message in channel.history(limit=20):
        if message.author == interaction.client.user:
            if message.embeds and message.embeds[0].title == "Discord Regelwerk":
                await message.delete()

    await channel.send(embed=embed)

    await interaction.response.send_message(
        f"Regelwerk wurde in {channel.mention} gesendet.",
        ephemeral=True
    )

#<--------------------------------------------------------------------------------------------------------------------->

VERIFY_ROLE_ID = 1500395938676477982
RULES_CHANNEL_ID = 1500405270747021382


class VerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Verifizieren",
        emoji="✅",
        style=discord.ButtonStyle.success,
        custom_id="verify_button"
    )
    async def verify_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        role = interaction.guild.get_role(VERIFY_ROLE_ID)

        if role is None:
            return await interaction.response.send_message(
                "Verifizierungsrolle wurde nicht gefunden.",
                ephemeral=True
            )

        if role in interaction.user.roles:
            return await interaction.response.send_message(
                "Du bist bereits verifiziert.",
                ephemeral=True
            )

        await interaction.user.add_roles(role, reason="Verifizierung über Regelwerk")

        await interaction.response.send_message(
            "Du wurdest erfolgreich verifiziert.",
            ephemeral=True
        )


@bot.tree.command(
    name="regelwerk",
    description="Sendet das Discord-Regelwerk mit Verifizierung",
    guild=discord.Object(id=GUILD_ID)
)
async def regelwerk(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        return await interaction.response.send_message(
            "Du brauchst Administrator-Rechte.",
            ephemeral=True
        )

    channel = interaction.client.get_channel(RULES_CHANNEL_ID)

    if channel is None:
        try:
            channel = await interaction.client.fetch_channel(RULES_CHANNEL_ID)
        except Exception:
            return await interaction.response.send_message(
                "Regelwerk-Channel nicht gefunden. ID prüfen.",
                ephemeral=True
            )

    embed = discord.Embed(
        title="Discord Verhaltenskodex",
        description=(
            "> Hallo miteinander,\n"
            "> Durch das Betreten unseres Discord Servers stimmst du automatisch den Richtlinien zu. "
            "> Diese sind eine Erweiterung der offiziellen Discord-Nutzungsbedingungen und Community Standards.\n\n"

            "━━━━━━━━━━━  **GrundPrinzip**  ━━━━━━━━━━━\n\n"
            "> ・ **Höflichkeit und Respekt:** Wenn wir gemeinsam freundlich zueinander sind, erreichen wir mehr als manch anderer.\n"
            "> ・ **Befolgen von Anweisungen vom Team:** Wenn man von jemandem mit der ST | Team oder ST | Highteam Rolle aufgefordert wird, "
            "hat man den Aufforderungen nachzugehen.\n"
            "> ・ **Werbeverbot:** Werbung für Casino oder andere Discord-Communitys ist streng untersagt und wird mit einem permanenten Ban geahndet.\n\n"
            "> ・ **Rechtliche Inhalte:** Illegale Inhalte jeglicher Art werden mit einem Ban geahndet.\n"
            "> ・ **Keine NSFW/NSFL-Content:** Wird je nach Art des Verstoßes mit einem Ban oder Timeout geahndet.\n"
            "> ・ **Keine Diskriminierung:** Rassismus, Sexismus oder Hassbotschaften sind absolut tabu und werden mit einem PCMA bestraft.\n"
            "> ・ **Meta-Gaming:** Spielfehler oder Reden im Discord wird mit einem Admin Jail bestraft.\n\n"

            "━━━━━━━━  **Namensgebung & Profilgestaltung**  ━━━━━━━━\n\n"
            "> ・ **Angemessene Nicknames:** Keine Beleidigungen oder rassistischen Namensgebungen.\n"
            "> ・ **Profilbilder:** Keine verstörenden oder NSFW-Bilder.\n"

            "━━━━━━━━  **Verhalten in Text & Sprachkanälen**  ━━━━━━━━\n"
            "> ・ **Support-Anfragen:** Nur über Tickets oder vorgesehene Kanäle.\n"
            "> ・ **Mentions:** Teammitglieder nur bei dringenden Situationen markieren.\n"
            "> ・ **Korrekte Nutzung der Kanäle:** Kanalbeschreibungen beachten.\n"
            "> ・ **Kein Spam:** Wird mit Timeout bestraft.\n\n"

            "━━━━━━━━━━━  **Sprachchat Regeln**  ━━━━━━━━━━━\n\n"
            "> ・ **Kein Stören:** Störende Geräusche vermeiden.\n"
            "> ・ **Soundboard & Voice Changer:** Verboten.\n"
            "> ・ **Kein Channel-Hopping:** Wird mit Timeout bestraft.\n"
            "> ・ **Aufnahmen nicht gestattet:** Ohne Erlaubnis verboten.\n"
            "> ・ **Hintergrundgeräusche minimieren:** Möglichst ruhig bleiben.\n\n"

            "━━━━━━━━━━  **Datenschutz & Sicherheit**  ━━━━━━━━━━\n\n"
            "> ・ **Spoffing:** Verboten und wird bestraft.\n"
            "> ・ **Keine Bots:** Automatisierte Accounts werden entfernt.\n"
            "> ・ **Keine schädlichen Links:** Werden an Discord gemeldet.\n\n"

            "━━━━━━━━━━━  **Rechte des Teams**  ━━━━━━━━━━━\n\n"
            "> ・ Das Serverteam darf auch ohne direkten Regelverstoß Maßnahmen ergreifen.\n"
            ">    Regeln können jederzeit geändert werden.\n\n"

            "> Viel Spaß auf Stratus Roleplay <3\n\n"
            "> Mit freundlichen Grüßen\n"
            "> Das Stratus Serverteam!"
        ),
        color=0xfdb5fd
    )
    embed.set_image(url="https://cdn.discordapp.com/attachments/1500405186860941312/1500427138812346449/standard_1.gif?ex=69f8652a&is=69f713aa&hm=9a71f19fc3873bfdb264ddefc8068738a4f4db2db9f6ff3c6b7f215528cb582e&")
    embed.set_footer(text=f"Stratus Roleplay | {datetime.now().strftime('%d.%m.%Y %H:%M')}")

    async for message in channel.history(limit=20):
        if message.author == interaction.client.user:
            if message.embeds and message.embeds[0].title == "Discord Regelwerk":
                await message.delete()

    await channel.send(embed=embed, view=VerifyView())

    await interaction.response.send_message(
        f"Regelwerk wurde in {channel.mention} gesendet.",
        ephemeral=True
    )

#<--------------------------------------------------------------------------------------------------------------------->

bot.run(token, log_handler=handler, log_level=logging.DEBUG)