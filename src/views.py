import discord
import discord.ui as ui

class Views(discord.ui.View):

    def __init__(self, pause: bool):

        super().__init__(
                ui.Button(
                        style= discord.ButtonStyle.gray if not pause else discord.ButtonStyle.red,
                        emoji= "<:pause:1432302054004752386>" if not pause else "<:play:1313024253376987197>",
                        custom_id= "pause" if not pause else "resume"
                    ),
                ui.Button(
                        style= discord.ButtonStyle.gray ,
                        emoji= "<:skipforward:1432276104798011483>",
                        custom_id= "skipforward"
                    ),
                ui.Button(
                        style= discord.ButtonStyle.gray ,
                        emoji= "<:listmusic:1432301655868571658>",
                        custom_id= "listmusic"
                    )
            )
        
class PlayViews(discord.ui.View):
       
       def __init__(self, last: bool, back: bool ,next: bool, later: bool):

        super().__init__(
                ui.Button(
                        style= discord.ButtonStyle.gray ,
                        emoji= "<:last:1313781904230584360>",
                        custom_id= "last",
                        disabled=False if last else True
                    ),
                ui.Button(
                        style= discord.ButtonStyle.gray ,
                        emoji= "<:back:1313781923788750959>",
                        custom_id= "back",
                        disabled=False if back else True
                    ),
                ui.Button(
                        style= discord.ButtonStyle.gray ,
                        emoji= "<:next:1313781942575038545>",
                        custom_id= "next",
                        disabled=False if next else True
                    ),
                ui.Button(
                        style= discord.ButtonStyle.gray ,
                        emoji= "<:later:1313781888313462794>",
                        custom_id= "later",
                        disabled=False if later else True
                    )
            )