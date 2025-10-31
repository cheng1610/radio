import discord
from dataclasses import dataclass
from typing import List

@dataclass
class response:
    source: discord.FFmpegPCMAudio
    title: str
    thumbnail: str
    query: str
    duration: str
    url:str
    message: discord.InteractionMessage
    player: discord.User

class Queue:
    def __init__(self):
        self.items: List[response] = []
        
    def put(self, item : response) -> None:
        self.items.append(item)

    def current(self):
        if not self.items:
            return None
        return self.items[0]

    def pop(self):
        self.items.pop(0)
    
    def skip(self) -> bool:
        if not self.items:
            return None
        return self.items.index(self.current())+1 < len(self.items)

    @property
    def size(self):
        return len(self.items)