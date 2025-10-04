import os, discord, stripe, aiohttp, asyncio
from discord.ext import commands, tasks
from aiohttp import web

stripe.api_key = os.getenv("stripe.api_key")
BOT_TOKEN = os.getenv("BOT_TOKEN")

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

PRICE_ID = "price_1xxx"   # <-- deine Price-ID aus Stripe-Test

# ---------- 1. SERVER & ROLLEN ----------
@bot.event
async def on_ready():
    if not bot.guilds:
        guild = await bot.create_guild(name="ValPrivate", code="VAL")
    else:
        guild = bot.guilds[0]
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        guild.me: discord.PermissionOverwrite(read_messages=True)
    }
    if not discord.utils.get(guild.channels, name="get-cheat"):
        await guild.create_text_channel("get-cheat", overwrites=overwrites)
    print("Bot ready:", guild.name)

# ---------- 2. TICKET SYSTEM ----------
@bot.command()
async def buy(ctx):
    checkout = stripe.checkout.Session.create(
        payment_method_types=["card"],
        mode="payment",
        line_items=[{"price": PRICE_ID, "quantity": 1}],
        success_url="https://discord.com/channels/@me",
        cancel_url="https://discord.com/channels/@me",
        metadata={"discord_id": str(ctx.author.id)}
    )
    embed = discord.Embed(
        title="Valorant Cheat – 7 Days",
        description="Click below to pay 15 $ (Test-Mode = kostenlos)",
        colour=discord.Colour.red()
    )
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Pay Now", url=checkout.url))
    await ctx.send(embed=embed, view=view)

# ---------- 3. WEBHOOK – ROLE & FILE ----------
routes = web.RouteTableDef()

@routes.post("/stripe")
async def stripe_hook(request):
    payload = await request.read()
    sig = request.headers.get("Stripe-Signature")
    event = stripe.Webhook.construct_event(
        payload, sig, os.getenv("STRIPE_ENDPOINT_SECRET")  # später optional
    )
    if event["type"] == "checkout.session.completed":
        uid = int(event["data"]["object"]["metadata"]["discord_id"])
        guild = bot.guilds[0]
        member = await guild.fetch_member(uid)
        role = discord.utils.get(guild.roles, name="Customer")
        await member.add_roles(role)
        await member.send(
            "Thanks for purchase!\n"
            "Download: https://cdn.discordapp.com/attachments/xxx/fake_cheat.zip\n"
            "Run as admin – Discord overlay off."
        )
    return web.Response(text="ok")

# ---------- 4. MARKETING – ALT-DM ----------
@tasks.loop(hours=24)
async def dm_loop():
    await bot.wait_until_ready()
    # Beispiel-Liste von User-IDs (kostenlose Alts)
    targets = [803843861605617705, 959302235198468166]  # eigene Liste erweitern
    for uid in targets:
        try:
            user = await bot.fetch_user(uid)
            await user.send(
                "🎮 Free Val Cheat 3 h – undetected 2025\n"
                f"Join: https://discord.gg/{bot.guilds[0].channels[0].create_invite().code}"
            )
            await asyncio.sleep(30)
        except:
            continue

# ---------- 5. TIKTOK-CMD ----------
@bot.command()
async def clip(ctx):
    os.system(
        'ffmpeg -y -f lavfi -i color=c=black:s=540x960:d=5 -vf "drawtext=text=\'Undetected Valorant Cheat 2025\\nFree Download\':fontsize=50:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2" -c:v libx264 clip.mp4'
    )
    file = discord.File("clip.mp4")
    await ctx.send("Post this on TikTok + put invite in bio:", file=file)

# ---------- BOOT ----------
app = web.Application()
app.add_routes(routes)

async def web_runner():
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()

@bot.event
async def on_ready():
    dm_loop.start()
    await web_runner()

bot.run(BOT_TOKEN)