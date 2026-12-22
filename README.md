# TextRPG

A Python toolkit for building a multiplayer cyberpunk text adventure. Design a city in the map editor, populate it with characters and quests, then use the Discord engine to explore it with a party.

## A first district

Start with a rooftop market, a lift station and a repair shop. Give a courier a missing shipment and put a damaged delivery drone at the station. This small map gives you a way to check movement, dialogue and quest progression before expanding the world.

| Task | Tool |
| --- | --- |
| Draw rooms and save a JSON map | [Map editor](Game_Tools/map_builder_2.py) |
| Create characters and dialogue | [NPC manager](Game_Tools/npc_manager.py) |
| Design items, enemies and abilities | [Items](Game_Tools/Item_table_builder.py), [bestiary](Game_Tools/build_beastiary.py), [skills](Game_Tools/skill_table_builder.py) |
| Build objectives | [Quest editor](Game_Tools/quest_machine.py) |
| Run the multiplayer game | [Discord engine](Game_Tools/game_engine.py) |

## Local setup

Use Python with Tk support. From the repository root in PowerShell, run the tools from the same directory so their relative data paths agree.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd Game_Tools
python map_builder_2.py
```

Save your map before using the other editors. Keep the map name consistent across tools. The engine derives database paths from the map filename, including `skill_db/<map>_skills.db` and `quests/<map>_quests.db`. Use a fresh test world and back up your databases before applying bulk edits.

## Services and local data

Create a local `.env` in `Game_Tools` only for the features you plan to run.

- `DISCORD_BOT_TOKEN` connects the game engine to a Discord bot. Enable the message content intent and test in a private server. Run `python game_engine.py`, select the map and try `!help`.
- `OPENAI_API_KEY` supports generated descriptions and dialogue. Some editors initialize the client at startup. Generation may send world data to an external service and incur charges. Check compatibility before running large batches.

This is a development toolkit. The repository excludes playable world data, player saves, credentials and generated databases. Some editors use older provider APIs. A complete game requires configuring the bot and creating matching world files.
