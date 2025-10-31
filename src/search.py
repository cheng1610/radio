import discord
from youtubesearchpython.__future__ import VideosSearch
from pytubefix import YouTube
from pytubefix.cli import on_progress
from typing import Optional
from .music_queue import response
from .utils import transform

async def __youtube_search(query: str) -> str:
    videosSearch = VideosSearch(query, limit = 2)
    res = await videosSearch.next()
    url = res.get('result')[0]['link']
    return url

async def responses(
        url: Optional[str] = None,
        query: Optional[str] = None,
        message: discord.InteractionMessage = None,
        player: discord.User = None
    ) -> response:

    if not url:
        url = await __youtube_search(query)

    try:
        yt = YouTube(url, on_progress_callback=on_progress)
        source = yt.streams.get_audio_only().url

        res = response(
                source=source,
                title=yt.title,
                thumbnail=yt.thumbnail_url,
                query=query,
                duration=transform(yt.length),
                url=url,
                message=message,
                player=player
            )
        
    except Exception as error:
        return error
    
    return res