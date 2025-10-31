import discord
import os 
import asyncio
import re
import datetime
from datetime import datetime, UTC
from dotenv import load_dotenv
from src.music_queue import Queue
from src.views import Views, PlayViews
from src.search import responses
from src.music_clients import Clients, client
from typing import Optional

load_dotenv()

_FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 
    'options': '-vn'
}
INTENTS = discord.Intents.all() 

bot = discord.Bot(intents=INTENTS)

Client = Clients()
queue = Queue()

@bot.event
async def on_ready():
    print(f"✅ {bot.user} is ready and online!")
    print("⏳ Syncing slash commands...")

    await bot.sync_commands()
    for cmd in bot.application_commands:
        print(f"✅ Synced commands: {cmd}")

@bot.slash_command(name="play", description="play music")
async def play(
    ctx: discord.ApplicationContext, 
    query:str
    ):

    await ctx.interaction.response.defer()

    if ctx.author.voice:  
        if ctx.bot.voice_clients:
            if ctx.author.voice.channel != ctx.me.voice.channel:
                return await ctx.respond(f"i have already in vc channel!", ephemeral=True)

        else:
            try:
                print('waiting to connect...')
                vc = await ctx.author.voice.channel.connect()  
                print("connect!")
                await ctx.interaction.followup.send('joined!')

            except Exception as e:
                print(e)
                return await ctx.respond(f"error message: `{e}`")
            
    if not ctx.author.voice:
        return await ctx.respond("you should join a voice channel first！")
    
    if not ctx.bot.voice_clients:
        return await ctx.respond("you should join a voice channel first！")
    
    message = await ctx.interaction.followup.send('the song added to queue!')

    pattern = re.compile(
        r'^(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/)[\w\-]{11}(&\S*)?$'
    )

    if pattern.match(query):
        res = await responses(url=query, message=message, player=ctx.author)
    else:
        res = await responses(query=query, message=message, player=ctx.author)

    queue.put(res)

    if isinstance(res, Exception):
        return await ctx.respond(f"error message : `{res}`")
    
    if not Client.get(ctx.guild.id):
        Client.add(
            ctx.guild.id,
            client(
                vc=vc,
                queue=queue
            )
        )

    return await start_music(ctx, Client.get(ctx.guild.id).vc)
    

async def start_music(
        ctx : discord.ApplicationContext,
        vc : discord.VoiceClient,
    ):

    assert vc, "no vc, please retry"

    if not vc.is_playing():

        current = queue.current()
        message = current.message

        player = discord.FFmpegPCMAudio(
            current.source,
            **_FFMPEG_OPTIONS
        )
    
        vc.play(
            player, 
            after=lambda e : asyncio.run_coroutine_threadsafe(
                    after_playing(e if e else None, vc, ctx),
                    bot.loop
                )
            )

        embed = music_embed(current)
        await message.reply(f"now playing **{current.title}**")
        return await ctx.send(embed=embed, view=Views(False))

async def play_next(
        vc: discord.VoiceClient, 
        ctx: discord.ApplicationContext
    ):

    current = queue.current()
    message = current.message

    player = discord.FFmpegPCMAudio(
        current.source,
        **_FFMPEG_OPTIONS
    )

    vc.play(
        player, 
        after=lambda e : asyncio.run_coroutine_threadsafe(
                after_playing(e if e else None, vc, ctx),
                bot.loop
            )
        )
    
    embed = music_embed(current)

    await message.reply(f"now playing **{current.title}**")
    return await ctx.send(embed=embed, view=Views(vc.is_paused()))

async def after_playing(
        error : Optional[Exception], 
        vc : discord.VoiceClient, 
        ctx : discord.ApplicationContext,
    ):

    queue.pop()

    if error:
        await ctx.send(f'oops there is an error: `{error}`')

    if not queue.size:
        await ctx.send(f'there is no any item in queue')

    if queue.skip():
        bot.loop.create_task(play_next(vc, ctx))

    if not vc.is_playing() and not queue.skip():
        await asyncio.sleep(60)
        if not queue.skip() and not vc.is_playing():
            await ctx.send('good bye!')
            await vc.disconnect()

def music_embed(current) -> discord.Embed:
    embed = discord.Embed(
            title=current.title,
            thumbnail=current.thumbnail,
            url=current.url
        )
    
    embed.add_field(
            name=f"<:audiolines:1432287502978252923>  `[{current.duration}]`",
            value=''
        )   
    
    return embed

@bot.slash_command(name="pause", description="pause the audio playing")
async def pause(ctx: discord.ApplicationContext): 
    vc = Client.get(ctx.guild.id).vc

    if vc:
        if not vc.is_paused():
            vc.pause()
            return await ctx.respond('paused the audio')
        
        return await ctx.respond('audio was paused')
    return await ctx.respond('please try again',ephemeral=True)

@bot.slash_command(name="resume", description="resumes the audio playing")
async def resume(ctx: discord.ApplicationContext):
    vc = Client.get(ctx.guild.id).vc

    if vc:
        if vc.is_paused():
            vc.resume()
            return await ctx.respond('resumed the audio')
        
        return await ctx.respond('audio was resumed')
    return await ctx.respond('please try again',ephemeral=True)

@bot.slash_command(name="skip", description="skip music")
async def skip(ctx: discord.ApplicationContext):
    vc = Client.get(ctx.guild.id).vc

    if vc and queue.size>1:
        await ctx.respond('skiped!',ephemeral=True)
        vc.stop()

    else:
        return await ctx.respond('Please try again!',ephemeral=True) 

@bot.slash_command(name="playlist", description="show playlist")
async def playlist(ctx: discord.ApplicationContext):
    size = queue.size
    icon = ctx.author.display_avatar.url

    client = Client.get(ctx.guild.id)
    client.current_page = 0

    per_page = 10
    pages = (size + per_page - 1) // per_page

    embed = discord.Embed(
            title='PlayList',
            description=f"There {"are" if size>1 else "is"} `{size}` {"songs" if size>1 else "songs"} in the playlist",
            color=discord.Color.blurple(),
            timestamp=datetime.now(UTC)
        )

    if size:
        for i, v in enumerate(queue.items):
            embed.add_field(
                    name=f"{i+1}. {v.title} `[{v.duration}]`",
                    value='',
                    inline=False
                )
            
            if i+1==11:
                break
    
    else:
        embed.description = "No songs in queue."

    embed.set_footer(
            text='result by',
            icon_url=icon
        )
    
    page = client.current_page
    offsets = [-2, -1, 1, 2]
    checks = [0 <= page + o < pages for o in offsets]
            
    await ctx.respond(
        embed=embed, 
        view=PlayViews(
            *checks
        )
    )
  
@bot.event
async def on_interaction(interaction: discord.Interaction):
    
    client = Client.get(interaction.guild.id)
     
    vc = getattr(client, "vc", None)

    if queue.size:
        player_id = queue.current().player.id

    if interaction.data and vc:
        custom_id = interaction.data.get('custom_id')

        if player_id!=interaction.user.id:
            await interaction.response.defer(invisible=True)
            return await interaction.followup.send("you cant do it!", ephemeral=True)

        if custom_id in {"pause", "resume", "skipforward"}:
                
            if custom_id == "pause":
                    vc.pause()
                    pause= True

            elif custom_id == "resume":
                    vc.resume()
                    pause = False
               
            elif custom_id == "skipforward":
                    if queue.size>1:  
                        try:
                            vc.stop()
                        except:
                            await interaction.followup.send("Please try it again!", ephemeral=True)

                        pause = False
                    else:  
                        pause = False
                        await interaction.respond("Please try it again!", ephemeral=True)

            try:
                await interaction.response.edit_message(view=Views(pause))

            except discord.errors.InteractionResponded:
                await interaction.followup.edit_message(
                    message_id=interaction.message.id,
                    view=Views(pause)
                )

            
        if custom_id=='listmusic':
            icon = interaction.user.display_avatar.url
            client.current_page = 0

            size = queue.size
            items_per_page = 10
            pages = (size + items_per_page - 1) // items_per_page

            embed = discord.Embed(
                        title='PlayList',
                        description=f"There {"are" if size>1 else "is"} `{size}` {"items" if size>1 else "item"} in the playlist",
                        timestamp=datetime.now(UTC),
                        color=discord.Color.blurple(),
                    )

            if size:
                for i, v in enumerate(queue.items):
                    embed.add_field(
                            name=f"{i+1}. {v.title} `[{v.duration}]`",
                            value='',
                            inline=False
                        )
                        
                    if i+1==11:
                        break

            else:
                embed.description = "No songs in queue."

            embed.set_footer(
                        text='result by',
                        icon_url=icon
                    )
            
            page = client.current_page
            offsets = [-2, -1, 1, 2]
            checks = [0 <= page + o < pages for o in offsets]

            await interaction.respond(
                embed=embed, 
                view=PlayViews(
                    *checks
                )
            )

        if custom_id in {"last", "back", "next", "later"}:
            icon = interaction.user.display_avatar.url
            size = queue.size
            per_page = 10
            pages = (size + per_page - 1) // per_page

            if custom_id == "last":
                client.current_page -= 2 

            elif custom_id == "back" and client.current_page > 0:
                client.current_page -= 1

            elif custom_id == "next" and client.current_page < pages - 1:
                client.current_page += 1

            elif custom_id == "later":
                client.current_page += 2

            start = client.current_page * per_page
            end = start + per_page
            songs = queue.items[start:end]

            embed = discord.Embed(
                title="PlayList",
                description=f"There are `{size}` songs in the playlist",
                color=discord.Color.blurple(),
                timestamp=datetime.now(UTC)
            )

            embed.set_footer(
            text='result by',
            icon_url=icon
            )

            if songs:
                for i, v in enumerate(songs, start=start + 1):
                    embed.add_field(
                        name=f"{i}. {v.title}",
                        value=f"`[{v.duration}]`",
                        inline=False
                    )
            else:
                embed.description = "No songs in queue."

            page = client.current_page
            offsets = [-2, -1, 1, 2]
            checks = [0 <= page + o < pages for o in offsets]

            await interaction.response.edit_message(
                embed=embed,
                view=PlayViews(
                        *checks
                    )
            )

    await bot.process_application_commands(interaction)


if __name__=="__main__":
    bot.run(os.getenv('TOKEN'))