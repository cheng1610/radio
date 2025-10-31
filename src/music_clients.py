import discord
from .music_queue import Queue
from typing import Dict
from dataclasses import dataclass

@dataclass
class client:
    vc: discord.VoiceClient
    current_page: int = None
    queue: Queue = None

class Clients:
    def __init__(self):
        self.clients : Dict[int, client] = {}

    def add(self, id: int, client: client):
        self.clients[id] = client

    def remove(self, id: int):
        self.clients.pop(id)

    def get(self, id: int):
        return self.clients.get(id)