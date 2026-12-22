import json
import sqlite3
import discord
from discord.ext import commands
import os
import re
import random
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.colors as mcolors
import platform
import tkinter as tk
from tkinter import filedialog
import asyncio  # Make sure this is at the top of your script
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class GameEngine:
    def __init__(self, bot):
        self.map_file = self.get_map_file()
        self.map_name = os.path.splitext(os.path.basename(self.map_file))[0]
        self.player_battle_states = {}
        self.elemental_effects = {
            'Fire': 'Burn',
            'Water': 'Soak',
            'Earth': 'Stun',
            'Air': 'Silence',
            'Lightning': 'Paralyze',
            'Ice': 'Freeze',
            'Light': 'Blind',
            'Dark': 'Curse',
            'Physical': 'Bleed',
            'None': 'None',
        }



        self.skill_db_file = f'skill_db/{self.map_name}_skills.db'
        self.parties = {}  # Maps party IDs to lists of player names
        self.pending_party_invites = {}  # Maps party leaders to lists of invited players
        self.player_context = {}  # Dictionary to map player names to their latest ctx
        self.bot = bot
        # ...
        self.player_user_ids = {}  # Map player names to user IDs
        self.party_battle_states = {}
        self.pending_quests = {}  # Stores pending quests for players
        print("[DEBUG] Created GameEngine with an empty pending_quests dict.")
        if not os.path.exists(self.skill_db_file):
            print(f"Skill database {self.skill_db_file} not found.")
            self.skill_db_conn = None
        else:
            self.skill_db_conn = sqlite3.connect(self.skill_db_file)

        self.load_map()

        self.conn = self.create_database_connection('players_db/players.db')
        if self.conn:
            self.create_players_table()
        self.create_inventory_database()


    def get_map_file(self):
        """Open file dialog for Windows or request file path for Linux."""
        if platform.system() == "Windows":
            root = tk.Tk()
            root.withdraw()
            file_path = filedialog.askopenfilename(
                title="Select Map File",
                filetypes=(("JSON Files", "*.json"), ("All Files", "*.*"))
            )
            root.destroy()
            return file_path
        else:
            return input("Please enter the path to the map file: ")

    def load_map(self):
        """Load the map from the JSON file and partition skills among libraries."""
        print("Loading map...")
        try:
            with open(self.map_file, 'r') as f:
                data = json.load(f)
                self.game_map = data["game_map"]
                self.general_map_data = data["general_map_data"]

                # Determine the corresponding game item table based on the map file name
                self.item_db_file = f'item_db/{self.map_name}_game_item_table.db'
                print(f"Item database file: {self.item_db_file}")

                # Ensure the database file exists or create it
                if not os.path.exists(self.item_db_file):
                    print(f"Item database {self.item_db_file} not found.")
                else:
                    print(f"Using item database: {self.item_db_file}")

                print(f"Map loaded from {self.map_file}")

                # Partition skills among libraries
                self.partition_skills_among_libraries()

        except FileNotFoundError:
            print(f"Map file {self.map_file} not found.")
            self.game_map = {}
            self.general_map_data = {}
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON from {self.map_file}: {e}")
            self.game_map = {}
            self.general_map_data = {}



    def create_database_connection(self, db_file):
        """Create a database connection to the SQLite database specified by db_file."""
        if not os.path.exists(db_file):
            print(f"Database file {db_file} does not exist. Creating a new one.")
            conn = sqlite3.connect(db_file)
            return conn
        try:
            conn = sqlite3.connect(db_file)
            print(f"Successfully connected to database {db_file}")
            return conn
        except sqlite3.Error as e:
            print(f"Error connecting to database {db_file}: {e}")
            return None

    def create_inventory_database(self):
        """Create the inventories database if it does not exist."""
        if not os.path.exists('inventories_db'):
            os.makedirs('inventories_db')
        db_file = 'inventories_db/inventories.db'
        if not os.path.exists(db_file):
            print(f"Inventory database file {db_file} does not exist. Creating a new one.")
            conn = sqlite3.connect(db_file)
            conn.close()
            print("Inventory database created successfully.")

    def create_players_table(self):
        """Create the players table if it does not exist."""
        if not self.conn:
            print("No database connection established.")
            return

        try:
            c = self.conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS players (
                            id INTEGER PRIMARY KEY,
                            discord_id TEXT UNIQUE,
                            player_name TEXT UNIQUE,
                            current_cell TEXT,
                            inventory_file TEXT,
                            gold INTEGER DEFAULT 1000  -- New column for storing player's gold
                        )''')
            self.conn.commit()
            print("Players table created successfully with gold column.")
        except sqlite3.Error as e:
            print(f"Error creating players table: {e}")

    def create_player_skills_db(self, player_name):
        """Create a new skills database for the player."""
        skills_db_file = f'skill_db/{player_name}_skills.db'
        if not os.path.exists('skill_db'):
            os.makedirs('skill_db')
        conn_skills = sqlite3.connect(skills_db_file)
        c_skills = conn_skills.cursor()
        c_skills.execute('''CREATE TABLE IF NOT EXISTS player_skills (
                                skill_id INTEGER PRIMARY KEY,
                                skill_name TEXT,
                                skill_type TEXT,
                                skill_category TEXT,
                                element TEXT,
                                mp_cost INTEGER,
                                power INTEGER,
                                accuracy INTEGER,
                                cooldown INTEGER,
                                effect TEXT,
                                description TEXT,
                                gpt_description TEXT,
                                level_requirement INTEGER
                            )''')
        conn_skills.commit()
        conn_skills.close()
        print(f"Skills database {skills_db_file} created for player {player_name}.")
        # Update the player's stats table to include the skill_table_file
        c = self.conn.cursor()
        c.execute(f"UPDATE {player_name}_stats SET skill_table_file = ? WHERE id = 1", (skills_db_file,))
        self.conn.commit()

    def create_player_stats_table(self, player_name):
        """Create a new stats table for the player."""
        try:
            c = self.conn.cursor()
            c.execute(f'''CREATE TABLE IF NOT EXISTS {player_name}_stats (
                            id INTEGER PRIMARY KEY,
                            class TEXT,
                            current_cell TEXT,
                            explored_cells TEXT,
                            quests TEXT,
                            quest_status TEXT,
                            equipped_armor INTEGER,
                            equipped_weapon INTEGER,
                            hp INTEGER,
                            mp INTEGER,
                            max_hp INTEGER,
                            max_mp INTEGER,
                            attack_power INTEGER,
                            magic_power INTEGER,
                            defense INTEGER,
                            magic_defense INTEGER,
                            luck INTEGER,
                            experience_points INTEGER,
                            current_level INTEGER,
                            exp_to_next_level INTEGER,
                            status_effect TEXT,
                            has_phone BOOLEAN DEFAULT 0,
                            inventory_file TEXT
                        )''')
            # Check if 'skill_table_file' column exists
            c.execute(f"PRAGMA table_info({player_name}_stats)")
            columns = [column_info[1] for column_info in c.fetchall()]
            if 'skill_table_file' not in columns:
                # Add the column
                c.execute(f"ALTER TABLE {player_name}_stats ADD COLUMN skill_table_file TEXT")
                self.conn.commit()
                print(f"Added 'skill_table_file' column to {player_name}_stats table.")
        except sqlite3.Error as e:
            print(f"Error creating stats table for {player_name}: {e}")

    def partition_skills_among_libraries(self):
        """Partition skills among the libraries found in the map."""
        # Identify all unique libraries based on room_name
        library_room_names = set()
        for cell_data in self.game_map.values():
            #room_name = cell_data.get("room_name", "")
            room_name = cell_data.get("space_type", "")
            if room_name.startswith("library"):
                library_room_names.add(room_name)

        if not library_room_names:
            print("No libraries found in the map.")
            self.library_skills = {}
            return

        # Load all skills from the skill database
        if not self.skill_db_conn:
            print("Skill database not found. Cannot partition skills among libraries.")
            self.library_skills = {}
            return

        c_skill = self.skill_db_conn.cursor()
        c_skill.execute("SELECT * FROM skills")
        all_skills = c_skill.fetchall()
        if not all_skills:
            print("No skills found in the skill database.")
            self.library_skills = {}
            return

        # Evenly distribute skills among libraries
        libraries = list(library_room_names)
        num_libraries = len(libraries)
        num_skills = len(all_skills)
        skills_per_library = num_skills // num_libraries
        extra_skills = num_skills % num_libraries

        self.library_skills = {}
        skill_index = 0
        for i, library in enumerate(libraries):
            skills_in_library = all_skills[skill_index:skill_index + skills_per_library]
            skill_index += skills_per_library
            # Distribute extra skills if any
            if i < extra_skills:
                skills_in_library.append(all_skills[skill_index])
                skill_index += 1
            self.library_skills[library] = skills_in_library

        # Debug print statements to indicate which skills went to which library
        print("Skills partitioned among libraries:")
        for library, skills in self.library_skills.items():
            skill_names = [skill[1] for skill in skills]  # Assuming skill_name is at index 1
            print(f"Library '{library}' has skills: {', '.join(skill_names)}")



    def fetch_random_items(self, item_type, count=1):
        """Fetch random items of a given type from the corresponding game_item_table.db."""
        print(self.item_db_file)
        conn = sqlite3.connect(self.item_db_file)
        c = conn.cursor()
        c.execute(
            '''SELECT * FROM game_item_table WHERE category = ? ORDER BY RANDOM() LIMIT ?''',
            (item_type, count))
        items = c.fetchall()
        conn.close()
        print(f"Fetched random items of type '{item_type}': {items}")
        return items


    def add_random_items(self, table_name, item_types, max_retries=10):
        """Add random items to the player's inventory, ensuring no duplicate items."""
        conn = sqlite3.connect('inventories_db/inventories.db')
        c = conn.cursor()
        added_items = []

        try:
            for item_type in item_types:
                retries = 0  # Reset retries for each item type
                while retries < max_retries:
                    # Fetch one random item of the specified type
                    items = self.fetch_random_items(item_type, 1)
                    if not items:
                        print(f"No items of type '{item_type}' found.")
                        break

                    # Extract the item data
                    item = items[0]
                    (
                        item_id, fetched_item_type, cell_discovered, current_location, can_be_inventoried,
                        can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory,
                        HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
                        Store_Value, INV_Limit, category
                    ) = item

                    # Check if the item_id already exists in the inventory
                    c.execute(f"SELECT item_id FROM {table_name} WHERE item_id = ?", (item_id,))
                    if c.fetchone():
                        print(f"Duplicate item detected for item_id {item_id}. Retrying...")
                        retries += 1
                        continue  # Retry with a new random item

                    # Insert the item into the inventory
                    try:
                        c.execute(
                            f'''INSERT INTO {table_name} (
                                    item_id, item_type, cell_discovered, current_location, can_be_inventoried, 
                                    can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory, 
                                    HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def, 
                                    Store_Value, INV_Limit, category) 
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                            (
                                item_id, fetched_item_type, cell_discovered, current_location, can_be_inventoried,
                                can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory,
                                HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
                                Store_Value, INV_Limit, category
                            )
                        )
                        added_items.append(item_id)
                        print(f"Added item to inventory table {table_name}: {fetched_item_type}")
                        break  # Exit the retry loop for this item type after successful addition
                    except sqlite3.IntegrityError as e:
                        print(f"Failed to add item due to integrity error: {e}")
                        retries += 1

                if retries >= max_retries:
                    print(f"Max retries reached while trying to add item of type '{item_type}'. Skipping this item.")

            conn.commit()
            conn.close()
            print(f"Random items added to inventory table {table_name}: {added_items}")

            # Update game_item_table to reflect the owner
            game_item_conn = sqlite3.connect(self.item_db_file)
            game_item_cursor = game_item_conn.cursor()
            for item_id in added_items:
                game_item_cursor.execute('''UPDATE game_item_table SET users_inventory = ? WHERE item_id = ?''',
                                         (table_name, item_id))
                print(f"Updated game_item_table for item_id {item_id} with users_inventory {table_name}")
            game_item_conn.commit()
            game_item_conn.close()

            return added_items
        except sqlite3.Error as e:
            print(f"Error adding random items to inventory table {table_name}: {e}")
            return []



    async def create_player(self, ctx):
        """Create a new player associated with the Discord user."""
        discord_id = str(ctx.author.id)
        start_point = self.general_map_data.get("start_point", "0,0")
        if isinstance(start_point, list):
            start_point = ",".join(map(str, start_point))

        player_name = ctx.author.display_name
        player_inventory_table = f"{player_name}_inventory"
        random_stats = self.generate_random_stats()

        try:
            c = self.conn.cursor()
            c.execute(
                '''INSERT INTO players (discord_id, player_name, current_cell, inventory_file, gold) VALUES (?, ?, ?, ?, ?)''',
                (discord_id, player_name, start_point, player_inventory_table, 1000))  # Start with 1000 gold
            self.conn.commit()

            self.create_player_stats_table(player_name)
            await self.create_inventory_table(player_inventory_table)

            # Create player's skills database
            self.create_player_skills_db(player_name)

            # Add random items: 1 armor, 1 weapon, 2 consumables
            added_items = self.add_random_items(player_inventory_table,
                                                ['armor', 'weapon', 'cons_hp', 'cons_mp', 'cons_status', 'damage_cons'])

            armor_id = added_items[0] if len(added_items) > 0 else None
            weapon_id = added_items[1] if len(added_items) > 1 else None

            c.execute(f'''INSERT INTO {player_name}_stats (class, current_cell, explored_cells, quests, quest_status,
                            equipped_armor, equipped_weapon, hp, mp, max_hp, max_mp, attack_power, magic_power, defense, 
                            magic_defense, luck, experience_points, current_level, exp_to_next_level, status_effect, has_phone, inventory_file, skill_table_file)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                      ('NoSuchNeo', start_point, '', '', '', armor_id, weapon_id, random_stats['hp'],
                       random_stats['mp'], random_stats['max_hp'], random_stats['max_mp'],
                       random_stats['attack_power'] * 5, random_stats['magic_power'], random_stats['defense'] * 100,
                       random_stats['magic_defense'], random_stats['luck'], 0, 1, 50, 'none', 0,
                       player_inventory_table, f'skill_db/{player_name}_skills.db'))
            self.conn.commit()

            await ctx.send(f"Player {ctx.author.display_name} created successfully with 1000 gold.")
            await self.start_game(ctx)
        except sqlite3.IntegrityError:
            await ctx.send(f"Player {ctx.author.display_name} already exists.")
        except sqlite3.Error as e:
            print(f"Error creating player: {e}")
            await ctx.send(f"Error creating player: {e}")





    async def create_inventory_table(self, table_name):
        """Create a new inventory table for the player."""
        try:
            conn = sqlite3.connect('inventories_db/inventories.db')
            c = conn.cursor()
            c.execute(f'''CREATE TABLE IF NOT EXISTS {table_name} (
                            item_id INTEGER PRIMARY KEY,
                            item_type TEXT,
                            cell_discovered TEXT,
                            current_location TEXT,
                            can_be_inventoried BOOLEAN DEFAULT 0,
                            can_be_held BOOLEAN DEFAULT 0,
                            can_be_moved BOOLEAN DEFAULT 0,
                            key_item BOOLEAN DEFAULT 0,
                            item_description TEXT,
                            gpt_rewrite TEXT,
                            users_inventory TEXT,
                            HP_affect INTEGER DEFAULT 0,
                            MP_affect INTEGER DEFAULT 0,
                            Status_Cure TEXT DEFAULT 'none',
                            Attack_PWR INTEGER DEFAULT 0,
                            Attack_DEF INTEGER DEFAULT 0,
                            Magic_PWR INTEGER DEFAULT 0,
                            Magic_Def INTEGER DEFAULT 0,
                            Store_Value INTEGER DEFAULT 0,
                            INV_Limit INTEGER DEFAULT 99,
                            category TEXT
                        )''')
            conn.commit()
            conn.close()
            print(f"Inventory table {table_name} created successfully.")
        except sqlite3.Error as e:
            print(f"Error creating inventory table: {e}")

    def generate_random_stats(self):
        """Generate random stats for a new player."""
        max_hp = random.randint(1200, 1300)
        max_mp = random.randint(200, 300)
        hp = max_hp  # Start at full HP
        mp = max_mp  # Start at full MP

        return {
            "max_hp": max_hp,
            "max_mp": max_mp,
            "hp": hp,
            "mp": mp,
            "attack_power": random.randint(50, 100),
            "magic_power": random.randint(50, 100),
            "defense": random.randint(50, 100),
            "magic_defense": random.randint(50, 100),
            "luck": random.randint(1, 20)
        }

    async def pick_up_item(self, ctx, item_name):
        player_name = ctx.author.display_name
        c = self.conn.cursor()

        # Fetch the player's current location
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()[0]

        # Check if the current location is a store
        cell_data = self.game_map.get(current_cell, {})
        room_name = cell_data.get("space_type", "")

        if room_name.startswith("store"):
            await ctx.send("You are in a store. You must buy items from the merchant.")
            return

        # Lowercase and remove punctuation from item_name
        target_item = re.sub(r'[^\w\s]', '', item_name.lower())

        # Get items in the current cell from game_item_table based on current_location
        conn = sqlite3.connect(self.item_db_file)
        c_item = conn.cursor()
        c_item.execute('''SELECT * FROM game_item_table WHERE current_location = ?''', (current_cell,))
        items_in_cell = c_item.fetchall()

        item_data = None
        for row in items_in_cell:
            # row is the entire row from game_item_table
            # Typically row[0] = item_id, row[1] = item_type, etc.
            # So let's check row[1] = item_type for a name match:
            if target_item in row[1].lower():
                item_data = row
                break

        if not item_data:
            await ctx.send(f"Item '{item_name}' not found in this cell.")
            conn.close()
            return

        # Check if the item is in an allowable category
        allowed_categories = ['cons_hp', 'cons_mp', 'cons_status', 'armor', 'weapon', 'key_item']
        if item_data[-1] not in allowed_categories:  # Assuming the category is the last item in the tuple
            await ctx.send(f"The item '{item_name}' is not something you can pick up.")
            conn.close()
            return

        # Check if the item is already in the player's inventory
        inventory_table = f"{player_name}_inventory"
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()
        c_inventory.execute(f'''SELECT item_id FROM {inventory_table} WHERE item_id = ?''', (item_data[0],))
        existing_item = c_inventory.fetchone()

        if existing_item:
            await ctx.send(f"You already have '{item_name}' in your inventory.")
            conn_inventory.close()
            conn.close()
            return

        # Map the row to the correct columns
        (
            item_id, item_type, cell_discovered, cur_loc, can_be_inventoried,
            can_be_held, can_be_moved, key_item, item_description, gpt_rewrite,
            users_inventory, HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF,
            Magic_PWR, Magic_Def, Store_Value, INV_Limit, category
        ) = item_data

        # Add the item to the inventory
        self.add_item_to_inventory(
            player_name, item_id, item_type, cell_discovered, cur_loc, can_be_inventoried,
            can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory,
            HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
            Store_Value, INV_Limit, category
        )

        # Update users_inventory in game_item_table by adding the current player's name
        new_users_inventory = (users_inventory + ',' + player_name) if users_inventory else player_name
        c_item.execute('''UPDATE game_item_table SET users_inventory = ? WHERE item_id = ?''',
                       (new_users_inventory, item_id))
        conn.commit()

        # (1) Check if picking up this item satisfies any fetch-event in the player's current quest_status
        #     We'll do a simple check if the player's "current_event" is a fetch type that requires item_id == this item_id.
        # (2) If so, we call advance_quest(...) with that event's next_event.

        # First, load the player's quest_status
        c.execute(f"SELECT quest_status FROM {player_name}_stats WHERE id=1")
        quest_status_str = c.fetchone()[0]
        if quest_status_str:
            # Example format: "1:2,3:2" => quest_id: event_id
            quest_status_dict = {}
            for pair in quest_status_str.split(","):
                qid, eid = pair.split(":")
                quest_status_dict[qid.strip()] = eid.strip()

            # We'll check each quest in that dict to see if the event is a fetch for item_id = item_data[0]
            # This means we must open the quest DB, find quest_{qid}, check row for event_id=eid, see if type='fetch' AND required_id==this item_id
            quest_db_path = f"quests/{self.map_name}_quests.db"
            quest_conn = sqlite3.connect(quest_db_path)
            quest_c = quest_conn.cursor()

            quests_advanced = False
            for qid, eid in quest_status_dict.items():
                # Check that quest_{qid} table
                table_name = f"quest_{qid}"
                try:
                    quest_c.execute(f'''SELECT type, required_id, next_event
                                        FROM {table_name}
                                        WHERE id = ?''', (eid,))
                    row = quest_c.fetchone()
                    if not row:
                        continue

                    event_type, req_id, next_evt = row
                    # Compare item_id as string vs. req_id, or if your DB stores them as ints, cast them
                    if event_type.lower() == 'fetch':
                        # If the quest's required_id is numeric
                        if str(req_id).strip() == str(item_id):
                            # We match => so let's do advance_quest
                            await self.advance_quest(ctx, player_name, int(qid), int(next_evt))
                            quests_advanced = True
                except sqlite3.Error as e:
                    print(f"[ERROR] pick_up_item: cannot read quest_{qid}, event {eid}: {e}")

            quest_conn.close()
            if quests_advanced:
                await ctx.send("You have picked up a quest-related item and advanced your quest!")

        await ctx.send(f"You have picked up '{item_name}'.")
        conn.close()
        conn_inventory.close()



    async def buy_item(self, ctx, item_name):
        """Buy an item from a merchant, prompting the player to choose between versions if necessary."""
        player_name = ctx.author.display_name

        # Fetch the player's current cell
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()[0]

        # Check if the current location is a store
        cell_data = self.game_map.get(current_cell, {})
        #room_name = cell_data.get("room_name", "")
        room_name = cell_data.get("space_type", "")
        if not room_name.startswith("store"):
            await ctx.send("You can only buy items in a store.")
            return

        # Fetch the player's gold
        c.execute('''SELECT gold FROM players WHERE player_name = ?''', (player_name,))
        player_gold = c.fetchone()[0]

        # Lowercase and remove punctuation from item_name
        target_item = re.sub(r'[^\w\s]', '', item_name.lower())

        # Get items in the current cell from game_item_table based on current_location
        conn = sqlite3.connect(self.item_db_file)
        c_item = conn.cursor()
        c_item.execute('''SELECT * FROM game_item_table WHERE current_location = ? AND item_type = ?''',
                       (current_cell, target_item))
        items_in_cell = c_item.fetchall()

        if not items_in_cell:
            await ctx.send(f"Item '{item_name}' not found in this store.")
            conn.close()
            return

        # Handle multiple versions and selection logic as before
        if len(items_in_cell) > 1:
            embed = discord.Embed(
                title="Multiple Versions Available",
                description="Please choose one of the following options:",
                color=discord.Color.blue()
            )

            choices = []
            for idx, item in enumerate(items_in_cell):
                (
                    item_id, item_type, cell_discovered, current_location, can_be_inventoried,
                    can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory,
                    HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
                    Store_Value, INV_Limit, category
                ) = item

                item_details = (
                    f"**{item_type}** (ID: {item_id})\n"
                    f"Description: {item_description}\n"
                    f"Cost: {Store_Value} gold\n"
                    f"HP Affect: {HP_affect}, MP Affect: {MP_affect}\n"
                    f"Attack Power: {Attack_PWR}, Defense: {Attack_DEF}\n"
                    f"Magic Power: {Magic_PWR}, Magic Defense: {Magic_Def}\n"
                    f"Status Cure: {Status_Cure}\n"
                )
                choices.append(item_details)
                embed.add_field(name=f"Option {idx + 1}", value=item_details, inline=False)

            await ctx.send(embed=embed)

            def check(m):
                return m.author == ctx.author and m.content.isdigit() and 1 <= int(m.content) <= len(choices)

            try:
                msg = await bot.wait_for('message', check=check, timeout=30)
                choice = int(msg.content) - 1
                selected_item = items_in_cell[choice]
            except Exception as e:
                await ctx.send("No valid selection made. Canceling purchase.")
                conn.close()
                return
        else:
            selected_item = items_in_cell[0]

        # Extract item fields
        (
            item_id, item_type, cell_discovered, current_location, can_be_inventoried,
            can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory,
            HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
            Store_Value, INV_Limit, category
        ) = selected_item

        # Check if the player has enough gold to buy the item
        store_value = Store_Value
        if player_gold < store_value:
            await ctx.send(f"You don't have enough gold to buy '{item_name}'. You need {store_value} gold.")
            conn.close()
            return

        # Deduct the price from the player's gold
        new_gold = player_gold - store_value
        c.execute('''UPDATE players SET gold = ? WHERE player_name = ?''', (new_gold, player_name))
        self.conn.commit()

        # Update users_inventory in the game_item_table by adding the current player's name
        users_inventory = \
        c_item.execute('''SELECT users_inventory FROM game_item_table WHERE item_id = ?''', (item_id,)).fetchone()[0]
        new_users_inventory = users_inventory + ',' + player_name if users_inventory else player_name
        c_item.execute('''UPDATE game_item_table SET users_inventory = ? WHERE item_id = ?''',
                       (new_users_inventory, item_id))
        conn.commit()

        # Add the item to the player's inventory
        self.add_item_to_inventory(
            player_name, item_id, item_type, cell_discovered, current_location, can_be_inventoried,
            can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, new_users_inventory,
            HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
            Store_Value, INV_Limit, category
        )

        await ctx.send(f"You bought '{item_name}' for {store_value} gold. You now have {new_gold} gold left.")
        conn.close()





    def add_item_to_inventory(self, player_name, item_id, item_type, cell_discovered, current_location,
                              can_be_inventoried, can_be_held, can_be_moved, key_item, item_description, gpt_rewrite,
                              users_inventory, HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR,
                              Magic_Def, Store_Value, INV_Limit, category):
        """Add an item to the player's inventory in the inventories.db."""
        try:
            inventory_table = f"{player_name}_inventory"
            conn = sqlite3.connect('inventories_db/inventories.db')
            c = conn.cursor()

            # Ensure that the player's inventory table exists
            c.execute(f'''SELECT name FROM sqlite_master WHERE type='table' AND name=?''', (inventory_table,))
            table_exists = c.fetchone()

            if table_exists:
                # Check if the item is already in the player's inventory
                c.execute(f'''SELECT item_id FROM {inventory_table} WHERE item_id = ?''', (item_id,))
                existing_item = c.fetchone()

                if existing_item:
                    print(f"Item {item_type} (ID: {item_id}) is already in {player_name}'s inventory.")
                    conn.close()
                    return

                # Add the item to the player's inventory
                c.execute(f'''INSERT INTO {inventory_table} 
                              (item_id, item_type, cell_discovered, current_location, can_be_inventoried, 
                               can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory, 
                               HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def, 
                               Store_Value, INV_Limit, category) 
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                          (item_id, item_type, cell_discovered, current_location, can_be_inventoried,
                           can_be_held, can_be_moved, key_item, item_description, gpt_rewrite, users_inventory,
                           HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def,
                           Store_Value, INV_Limit, category))
                conn.commit()
                print(f"Item {item_type} (ID: {item_id}) added to {player_name}'s inventory.")
            else:
                print(f"Inventory table {inventory_table} does not exist for player {player_name}.")

            conn.close()

        except sqlite3.Error as e:
            print(f"Error adding item to inventory: {e}")

    async def learn_skill(self, ctx, skill_name):
        """Allow the player to learn a skill from the library."""
        player_name = ctx.author.display_name
        # Fetch the player's current cell and gold
        c = self.conn.cursor()
        c.execute('''SELECT current_cell, gold FROM players WHERE player_name = ?''', (player_name,))
        result = c.fetchone()
        if result:
            current_cell, player_gold = result
        else:
            await ctx.send(f"Player {player_name} not found. Use !createplayer to create a new player.")
            return

        # Get the room_name of the current cell
        cell_data = self.game_map.get(current_cell, {})
        #room_name = cell_data.get("room_name", "")
        room_name = cell_data.get("space_type", "")
        if not room_name.startswith("library"):
            await ctx.send("You can only learn skills in a library.")
            return

        # Get skills available in this library
        skills_in_library = self.library_skills.get(room_name, [])
        if not skills_in_library:
            await ctx.send("No skills available in this library.")
            return

        # Check if the skill is available in this library
        skill = next((s for s in skills_in_library if s[1].lower() == skill_name.lower()), None)
        if not skill:
            await ctx.send(f"Skill '{skill_name}' is not available in this library.")
            return

        # Check if the player already knows this skill
        skills_db_file = f'skill_db/{player_name}_skills.db'
        if not os.path.exists(skills_db_file):
            # Create the player's skills database
            self.create_player_skills_db(player_name)
        conn_player_skills = sqlite3.connect(skills_db_file)
        c_player_skills = conn_player_skills.cursor()
        c_player_skills.execute("PRAGMA table_info(player_skills)")
        columns = [row[1] for row in c_player_skills.fetchall()]
        if 'AoE' not in columns:
            c_player_skills.execute("ALTER TABLE player_skills ADD COLUMN AoE INTEGER DEFAULT 0")
            conn_player_skills.commit()

        c_player_skills.execute("SELECT * FROM player_skills WHERE skill_name = ?", (skill_name,))
        existing_skill = c_player_skills.fetchone()
        if existing_skill:
            await ctx.send(f"You already know the skill '{skill_name}'.")
            conn_player_skills.close()
            return

        # Determine the cost of the skill
        level_requirement = skill[-2]  # Assuming level_requirement is second-to-last column
        skill_cost = level_requirement * 100
        if player_gold < skill_cost:
            await ctx.send(f"You don't have enough gold to learn '{skill_name}'. You need {skill_cost} gold.")
            conn_player_skills.close()
            return

        # Deduct gold from player
        new_gold = player_gold - skill_cost
        c.execute('''UPDATE players SET gold = ? WHERE player_name = ?''', (new_gold, player_name))
        self.conn.commit()

        # Add the skill to player's skills database
        c_player_skills.execute('''INSERT INTO player_skills (
                                    skill_id, skill_name, skill_type, skill_category, element, mp_cost, power, 
                                    accuracy, cooldown, effect, description, gpt_description, level_requirement, AoE)
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', skill)
        conn_player_skills.commit()
        conn_player_skills.close()
        await ctx.send(f"You have learned the skill '{skill_name}'! You now have {new_gold} gold.")



    async def display_available_skills(self, ctx, page: int = 1, sort_by="level"):
        """Display skills available for learning in the current library with sorting options."""
        player_name = ctx.author.display_name

        try:
            # Fetch player's current level from their stats table
            c = self.conn.cursor()
            c.execute(f'''SELECT current_level, current_cell FROM {player_name}_stats WHERE id = 1''')
            player_level, current_cell = c.fetchone()

            # Get the room_name of the current cell
            cell_data = self.game_map.get(current_cell, {})
            #room_name = cell_data.get("room_name", "")
            room_name = cell_data.get("space_type", "")
            if not room_name.startswith("library"):
                await ctx.send("You can only view available skills in a library.")
                return

            # Get skills available in this library
            skills_in_library = self.library_skills.get(room_name, [])
            if not skills_in_library:
                await ctx.send("No skills available in this library.")
                return

            # Sort skills based on player's sorting preference
            if sort_by == "price":
                skills_in_library.sort(key=lambda s: s[-2] * 100)  # Assuming level_requirement is second-to-last column
            elif sort_by in ["physical", "healing", "offensive", "support", "utility"]:
                skills_in_library = [s for s in skills_in_library if s[2].lower() == sort_by]  # Filter by skill type
            elif sort_by == "AoE":
                skills_in_library.sort(key=lambda s: s[-1], reverse=True)  # Sort by AoE (1 or 0)
            else:
                skills_in_library.sort(key=lambda s: s[-2])  # Default: sort by level requirement

            # Separate skills by level requirement
            available_skills = [s for s in skills_in_library if s[-2] <= player_level]
            future_skills = [s for s in skills_in_library if s[-2] > player_level]

            # Format skills into a table-like structure
            def format_skill(skill):
                skill_name = f"**{skill[1]}**"
                level_requirement = skill[-2]
                mp_cost = skill[5]
                element = skill[4]
                effect = skill[9]
                aoe = "Yes" if skill[-1] else "No"
                cost = level_requirement * 100

                table = (
                    f"Lvl   | MP   | Effect       | Element  | AoE\n"
                    f"--------------------------------------------\n"
                    f"{level_requirement:<5} | {mp_cost:<4} | {effect:<12} | {element:<8} | {aoe}\n"
                    f"Cost: {cost:<5}g\n"
                    f"--------------------------------------------"
                )
                return f"{skill_name}\n```{table}```"

            # Combine all formatted skills into a list
            skill_lines = []
            for skill in available_skills:
                skill_lines.append(format_skill(skill))

            if future_skills:
                skill_lines.append("**Future Skills:**")
                for skill in future_skills:
                    skill_lines.append(format_skill(skill))

            # Paginate skills (ensure no skill gets cut off between pages)
            pages = []
            current_page = ""
            for line in skill_lines:
                if len(current_page) + len(line) + 1 > 3750:  # Ensure page stays below character limit
                    pages.append(current_page)
                    current_page = ""
                current_page += line + "\n"
            if current_page:
                pages.append(current_page)  # Add the last page

            total_pages = len(pages)

            # Validate page number
            if page < 1 or page > total_pages:
                await ctx.send(f"Page {page} does not exist. There are {total_pages} pages in this library.")
                return

            # Display the requested page
            embed = discord.Embed(
                title=f"Skills Available in {room_name} (Page {page}/{total_pages})",
                description=pages[page - 1],
                color=discord.Color.blue()
            )
            await ctx.send(embed=embed)

        except sqlite3.Error as e:
            print(f"Error fetching skills for {player_name}: {e}")
            await ctx.send(f"An error occurred while fetching skills: {e}")



    def split_into_chunks(self, lines, max_length):
        """Split a list of lines into chunks that fit within a max length."""
        chunks = []
        current_chunk = []
        current_length = 0

        for line in lines:
            line_length = len(line) + 1  # Account for newline character
            if current_length + line_length > max_length:
                chunks.append(current_chunk)
                current_chunk = []
                current_length = 0
            current_chunk.append(line)
            current_length += line_length

        if current_chunk:
            chunks.append(current_chunk)

        return chunks




    import os
    async def save_player(self, ctx):
        """Save the player's current stats, inventory, and item states to a dedicated save file."""
        player_name = ctx.author.display_name
        save_dir = 'saved_games'
        save_db_path = os.path.join(save_dir, f'{player_name}_save_data.db')

        # Ensure the saved_games directory exists
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            print(f"[DEBUG] Created directory: {save_dir}")

        # Connect to or create the save database
        save_conn = sqlite3.connect(save_db_path)
        save_cursor = save_conn.cursor()
        print(f"[DEBUG] Connected to save database: {save_db_path}")

        try:
            # Save player stats
            print(f"[DEBUG] Fetching data from {player_name}_stats in main database")
            c = self.conn.cursor()
            c.execute(f'''SELECT * FROM {player_name}_stats''')
            stats_data = c.fetchall()
            print(f"[DEBUG] Fetched {len(stats_data)} rows from {player_name}_stats")

            # Create table in save database
            print(f"[DEBUG] Creating {player_name}_save_stats table in save database")
            save_cursor.execute(f'''
                CREATE TABLE IF NOT EXISTS {player_name}_save_stats (
                    id INTEGER PRIMARY KEY,
                    class TEXT,
                    current_cell TEXT,
                    explored_cells TEXT,
                    quests TEXT,
                    quest_status TEXT,
                    equipped_armor INTEGER,
                    equipped_weapon INTEGER,
                    hp INTEGER,
                    mp INTEGER,
                    max_hp INTEGER,
                    max_mp INTEGER,
                    attack_power INTEGER,
                    magic_power INTEGER,
                    defense INTEGER,
                    magic_defense INTEGER,
                    luck INTEGER,
                    experience_points INTEGER,
                    current_level INTEGER,
                    exp_to_next_level INTEGER,
                    status_effect TEXT,
                    has_phone BOOLEAN,
                    inventory_file TEXT,
                    skill_table_file TEXT
                )
            ''')
            save_cursor.execute(f'DELETE FROM {player_name}_save_stats')
            save_cursor.executemany(f'''
                INSERT INTO {player_name}_save_stats VALUES ({','.join(['?'] * len(stats_data[0]))})
            ''', stats_data)
            print(f"[DEBUG] Saved player stats to {player_name}_save_stats in save database")

            # Save player inventory
            inventory_table = f"{player_name}_inventory"
            print(f"[DEBUG] Fetching data from {inventory_table} in inventories database")
            conn_inventory = sqlite3.connect('inventories_db/inventories.db')
            c_inventory = conn_inventory.cursor()
            c_inventory.execute(f'''SELECT * FROM {inventory_table}''')
            inventory_data = c_inventory.fetchall()
            conn_inventory.close()
            print(f"[DEBUG] Fetched {len(inventory_data)} rows from {inventory_table}")

            # Create table in save database
            print(f"[DEBUG] Creating {player_name}_save_inventory table in save database")
            save_cursor.execute(f'''
                CREATE TABLE IF NOT EXISTS {player_name}_save_inventory (
                    item_id INTEGER PRIMARY KEY,
                    item_type TEXT,
                    cell_discovered TEXT,
                    current_location TEXT,
                    can_be_inventoried BOOLEAN,
                    can_be_held BOOLEAN,
                    can_be_moved BOOLEAN,
                    key_item BOOLEAN,
                    item_description TEXT,
                    gpt_rewrite TEXT,
                    users_inventory TEXT,
                    HP_affect INTEGER,
                    MP_affect INTEGER,
                    Status_Cure TEXT,
                    Attack_PWR INTEGER,
                    Attack_DEF INTEGER,
                    Magic_PWR INTEGER,
                    Magic_Def INTEGER,
                    Store_Value INTEGER,
                    INV_Limit INTEGER,
                    category TEXT
                )
            ''')
            save_cursor.execute(f'DELETE FROM {player_name}_save_inventory')
            save_cursor.executemany(f'''
                INSERT INTO {player_name}_save_inventory VALUES ({','.join(['?'] * len(inventory_data[0]))})
            ''', inventory_data)
            print(f"[DEBUG] Saved inventory to {player_name}_save_inventory in save database")

            save_conn.commit()
            await ctx.send("Your progress has been saved successfully.")
        except sqlite3.Error as e:
            print(f"[ERROR] Failed to save progress: {e}")
            await ctx.send(f"Failed to save progress: {e}")
        finally:
            save_conn.close()
            print(f"[DEBUG] Closed save database connection")

    async def load_player(self, ctx):
        """Load the player's saved stats, inventory, and item states, overwriting the current data."""
        player_name = ctx.author.display_name
        save_db_path = os.path.join('saved_games', f'{player_name}_save_data.db')

        # Check if the save file exists
        if not os.path.exists(save_db_path):
            await ctx.send("No saved game found. Please use !save to create a save first.")
            print(f"[DEBUG] No save file found at {save_db_path}")
            return

        # Connect to the save database
        save_conn = sqlite3.connect(save_db_path)
        save_cursor = save_conn.cursor()
        print(f"[DEBUG] Connected to save database: {save_db_path}")

        try:
            # Restore player stats
            print(f"[DEBUG] Fetching data from {player_name}_save_stats in save database")
            save_cursor.execute(f'''SELECT * FROM {player_name}_save_stats''')
            stats_data = save_cursor.fetchall()
            print(f"[DEBUG] Fetched {len(stats_data)} rows from {player_name}_save_stats")

            # Recreate {player_name}_stats table in main database
            c = self.conn.cursor()
            c.execute(f'DROP TABLE IF EXISTS {player_name}_stats')
            print(f"[DEBUG] Dropped existing {player_name}_stats table in main database")
            c.execute(f'''
                CREATE TABLE {player_name}_stats (
                    id INTEGER PRIMARY KEY,
                    class TEXT,
                    current_cell TEXT,
                    explored_cells TEXT,
                    quests TEXT,
                    quest_status TEXT,
                    equipped_armor INTEGER,
                    equipped_weapon INTEGER,
                    hp INTEGER,
                    mp INTEGER,
                    max_hp INTEGER,
                    max_mp INTEGER,
                    attack_power INTEGER,
                    magic_power INTEGER,
                    defense INTEGER,
                    magic_defense INTEGER,
                    luck INTEGER,
                    experience_points INTEGER,
                    current_level INTEGER,
                    exp_to_next_level INTEGER,
                    status_effect TEXT,
                    has_phone BOOLEAN,
                    inventory_file TEXT,
                    skill_table_file TEXT
                )
            ''')
            print(f"[DEBUG] Created new {player_name}_stats table in main database")
            c.executemany(f'''
                INSERT INTO {player_name}_stats VALUES ({','.join(['?'] * len(stats_data[0]))})
            ''', stats_data)
            print(f"[DEBUG] Inserted stats data into {player_name}_stats table in main database")

            save_conn.commit()
            await ctx.send("Your saved game has been loaded successfully.")
        except sqlite3.Error as e:
            print(f"[ERROR] Failed to load saved game: {e}")
            await ctx.send(f"Failed to load saved game: {e}")
        finally:
            save_conn.close()
            print(f"[DEBUG] Closed save database connection")

    async def handle_player_defeat(self, ctx):
        """Handle player defeat, offering Restart or Load Save options."""

        def check(m):
            return m.author == ctx.author and m.content.lower() in ["restart", "load save"]

        defeat_embed = discord.Embed(
            title="☠️ Defeat...",
            description="You were defeated in battle. Better luck next time!",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=defeat_embed)

        try:
            msg = await bot.wait_for('message', check=check, timeout=30)
            if msg.content.lower() == "restart":
                await self.restart_player(ctx)
            elif msg.content.lower() == "load save":
                await self.load_player(ctx)
        except asyncio.TimeoutError:
            await ctx.send("No response. Returning to the main menu.")
            await self.restart_player(ctx)

    import os  # Ensure this is at the top of your script if not already imported

    async def restart_player(self, ctx):
        """Reset player data for a fresh start, including deleting saved game data."""
        player_name = ctx.author.display_name
        c = self.conn.cursor()
        try:
            # Delete player records from the main database
            c.execute(f"DELETE FROM players WHERE player_name = ?", (player_name,))
            c.execute(f"DROP TABLE IF EXISTS {player_name}_stats")
            self.conn.commit()

            # Delete the player's inventory table from the inventories database
            conn_inventory = sqlite3.connect('inventories_db/inventories.db')
            c_inventory = conn_inventory.cursor()
            c_inventory.execute(f"DROP TABLE IF EXISTS {player_name}_inventory")
            conn_inventory.commit()
            conn_inventory.close()

            # Delete the save game file
            save_dir = 'saved_games'
            save_db_path = os.path.join(save_dir, f'{player_name}_save_data.db')
            if os.path.exists(save_db_path):
                os.remove(save_db_path)
                print(f"Deleted save game file at {save_db_path}")
            else:
                print(f"No save game file found at {save_db_path} to delete.")

            await ctx.send(
                "Your player has been reset, and your saved game data has been deleted. Use `!createplayer` to start over.")
        except sqlite3.Error as e:
            await ctx.send(f"Failed to restart player: {e}")
        except Exception as e:
            await ctx.send(f"An error occurred: {e}")



    async def start_game(self, ctx):
        """Start the game and move players to start position."""
        player_name = ctx.author.display_name

        c = self.conn.cursor()
        c.execute(f'''SELECT * FROM {player_name}_stats WHERE id = 1''')
        player = c.fetchone()

        if player:
            start_cell = self.general_map_data.get("start_point", "0,0")
            if isinstance(start_cell, list):
                start_cell = ",".join(map(str, start_cell))
            self.update_player_location(player_name, start_cell)
            await ctx.send(f"Welcome {ctx.author.display_name}! You are now at the start position: {start_cell}")
            await self.display_cell(ctx, start_cell)
        else:
            await ctx.send(f"Player {ctx.author.display_name} not found. Use !createplayer to create a new player.")



    ############################ Party System ############################

    async def party(self, ctx, action=None, target_player=None):
        """
        Handle party-related commands.

        Parameters:
        - action: Action to perform (e.g., 'create', 'join', 'leave', 'invite').
        - target_player: Target player for the action (optional).
        """
        player_name = ctx.author.display_name
        self.player_user_ids[player_name] = ctx.author.id
        if not action:
            # Display current party members or inform the user they are not in a party
            for party_id, members in self.parties.items():
                if player_name in members:
                    await ctx.send(f"Party Members: {', '.join(members)}")
                    return
            await ctx.send("You are not in a party. Use `!party create` to start a party.")
            return

        action = action.lower()

        if action == "create":
            # Create a new party
            if player_name in [member for members in self.parties.values() for member in members]:
                await ctx.send("You are already in a party.")
                return

            party_id = len(self.parties) + 1
            self.parties[party_id] = [player_name]
            self.pending_party_invites[player_name] = []  # Initialize invite list
            await ctx.send(f"{player_name} created a party.")
            return

        elif action == "leave":
            # Leave the current party
            for party_id, members in self.parties.items():
                if player_name in members:
                    members.remove(player_name)
                    await ctx.send(f"{player_name} left the party.")
                    if not members:
                        del self.parties[party_id]  # Remove empty party
                        # Also remove any pending invites for this party leader
                        if player_name in self.pending_party_invites:
                            del self.pending_party_invites[player_name]
                    return

            await ctx.send("You are not in a party.")
            return

        elif action == "invite" and target_player:
            # Invite a player to the current party
            for party_id, members in self.parties.items():
                if player_name in members:
                    if target_player in [member for members in self.parties.values() for member in members]:
                        await ctx.send(f"{target_player} is already in a party.")
                        return

                    # Initialize pending_party_invites[player_name] if it doesn't exist
                    if player_name not in self.pending_party_invites:
                        self.pending_party_invites[player_name] = []

                    if target_player in self.pending_party_invites.get(player_name, []):
                        await ctx.send(f"You've already invited {target_player}.")
                        return

                    # Add to pending invites
                    self.pending_party_invites[player_name].append(target_player)

                    # Notify the invited player
                    if await self.send_message_to_player(
                            player_name,
                            target_player,
                            f"You've been invited to join {player_name}'s party! Use `!party join {player_name}` to accept."
                    ):
                        await ctx.send(f"{target_player} has been invited to join your party.")
                    else:
                        await ctx.send(f"Could not notify {target_player}. They might have DMs disabled.")
                    return

            await ctx.send("You need to be in a party to invite players.")
            return

        elif action == "join" and target_player:
            # Join a party if an invitation exists
            if player_name in [member for members in self.parties.values() for member in members]:
                await ctx.send("You are already in a party. Leave your current party first with `!party leave`.")
                return

            if target_player not in self.pending_party_invites or player_name not in self.pending_party_invites.get(
                    target_player, []):
                await ctx.send(f"You don't have an invitation from {target_player}.")
                return

            # Add player to the target player's party
            for party_id, members in self.parties.items():
                if target_player in members:
                    members.append(player_name)
                    self.pending_party_invites[target_player].remove(player_name)

                    # Notify the joining player
                    await ctx.send(f"{player_name} has joined {target_player}'s party.")

                    # Notify the party leader
                    await self.send_message_to_player(player_name, target_player,
                                                      f"{player_name} has joined your party!")
                    return

            await ctx.send(f"{target_player} is not in a party.")
            return

        else:
            await ctx.send(
                "Invalid action. Use `!party create`, `!party join <player_name>`, `!party leave`, or `!party invite <player_name>`."
            )

    async def warp_party(self, player_name, new_cell):
        self.update_player_location(player_name, new_cell)
        await self.display_cell(ctx=None, cell=new_cell, player_name=player_name)


    async def display_cell_to_user(self, user, cell_name):
        cell = self.game_map.get(cell_name)
        if not cell:
            await user.send(f"Cell {cell_name} not found.")
            return

        description = f"You are now at {cell_name}.\n"
        description += f"{cell['description']}\n"

        adjacent_rooms = cell["adjacent_rooms"]
        directions = self.format_directions(adjacent_rooms, cell_name)
        description += f"Available directions: {', '.join(directions)}\n"

        items_in_cell = self.get_items_in_cell(cell_name)
        if items_in_cell:
            description += f"Items in this cell: {', '.join(items_in_cell)}\n"

        npcs_in_cell = self.get_npcs_in_cell(cell_name)
        if npcs_in_cell:
            description += f"NPCs in this cell: {', '.join(npcs_in_cell)}\n"

        await user.send(description)

    async def sync_party_movement(self, party_id, leader_cell):
        members = self.parties[party_id]

        for member in members:
            if self.get_player_location(member) != leader_cell:
                await self.warp_party(member, leader_cell)

    def get_player_location(self, player_name):
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        location = c.fetchone()
        return location[0] if location else None

    async def walk_player(self, ctx, direction):
        """
        Simplified walk function for quest handling based on cell coordinates.
        Now branches on event_type (fetch, deliver, defeat, interact, explore)
        rather than always calling advance_quest immediately.
        """
        player_name = ctx.author.display_name
        print(f"[DEBUG] Walking player: {player_name}, direction={direction}")

        # Fetch the player's current cell
        c = self.conn.cursor()
        c.execute("SELECT current_cell FROM players WHERE player_name = ?", (player_name,))
        row = c.fetchone()

        if not row:
            print(f"[DEBUG] No current cell found for player: {player_name}")
            await ctx.send(f"Player {player_name} not found. Use !createplayer to create a new player.")
            return

        current_cell = row[0]
        new_cell = self.calculate_new_cell(current_cell, direction)
        print(f"[DEBUG] Current cell: {current_cell}, New cell: {new_cell}")

        # Check if the new cell is valid and reachable
        if new_cell in self.game_map[current_cell]["adjacent_rooms"] \
                and self.game_map[new_cell]["type"] != "empty":
            print(f"[DEBUG] New cell {new_cell} is valid and reachable.")

            # Update player location
            self.update_player_location(player_name, new_cell)
            print(f"[DEBUG] Updated player location to {new_cell}")

            # Check for quest events in this cell
            quest_db_path = f"quests/{self.map_name}_quests.db"
            active_event = self.find_quest_event_by_location(player_name, new_cell, quest_db_path)

            if active_event:
                quest_id = active_event["quest_id"]
                event_id = active_event["event_id"]
                event_type = active_event["event_type"]
                required_id = active_event["required_id"]  # e.g. item, npc, or enemy ID
                next_event_id = active_event["next_event"]  # which event to go to after
                gpt_text = active_event.get("gpt_dialogue", "").strip()

                print(f"[DEBUG] Found active event: "
                      f"Quest={quest_id}, Event={event_id}, Type={event_type}, Dialogue={gpt_text}")

                # If this is the first event for a quest (quest start)
                if event_id == 1:
                    print(f"[DEBUG] Prompting player {player_name} to accept/deny quest {quest_id}.")
                    await ctx.send(
                        f"You've discovered a new quest: **Quest {quest_id}**!\n"
                        f"{gpt_text}\n"
                        "Type !quests accept to start this quest or !quests deny to ignore it."
                    )
                    self.pending_quests[player_name] = quest_id
                    print(f"[DEBUG] Setting pending_quests[{player_name}] = {quest_id}")

                else:
                    # Show the dialogue text for the event
                    await ctx.send(f"**[Quest {quest_id}, Event {event_id}]**\n{gpt_text}")

                    # Now branch based on event_type
                    if event_type == "fetch":
                        await ctx.send("**(Fetch Event)** You need to find/pick up the required item.")
                        # We do NOT advance here—rather, we let the user pick up the item.
                        # E.g., self.handle_fetch_event(...) if you want to spawn items, etc.
                        self.handle_fetch_event(player_name, quest_id, event_id, required_id, next_event_id)

                    elif event_type == "deliver":
                        await ctx.send("**(Deliver Event)** You need to deliver the required item.")
                        # Possibly check if user has item right now, or wait until user tries something:
                        #self.handle_deliver_event(player_name, quest_id, event_id, required_id, next_event_id)
                        await self.handle_deliver_event(ctx, player_name, quest_id, event_id, required_id,
                                                        next_event_id)

                    elif event_type == "defeat":
                        await ctx.send("**(Defeat Event)** Prepare to battle an enemy!")
                        # E.g., spawn or track the enemy—advance after you confirm the user has defeated it
                        self.handle_defeat_event(ctx, player_name, quest_id, event_id, required_id, next_event_id)

                    elif event_type == "interact":
                        await ctx.send("**(Interact Event)** You must talk to an NPC here.")
                        # Possibly wait until user says "!talk" or something:
                        self.handle_interact_event(player_name, quest_id, event_id, required_id, next_event_id)

                    elif event_type == "explore":
                        await ctx.send("**(Explore Event)** Explore the cell to complete this objective.")
                        # For an explore-type event, you might update quest status right away:
                        await self.handle_explore_event(ctx, player_name, quest_id, event_id, required_id, next_event_id)

                    else:
                        # fallback or unknown event type
                        print(f"[DEBUG] Unrecognized event type '{event_type}'. Doing nothing special.")

            else:
                print(f"[DEBUG] No active quest events in cell {new_cell}.")
                await self.display_cell(ctx=ctx, cell=new_cell)

            # Check for random battles
            print(f"[DEBUG] Checking for random battles in cell {new_cell}.")
            await self.check_for_battle(ctx)

            # Sync party movement
            for party_id, members in self.parties.items():
                if player_name in members:
                    print(f"[DEBUG] Syncing party movement for party ID {party_id}.")
                    await self.sync_party_movement(party_id, new_cell)

        else:
            print(f"[DEBUG] Invalid direction or cell unreachable: {direction}")
            await ctx.send(
                f"Invalid direction. "
                f"Available directions: "
                f"{', '.join(self.format_directions(self.game_map[current_cell]['adjacent_rooms'], current_cell))}"
            )

    def calculate_new_cell(self, current_cell, direction):
        """Calculate the new cell based on the direction."""
        x, y = map(int, current_cell.split(","))
        if direction == "north":
            y -= 1
        elif direction == "south":
            y += 1
        elif direction == "east":
            x += 1
        elif direction == "west":
            x -= 1
        return f"{x},{y}"

    async def run_player(self, ctx, direction):
        """Move the player quickly in the specified direction."""
        player_name = ctx.author.display_name
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()

        if current_cell:
            current_cell = current_cell[0]
            current_cell_type = self.game_map[current_cell]["type"]

            if current_cell_type == "path":
                new_cell = self.calculate_run_cell(current_cell, direction)
                if new_cell:
                    self.update_player_location(player_name, new_cell)
                    await ctx.send(f"You run {direction} to {new_cell}.")
                    await self.display_cell(ctx, new_cell)
                else:
                    await ctx.send("You can't run that way.")
            else:
                await ctx.send("You can't run in here.")
        else:
            await ctx.send(f"Player {ctx.author.display_name} not found. Use !createplayer to create a new player.")

    def calculate_run_cell(self, current_cell, direction):
        """Calculate the new cell for the run action based on the direction."""
        x, y = map(int, current_cell.split(","))
        path_cells = []

        while True:
            if direction == "north":
                y -= 1
            elif direction == "south":
                y += 1
            elif direction == "east":
                x += 1
            elif direction == "west":
                x -= 1

            new_cell = f"{x},{y}"
            if new_cell not in self.game_map or self.game_map[new_cell]["type"] != "path":
                break

            adjacent_paths = sum(1 for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                                 if f"{x + dx},{y + dy}" in self.game_map and self.game_map[f"{x + dx},{y + dy}"][
                                     "type"] == "path")

            if adjacent_paths > 2 or any(self.game_map[f"{x + dx},{y + dy}"]["type"] in ["indoor", "outdoor"]
                                         for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]):
                return new_cell

            path_cells.append(new_cell)

        return path_cells[-1] if path_cells else current_cell

    def format_directions(self, adjacent_rooms, current_cell):
        """Format adjacent room coordinates into directions."""
        direction_map = {
            (1, 0): "east",
            (-1, 0): "west",
            (0, 1): "south",
            (0, -1): "north"
        }
        directions = []
        curr_x, curr_y = map(int, current_cell.split(","))
        for room in adjacent_rooms:
            if self.game_map[room]["type"] != "empty":  # Ensure non-traversable cells are excluded
                x, y = map(int, room.split(","))
                dx = x - curr_x
                dy = y - curr_y
                if (dx, dy) in direction_map:
                    directions.append(direction_map[(dx, dy)])
        return directions

    def generate_map_image(self, discovered_cells, current_cell, user_name):
        """Generate the map image with fog of war effect."""
        grid_size = (100, 100)  # Assuming a 100x100 grid size, adjust as necessary
        image = np.zeros(grid_size)

        # Mark discovered cells
        for cell in discovered_cells:
            if cell and ',' in cell:  # Ensure cell is not empty and valid
                x, y = map(int, cell.split(','))
                image[x, y] = 1  # Mark discovered cells

        # Mark the current cell
        if current_cell and ',' in current_cell:  # Ensure current cell is valid
            cx, cy = map(int, current_cell.split(','))
            image[cx, cy] = 2  # Mark current cell

            # Mark adjacent cells to the current cell
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < grid_size[0] and 0 <= ny < grid_size[1] and image[
                    nx, ny] == 0:  # Only update if it's not already discovered
                    image[nx, ny] = 3  # Mark adjacent cells

        # Rotate the image 90 degrees counterclockwise, flip horizontally, and flip vertically
        image = np.rot90(image)
        # image = np.fliplr(image)
        image = np.flipud(image)

        # Define the colormap
        cmap = mcolors.ListedColormap(['black', 'white', 'yellow', 'grey'])
        bounds = [0, 1, 2, 3, 4]
        norm = mcolors.BoundaryNorm(bounds, cmap.N)

        # Create the plot
        plt.figure(figsize=(10, 10))
        plt.imshow(image, cmap=cmap, norm=norm, interpolation='none')
        plt.axis('off')

        # Save the image to a file
        plt.savefig(user_name + 'map.jpg')
        plt.close()

    async def send_map_image(self, ctx):
        """Send the map image to Discord."""
        player_name = ctx.author.display_name
        c = self.conn.cursor()
        c.execute(f'''SELECT current_cell, explored_cells FROM {player_name}_stats WHERE id = 1''')
        player_data = c.fetchone()

        if player_data:
            current_cell, explored_cells = player_data
            discovered_cells = set(explored_cells.strip('()').split('),(')) if explored_cells else set()
            discovered_cells.add(current_cell)

            self.generate_map_image(discovered_cells, current_cell, ctx.author.display_name)
            user = ctx.author
            await user.send(file=discord.File(ctx.author.display_name + 'map.jpg'))
        else:
            await ctx.send(f"Player {ctx.author.display_name} not found. Use !createplayer to create a new players.")

    async def talk_to_npc(self, ctx, user_input):
        """
        Updated logic: If the player is currently on an 'interact' event that requires a specific NPC ID,
        we display that quest's gpt_dialogue and then advance the quest. Otherwise, fallback to normal NPC dialog.
        """
        player_name = ctx.author.display_name

        # Fetch the player's current cell
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        row_cell = c.fetchone()
        if not row_cell:
            await ctx.send(f"Player {player_name} not found.")
            return
        current_cell = row_cell[0]

        # Check for NPCs in the current cell
        cell_data = self.game_map.get(current_cell, {})
        npcs_in_cell = cell_data.get("npcs", [])
        if not npcs_in_cell:
            await ctx.send("There are no NPCs here to talk to.")
            return

        # Load the NPC DB
        map_name = os.path.splitext(os.path.basename(self.map_file))[0]
        npc_db_file = f'npc_dbs/{map_name}_npc_table.db'
        conn_npc = sqlite3.connect(npc_db_file)
        c_npc = conn_npc.cursor()

        # Fetch all NPCs that are in this cell by name/id
        placeholders = ','.join('?' for _ in npcs_in_cell)
        c_npc.execute(f'''SELECT npc_character_name, id 
                          FROM npc_table 
                          WHERE npc_character_name IN ({placeholders})''',
                      npcs_in_cell)
        npc_data_list = c_npc.fetchall()
        npc_names = {npc_name: npc_id for npc_name, npc_id in npc_data_list}

        # Clean the user input
        cleaned_input = re.sub(r'\b(?:to|the|a|hey|whats|your|is|it)\b', '', user_input, flags=re.IGNORECASE).strip()
        user_words = cleaned_input.lower().split()

        # Find which NPC the user mentioned
        selected_npc_name = None
        for word in user_words:
            for npc_name in npc_names.keys():
                if word.lower() in npc_name.lower():
                    selected_npc_name = npc_name
                    break
            if selected_npc_name:
                break

        if not selected_npc_name:
            await ctx.send("No matching NPC found. Please be more specific.")
            conn_npc.close()
            return

        npc_id = npc_names[selected_npc_name]

        # Retrieve quest_status from player's stats
        c.execute(f"SELECT quest_status FROM {player_name}_stats WHERE id=1")
        row_quest = c.fetchone()
        if row_quest:
            quest_status_str = row_quest[0]
        else:
            quest_status_str = None  # Player has no quest_status

        relevant_quest_id = None
        relevant_event_id = None
        relevant_gpt_dialogue = ""

        # We will open the quest DB *once*, then do all relevant checks here
        quest_db_path = f"quests/{self.map_name}_quests.db"
        quest_conn = sqlite3.connect(quest_db_path)
        quest_c = quest_conn.cursor()

        try:
            if quest_status_str:
                # Parse something like "1:2,3:2" => { "1":"2", "3":"2" }
                quest_status_dict = {}
                for pair in quest_status_str.split(","):
                    qid, eid = pair.split(":")
                    quest_status_dict[qid.strip()] = eid.strip()

                # Check each active quest/event to see if it’s an 'interact' type requiring npc_id
                for qid, eid in quest_status_dict.items():
                    table_name = f"quest_{qid}"
                    try:
                        quest_c.execute(f'''SELECT type, required_id, next_event, gpt_dialogue
                                            FROM {table_name} 
                                            WHERE id=?''', (eid,))
                        row_evt = quest_c.fetchone()
                        if not row_evt:
                            continue

                        evt_type, req_id, next_evt, evt_dialogue = row_evt
                        if evt_type == 'interact' and str(req_id).strip() == str(npc_id):
                            # This is the quest event we want
                            relevant_quest_id = qid
                            relevant_event_id = eid
                            relevant_gpt_dialogue = evt_dialogue or ""
                            break
                    except sqlite3.Error as e:
                        print(f"[ERROR] talk_to_npc: cannot read quest_{qid}, event {eid}: {e}")

            # If we found a matching 'interact' event, show dialogue + advance quest
            if relevant_quest_id and relevant_event_id:
                if relevant_gpt_dialogue.strip():
                    await ctx.send(f"**[Quest {relevant_quest_id}, Interact Event]**\n{relevant_gpt_dialogue}")

                # Now retrieve the next_event using quest_c, not self.conn!
                table_name = f"quest_{relevant_quest_id}"
                quest_c.execute(f'''SELECT next_event 
                                    FROM {table_name} 
                                    WHERE id=?''', (relevant_event_id,))
                next_evt_row = quest_c.fetchone()

                if next_evt_row:
                    next_event_id = next_evt_row[0]
                    await self.advance_quest(ctx, player_name, int(relevant_quest_id), int(next_event_id))
                    await ctx.send(f"**Quest {relevant_quest_id}** advanced to event {next_event_id}!")

                # Close quest_conn and conn_npc, then return
                quest_conn.close()
                conn_npc.close()
                return

            # If NOT a quest 'interact', fallback to normal NPC dialogue
            c_npc.execute('''SELECT dialogue_topic_1, dialogue_topic_2, dialogue_topic_3, dialogue_topic_4, 
                                    quest_dialogue, quest_status, npc_story
                             FROM npc_table 
                             WHERE id = ?''',
                          (npc_id,))
            npc_data = c_npc.fetchone()

            if not npc_data:
                embed = discord.Embed(
                    title="Error",
                    description=f"NPC '{selected_npc_name}' not found in the database.",
                    color=discord.Color.red()
                )
                await ctx.send(embed=embed)
                return

            dialogue_topics = npc_data[:4]
            quest_dialogue = npc_data[4]
            npc_quest_status = npc_data[5]
            npc_story = npc_data[6]

            # Decide which response to give
            story_mode = "story" in user_input.lower()
            if story_mode and npc_story:
                response = npc_story
            elif npc_quest_status == "active":
                response = quest_dialogue
            elif npc_quest_status == "pending":
                response = "Still working on that quest, are you?"
            else:
                response = random.choice(dialogue_topics)

            embed_title = (
                f"Conversation with {selected_npc_name}"
                if not story_mode else
                f"Story of {selected_npc_name}"
            )
            response_color = discord.Color.green() if not story_mode else discord.Color.blue()
            response_message = (
                f"{selected_npc_name} says: \"{response}\""
                if not story_mode else
                f"{selected_npc_name}'s Story: \"{npc_story}\""
            )

            embed = discord.Embed(
                title=embed_title,
                color=response_color
            )

            # If the response is very long, split into 2000-char chunks
            for i in range(0, len(response_message), 2000):
                embed.description = response_message[i:i + 2000]
                await ctx.send(embed=embed)

        finally:
            # Ensure we close both DB connections
            quest_conn.close()
            conn_npc.close()

    async def handle_explore_event(self, ctx, player_name, quest_id, event_id, required_id, next_event_id):
        """
        Handle an 'explore' event. Exploration events typically complete
        automatically when the player arrives in the correct cell.

        This method will:
          1) Retrieve the gpt_dialogue from the quest's DB.
          2) Send that text to the player.
          3) Advance the quest to the `next_event_id`.
        """

        print(f"[DEBUG] handle_explore_event => quest {quest_id}, event {event_id}, required_id={required_id}")

        # 1) Open the quest database for this map
        quest_db_path = f"quests/{self.map_name}_quests.db"
        try:
            conn = sqlite3.connect(quest_db_path)
            c = conn.cursor()

            # 2) Fetch the GPT dialogue (if any) for this exact event
            table_name = f"quest_{quest_id}"
            c.execute(f"SELECT gpt_dialogue FROM {table_name} WHERE id=?", (event_id,))
            row = c.fetchone()
            if row and row[0]:
                gpt_dialogue = row[0].strip()
            else:
                gpt_dialogue = ""

        except sqlite3.Error as e:
            print(f"[ERROR] handle_explore_event: Could not fetch dialogue for quest {quest_id}, event {event_id}: {e}")
            gpt_dialogue = ""
        finally:
            conn.close()

        # 3) If we have a recorded Discord context for this player, send them the dialogue
        #    (In many setups, we store the latest "ctx" object in self.player_context[player_name])
        if player_name in self.player_context:
            if gpt_dialogue:
                # We can't use 'await' directly inside a non-async function,
                # so we schedule this with ensure_future:
                asyncio.ensure_future(
                    self.player_context[player_name].send(
                        f"**[Quest {quest_id}, Explore Event]**\n{gpt_dialogue}"
                    )
                )

        # 4) Advance the quest to the next event
        await self.advance_quest(ctx, player_name, quest_id, next_event_id)

        # Optionally, let the player know they've advanced
        if player_name in self.player_context:
            asyncio.ensure_future(
                self.player_context[player_name].send(
                    f"**Quest {quest_id}** advanced to event {next_event_id}!"
                )
            )

    async def sell_item(self, ctx, item_name):
        """Sell an item to a merchant."""
        player_name = ctx.author.display_name

        # Fetch the player's current cell
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()[0]

        # Check if the current location is a store
        cell_data = self.game_map.get(current_cell, {})
        #room_name = cell_data.get("room_name", "")
        room_name = cell_data.get("space_type", "")

        if not room_name.startswith("store"):
            await ctx.send("You can only sell items in a store.")
            return

        # Fetch the player's inventory
        inventory_table = f"{player_name}_inventory"
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()

        # Fetch all items of the specified type from the player's inventory, order by item_id descending
        c_inventory.execute(f'''SELECT * FROM {inventory_table} WHERE item_type = ? ORDER BY item_id DESC''',
                            (item_name,))
        inventory_items = c_inventory.fetchall()

        if not inventory_items:
            await ctx.send(f"You don't have any '{item_name}' to sell.")
            conn_inventory.close()
            return

        # Sell the item with the highest item_id (first in the list)
        item_to_sell = inventory_items[0]
        item_id = item_to_sell[0]  # Assuming item_id is the first column in the inventory table
        store_value = item_to_sell[18]  # Assuming Store_Value is at index 18
        sell_value = int(store_value * 0.9)  # Sell value is 90% of Store_Value

        # Remove the item from the player's inventory
        c_inventory.execute(f'''DELETE FROM {inventory_table} WHERE item_id = ?''', (item_id,))
        conn_inventory.commit()
        conn_inventory.close()

        # Update the game_item_table by removing the player's name from users_inventory
        conn_game_item = sqlite3.connect(self.item_db_file)
        c_game_item = conn_game_item.cursor()
        c_game_item.execute('''SELECT users_inventory FROM game_item_table WHERE item_id = ?''', (item_id,))
        users_inventory = c_game_item.fetchone()[0]

        if users_inventory:
            updated_users_inventory = ','.join([user for user in users_inventory.split(',') if user != player_name])
            c_game_item.execute('''UPDATE game_item_table SET users_inventory = ? WHERE item_id = ?''',
                                (updated_users_inventory, item_id))
            conn_game_item.commit()

        conn_game_item.close()

        # Add the sell value to the player's gold
        c.execute('''SELECT gold FROM players WHERE player_name = ?''', (player_name,))
        current_gold = c.fetchone()[0]
        new_gold = current_gold + sell_value
        c.execute('''UPDATE players SET gold = ? WHERE player_name = ?''', (new_gold, player_name))
        self.conn.commit()

        await ctx.send(f"You sold '{item_name}' for {sell_value} gold. You now have {new_gold} gold.")

    async def use_item(self, ctx, item_name):
        """Allow the player to use an item from their inventory."""
        player_name = ctx.author.display_name
        inventory_table = f"{player_name}_inventory"

        try:
            # Connect to the inventory database
            conn_inventory = sqlite3.connect('inventories_db/inventories.db')
            c_inventory = conn_inventory.cursor()

            # Search for the item in the player's inventory by name
            c_inventory.execute(f'''SELECT * FROM {inventory_table} WHERE item_type = ?''', (item_name,))
            item_data = c_inventory.fetchone()

            if not item_data:
                await ctx.send(f"Item '{item_name}' not found in your inventory.")
                conn_inventory.close()
                return

            # Extract necessary item attributes
            item_id = item_data[0]
            print(f"Item ID: {item_id}")
            category = item_data[-1]  # Assuming 'category' is the last column
            print(f"Category: {category}")
            hp_affect = item_data[11]  # HP_affect index
            print(f"Hp Affect: {hp_affect}")
            mp_affect = item_data[12]  # MP_affect index
            print(f"MP affect: {mp_affect}")
            status_cure = item_data[13]  # Status_Cure index
            print(f"status: {status_cure}")

            # Apply effects based on category
            if category == 'cons_hp':
                # Heal HP
                self.modify_player_hp(player_name, hp_affect)
                await ctx.send(f"You used '{item_name}' and restored {hp_affect} HP!")
            elif category == 'cons_mp':
                # Restore MP
                self.modify_player_mp(player_name, mp_affect)
                await ctx.send(f"You used '{item_name}' and restored {mp_affect} MP!")
            elif category == 'cons_status':
                # Cure status effect
                self.cure_player_status(player_name, status_cure)
                await ctx.send(f"You used '{item_name}' and cured your '{status_cure}' status!")
            else:
                await ctx.send(f"Item '{item_name}' cannot be used.")

            # Remove the item from inventory if it's consumable
            c_inventory.execute(f'''DELETE FROM {inventory_table} WHERE item_id = ?''', (item_id,))
            conn_inventory.commit()
            conn_inventory.close()

        except sqlite3.Error as e:
            await ctx.send(f"An error occurred while using the item: {e}")

    def modify_player_hp(self, player_name, hp_change):
        """Modify the player's HP by hp_change, ensuring it does not exceed max_hp or drop below 0."""
        try:
            c = self.conn.cursor()
            c.execute(f'''SELECT hp, max_hp FROM {player_name}_stats WHERE id = 1''')
            hp, max_hp = c.fetchone()

            new_hp = hp + hp_change
            new_hp = max(0, min(new_hp, max_hp))  # Ensure new_hp is between 0 and max_hp

            c.execute(f'''UPDATE {player_name}_stats SET hp = ? WHERE id = 1''', (new_hp,))
            self.conn.commit()
            print(f"{player_name}'s HP updated to {new_hp}/{max_hp}.")
        except sqlite3.Error as e:
            print(f"Error modifying player's HP: {e}")

    def modify_player_mp(self, player_name, mp_change):
        """Modify the player's MP by mp_change, ensuring it does not exceed max_mp or drop below 0."""
        try:
            c = self.conn.cursor()
            c.execute(f'''SELECT mp, max_mp FROM {player_name}_stats WHERE id = 1''')
            mp, max_mp = c.fetchone()

            new_mp = mp + mp_change
            new_mp = max(0, min(new_mp, max_mp))  # Ensure new_mp is between 0 and max_mp

            c.execute(f'''UPDATE {player_name}_stats SET mp = ? WHERE id = 1''', (new_mp,))
            self.conn.commit()
            print(f"{player_name}'s MP updated to {new_mp}/{max_mp}.")
        except sqlite3.Error as e:
            print(f"Error modifying player's MP: {e}")

    def cure_player_status(self, player_name, status_to_cure):
        """Cure the player's status effect if it matches status_to_cure."""
        try:
            c = self.conn.cursor()
            c.execute(f'''SELECT status_effect FROM {player_name}_stats WHERE id = 1''')
            current_status = c.fetchone()[0]

            if current_status == status_to_cure:
                c.execute(f'''UPDATE {player_name}_stats SET status_effect = ? WHERE id = 1''', ('none',))
                self.conn.commit()
                print(f"{player_name}'s status effect '{status_to_cure}' has been cured.")
                return True
            else:
                print(f"{player_name} does not have the status effect '{status_to_cure}' to cure.")
                return False
        except sqlite3.Error as e:
            print(f"Error curing player's status effect: {e}")
            return False

    async def look(self, ctx, target=None):
        """Provide information about the current cell or a specific item/NPC."""
        player_name = ctx.author.display_name
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()

        if current_cell:
            current_cell = current_cell[0]
            cell_data = self.game_map.get(current_cell, {})

            if not target:
                # Display the current cell description
                await self.display_cell(ctx, current_cell)
            else:
                # Lowercase and remove punctuation from target
                target_item = re.sub(r'[^\w\s]', '', target.lower())

                # Check if the target is an NPC in the current cell
                npcs_in_cell = cell_data.get("npcs", [])
                for npc_name in npcs_in_cell:
                    if target_item in npc_name.lower():
                        # Load the appropriate NPC table based on the map name
                        map_name = os.path.splitext(os.path.basename(self.map_file))[0]
                        npc_db_file = f'npc_dbs/{map_name}_npc_table.db'
                        conn_npc = sqlite3.connect(npc_db_file)
                        c_npc = conn_npc.cursor()

                        # Fetch the NPC's description and other details
                        c_npc.execute(
                            '''SELECT gpt_description, is_merchant, merchandise FROM npc_table WHERE npc_character_name = ?''',
                            (npc_name,))
                        npc_data = c_npc.fetchone()

                        if npc_data:
                            npc_description, is_merchant, merchandise = npc_data

                            embed = discord.Embed(
                                title=f"{npc_name}",
                                description=npc_description,
                                color=discord.Color.blue()
                            )

                            if int(is_merchant) == 1:  # Only show merchandise if is_merchant is 1
                                if merchandise:  # Check if merchandise is not None
                                    items = merchandise.split(', ')
                                    conn_item = sqlite3.connect(self.item_db_file)
                                    c_item = conn_item.cursor()
                                    merch_details = ""
                                    for item_entry in items:
                                        item_id_match = re.search(r'ID: (\d+)', item_entry)
                                        if item_id_match:
                                            item_id = item_id_match.group(1)
                                            c_item.execute(
                                                '''SELECT item_type, Store_Value FROM game_item_table WHERE item_id = ?''',
                                                (item_id,))
                                            item_data = c_item.fetchone()
                                            if item_data:
                                                item_name, store_value = item_data
                                                merch_details += f"- **{item_name}** (Price: {store_value} coins)\n"
                                    conn_item.close()
                                    embed.add_field(name="Merchant's Warez",
                                                    value=merch_details or "No items available.")
                                else:
                                    embed.add_field(name="Merchant's Warez",
                                                    value="This merchant currently has no items for sale.")

                            await ctx.send(embed=embed)
                        else:
                            await ctx.send(f"No detailed description found for {npc_name}.")

                        conn_npc.close()
                        return

                # Fetch items in the current cell from game_item_table based on current_location
                conn = sqlite3.connect(self.item_db_file)
                c_item = conn.cursor()
                c_item.execute(
                    '''SELECT item_id, item_type, gpt_rewrite FROM game_item_table WHERE current_location = ?''',
                    (current_cell,))
                items_in_cell = c_item.fetchall()

                # Check if the item is in the player's inventory
                inventory_table = f"{player_name}_inventory"
                conn_inventory = sqlite3.connect('inventories_db/inventories.db')
                c_inventory = conn_inventory.cursor()
                c_inventory.execute(f'''SELECT item_id FROM {inventory_table}''')
                inventory_items = [row[0] for row in c_inventory.fetchall()]
                conn_inventory.close()

                # Find the item in the cell or in the inventory
                found_item = None
                description = None
                for item_id, item_type, gpt_rewrite in items_in_cell:
                    if target_item in item_type.lower():
                        if item_id in inventory_items:
                            await ctx.send(f"You already have '{target}' in your inventory.")
                            conn.close()
                            return
                        found_item = item_type
                        description = gpt_rewrite or f"{found_item} is here. Description: A mysterious object."
                        break

                if found_item:
                    embed = discord.Embed(
                        title=f"{found_item}",
                        description=description,
                        color=discord.Color.green()
                    )
                    await ctx.send(embed=embed)
                else:
                    await ctx.send(f"{target} not found in this cell or you may already have it in your inventory.")
                conn.close()
        else:
            await ctx.send(f"Player {ctx.author.display_name} not found. Use !createplayer to create a new player.")


    def update_player_location(self, player_name, new_cell):
        """Update the player's current cell location and add the cell to explored cells."""
        try:
            c = self.conn.cursor()
            c.execute(f'''SELECT explored_cells FROM {player_name}_stats WHERE id = 1''')
            explored_cells = c.fetchone()[0]

            if explored_cells:
                discovered_cells = set(explored_cells.strip('()').split('),('))  # Split and convert to a set
            else:
                discovered_cells = set()

            # Format the new cell properly and add to the set
            new_cell_formatted = f"{new_cell}"
            discovered_cells.add(new_cell_formatted)
            updated_explored_cells = ','.join([f"({cell})" for cell in discovered_cells])

            # Update the current cell and explored cells in the database
            c.execute(f'''UPDATE {player_name}_stats SET current_cell = ?, explored_cells = ? WHERE id = 1''',
                      (new_cell, updated_explored_cells))
            c.execute('''UPDATE players SET current_cell = ? WHERE player_name = ?''', (new_cell, player_name))
            self.conn.commit()
            print(f"Player {player_name}'s location updated to {new_cell}. Explored cells: {updated_explored_cells}")
        except sqlite3.Error as e:
            print(f"Error updating player's location: {e}")

    async def display_cell(self, ctx=None, cell=None, player_name=None):
        """Display the current cell description and available directions."""
        # Determine the player_name
        if player_name is None:
            if ctx:
                player_name = ctx.author.display_name
            else:
                print("display_cell called without ctx or player_name")
                return

        # Fetch cell data
        cell_data = self.game_map.get(cell, {})
        description = cell_data.get("gpt_cell_description", "An empty space.")
        npcs = cell_data.get("npcs", [])
        adjacent_rooms = cell_data.get("adjacent_rooms", [])
        players_in_cell = self.get_players_in_cell(cell, exclude_player=player_name)
        players_text = f"You are here with: {', '.join(players_in_cell)}" if players_in_cell else ""

        # Fetch items in the current cell from game_item_table based on current_location
        conn = sqlite3.connect(self.item_db_file)
        c = conn.cursor()
        c.execute('''SELECT item_type FROM game_item_table WHERE current_location = ?''', (cell,))
        items_in_cell = c.fetchall()
        conn.close()

        # Fetch player's inventory to filter out items already picked up based on item_type
        inventory_table = f"{player_name}_inventory"
        conn_inventory_db = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory_db.cursor()
        c_inventory.execute(f'''SELECT item_type FROM {inventory_table}''')
        inventory_items = [row[0].lower() for row in c_inventory.fetchall()]
        conn_inventory_db.close()

        # Filter out items that are already in the player's inventory based on item_type
        visible_items = [item[0] for item in items_in_cell if item[0].lower() not in inventory_items]
        items_text = f"Items here: {', '.join(visible_items)}" if visible_items else "No items here."

        npcs_text = f"NPCs here: {', '.join(npcs)}" if npcs else "No NPCs here."

        # Attempt to fetch enemies from player_battle_states if applicable
        enemies = self.player_battle_states.get(player_name, {}).get('enemies', [])
        enemy_text = (
            f"Enemies here: {', '.join(['{}: {}'.format(enemy['enemy_name'], enemy['enemy_sub_type']) for enemy in enemies])}"
            if enemies else "No enemies here."
        )

        # Calculate available directions
        direction_map = {
            (1, 0): "east",
            (-1, 0): "west",
            (0, 1): "south",
            (0, -1): "north"
        }
        directions = []
        curr_x, curr_y = map(int, cell.split(","))
        for room in adjacent_rooms:
            if self.game_map[room]["type"] != "empty":  # Ensure non-traversable cells are excluded
                x, y = map(int, room.split(","))
                dx = x - curr_x
                dy = y - curr_y
                if (dx, dy) in direction_map:
                    directions.append(direction_map[(dx, dy)])

        # Create the embed
        embed = discord.Embed(
            title=f"Location: {cell}",
            description=description,
            color=discord.Color.dark_gray()
        )
        embed.add_field(name="Players", value=players_text if players_text else "No other players here.")
        embed.add_field(name="Items", value=items_text)
        embed.add_field(name="NPCs", value=npcs_text)
        embed.add_field(name="Enemies", value=enemy_text)
        embed.add_field(
            name="Available Directions",
            value=", ".join(directions) if directions else "No directions available"
        )

        # Send the embed
        if ctx:
            await ctx.send(embed=embed)
        else:
            # Fetch the player's Discord ID from the database
            c = self.conn.cursor()
            c.execute('''SELECT discord_id FROM players WHERE player_name = ?''', (player_name,))
            result = c.fetchone()
            if result:
                discord_id = result[0]
                try:
                    user = await self.bot.fetch_user(discord_id)
                    if user:
                        await user.send(embed=embed)
                    else:
                        print(f"User not found for discord_id {discord_id}")
                except discord.Forbidden:
                    print(f"Cannot send message to {player_name}. They might have DMs disabled.")
            else:
                print(f"Player {player_name} not found in database.")





    def get_players_in_cell(self, cell, exclude_player=None):
        """Get the list of players in the specified cell."""
        try:
            c = self.conn.cursor()
            c.execute(f'''SELECT player_name FROM players WHERE current_cell = ?''', (cell,))
            players = c.fetchall()
            if exclude_player:
                return [player[0] for player in players if player[0] != exclude_player]
            return [player[0] for player in players]
        except sqlite3.Error as e:
            print(f"Error getting players in cell: {e}")
            return []

    async def send_message_to_player(self, sender, receiver_name, message):
        """Send a message from one player to another."""
        c = self.conn.cursor()
        c.execute('''SELECT discord_id FROM players WHERE player_name = ?''', (receiver_name,))
        receiver_id = c.fetchone()

        if receiver_id:
            receiver_id = receiver_id[0]
            receiver = await bot.fetch_user(receiver_id)
            embed = discord.Embed(
                title=f"Message from {sender}",
                description=message,
                color=discord.Color.blue()
            )
            try:
                await receiver.send(embed=embed)
                return True
            except discord.Forbidden:
                return False
        return False

    async def say(self, ctx, target_name=None, message=None):
        """Allow players to speak to others in the same cell."""
        sender_name = ctx.author.display_name

        # Extract the message if target_name is None
        if target_name is None:
            target_name, message = self.extract_target_name_and_message(message)

        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (sender_name,))
        sender_cell = c.fetchone()

        if sender_cell:
            sender_cell = sender_cell[0]

            if target_name:
                c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (target_name,))
                target_cell = c.fetchone()

                if target_cell:
                    target_cell = target_cell[0]
                    if sender_cell == target_cell:
                        if await self.send_message_to_player(sender_name, target_name, message):
                            await ctx.send(f"You said to {target_name}: {message}")
                        else:
                            await ctx.send(f"Could not send message to {target_name}.")
                    else:
                        await ctx.send(f"{target_name} is not close enough to hear you.")
                else:
                    await ctx.send(f"Player {target_name} does not exist.")
            else:
                c.execute('''SELECT player_name FROM players WHERE current_cell = ?''', (sender_cell,))
                players_in_cell = c.fetchall()
                for player in players_in_cell:
                    player_name = player[0]
                    if player_name != sender_name:
                        await self.send_message_to_player(sender_name, player_name, message)
                await ctx.send(f"You said to everyone: {message}")
        else:
            await ctx.send(f"Player {sender_name} not found. Use !createplayer to create a new player.")

    def extract_target_name_and_message(self, message):
        """Extract target name and message from the combined message."""
        if message and message.startswith("!"):
            parts = message.split(" ", 1)
            if len(parts) == 2:
                target_name = parts[0][1:]
                message = parts[1]
                return target_name, message
        return None, message

    def drop_item_from_inventory(self, player_name, item_name):
        """Drop an item from the player's inventory, updating its location to the player's current cell, with restrictions in stores."""
        inventory_table = f"{player_name}_inventory"

        try:
            # Connect to the players database to check the current cell
            conn_player = sqlite3.connect('players_db/players.db')
            c_player = conn_player.cursor()
            c_player.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
            current_cell = c_player.fetchone()[0]
            conn_player.close()

            # Get the room name of the current cell to check if it's a store
            cell_data = self.game_map.get(current_cell, {})
            #room_name = cell_data.get("room_name", "")
            room_name = cell_data.get("space_type", "")

            if room_name.lower().startswith("store"):
                return f"You can't drop items here. Please leave the store to drop '{item_name}'."

            # Connect to the inventory database
            conn_inventory = sqlite3.connect('inventories_db/inventories.db')
            c_inventory = conn_inventory.cursor()

            # Check if the item exists in the player's inventory
            c_inventory.execute(f'''SELECT item_id, item_type FROM {inventory_table} WHERE item_type = ?''',
                                (item_name,))
            item_data = c_inventory.fetchone()

            if not item_data:
                conn_inventory.close()
                return f"You don't have an item called '{item_name}' in your inventory."

            item_id, item_type = item_data

            # Remove the item from the player's inventory
            c_inventory.execute(f'''DELETE FROM {inventory_table} WHERE item_id = ?''', (item_id,))
            conn_inventory.commit()
            conn_inventory.close()
            print(f"Item {item_name} (ID: {item_id}) removed from {player_name}'s inventory.")

            # Update the `users_inventory` and `current_location` in the game_item_table
            conn_game_item = sqlite3.connect(self.item_db_file)
            c_game_item = conn_game_item.cursor()

            # Fetch the current users_inventory and current_location for the item
            c_game_item.execute('''SELECT users_inventory, current_location FROM game_item_table WHERE item_id = ?''',
                                (item_id,))
            users_inventory, current_location = c_game_item.fetchone()

            # Remove the player's name from the users_inventory list
            if users_inventory:
                updated_users_inventory = ','.join([user for user in users_inventory.split(',') if user != player_name])

            # Update the users_inventory and current_location in the game_item_table
            c_game_item.execute(
                '''UPDATE game_item_table SET users_inventory = ?, current_location = ? WHERE item_id = ?''',
                (updated_users_inventory, current_cell, item_id))
            conn_game_item.commit()
            conn_game_item.close()

            print(
                f"Updated game_item_table for item_id {item_id}: users_inventory = '{updated_users_inventory}', current_location = '{current_cell}'")

            return f"You have dropped '{item_name}' in the current cell."

        except sqlite3.Error as e:
            return f"An error occurred while dropping the item: {e}"



    async def warp_player(self, ctx, target_cell):
        """Warp the player to the specified cell."""
        player_name = ctx.author.display_name

        # Check if the player exists in the players table
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        player_exists = c.fetchone()

        if not player_exists:
            await ctx.send(
                f"Player {player_name} not found. Please use the `!createplayer` command to create a player first.")
            return

        # Check if the target cell exists in the game map
        if target_cell not in self.game_map:
            await ctx.send(f"The cell {target_cell} does not exist in the game map.")
            return

        # Check if the target cell is a traversable cell (i.e., not 'empty')
        if self.game_map[target_cell]["type"] == "empty":
            await ctx.send(f"The cell {target_cell} is not a traversable location.")
            return

        # Update the player's location to the target cell
        self.update_player_location(player_name, target_cell)

        # Display the new cell's description
        await self.display_cell(ctx, target_cell)
        await ctx.send(f"You have been warped to cell {target_cell}.")

    async def display_merchandise(self, ctx, page: int = 1):
        """Display all unique items for sale in the current store with pagination."""
        player_name = ctx.author.display_name

        # Fetch the player's current cell
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()[0]

        # Check if the current location is a store
        cell_data = self.game_map.get(current_cell, {})
        #room_name = cell_data.get("room_name", "")
        room_name = cell_data.get("space_type", "")

        if not room_name.startswith("store"):
            await ctx.send("You can only view merchandise in a store.")
            return

        # Fetch items in the current cell from game_item_table based on current_location
        conn_game_item = sqlite3.connect(self.item_db_file)
        c_game_item = conn_game_item.cursor()
        c_game_item.execute('''SELECT item_type, item_description, Store_Value, HP_affect, MP_affect, 
                                      Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def, Status_Cure, category
                               FROM game_item_table WHERE current_location = ?''', (current_cell,))
        items_in_cell = c_game_item.fetchall()
        conn_game_item.close()

        # Filter and display only unique items in specified categories
        allowed_categories = ['consumable', 'armor', 'weapon']
        unique_items = {}

        for item in items_in_cell:
            item_type, description, store_value, hp_affect, mp_affect, attack_pwr, attack_def, magic_pwr, magic_def, status_cure, category = item
            if category in allowed_categories and item_type not in unique_items:
                unique_items[item_type] = {
                    "description": description,
                    "store_value": store_value,
                    "hp_affect": hp_affect,
                    "mp_affect": mp_affect,
                    "attack_pwr": attack_pwr,
                    "attack_def": attack_def,
                    "magic_pwr": magic_pwr,
                    "magic_def": magic_def,
                    "status_cure": status_cure,
                    "category": category
                }

        if not unique_items:
            await ctx.send("This store has no items for sale in the allowed categories.")
            return

        # Format items into a table-like structure
        def format_item(name, details):
            table = (
                f"Type         | HP   | MP   | Atk   | Def\n"
                f"----------------------------------------\n"
                f"{name:<12} | {details['hp_affect']:<4} | {details['mp_affect']:<4} | "
                f"{details['attack_pwr']}/{details['magic_pwr']:<6} | {details['attack_def']}/{details['magic_def']:<6}\n"
                f"Category     | {details['category']}\n"
                f"Cost         | {details['store_value']} gold\n"
                f"Status Cure  | {details['status_cure']}\n"
                f"----------------------------------------"
            )
            return f"**{name}**\n```{table}```"

        # Combine all formatted items into a list
        item_lines = []
        for item_type, details in unique_items.items():
            item_lines.append(format_item(item_type, details))

        # Paginate the items
        item_str = "\n".join(item_lines)
        pages = [item_str[i:i + 3750] for i in range(0, len(item_str), 3750)]  # Character limit buffer
        total_pages = len(pages)

        # Validate the page number
        if page < 1 or page > total_pages:
            await ctx.send(f"Page {page} does not exist. There are {total_pages} pages in this store.")
            return

        # Display the requested page
        embed = discord.Embed(
            title=f"Merchandise Available in {room_name} (Page {page}/{total_pages})",
            description=pages[page - 1],
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)



    async def equip(self, ctx, item_name: str):
        """Equip an item from your inventory."""
        player_name = ctx.author.display_name
        inventory_table = f"{player_name}_inventory"
        stats_table = f"{player_name}_stats"

        try:
            # Connect to the inventory database
            conn_inventory = sqlite3.connect('inventories_db/inventories.db')
            c_inventory = conn_inventory.cursor()

            # Search for the item in the player's inventory by name
            c_inventory.execute(f'''SELECT item_id, item_type, category FROM {inventory_table} WHERE item_type = ?''', (item_name,))
            item_data = c_inventory.fetchone()
            conn_inventory.close()

            if not item_data:
                await ctx.send(f"Item '{item_name}' not found in your inventory.")
                return

            item_id, item_type, category = item_data

            # Connect to the stats database
            conn_stats = sqlite3.connect('players_db/players.db')
            c_stats = conn_stats.cursor()

            # Check what the player currently has equipped
            c_stats.execute(f'''SELECT equipped_weapon, equipped_armor FROM {stats_table} WHERE id = 1''')
            equipped_weapon, equipped_armor = c_stats.fetchone()

            # Determine whether the item is a weapon or armor
            if category == 'weapon':
                if equipped_weapon:
                    # Unequip the currently equipped weapon
                    await self.unequip(ctx, item_type="weapon")

                # Equip the new weapon
                c_stats.execute(f'''UPDATE {stats_table} SET equipped_weapon = ? WHERE id = 1''', (item_id,))
                await ctx.send(f"You equipped {item_name}.")

            elif category == 'armor':
                if equipped_armor:
                    # Unequip the currently equipped armor
                    await self.unequip(ctx, item_type="armor")

                # Equip the new armor
                c_stats.execute(f'''UPDATE {stats_table} SET equipped_armor = ? WHERE id = 1''', (item_id,))
                await ctx.send(f"You equipped {item_name}.")

            conn_stats.commit()
            conn_stats.close()

        except sqlite3.Error as e:
            await ctx.send(f"An error occurred while equipping the item: {e}")

    async def unequip(self, ctx, item_id: int, item_category: str, item_name: str):
        """Unequip an item from the player's equipment."""
        player_name = ctx.author.display_name
        stats_table = f"{player_name}_stats"

        try:
            # Connect to the stats database
            conn_stats = sqlite3.connect('players_db/players.db')
            c_stats = conn_stats.cursor()

            if item_category == 'weapon':
                # Check if this is the equipped weapon
                c_stats.execute(f'''SELECT equipped_weapon FROM {stats_table} WHERE id = 1''')
                equipped_weapon = c_stats.fetchone()[0]

                if equipped_weapon == item_id:
                    # Unequip the weapon
                    c_stats.execute(f'''UPDATE {stats_table} SET equipped_weapon = NULL WHERE id = 1''')
                    conn_stats.commit()
                    await ctx.send(f"You unequipped your {item_name}.")
                else:
                    await ctx.send(f"{item_name} is not currently equipped.")

            elif item_category == 'armor':
                # Check if this is the equipped armor
                c_stats.execute(f'''SELECT equipped_armor FROM {stats_table} WHERE id = 1''')
                equipped_armor = c_stats.fetchone()[0]

                if equipped_armor == item_id:
                    # Unequip the armor
                    c_stats.execute(f'''UPDATE {stats_table} SET equipped_armor = NULL WHERE id = 1''')
                    conn_stats.commit()
                    await ctx.send(f"You unequipped your {item_name}.")
                else:
                    await ctx.send(f"{item_name} is not currently equipped.")

            conn_stats.close()

        except sqlite3.Error as e:
            await ctx.send(f"An error occurred while unequipping the {item_name}: {e}")




    ################################### Battle System ######################################

    async def random_battle(self, ctx):
        """Set up and start a randomized battle. If the player is in a real party (more than one member), start a party battle, otherwise single-player."""
        player_name = ctx.author.display_name

        # Determine if the player is in a party and how many members are in it
        party_id = None
        party_size = 0
        for pid, members in self.parties.items():
            if player_name in members:
                party_id = pid
                party_size = len(members)
                break

        existing_enemy_names = set()  # Track used names for unique naming
        enemies = [await self.get_random_enemy(player_name, existing_enemy_names) for _ in range(random.randint(1, 4))]

        # Check party size to decide battle mode
        if party_id is not None and party_size > 1:
            # Player is in a party with more than one member, start a party battle
            await self.start_party_battle(ctx, party_id, enemies)
        else:
            # Player is solo (or effectively solo since no other party members are present)
            await self.battle(ctx, enemies)

    def create_enemy_party(self, enemies):
        enemy_party_id = some_unique_id()  # generate unique ID
        self.party_battle_states[enemy_party_id] = {
            'enemies': [],  # might be optional if we're storing them as members
            'party_members': {},  # store enemies as members here
            'battle_active': True,
            'turn_lock': asyncio.Event(),
            'enemy_tasks': [],
            'turn_count': 0,
            'is_enemy_party': True  # indicate this is an enemy group
        }

        # Populate party_members with enemy data, keyed by enemy name:
        for enemy in enemies:
            self.party_battle_states[enemy_party_id]['party_members'][enemy['enemy_name']] = {
                'hp': enemy['current_hp'],
                'max_hp': enemy['total_hp'],
                'mp': enemy['current_mp'],
                'max_mp': enemy['total_mp'],
                'attack_power': enemy['phys_pwr'],
                'magic_power': enemy['magic_pwr'],
                'defense': enemy['phys_def'],
                'magic_defense': enemy['magic_def'],
                'luck': enemy.get('luck', 0),
                'level': enemy.get('current_level', 1),
                'buffs': {},
                'debuffs': {},
                'status_effects': {},
                # base stats for resetting
                'base_attack': enemy['phys_pwr'],
                'base_defense': enemy['phys_def'],
                'base_magic_power': enemy['magic_pwr'],
                'base_magic_defense': enemy['magic_def'],
                'base_luck': enemy.get('luck', 0)
            }

        return enemy_party_id

    async def start_party_battle(self, ctx, party_id, enemies):
        """Initialize a party battle for all members of the specified party."""
        party_members = self.parties[party_id]

        # Create the party battle state
        self.party_battle_states[party_id] = {
            'enemies': enemies,
            'party_members': {},  # Will hold stats for each member similar to single-player
            'battle_active': True,
            'turn_lock': asyncio.Event(),
            'enemy_tasks': [],
            'turn_count': 0,
        }

        # Load each party member's stats
        c = self.conn.cursor()
        for member in party_members:
            c.execute(f'''
                SELECT hp, max_hp, mp, max_mp, attack_power, magic_power, defense, magic_defense, luck, current_level
                FROM {member}_stats WHERE id = 1
            ''')
            (hp, max_hp, mp, max_mp, ap, mpw, df, mdf, luck, lvl) = c.fetchone()

            self.party_battle_states[party_id]['party_members'][member] = {
                'hp': hp,
                'max_hp': max_hp,
                'mp': mp,
                'max_mp': max_mp,
                'attack_power': ap,
                'magic_power': mpw,
                'defense': df,
                'magic_defense': mdf,
                'luck': luck,
                'level': lvl,
                'buffs': {},
                'debuffs': {},
                'status_effects': {},
                # Store base stats for buff resetting
                'base_attack': ap,
                'base_defense': df,
                'base_magic_power': mpw,
                'base_magic_defense': mdf,
                'base_luck': luck
            }

        # Display enemies and party info
        embed = discord.Embed(
            title="⚔️ A Party Battle Begins!",
            description="The party faces multiple enemies!",
            color=discord.Color.red()
        )
        for enemy in enemies:
            embed.add_field(
                name=enemy['enemy_name'],
                value=f"Type: {enemy['enemy_sub_type']}\nHP: {enemy['current_hp']}/{enemy['total_hp']}",
                inline=False
            )
        await self.broadcast_message(ctx, party_id, embed=embed)
        #await ctx.send(embed=embed)


        # Start enemy attack tasks
        for enemy in enemies:
            task = asyncio.create_task(self.enemy_attack_party(ctx, party_id, enemy))
            self.party_battle_states[party_id]['enemy_tasks'].append(task)

        # Begin turn processing
        await self.process_party_turns(ctx, party_id)

    def find_party_member_by_name(self, party_id, target_name):
        """Find a party member by name in the specified party, case-insensitive.
           This now works for both player and enemy parties."""
        # Get the party state
        if party_id not in self.party_battle_states:
            return None

        state = self.party_battle_states[party_id]
        members = state['party_members']  # Works for both player and enemy parties

        # Case-insensitive search
        target_lower = target_name.lower()
        for member_name in members.keys():
            if member_name.lower() == target_lower:
                return member_name

        return None


    async def process_party_turns(self, ctx, party_id):
        """Handle turn-by-turn actions for a party-based battle (player parties or enemy parties)."""
        while party_id in self.party_battle_states and self.party_battle_states[party_id]['battle_active']:
            if party_id not in self.party_battle_states:
                return
            state = self.party_battle_states[party_id]
            enemies = state['enemies']
            members = state['party_members']
            is_enemy_party = state.get('is_enemy_party', False)

            # Check victory/defeat conditions
            # For a player party, victory means all enemies defeated, defeat means all players defeated.
            # For an enemy party, you might define similar conditions. For simplicity, let's assume:
            # - If it's an enemy party: victory = all player's side units are defeated, defeat = all enemy units defeated.
            # This might depend on how you're structuring encounters.
            if party_id not in self.party_battle_states:
                return
            # For now, assume same logic: if all enemies are dead => party victorious, if all party members are dead => defeat.
            if all(e['current_hp'] <= 0 for e in enemies):
                # Victory
                state['battle_active'] = False
                for task in state['enemy_tasks']:
                    task.cancel()
                # If it's a player party, award_party_exp
                if not is_enemy_party:
                    await self.award_party_exp(ctx, party_id, enemies)
                del self.party_battle_states[party_id]
                return

            if all(m_data['hp'] <= 0 for m_data in members.values()):
                # Defeat
                state['battle_active'] = False
                for task in state['enemy_tasks']:
                    task.cancel()
                await self.broadcast_to_party(party_id, "All party members have been defeated...")
                # Handle defeat (e.g., load saves or restart)
                del self.party_battle_states[party_id]
                return

            # Apply buffs/debuffs at start of round
            self.apply_party_buffs_debuffs(party_id)
            await self.apply_party_status_effects(ctx, party_id)

            # If this is a player-controlled party
            if not is_enemy_party:
                # Player turns
                for member_name, mdata in members.items():
                    if mdata['hp'] > 0:
                        prompt_embed = discord.Embed(
                            title=f"🎮 {member_name}'s Turn",
                            description=(
                                "Choose an action:\n"
                                "`!attack [enemy_name]` - Attack an enemy\n"
                                "`!skill [skill_name] [target]` - Use a skill (target can be enemy or ally if support/heal)\n"
                                "`!defend` - Defend\n"
                                "`!escape` - Attempt to flee\n"
                                "`!throw [item_name] [target_enemy]` - Throw a damage_cons item at an enemy\n"
                            ),
                            color=discord.Color.gold()
                        )

                        await self.broadcast_message(ctx, party_id, embed=prompt_embed)

                        try:
                            msg = await self.bot.wait_for('message',
                                                          check=lambda m: m.author.display_name == member_name,
                                                          timeout=30)
                        except asyncio.TimeoutError:
                            await self.broadcast_message(ctx, party_id, content=f"{member_name} hesitated!")
                            continue

                        action = msg.content.lower()

                        # Determine what the action does
                        await self.process_party_member_action(ctx, party_id, member_name, action)

            else:
                # Enemy party scenario: each enemy member acts via AI
                # Similar to enemy_attack_party logic, but now for each member in party_members
                for member_name, mdata in members.items():
                    if mdata['hp'] > 0:
                        # Enemy party members (which are effectively enemies)
                        # Decide action based on AI logic: They can attack, use skills, etc.

                        # For simplicity, let's say they always pick a target from the enemies list (which might represent the player's side in a future scenario)
                        # You need to define what "enemies" means here. If this "enemy party" is actually the enemies that the player is fighting,
                        # then you might need a different structure. Possibly "opposing_units" or something else.

                        # Just as an example:
                        living_enemies = [e for e in enemies if e['current_hp'] > 0]
                        if not living_enemies:
                            # No enemies left, they win
                            continue

                        # Pick a random target
                        target_unit = random.choice(living_enemies)

                        # Build attacker and target dicts
                        attacker = {
                            'name': member_name,
                            'current_hp': mdata['hp'],
                            'total_hp': mdata['max_hp'],
                            'attack_power': mdata['attack_power'],
                            'magic_power': mdata['magic_power'],
                            'luck': mdata['luck'],
                            # 'is_enemy': True if you consider them enemies as well.
                        }
                        target = {
                            'name': target_unit['enemy_name'],
                            'current_hp': target_unit['current_hp'],
                            'total_hp': target_unit['total_hp'],
                            'defense': target_unit.get('phys_def', 0),
                            'magic_defense': target_unit.get('magic_def', 0),
                            'enemy_sub_type': target_unit.get('enemy_sub_type', '')
                        }

                        # Decide action: basic attack for now
                        # You can implement decide_enemy_skill or similar for enemy parties.
                        self.perform_attack(ctx, attacker, target, attack_type='attack', party_id=party_id)
                        target_unit['current_hp'] = target['current_hp']

                        if target_unit['current_hp'] <= 0:
                            await self.broadcast_message(ctx, party_id,
                                                         content=f"{member_name} defeated {target_unit['enemy_name']}!")

            # After all members act (player or enemy), let the enemy tasks proceed
            state['turn_count'] += 1
            state['turn_lock'].set()  # Allow enemies to act if needed
            await asyncio.sleep(1)



    async def process_party_member_action(self, ctx, party_id, member_name, action_str):
        if party_id not in self.party_battle_states:
            # The battle might have ended (e.g., escape)
            return
        state = self.party_battle_states[party_id]
        enemies = state['enemies']
        members = state['party_members']

        action_str = action_str.strip().lower()

        if action_str.startswith("!attack"):
            target_name = action_str[7:].strip()
            target_enemy = self.find_enemy_by_name(enemies, target_name)
            if not target_enemy:
                # Attack weakest enemy if no valid target
                target_enemy = min((e for e in enemies if e['current_hp'] > 0), key=lambda e: e['current_hp'],
                                   default=None)

            if target_enemy and target_enemy['current_hp'] > 0:
                attacker = self.build_party_attacker_dict(party_id, member_name)
                target = self.build_enemy_target_dict(target_enemy)
                self.perform_attack(ctx, attacker, target, party_id=party_id)  ### <<< add party_id here too
                target_enemy['current_hp'] = target['current_hp']
                if target_enemy['current_hp'] <= 0:
                    await self.broadcast_message(ctx, party_id, content=f"{member_name} defeated {target_enemy['enemy_name']}!")
            else:
                await self.broadcast_message(ctx, party_id,
                                             content="No valid enemy target found or it’s already defeated.")

        elif action_str.startswith("!skill"):
            content = action_str[6:].strip()
            if not content:
                await self.broadcast_message(ctx, party_id,
                                             content="Please specify the skill name. `!skill [skill_name] [target]`")
                return
            await self.handle_party_skill(ctx, party_id, member_name, content)

        elif action_str == "!defend":
            mdata = members[member_name]
            mdata['buffs']['defense'] = {'amount': 10, 'turns_remaining': 1}
            await self.broadcast_message(ctx, party_id,
                                         content=f"{member_name} takes a defensive stance, raising their defense!")

        elif action_str == "!escape":
            await self.escape_party_battle(ctx, party_id)

        elif action_str.startswith("!throw"):
            content = action_str[6:].strip()
            if not content:
                await self.broadcast_message(ctx, party_id,
                                             content="Specify an item to throw. `!throw [item_name] [enemy_name]`")
                return
            await self.handle_party_throw(ctx, party_id, member_name, content)

        elif action_str.startswith("!enemy"):
            return

        else:
            await self.broadcast_message(ctx, party_id,
                                         content="Invalid command. Please use `!attack`, `!skill`, `!defend`, `!escape`, or `!throw`.")


    ###< START NEW METHOD
    async def escape_party_battle(self, ctx, party_id):
        """Handle escaping from a party battle. All party members flee and pay a small gold penalty."""

        # Retrieve the party state
        state = self.party_battle_states.get(party_id)
        if not state or not state['battle_active']:
            await self.broadcast_message(ctx, party_id, content="The battle is not active or already ended.")
            return

        # Mark the battle as ended
        state['battle_active'] = False

        # Cancel enemy tasks
        for task in state['enemy_tasks']:
            task.cancel()

        # Apply escape penalty to each party member
        party_members = self.parties.get(party_id, [])
        for member in party_members:
            c = self.conn.cursor()
            c.execute('''SELECT gold FROM players WHERE player_name = ?''', (member,))
            current_gold = c.fetchone()[0]
            escape_penalty = max(1, int(current_gold * 0.01))  # 1% gold penalty
            new_gold = max(0, current_gold - escape_penalty)
            c.execute('''UPDATE players SET gold = ? WHERE player_name = ?''', (new_gold, member))
            self.conn.commit()

            await self.send_message_to_player(
                "System",
                member,
                f"You fled the battle, costing you {escape_penalty} gold. You now have {new_gold} gold remaining. No rewards or EXP were gained."
            )

        # Notify the party in the battle channel
        await self.broadcast_message(
            ctx,
            party_id,
            content="Your party has chosen to flee the battle. No rewards or EXP gained."
        )

        # Clean up the party_battle_states entry
        del self.party_battle_states[party_id]
    ###< END NEW METHOD


    async def handle_party_throw(self, ctx, party_id, member_name, content):
        """
        Handle the !throw command during a party battle.
        Syntax: !throw [item_name] [enemy_name (optional)]

        If no enemy_name is specified or found, throw at the weakest enemy.
        The item must be a damage_cons category item from the player's inventory.
        """
        state = self.party_battle_states[party_id]
        enemies = state['enemies']
        members = state['party_members']

        # Parse the content for item and optional target enemy
        parts = content.split()
        if not parts:
            await ctx.send("Specify an item to throw. `!throw [item_name] [enemy_name (optional)]`")
            return

        item_name = parts[0]
        target_name = ' '.join(parts[1:]).strip() if len(parts) > 1 else None

        # Fetch player's inventory to find damage_cons items
        inventory_table = f"{member_name}_inventory"
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()
        c_inventory.execute(
            f"SELECT item_id, item_type, HP_affect FROM {inventory_table} WHERE category = 'damage_cons'"
        )
        damage_items = c_inventory.fetchall()
        conn_inventory.close()

        if not damage_items:
            await ctx.send(f"{member_name}, you don't have any throwable damage_cons items in your inventory.")
            return

        # Attempt to match the item based on input item_name
        matched_item = None
        lower_item_name = item_name.lower()
        for item_id, itype, hp_affect in damage_items:
            if lower_item_name in itype.lower():
                matched_item = {"item_id": item_id, "item_type": itype, "hp_affect": hp_affect}
                break

        if not matched_item:
            available_items = ", ".join([i[1] for i in damage_items])
            await ctx.send(f"No matching item found named '{item_name}'. You have: {available_items}")
            return

        # Determine the target enemy
        target_enemy = None
        if target_name:
            target_enemy = self.find_enemy_by_name(enemies, target_name)
        if not target_enemy:
            # Default to the weakest enemy
            target_enemy = min((e for e in enemies if e['current_hp'] > 0), key=lambda e: e['current_hp'], default=None)

        if not target_enemy or target_enemy['current_hp'] <= 0:
            await ctx.send("No valid enemy target found or it's already defeated.")
            return

        # Calculate damage
        # Get player's attack_power and luck from party state
        player_data = members[member_name]
        attack_power = player_data['attack_power']
        luck = player_data['luck']

        is_critical_hit = random.random() < (luck / 100.0)
        damage_multiplier = 2 if is_critical_hit else 1

        phys_def = target_enemy.get('phys_def', 0)
        damage = max(1, int((attack_power + matched_item['hp_affect']) * damage_multiplier - (phys_def * 0.5)))

        target_enemy['current_hp'] -= damage

        # Remove the thrown item from inventory
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()
        c_inventory.execute(f"DELETE FROM {inventory_table} WHERE item_id = ?", (matched_item['item_id'],))
        conn_inventory.commit()
        conn_inventory.close()

        # Display the result
        embed = discord.Embed(
            title="Throw Attack",
            description=f"{member_name} threw **{matched_item['item_type']}** at {target_enemy['enemy_name']}!",
            color=discord.Color.orange()
        )
        embed.add_field(name="Damage Dealt", value=f"**{damage} damage**!")
        embed.add_field(
            name=target_enemy['enemy_name'],
            value=f"{target_enemy['enemy_sub_type']} (HP: {target_enemy['current_hp']}/{target_enemy['total_hp']})",
            inline=False
        )
        if is_critical_hit:
            embed.set_footer(text="Critical Hit!")
        await self.broadcast_message(ctx, party_id, embed=embed)

        # Check if the target enemy was defeated
        if target_enemy['current_hp'] <= 0:
            await self.broadcast_message(ctx, party_id, content=f"{member_name} defeated {target_enemy['enemy_name']}!")
            # Check if all enemies are defeated
            if all(e['current_hp'] <= 0 for e in enemies):
                # End the battle if all enemies are defeated
                state['battle_active'] = False
                for task in state['enemy_tasks']:
                    task.cancel()

                # Here you should handle awarding exp, gold, items, and possibly level ups to the entire party.
                # This might be a method similar to `award_party_exp(ctx, party_id, enemies)`.
                await self.award_party_exp(ctx, party_id, enemies)
                del self.party_battle_states[party_id]




    async def handle_party_skill(self, ctx, party_id, member_name, content):
        state = self.party_battle_states[party_id]
        members = state['party_members']
        enemies = state['enemies']

        # Fetch player skills from their DB as before
        player_skills = self.get_player_skill_list(member_name)
        skill_result = self.find_skill_and_target(content, player_skills)
        if not skill_result:
            await ctx.send("You don't know a skill by that name.")
            return
        elif isinstance(skill_result, list):
            await ctx.send(f"Multiple skill matches found: {', '.join(skill_result)}. Be more specific.")
            return

        skill_name, target_name = skill_result
        skill_info = self.get_skill_info(skill_name, player=True, player_name=member_name)
        if not skill_info:
            await ctx.send(f"Skill data for '{skill_name}' not found.")
            return

        # Check MP
        if members[member_name]['mp'] < skill_info['mp_cost']:
            await ctx.send(f"{member_name} does not have enough MP for {skill_name}.")
            return
        members[member_name]['mp'] -= skill_info['mp_cost']

        attacker = self.build_party_attacker_dict(party_id, member_name)
        skill_type = skill_info['skill_type'].lower()

        if skill_type == 'offensive':
            # Must target enemy
            target_enemy = None
            if target_name:
                target_enemy = self.find_enemy_by_name(enemies, target_name)
            if not target_enemy:
                # If no valid target name given, pick a random or weakest enemy
                target_enemy = min((e for e in enemies if e['current_hp'] > 0), key=lambda x: x['current_hp'],
                                   default=None)

            if not target_enemy or target_enemy['current_hp'] <= 0:
                await ctx.send("No valid enemy target for that skill.")
                return

            target = self.build_enemy_target_dict(target_enemy)
            self.perform_attack(ctx, attacker, target, attack_type='skill', skill_info=skill_info,
                                enemy_data=target_enemy, party_id=party_id)

            target_enemy['current_hp'] = target['current_hp']
            if target_enemy['current_hp'] <= 0:
                await self.party_broadcast(ctx, party_id,
                                           content=f"{member_name} defeated {target_enemy['enemy_name']}!")

        elif skill_type in ('healing', 'support', 'defensive'):
            # Target can be self or any ally
            if not target_name:
                # If no target specified, assume self
                target_member = member_name
            else:
                target_member = self.find_party_member_by_name(party_id, target_name)

            if target_member:
                # Found a party member target
                await self.apply_support_skill(ctx, party_id, member_name, target_member, skill_info)
            else:
                # If we didn't find a party member, maybe the attacker is an enemy and wants to target another enemy
                # Check if the attacker is actually in the party_members (which means a player) or not
                if member_name not in members:
                    # Attacker is not a party member => consider them as an enemy
                    # Find enemy target
                    if target_name:
                        target_enemy = next((e for e in enemies if e['enemy_name'].lower() == target_name.lower()),
                                            None)
                    else:
                        # If no target name given for an enemy using a support skill, assume self-target
                        # or pick a random ally (like the attacker itself)
                        target_enemy = next((e for e in enemies if e['enemy_name'].lower() == member_name.lower()),
                                            None)

                    if target_enemy:
                        await self.apply_support_skill_to_enemy(ctx, party_id, member_name, target_enemy, skill_info)
                    else:
                        # No enemy found to support
                        await ctx.send(f"No valid ally '{target_name}' found to support.")
                else:
                    # The attacker is a player but no party member found by that name:
                    # fallback to self
                    await self.apply_support_skill(ctx, party_id, member_name, member_name, skill_info)

        else:
            await ctx.send("This skill type is not implemented yet.")



    async def apply_support_skill_to_enemy(self, ctx, party_id, user_name, target_enemy, skill_info):
        # Similar logic to apply_support_skill, but target_enemy is a dict from `enemies`
        state = self.party_battle_states[party_id]
        enemies = state['enemies']

        skill_type = skill_info['skill_type'].lower()
        power = skill_info['power']
        aoe = skill_info['aoe']
        effect = skill_info.get('effect', '').lower()
        duration = 3
        gpt_description = skill_info.get('gpt_description', "No description available.")

        if skill_type == 'healing':
            # Heal the enemy or all enemies if aoe
            if aoe:
                for e in enemies:
                    e['current_hp'] = min(e['total_hp'], e['current_hp'] + power)
                await self.broadcast_message(ctx, party_id,
                                             content=f"{user_name} used {skill_info['skill_name']} and healed all allies by {power} HP!")
            else:
                before_hp = target_enemy['current_hp']
                target_enemy['current_hp'] = min(target_enemy['total_hp'], target_enemy['current_hp'] + power)
                healed_amount = target_enemy['current_hp'] - before_hp
                await self.broadcast_message(ctx, party_id,
                                             content=f"{user_name} used {skill_info['skill_name']} on {target_enemy['enemy_name']}, restoring {healed_amount} HP!")
        elif skill_type in ('support', 'defensive'):
            # Apply a buff to the enemy
            # We'll store buffs on enemies similar to how we do on members
            if 'buffs' not in target_enemy:
                target_enemy['buffs'] = {}

            if effect in ['phys_pwr', 'magic_pwr', 'phys_def', 'magic_def', 'luck']:
                # Apply a buff to that stat
                target_enemy['buffs'][effect] = {
                    'amount': power,
                    'turns_remaining': duration
                }
                await self.broadcast_message(ctx, party_id,
                                             content=f"{user_name} used {skill_info['skill_name']} on {target_enemy['enemy_name']}, increasing their {effect} by {power} for {duration} turns!")
            else:
                await self.broadcast_message(ctx, party_id,
                                             content=f"{skill_info['skill_name']} failed: Unknown effect '{effect}'!")
        else:
            await self.broadcast_message(ctx, party_id,
                                         content=f"{skill_info['skill_name']} is not implemented for {skill_type}.")

    async def apply_support_skill(self, ctx, party_id, member_name, target_member, skill_info):
        """
        Apply a healing or support skill effect to a target member or the entire party,
        for both player and enemy parties.

        Parameters:
            ctx: The context.
            party_id: The ID of the party currently in battle.
            member_name: The name of the unit using the skill (can be a player or enemy name).
            target_member: The name of the target unit (player or enemy).
            skill_info: A dictionary of skill data including 'skill_type', 'power', 'aoe', 'effect', etc.
        """
        state = self.party_battle_states[party_id]
        party_members = state['party_members']  # Unified dict for members (players or enemies if it's an enemy party)

        skill_type = skill_info['skill_type'].lower()  # e.g., 'healing', 'support', 'defensive'
        power = skill_info['power']  # Amount of HP healed or amount of stat buff
        aoe = skill_info['aoe']  # 0 or 1
        gpt_description = skill_info.get('gpt_description', "No description available.")
        effect = skill_info.get('effect', '').lower()  # The stat to buff if support/defensive
        duration = 3  # Default duration, can be adjusted or derived from skill_info

        if skill_type == 'healing':
            # Healing skill: restore HP to a single target or entire party
            if aoe:
                # Heal all party members
                for m in party_members:
                    before_hp = party_members[m]['hp']
                    party_members[m]['hp'] = min(party_members[m]['max_hp'], party_members[m]['hp'] + power)
                await self.broadcast_message(
                    ctx, party_id,
                    content=f"{member_name} used {skill_info['skill_name']} and healed the entire party by {power} HP!\n{gpt_description}"
                )
            else:
                # Single-target heal
                if target_member not in party_members:
                    # Target not found in this party
                    await self.broadcast_message(ctx, party_id,
                                                 content=f"No valid target '{target_member}' found for healing.")
                    return

                before_hp = party_members[target_member]['hp']
                party_members[target_member]['hp'] = min(party_members[target_member]['max_hp'],
                                                         party_members[target_member]['hp'] + power)
                healed_amount = party_members[target_member]['hp'] - before_hp
                await self.broadcast_message(
                    ctx, party_id,
                    content=f"{member_name} used {skill_info['skill_name']} on {target_member}, restoring {healed_amount} HP!\n{gpt_description}"
                )

        elif skill_type in ('support', 'defensive'):
            # Support/Defensive skill: apply a stat buff to a single target or possibly AoE if needed
            # For AoE buffs, just loop over party_members similar to healing AoE.
            if aoe:
                # AoE buff
                for m in party_members:
                    if effect and effect in party_members[m]:
                        party_members[m]['buffs'][effect] = {
                            'amount': power,
                            'turns_remaining': duration
                        }
                await self.broadcast_message(
                    ctx, party_id,
                    content=(f"{member_name} used {skill_info['skill_name']} on the entire party, "
                             f"increasing {effect} by {power} for {duration} turns!\n{gpt_description}")
                )
            else:
                # Single target buff
                if target_member not in party_members:
                    # Target not found in this party
                    await self.broadcast_message(ctx, party_id,
                                                 content=f"No valid target '{target_member}' found for buff.")
                    return

                if not effect or effect not in party_members[target_member]:
                    # Effect doesn't match a known stat
                    await self.broadcast_message(
                        ctx, party_id,
                        content=f"{skill_info['skill_name']} failed: Unknown effect '{effect}'!"
                    )
                    return

                party_members[target_member]['buffs'][effect] = {
                    'amount': power,
                    'turns_remaining': duration
                }

                await self.broadcast_message(
                    ctx, party_id,
                    content=(f"{member_name} used {skill_info['skill_name']} on {target_member}, "
                             f"increasing their {effect} by {power} for {duration} turns!\n{gpt_description}")
                )
        else:
            # Other skill types not implemented
            await self.broadcast_message(
                ctx, party_id,
                content=f"{skill_info['skill_name']} is not implemented for type {skill_type}."
            )

    async def enemy_attack_party(self, ctx, party_id, enemy):
        """
        Enemy action loop for a party scenario.
        The enemy chooses a skill or basic attack and selects a target accordingly:
        - If using healing/support skill: target is an enemy ally (including itself) with lowest HP.
        - If using offensive skill: target is a player party member.
        - If just attacking: target is a player party member.
        """
        try:
            while enemy['current_hp'] > 0 and party_id in self.party_battle_states:
                state = self.party_battle_states[party_id]
                if not state['battle_active']:
                    return

                await state['turn_lock'].wait()

                # Build attacker dict
                attacker = self.build_enemy_attacker_dict(enemy)

                # Decide skill if any
                # Temporarily pick a target from player party for decision, but we will re-select after knowing skill type.
                # This is because decide_enemy_skill just returns a skill, not a target.
                # We'll handle target selection after we know the skill type.
                dummy_target_member = None
                living_player_members = [m for m, data in state['party_members'].items() if data['hp'] > 0]

                if not living_player_members:
                    # No players alive, enemy wins
                    return

                # Initially pick a random living player member as dummy target for decide_enemy_skill
                dummy_target_member = random.choice(living_player_members)
                dummy_target = self.build_party_member_target_dict(party_id, dummy_target_member)

                skill_info = self.decide_enemy_skill(enemy, attacker, dummy_target)

                if skill_info:
                    # We have a skill, determine if it's offensive or healing/supportive
                    skill_type = skill_info['skill_type'].lower()

                    # Deduct MP
                    attacker['current_mp'] -= skill_info['mp_cost']
                    enemy['current_mp'] = attacker['current_mp']

                    if skill_type == 'offensive':
                        # Offensive skill: target a player party member
                        living_player_members = [m for m, data in state['party_members'].items() if data['hp'] > 0]
                        if not living_player_members:
                            return
                        target_member = random.choice(living_player_members)
                        target = self.build_party_member_target_dict(party_id, target_member)
                        self.perform_attack(ctx, attacker, target, attack_type='skill', skill_info=skill_info,
                                            enemy_data=enemy, party_id=party_id)

                        # Update player's HP
                        state['party_members'][target_member]['hp'] = target['current_hp']
                        if target['current_hp'] <= 0:
                            await self.broadcast_message(ctx, party_id, content=f"{target_member} has been defeated!")

                    else:
                        # Healing or support skill: target an enemy ally (including self)
                        # Find the lowest HP ally in 'enemies'
                        allies = state['enemies']  # these are the enemy's allies
                        living_allies = [e for e in allies if e['current_hp'] > 0]
                        if not living_allies:
                            # No allies alive (including self?), just skip
                            return

                        # Pick the ally with the lowest HP percentage to heal/support
                        target_ally = min(living_allies, key=lambda al: al['current_hp'] / al['total_hp'])
                        # Build a target dict
                        ally_target = {
                            'name': target_ally['enemy_name'],
                            'current_hp': target_ally['current_hp'],
                            'total_hp': target_ally['total_hp'],
                            'defense': target_ally.get('phys_def', 0),
                            'magic_defense': target_ally.get('magic_def', 0),
                        }

                        # perform_attack will call apply_support_skill internally
                        self.perform_attack(ctx, attacker, ally_target, attack_type='skill', skill_info=skill_info,
                                            enemy_data=enemy, party_id=party_id)

                        # After support/healing, update the ally's HP (if it was a heal)
                        # apply_support_skill updates party_members if using a unified system for enemies?
                        # Since enemies are not strictly in party_members, we rely on apply_support_skill_to_enemy or apply_support_skill to update their HP.
                        # If apply_support_skill changes ally HP directly in state['party_members'] or enemies, no need to do it here.
                        # If not updated automatically, you'd need to re-sync. But given apply_support_skill is integrated, it should handle updates.

                else:
                    # No skill chosen, basic attack on player party member
                    living_player_members = [m for m, data in state['party_members'].items() if data['hp'] > 0]
                    if not living_player_members:
                        return  # All dead
                    target_member = random.choice(living_player_members)
                    target = self.build_party_member_target_dict(party_id, target_member)
                    self.perform_attack(ctx, attacker, target, enemy_data=enemy, party_id=party_id)

                    # Update the target member's HP
                    state['party_members'][target_member]['hp'] = target['current_hp']
                    if target['current_hp'] <= 0:
                        await self.broadcast_message(ctx, party_id, content=f"{target_member} has been defeated!")

                # Wait for next action
                await asyncio.sleep(random.uniform(5, 15))
        except asyncio.CancelledError:
            return



    def apply_party_buffs_debuffs(self, party_id):
        """Apply buffs and debuffs to each party member's stats at the start of their turn."""
        state = self.party_battle_states[party_id]
        members = state['party_members']

        for member_name, mdata in members.items():
            # Reset to base stats before applying buffs/debuffs
            mdata['attack_power'] = mdata['base_attack']
            mdata['defense'] = mdata['base_defense']
            mdata['magic_power'] = mdata['base_magic_power']
            mdata['magic_defense'] = mdata['base_magic_defense']
            mdata['luck'] = mdata['base_luck']

            # Apply buffs
            buffs = mdata.get('buffs', {})
            for stat, buff_info in buffs.items():
                # Apply buff if stat is a recognized key
                if stat in mdata:
                    mdata[stat] += buff_info['amount']
                    buff_info['turns_remaining'] -= 1

            # Remove expired buffs
            mdata['buffs'] = {stat: info for stat, info in buffs.items() if info['turns_remaining'] > 0}

            # Apply debuffs
            debuffs = mdata.get('debuffs', {})
            for stat, debuff_info in debuffs.items():
                if stat in mdata:
                    mdata[stat] -= debuff_info['amount']
                    debuff_info['turns_remaining'] -= 1

            # Remove expired debuffs
            mdata['debuffs'] = {stat: info for stat, info in debuffs.items() if info['turns_remaining'] > 0}

    async def apply_party_status_effects(self, ctx, party_id):
        """Apply status effects to all party members and enemies at the start of their turn."""
        state = self.party_battle_states[party_id]
        members = state['party_members']
        enemies = state['enemies']

        # Apply effects on party members
        for member_name, mdata in members.items():
            debuffs = mdata.get('debuffs', {})
            expired_debuffs = []
            for effect, details in debuffs.items():
                if effect.lower() == 'burn':
                    damage = details['damage_per_turn']
                    mdata['hp'] -= damage
                    await self.notify_effect(member_name, effect, f"Took {damage} burn damage!")
                elif effect.lower() == 'poison':
                    damage = details['damage_per_turn']
                    mdata['hp'] -= damage
                    await self.notify_effect(member_name, effect, f"Took {damage} poison damage!")

                details['duration'] -= 1
                if details['duration'] <= 0:
                    expired_debuffs.append(effect)

            # Remove expired effects
            for e in expired_debuffs:
                del debuffs[e]

        # Apply effects on enemies
        for enemy in enemies:
            if 'debuffs' in enemy:
                debuffs = enemy['debuffs']
                expired_debuffs = []
                for effect, details in debuffs.items():
                    if effect.lower() == 'burn':
                        damage = details['damage_per_turn']
                        enemy['current_hp'] -= damage
                        await self.notify_effect(enemy['enemy_name'], effect, f"Took {damage} burn damage!")
                    elif effect.lower() == 'poison':
                        damage = details['damage_per_turn']
                        enemy['current_hp'] -= damage
                        await self.notify_effect(enemy['enemy_name'], effect, f"Took {damage} poison damage!")

                    details['duration'] -= 1
                    if details['duration'] <= 0:
                        expired_debuffs.append(effect)

                # Remove expired effects from enemy
                for e in expired_debuffs:
                    del debuffs[e]

    def find_enemy_by_name(self, enemies, target_name):
        """Find and return an enemy from the enemies list by its name, case-insensitive."""
        if not target_name:
            return None

        target_name = target_name.lower()
        for enemy in enemies:
            if enemy['enemy_name'].lower() == target_name:
                return enemy
        return None

    async def get_random_enemy(self, player_name, existing_enemy_names):
        # Fetch player stats for HP, MP, and level to assign dynamic enemy stats
        c = self.conn.cursor()
        c.execute(f'''
            SELECT max_hp, max_mp, current_level, attack_power, magic_power, defense, magic_defense
            FROM {player_name}_stats WHERE id = 1
        ''')
        player_stats = c.fetchone()
        (player_total_hp, player_total_mp, player_level,
         player_attack_power, player_magic_power, player_defense, player_magic_defense) = player_stats

        # Fetch raw enemy data from the database
        bestiary_db = f'bestiary_dbs/{self.map_name}_bestiary.db'
        conn = sqlite3.connect(bestiary_db)
        c = conn.cursor()
        c.execute('SELECT * FROM bestiary ORDER BY RANDOM() LIMIT 1')
        enemy_data = c.fetchone()
        conn.close()

        # Format enemy data
        enemy = self.format_enemy_data(enemy_data)

        # Dynamically set HP, MP, and level based on player stats
        if enemy:
            # Assign enemy level with some variation around player level
            enemy['current_level'] = max(1, player_level + random.randint(-2, 2))

            # Calculate a level factor based on the enemy's level relative to the player's level
            level_factor = enemy['current_level'] / player_level if player_level > 0 else 1

            # Dynamically set HP and MP
            enemy['total_hp'] = int(player_total_hp * 0.5 * level_factor) + enemy['current_level'] * 10
            enemy['current_hp'] = enemy['total_hp']  # Start with full health

            enemy['total_mp'] = int(player_total_mp * 0.3 * level_factor) + enemy['current_level'] * 5
            enemy['current_mp'] = enemy['total_mp']  # Start with full MP

            # Adjust enemy stats based on their level
            enemy['phys_pwr'] = int(enemy['phys_pwr'] * level_factor)
            enemy['magic_pwr'] = int(enemy['magic_pwr'] * level_factor)
            enemy['phys_def'] = int(enemy['phys_def'] * level_factor)
            enemy['magic_def'] = int(enemy['magic_def'] * level_factor)

            # Add unique suffix if name is already taken
            base_name = enemy['enemy_name']
            suffix = 1
            while enemy['enemy_name'] in existing_enemy_names:
                suffix += 1
                enemy['enemy_name'] = f"{base_name}_{suffix}"
            existing_enemy_names.add(enemy['enemy_name'])  # Track this name as used

        return enemy

    def format_enemy_data(self, enemy_data):
        """Convert raw enemy data from the database into a usable format."""
        if enemy_data is None:
            return None
        enemy = {
            'enemy_id': enemy_data[0],
            'enemy_type': enemy_data[1],
            'enemy_sub_type': enemy_data[2],
            'enemy_name': enemy_data[3],
            'enemy_descriptors': enemy_data[4],
            'enemy_gpt_description': enemy_data[5],
            'weakness': enemy_data[6],
            'strength': enemy_data[7],
            'phys_pwr': enemy_data[8],
            'magic_pwr': enemy_data[9],
            'phys_def': enemy_data[10],
            'magic_def': enemy_data[11],
            'Attacks': enemy_data[12],
            'Skills': enemy_data[13],
            'attack_descriptions': enemy_data[14],
            'skill_descriptions': enemy_data[15],
            'total_hp': enemy_data[16],
            'current_hp': enemy_data[17],
            'total_mp': enemy_data[18],
            'current_mp': enemy_data[19],
            'current_level': enemy_data[20]
        }
        return enemy

    async def handle_defend(self, ctx, player_name):
        """
        Handle the !defend command during a single-player battle.
        This action applies a temporary defense buff to the player.
        """
        if player_name not in self.player_battle_states:
            await ctx.send("You are not currently in a battle.")
            return

        player_state = self.player_battle_states[player_name]

        # Apply a defense buff. For example, +10 defense for 1 turn:
        # If the player already has a defense buff, we can either refresh it or stack it.
        # Here we assume a simple overwrite or refresh logic.
        player_state['buffs']['player_defense'] = {
            'amount': 10,
            'turns_remaining': 1
        }

        await ctx.send("You brace yourself for the next attack, raising your defense!")

    async def battle(self, ctx, enemies):
        """Handle the battle sequence, including dynamic EXP and leveling after victory."""
        player_name = ctx.author.display_name
        c = self.conn.cursor()
        c.execute(f'''
            SELECT hp, max_hp, mp, max_mp, attack_power, magic_power, defense, magic_defense, luck, current_level, experience_points, exp_to_next_level
            FROM {player_name}_stats WHERE id = 1
        ''')
        player_stats = c.fetchone()

        (player_hp, max_hp, player_mp, max_mp, player_attack, player_magic_power, player_defense,
         player_magic_defense, player_luck, current_level, experience_points, exp_to_next_level) = player_stats

        self.player_battle_states[player_name] = {
            'enemies': enemies,
            'player_hp': player_hp,
            'total_hp': max_hp,
            'player_mp': player_mp,
            'total_mp': max_mp,
            'player_attack': player_attack,
            'player_magic_power': player_magic_power,
            'player_defense': player_defense,
            'player_magic_defense': player_magic_defense,
            'player_luck': player_luck,
            'turn_lock': asyncio.Event(),
            'enemy_tasks': [],
            'battle_active': True,
            'player_defeated_event': asyncio.Event(),
            'buffs': {},
            'debuffs': {},
            'turn_count': 0,
        }

        # Initial display of enemies
        embed = discord.Embed(
            title="⚔️ Enemies Appear!",
            description=f"**{len(enemies)} enemies** are ready to fight!",
            color=discord.Color.red()
        )
        for enemy in enemies:
            embed.add_field(
                name=f"🔹 {enemy['enemy_name']}",
                value=f"Type: {enemy['enemy_sub_type']}\n"
                      f"HP: **{enemy['current_hp']}/{enemy['total_hp']}**",
                inline=False
            )
        embed.set_footer(text="Prepare for battle!")
        await ctx.send(embed=embed)

        # Start enemy attack loops
        for enemy in enemies:
            task = asyncio.create_task(self.enemy_attack(ctx, player_name, enemy))
            self.player_battle_states[player_name]['enemy_tasks'].append(task)

        # Player's turn loop
        while self.player_battle_states[player_name]['battle_active'] and \
                self.player_battle_states[player_name]['player_hp'] > 0 and \
                any(enemy['current_hp'] > 0 for enemy in enemies):

            self.apply_buffs_and_debuffs(player_name)
            await self.apply_status_effects(player_name, enemies)
            self.player_battle_states[player_name]['turn_lock'].set()

            await ctx.send(embed=discord.Embed(
                title="🎮 Your Move!",
                description=(
                    "Choose an action:\n"
                    "`!attack [target]` - Attack an enemy\n"
                    "`!skill [skill_name] [target]` - Use a skill\n"
                    "`!defend` - Defend against incoming attacks\n"
                    "`!escape` - Attempt to flee the battle"
                ),
                color=discord.Color.gold()
            ))

            player_defeated_event = self.player_battle_states[player_name]['player_defeated_event']
            player_input_task = asyncio.create_task(bot.wait_for('message', check=lambda m: m.author == ctx.author))
            defeat_task = asyncio.create_task(player_defeated_event.wait())

            done, pending = await asyncio.wait(
                [player_input_task, defeat_task],
                return_when=asyncio.FIRST_COMPLETED,
                timeout=30
            )

            if defeat_task in done:
                # Handle player defeat
                player_input_task.cancel()
                await ctx.send("You were defeated...")
                self.player_battle_states[player_name]['battle_active'] = False
                for task in self.player_battle_states[player_name]['enemy_tasks']:
                    task.cancel()
                self.update_player_hp_mp_in_db(player_name, 0, self.player_battle_states[player_name]['player_mp'])
                del self.player_battle_states[player_name]
                await self.handle_player_defeat(ctx)
                return

            if player_input_task in done:
                msg = player_input_task.result()
                self.player_battle_states[player_name]['turn_lock'].clear()

                if msg.content.lower().startswith("!attack"):
                    await self.handle_attack(ctx, player_name, enemies, msg)
                elif msg.content.lower().startswith("!skill"):
                    await self.handle_skill(ctx, player_name, enemies, msg)
                elif msg.content.lower() == "!defend":
                    await self.handle_defend(ctx, player_name)
                elif msg.content.lower() == "!escape":
                    # Player attempts to escape the battle
                    self.player_battle_states[player_name]['battle_active'] = False

                    # Calculate the escape penalty (1% of current gold for testing purposes)
                    c = self.conn.cursor()
                    c.execute('''SELECT gold FROM players WHERE player_name = ?''', (player_name,))
                    current_gold = c.fetchone()[0]
                    escape_penalty = max(1, int(current_gold * 0.01))  # Ensure at least 1 gold is deducted for escaping

                    # Deduct gold and update in the database
                    new_gold = max(0, current_gold - escape_penalty)  # Prevent negative gold values
                    c.execute('''UPDATE players SET gold = ? WHERE player_name = ?''', (new_gold, player_name))
                    self.conn.commit()

                    # Notify the player
                    await ctx.send(
                        f"You fled the battle, but it cost you {escape_penalty} gold. "
                        f"You now have {new_gold} gold remaining. No rewards or EXP were gained."
                    )
                    # Clean up battle state and exit
                    for task in self.player_battle_states[player_name]['enemy_tasks']:
                        task.cancel()
                    del self.player_battle_states[player_name]
                    return

                elif msg.content.lower() == "!enemy":
                    return

                elif msg.content.lower().startswith("!throw"):
                    content = msg.content[len('!throw'):].strip()  # Extract the content after '!throw'
                    await self.throw(ctx, player_name, content)

                else:
                    await ctx.send("Invalid command. Please use `!attack`, `!skill`, `!defend`, or `!escape`.")

                self.player_battle_states[player_name]['turn_lock'].set()
                self.player_battle_states[player_name]['turn_count'] += 1

            else:
                player_input_task.cancel()
                await ctx.send("You hesitated... the enemy takes advantage!")
                self.player_battle_states[player_name]['turn_lock'].set()

            if self.player_battle_states[player_name]['player_hp'] <= 0:
                # Handle player defeat
                self.player_battle_states[player_name]['battle_active'] = False
                self.update_player_hp_mp_in_db(player_name, 0, self.player_battle_states[player_name]['player_mp'])
                await ctx.send("You were defeated...")
                for task in self.player_battle_states[player_name]['enemy_tasks']:
                    task.cancel()
                del self.player_battle_states[player_name]
                await self.handle_player_defeat(ctx)
                return

        if player_name in self.player_battle_states:
            # Victory handling
            self.player_battle_states[player_name]['battle_active'] = False
            for task in self.player_battle_states[player_name]['enemy_tasks']:
                task.cancel()
            self.update_player_hp_mp_in_db(player_name,
                                           self.player_battle_states[player_name]['player_hp'],
                                           self.player_battle_states[player_name]['player_mp'])

            # Award EXP dynamically
            total_exp, leveled_up = await self.award_exp(ctx, player_name, enemies)
            level_up_message = "You leveled up!" if leveled_up else ""
            if level_up_message:
                await ctx.send(f"{level_up_message}")

            del self.player_battle_states[player_name]

    def parse_descriptions(self, descriptions_text):
        """Parse descriptions wrapped with '####' and '****' markers."""
        descriptions = []
        parts = descriptions_text.split('####\n')
        for part in parts:
            if part.strip():
                desc = part.strip().split('\n****')[0]
                if desc:
                    descriptions.append(desc.strip())
        return descriptions

    def perform_attack(self, ctx, attacker, target, attack_type='attack', skill_info=None, enemy_data=None,
                       party_id=None):
        attacker_name = attacker.get('name', attacker.get('enemy_name', 'Unknown'))
        target_name = target.get('name', target.get('enemy_name', 'Unknown'))
        is_enemy_attacker = attacker.get('is_enemy', False)

        if attack_type == 'attack':
            # Basic physical attack logic unchanged
            attack_power = attacker.get('attack_power', 0)
            defense = target.get('defense', 0)
            luck = attacker.get('luck', 0)
            is_critical_hit = (random.random() < (luck / 100.0))
            damage_multiplier = 2 if is_critical_hit else 1
            damage = max(1, int((attack_power * random.uniform(0.9, 1.1) * damage_multiplier) - (defense * 0.5)))
            target['current_hp'] -= damage

            # Choose attack description
            if enemy_data and is_enemy_attacker:
                attack_descriptions_text = enemy_data.get('attack_descriptions', '')
                attack_descriptions = self.parse_descriptions(attack_descriptions_text)
                attack_description = random.choice(attack_descriptions) if attack_descriptions else ''
            else:
                attack_description = "A swift strike!"

            # Create and send attack embed
            attack_embed = discord.Embed(
                title="⚔️ Attack",
                description=f"🎯 **{attacker_name}** attacked **{target_name}**!",
                color=discord.Color.green()
            )
            attack_embed.add_field(name="📖 Attack Description", value=attack_description, inline=False)
            attack_embed.add_field(name="📊 Damage Dealt", value=f"**{damage} damage** dealt!", inline=False)
            attack_embed.add_field(
                name=target_name,
                value=f"Type: {target.get('enemy_sub_type', '')}\nHP: **{target['current_hp']}/{target['total_hp']}**",
                inline=False
            )
            if is_critical_hit:
                attack_embed.set_footer(text="💥 Critical Hit!")

            try:
                asyncio.ensure_future(self.broadcast_message(ctx, party_id, embed=attack_embed))
            except discord.HTTPException as e:
                print(f"Error sending attack embed: {e}")

        elif attack_type == 'skill':
            skill_name = skill_info['skill_name']
            power = skill_info['power']
            element = skill_info.get('element', 'None')
            skill_type = skill_info.get('skill_type', 'Offensive').lower()
            aoe = skill_info.get('aoe', 0)
            gpt_description = skill_info.get('gpt_description', '')

            # If enemy_data and skill descriptions available
            if enemy_data and is_enemy_attacker:
                skill_descriptions_text = enemy_data.get('skill_descriptions', '')
                skill_descriptions = self.parse_descriptions(skill_descriptions_text)
                skill_description = next(
                    (desc for desc in skill_descriptions if desc.startswith(f"{skill_name}:")), ''
                )
                if skill_description:
                    skill_description = skill_description[len(f"{skill_name}:"):].strip()
                else:
                    skill_description = ''
            else:
                skill_description = gpt_description

            if skill_type == 'offensive':
                # Offensive skill (damage)
                magic_power = attacker.get('magic_power', attacker.get('attack_power', 10))
                defense = target.get('magic_defense', target.get('defense', 5))
                luck = attacker.get('luck', 0)

                is_critical_hit = (random.random() < (luck / 100.0))
                damage_multiplier = 2 if is_critical_hit else 1
                damage = max(1, int((magic_power * (power / 100) * damage_multiplier) - (defense * 0.5)))
                target['current_hp'] -= damage

                skill_embed = discord.Embed(
                    title="⚔️ Skill Attack",
                    description=f"🎯 **{attacker_name}** used **'{skill_name}'** on **{target_name}**!",
                    color=discord.Color.blue()
                )
                skill_embed.add_field(name="📖 Skill Description", value=skill_description, inline=False)
                skill_embed.add_field(
                    name=target_name,
                    value=(f"{target.get('enemy_sub_type', '')} - **{damage} damage**! "
                           f"(HP: **{target['current_hp']}/{target['total_hp']}**)"),
                    inline=False
                )
                if is_critical_hit:
                    skill_embed.set_footer(text="💥 Critical Hit!")

                try:
                    asyncio.ensure_future(self.broadcast_message(ctx, party_id, embed=skill_embed))
                except discord.HTTPException as e:
                    print(f"Error sending offensive skill embed: {e}")

            elif skill_type in ('healing', 'support', 'defensive'):
                # Healing/support skill:
                # If attacker is enemy => use apply_support_skill_to_enemy
                # If attacker is player => use apply_support_skill

                if is_enemy_attacker:
                    # Enemy healing/support their ally
                    # Just call apply_support_skill_to_enemy directly since we know it's an enemy ally
                    # target['name'] should be the ally enemy_name
                    target_member = target['name']
                    # We'll call apply_support_skill_to_enemy for enemy scenarios
                    asyncio.ensure_future(
                        self.apply_support_skill_to_enemy(ctx, party_id, attacker_name, self.find_enemy_by_name(
                            self.party_battle_states[party_id]['enemies'], target_member), skill_info)
                    )
                else:
                    # Player healing/support
                    if party_id:
                        target_member = target['name']
                        # apply_support_skill for player or player party
                        asyncio.ensure_future(
                            self.apply_support_skill(ctx, party_id, attacker_name, target_member, skill_info)
                        )
                    else:
                        # Single-player scenario: player only
                        if skill_type == 'healing':
                            player_name = attacker_name
                            player_state = self.player_battle_states.get(player_name)
                            if player_state:
                                before_hp = player_state['player_hp']
                                new_hp = min(player_state['total_hp'], player_state['player_hp'] + power)
                                healed_amount = new_hp - before_hp
                                player_state['player_hp'] = new_hp
                                asyncio.ensure_future(ctx.send(
                                    f"{player_name} used '{skill_name}' and healed for {healed_amount} HP!\n{gpt_description}"
                                ))
                        else:
                            # support/defensive single-player
                            player_name = attacker_name
                            player_state = self.player_battle_states.get(player_name)
                            if player_state:
                                effect = skill_info.get('effect', '').lower()
                                duration = 3
                                if effect and effect in player_state:
                                    buffs = player_state.get('buffs', {})
                                    buffs[effect] = {'amount': power, 'turns_remaining': duration}
                                    player_state['buffs'] = buffs
                                    asyncio.ensure_future(ctx.send(
                                        f"{player_name} used '{skill_name}' and increased {effect} by {power} for {duration} turns!\n{gpt_description}"
                                    ))
                                else:
                                    asyncio.ensure_future(ctx.send(
                                        f"{player_name} tried to use '{skill_name}', but the effect '{effect}' is not recognized."
                                    ))
            else:
                # Other skill types not implemented
                e_embed = f"{skill_name} is not implemented for skill type {skill_type}."
                asyncio.ensure_future(self.broadcast_message(ctx, party_id, embed=e_embed))

    async def handle_attack(self, ctx, player_name, enemies, msg):
        # Extract target name if specified
        target_name = msg.content[8:].strip()  # Gets the target after `!attack`
        target_enemy = None

        if target_name:
            # Find target by name
            target_enemy = next(
                (enemy for enemy in enemies if enemy['enemy_name'].lower() == target_name.lower()), None
            )

        if not target_enemy:
            # Default to the weakest (lowest current HP) enemy if no specific target is provided
            target_enemy = min(
                (enemy for enemy in enemies if enemy['current_hp'] > 0),
                key=lambda e: e['current_hp'],
                default=None
            )

        if target_enemy and target_enemy['current_hp'] > 0:
            # Get player's info
            attacker = {
                'name': player_name,
                'current_hp': self.player_battle_states[player_name]['player_hp'],
                'total_hp': self.player_battle_states[player_name]['total_hp'],
                'attack_power': self.player_battle_states[player_name]['player_attack'],
                'luck': self.player_battle_states[player_name]['player_luck']
            }

            # Create a target dictionary with a 'name' key
            target = {
                'name': target_enemy['enemy_name'],
                'current_hp': target_enemy['current_hp'],
                'total_hp': target_enemy['total_hp'],
                'defense': target_enemy.get('phys_def', 0),
                'magic_defense': target_enemy.get('magic_def', 0),
                'enemy_sub_type': target_enemy.get('enemy_sub_type', '')
            }

            # Perform attack
            self.perform_attack(ctx, attacker, target)

            # Update the enemy's current HP
            target_enemy['current_hp'] = target['current_hp']

            # Check if target is defeated
            if target_enemy['current_hp'] <= 0:
                await ctx.send(f"You defeated {target_enemy['enemy_name']}!")

            # Check if all enemies are defeated
            if all(enemy['current_hp'] <= 0 for enemy in enemies):
                # Battle won
                self.player_battle_states[player_name]['battle_active'] = False
                # Cancel enemy attack tasks
                for task in self.player_battle_states[player_name]['enemy_tasks']:
                    task.cancel()
                # Update player's HP and MP in the database
                self.update_player_hp_mp_in_db(
                    player_name,
                    self.player_battle_states[player_name]['player_hp'],
                    self.player_battle_states[player_name]['player_mp']
                )
                return
        else:
            await ctx.send(f"{target_name} not found or already defeated.")

    async def handle_skill(self, ctx, player_name, enemies, msg):
        """Handle the usage of skills during a battle."""
        # Extract the content after '!skill'
        content = msg.content[len('!skill'):].strip()
        if not content:
            await ctx.send("Please specify the skill name. Usage: `!skill [skill_name] [target]`")
            return

        # Fetch player's skills
        skills_db_file = f'skill_db/{player_name}_skills.db'
        conn_skills = sqlite3.connect(skills_db_file)
        c_skills = conn_skills.cursor()
        c_skills.execute("SELECT skill_name FROM player_skills")
        player_skills = [row[0] for row in c_skills.fetchall()]
        conn_skills.close()

        # Find the skill name and target name
        skill_result = self.find_skill_and_target(content, player_skills)

        if not skill_result:
            await ctx.send(f"You do not know any skill matching '{content}'.")
            return
        elif isinstance(skill_result, list):
            # Multiple skills matched
            skill_list = ', '.join(skill_result)
            await ctx.send(f"Multiple skills match '{content}': {skill_list}. Please specify the full skill name.")
            return
        else:
            skill_name, target_name = skill_result

        # Fetch the skill data
        skill_info = self.get_skill_info(skill_name, player=True, player_name=player_name)
        if not skill_info:
            await ctx.send(f"Skill data for '{skill_name}' not found.")
            return

        # Check if player has enough MP
        if self.player_battle_states[player_name]['player_mp'] < skill_info['mp_cost']:
            await ctx.send(f"You do not have enough MP to use '{skill_name}'.")
            return

        # Deduct MP
        self.player_battle_states[player_name]['player_mp'] -= skill_info['mp_cost']

        # Prepare attacker dict
        attacker = {
            'name': player_name,
            'current_hp': self.player_battle_states[player_name]['player_hp'],
            'total_hp': self.player_battle_states[player_name]['total_hp'],
            'attack_power': self.player_battle_states[player_name]['player_attack'],
            'magic_power': self.player_battle_states[player_name]['player_magic_power'],
            'luck': self.player_battle_states[player_name]['player_luck']
        }

        # Determine target
        if skill_info['skill_type'] == 'Healing':
            target = attacker  # Self-healing for now
        else:
            if target_name:
                target_enemy = next(
                    (enemy for enemy in enemies if enemy['enemy_name'].lower() == target_name.lower()), None)
                if not target_enemy:
                    await ctx.send(f"Target '{target_name}' not found or already defeated.")
                    return
            else:
                target_enemy = random.choice([enemy for enemy in enemies if enemy['current_hp'] > 0])

            # Create a target dictionary with a 'name' key
            target = {
                'name': target_enemy['enemy_name'],
                'current_hp': target_enemy['current_hp'],
                'total_hp': target_enemy['total_hp'],
                'defense': target_enemy.get('phys_def', 0),
                'magic_defense': target_enemy.get('magic_def', 0),
                'enemy_sub_type': target_enemy.get('enemy_sub_type', '')
            }

        # Perform skill attack
        self.perform_attack(ctx, attacker, target, attack_type='skill', skill_info=skill_info)

        # Update target's HP
        if target != attacker:
            # Update enemy's HP
            target_enemy['current_hp'] = target['current_hp']
            # Check if target is defeated
            if target_enemy['current_hp'] <= 0:
                await ctx.send(f"You defeated {target_enemy['enemy_name']}!")
                # Check if all enemies are defeated
                if all(enemy['current_hp'] <= 0 for enemy in enemies):
                    # Battle won
                    self.player_battle_states[player_name]['battle_active'] = False
                    # Cancel enemy attack tasks
                    for task in self.player_battle_states[player_name]['enemy_tasks']:
                        task.cancel()
                    # Update player's HP and MP in the database
                    self.update_player_hp_mp_in_db(
                        player_name,
                        self.player_battle_states[player_name]['player_hp'],
                        self.player_battle_states[player_name]['player_mp']
                    )
                    return
        else:
            # Update player's HP
            self.player_battle_states[player_name]['player_hp'] = attacker['current_hp']

    def get_player_skill_list(self, player_name):
        """Retrieve a list of all skill names the player has learned."""
        skills_db_file = f'skill_db/{player_name}_skills.db'
        if not os.path.exists(skills_db_file):
            # Player has no skill database, so they likely know no skills yet.
            return []

        try:
            conn = sqlite3.connect(skills_db_file)
            c = conn.cursor()
            c.execute("SELECT skill_name FROM player_skills")
            skills = [row[0] for row in c.fetchall()]
            conn.close()
            return skills
        except sqlite3.Error as e:
            print(f"Error fetching player skill list for {player_name}: {e}")
            return []

    def find_skill_and_target(self, input_content, player_skills):
        """Finds the skill name and target name from the input content."""
        input_content = input_content.strip().lower()
        input_words = input_content.split()
        max_match_length = 0
        matching_skills = []
        for skill in player_skills:
            skill_lower = skill.lower()
            skill_words = skill_lower.split()
            match_length = 0
            for i in range(min(len(input_words), len(skill_words))):
                if input_words[i] == skill_words[i]:
                    match_length += 1
                else:
                    break
            if match_length > 0:
                if match_length > max_match_length:
                    max_match_length = match_length
                    matching_skills = [(skill, match_length)]
                elif match_length == max_match_length:
                    matching_skills.append((skill, match_length))
        if not matching_skills:
            return None
        if len(matching_skills) == 1:
            skill_name = matching_skills[0][0]
            match_length = matching_skills[0][1]
            target_words = input_words[match_length:]
            target_name = ' '.join(target_words) if target_words else None
            return skill_name, target_name
        else:
            # Multiple skills have the same match length
            skill_names = [skill for skill, _ in matching_skills]
            return skill_names

    def update_player_hp_mp_in_db(self, player_name, new_hp, new_mp):
        """Update the player's HP and MP in the database."""
        try:
            c = self.conn.cursor()
            c.execute(f'''UPDATE {player_name}_stats SET hp = ?, mp = ? WHERE id = 1''', (new_hp, new_mp))
            self.conn.commit()
            print(f"Updated {player_name}'s HP to {new_hp} and MP to {new_mp} in the database.")
        except sqlite3.Error as e:
            print(f"Error updating player's HP and MP: {e}")

    async def handle_offensive_skill(self, ctx, player_name, target_enemy, skill_name, power, element, aoe):
        """Handle offensive skills, applying AoE if specified."""
        gpt_description = self.get_skill_gpt_description(skill_name)
        player_magic_power = self.player_battle_states[player_name]['player_magic_power']
        player_luck = self.player_battle_states[player_name]['player_luck']

        # Critical hit logic: Higher luck increases the chance
        is_critical_hit = random.random() < (player_luck / 100)  # Example: Luck 15 = 15% crit chance
        damage_multiplier = 2 if is_critical_hit else 1  # Double damage on critical hit

        if aoe:
            # Handle Area of Effect (AoE) skills
            total_damage = 0
            defeated_enemies = []

            for enemy in self.player_battle_states[player_name]['enemies']:
                if enemy['current_hp'] > 0:
                    # Calculate damage
                    damage = max(1, int((player_magic_power * (power / 100) * damage_multiplier) - (
                                enemy['magic_def'] * 0.5)))
                    enemy['current_hp'] -= damage
                    total_damage += damage

                    # Apply status effect if the skill's element has one
                    if element in self.elemental_effects and self.elemental_effects[element] != 'None':
                        effect = self.elemental_effects[element]
                        enemy.setdefault('debuffs', {})[effect] = {
                            'duration': 3,  # Example duration
                            'damage_per_turn': 10  # Example DoT
                        }
                        await ctx.send(
                            f"🔸 **{enemy['enemy_name']}** ({enemy['enemy_sub_type']}) is now **{effect}**! "
                            f"It will take periodic damage for 3 turns."
                        )

                    # Check if the enemy is defeated
                    if enemy['current_hp'] <= 0:
                        defeated_enemies.append(enemy['enemy_name'])

            # Create and send an embed summarizing the AoE attack
            skill_embed = discord.Embed(
                title="⚡ AoE Skill Used",
                description=f"🌀 You used **'{skill_name}'** on all enemies!",
                color=discord.Color.blue()
            )
            skill_embed.add_field(
                name="📖 Skill Effect",
                value=gpt_description,
                inline=False
            )
            skill_embed.add_field(
                name="💥 Total Damage Dealt",
                value=f"**{total_damage} damage** distributed among all enemies!",
                inline=False
            )
            if is_critical_hit:
                skill_embed.set_footer(text="💥 Critical Hit!")
            await ctx.send(embed=skill_embed)

            # Notify about defeated enemies
            if defeated_enemies:
                await ctx.send(f"☠️ Defeated enemies: **{', '.join(defeated_enemies)}**.")

        else:
            # Handle single-target skills
            if target_enemy and target_enemy['current_hp'] > 0:
                # Calculate damage
                damage = max(1, int((player_magic_power * (power / 100) * damage_multiplier) - (
                            target_enemy['magic_def'] * 0.5)))
                target_enemy['current_hp'] -= damage

                # Apply status effect if the skill's element has one
                if element in self.elemental_effects and self.elemental_effects[element] != 'None':
                    effect = self.elemental_effects[element]
                    target_enemy.setdefault('debuffs', {})[effect] = {
                        'duration': 3,
                        'damage_per_turn': 10
                    }
                    effect_embed = discord.Embed(
                        title="⚠️ Status Effect",
                        description=f"**{target_enemy['enemy_name']}** is now **{effect}**!",
                        color=discord.Color.orange()
                    )
                    effect_embed.add_field(
                        name="🩸 Effect Details",
                        value=f"It will take periodic damage for 3 turns.",
                        inline=False
                    )
                    await ctx.send(embed=effect_embed)

                # Create and send an embed summarizing the single-target attack
                skill_embed = discord.Embed(
                    title="⚔️ Skill Used",
                    description=f"🎯 You used **'{skill_name}'** on **{target_enemy['enemy_name']}**!",
                    color=discord.Color.blue()
                )
                skill_embed.add_field(name="📖 Skill Effect", value=gpt_description, inline=False)
                skill_embed.add_field(
                    name=target_enemy['enemy_name'],
                    value=(f"{target_enemy['enemy_sub_type']} - **{damage} damage**! "
                           f"(HP: **{target_enemy['current_hp']}/{target_enemy['total_hp']}**)"),
                    inline=False
                )
                if is_critical_hit:
                    skill_embed.set_footer(text="💥 Critical Hit!")
                await ctx.send(embed=skill_embed)

                # Notify if the target enemy is defeated
                if target_enemy['current_hp'] <= 0:
                    await ctx.send(f"☠️ You defeated **{target_enemy['enemy_name']}**!")

    async def handle_defensive_skill(self, ctx, player_name, skill_name, power, duration):
        # Fetch gpt_description
        gpt_description = self.get_skill_gpt_description(skill_name)

        # Apply buff
        defense_increase = int(power)
        self.player_battle_states[player_name]['buffs']['player_defense'] = {
            'amount': defense_increase,
            'turns_remaining': duration
        }
        await ctx.send(
            f"You used '{skill_name}' and increased your defense by {defense_increase} for {duration} turns.\n{gpt_description}"
        )

    async def handle_support_skill(self, ctx, player_name, skill_name, effect, power, duration):
        # Fetch gpt_description
        gpt_description = self.get_skill_gpt_description(skill_name)

        # Apply buff
        amount = int(power)
        self.player_battle_states[player_name]['buffs'][effect] = {
            'amount': amount,
            'turns_remaining': duration
        }
        await ctx.send(
            f"You used '{skill_name}' and increased your {effect} by {amount} for {duration} turns.\n{gpt_description}"
        )

    async def handle_healing_skill(self, ctx, player_name, skill_name, power, aoe):
        """Handle healing skills, applying AoE if specified."""
        gpt_description = self.get_skill_gpt_description(skill_name)
        heal_amount = int(power)

        if aoe:
            # AoE healing logic
            total_healed = 0
            for player in self.get_all_players_in_cell(player_name):
                player_hp = self.player_battle_states[player]['player_hp']
                player_total_hp = self.player_battle_states[player]['total_hp']
                healed_amount = min(player_total_hp, player_hp + heal_amount) - player_hp
                self.player_battle_states[player]['player_hp'] += healed_amount
                total_healed += healed_amount

            heal_embed = discord.Embed(
                title="❤️ Healing Skill Used",
                description=f"You used **'{skill_name}'** and healed for **{heal_amount} HP**!",
                color=discord.Color.green()
            )
            heal_embed.add_field(
                name="Your HP",
                value=f"**{self.player_battle_states[player_name]['player_hp']}/{self.player_battle_states[player_name]['total_hp']}**",
                inline=False
            )
            await ctx.send(embed=heal_embed)


        else:
            # Single-target healing logic
            player_hp = self.player_battle_states[player_name]['player_hp']
            player_total_hp = self.player_battle_states[player_name]['total_hp']
            healed_amount = min(player_total_hp, player_hp + heal_amount) - player_hp
            self.player_battle_states[player_name]['player_hp'] += healed_amount

            await ctx.send(
                f"You used '{skill_name}' and healed yourself for {heal_amount} HP!\n{gpt_description}"
            )

    async def handle_utility_skil(self, ctx, player_name, target_enemy, skill_name):
        # Fetch gpt_description
        gpt_description = self.get_skill_gpt_description(skill_name)

        if skill_name.lower() == 'scan':
            if target_enemy and target_enemy['current_hp'] > 0:
                enemy_info = f"Name: {target_enemy['enemy_name']}\n" \
                             f"Type: {target_enemy['enemy_sub_type']}\n" \
                             f"HP: {target_enemy['current_hp']}/{target_enemy['total_hp']}\n" \
                             f"Weakness: {target_enemy['weakness']}\n" \
                             f"Strength: {target_enemy['strength']}"
                await ctx.send(f"You used 'Scan' on {target_enemy['enemy_name']}:\n{enemy_info}\n{gpt_description}")
            else:
                await ctx.send(f"Target not found or already defeated.")
        else:
            await ctx.send(f"The utility skill '{skill_name}' effect is not implemented yet.\n{gpt_description}")

    def get_skill_info(self, skill_name, player=False, player_name=None):
        """Fetch skill info from the appropriate skills database."""
        if player:
            skills_db_file = f'skill_db/{player_name}_skills.db'
            table_name = 'player_skills'
        else:
            skills_db_file = f'skill_db/{self.map_name}_skills.db'
            table_name = 'skills'

        try:
            conn = sqlite3.connect(skills_db_file)
            c = conn.cursor()
            c.execute(f"SELECT * FROM {table_name} WHERE LOWER(skill_name) = LOWER(?)", (skill_name.lower(),))
            skill_data = c.fetchone()
            conn.close()

            if skill_data:
                # Unpack skill data
                (skill_id, skill_name_db, skill_type, skill_category, element, mp_cost, power,
                 accuracy, cooldown, effect, description, gpt_description, level_requirement, aoe) = skill_data
                skill_info = {
                    'skill_name': skill_name_db,
                    'skill_type': skill_type,
                    'skill_category': skill_category,
                    'element': element,
                    'mp_cost': mp_cost,
                    'power': power,
                    'accuracy': accuracy,
                    'cooldown': cooldown,
                    'effect': effect,
                    'description': description,
                    'gpt_description': gpt_description,
                    'level_requirement': level_requirement,
                    'aoe': aoe
                }
                return skill_info
            else:
                return None
        except sqlite3.Error as e:
            print(f"Error fetching skill info for skill {skill_name}: {e}")
            return None

    def get_skill_gpt_description(self, skill_name):
        """Fetch the gpt_description for a given skill from the mapname_skills.db."""
        try:
            conn = sqlite3.connect(f'skill_db/{self.map_name}_skills.db')  # Adjust path if necessary
            c = conn.cursor()
            c.execute('''SELECT gpt_description FROM skills WHERE LOWER(skill_name) = LOWER(?)''', (skill_name,))
            result = c.fetchone()
            conn.close()
            return result[0] if result else "No detailed description available for this skill."
        except sqlite3.Error as e:
            print(f"Error fetching gpt_description for skill {skill_name}: {e}")
            return "Error retrieving skill description."

    def apply_buffs_and_debuffs(self, player_name):
        """Apply buffs and debuffs to the player's stats at the start of each turn."""
        player_state = self.player_battle_states[player_name]

        # Reset stats to base values
        if player_state['turn_count'] == 0:
            # Store base stats on the first turn
            player_state['base_attack'] = player_state['player_attack']
            player_state['base_defense'] = player_state['player_defense']
            player_state['base_magic_power'] = player_state['player_magic_power']
            player_state['base_magic_defense'] = player_state['player_magic_defense']
            player_state['base_luck'] = player_state['player_luck']
        else:
            # Reset to base stats before applying buffs/debuffs
            player_state['player_attack'] = player_state['base_attack']
            player_state['player_defense'] = player_state['base_defense']
            player_state['player_magic_power'] = player_state['base_magic_power']
            player_state['player_magic_defense'] = player_state['base_magic_defense']
            player_state['player_luck'] = player_state['base_luck']

        # Apply buffs
        buffs = player_state.get('buffs', {})
        for stat, buff_info in buffs.items():
            if stat in player_state:
                player_state[stat] += buff_info['amount']
                buff_info['turns_remaining'] -= 1

        # Remove expired buffs
        buffs = {stat: info for stat, info in buffs.items() if info['turns_remaining'] > 0}
        player_state['buffs'] = buffs

        # Apply debuffs
        debuffs = player_state.get('debuffs', {})
        for stat, debuff_info in debuffs.items():
            if stat in player_state:
                player_state[stat] -= debuff_info['amount']
                debuff_info['turns_remaining'] -= 1

        # Remove expired debuffs
        debuffs = {stat: info for stat, info in debuffs.items() if info['turns_remaining'] > 0}
        player_state['debuffs'] = debuffs

        # Handle interactions with status effects
        # (e.g., reducing buff duration if Silenced, preventing actions if Paralyzed)
        # This ensures no direct conflict between buffs/debuffs and status effects.



    async def apply_status_effects(self, player_name, enemies):
        """Apply status effects to the player and enemies at the start of their turn."""
        player_state = self.player_battle_states[player_name]

        # Apply effects on the player
        for effect, details in player_state.get('debuffs', {}).items():
            if effect == 'Burn':
                damage = details['damage_per_turn']
                player_state['player_hp'] -= damage
                await self.notify_effect(player_name, effect, f"Took {damage} burn damage!")
            elif effect == 'Poison':
                damage = details['damage_per_turn']
                player_state['player_hp'] -= damage
                await self.notify_effect(player_name, effect, f"Took {damage} poison damage!")
            # Reduce duration and remove expired effects
            details['duration'] -= 1
        player_state['debuffs'] = {k: v for k, v in player_state['debuffs'].items() if v['duration'] > 0}

        # Apply effects on enemies
        for enemy in enemies:
            if 'debuffs' in enemy:
                for effect, details in enemy['debuffs'].items():
                    if effect == 'Burn':
                        damage = details['damage_per_turn']
                        enemy['current_hp'] -= damage
                        await self.notify_effect(enemy['enemy_name'], effect, f"Took {damage} burn damage!")
                    # Reduce duration and remove expired effects
                    details['duration'] -= 1
                enemy['debuffs'] = {k: v for k, v in enemy['debuffs'].items() if v['duration'] > 0}

    async def notify_effect(self, target, effect, message):
        """Notify about active or new effects."""
        await ctx.send(f"{target} is affected by {effect}! {message}")

    async def enemy_attack(self, ctx, player_name, enemy):
        """Manage individual enemy attack timing and execution."""
        try:
            while enemy['current_hp'] > 0 and player_name in self.player_battle_states:
                # Check if the battle is still active
                if not self.player_battle_states[player_name]['battle_active']:
                    return  # Exit if the battle has ended

                await self.player_battle_states[player_name]['turn_lock'].wait()  # Wait for player's turn to end

                # Enemy decision making
                attack_choice = 'attack'
                skill_info = None

                # Prepare attacker and target dictionaries
                attacker = {
                    'name': enemy['enemy_name'],
                    'current_hp': enemy['current_hp'],
                    'total_hp': enemy['total_hp'],
                    'attack_power': enemy['phys_pwr'],
                    'magic_power': enemy['magic_pwr'],
                    'luck': enemy.get('luck', 0),
                    'current_mp': enemy.get('current_mp', enemy.get('total_mp', 0)),
                    'total_mp': enemy.get('total_mp', 0),
                    'is_enemy': True  # Flag to indicate this is an enemy
                }
                target = {
                    'name': player_name,
                    'current_hp': self.player_battle_states[player_name]['player_hp'],
                    'total_hp': self.player_battle_states[player_name]['total_hp'],
                    'defense': self.player_battle_states[player_name]['player_defense'],
                    'magic_defense': self.player_battle_states[player_name]['player_magic_defense']
                }

                # If the enemy has magics (skills), decide whether to use them
                if enemy.get('Skills'):
                    # Extract enemy skills
                    enemy_skills = enemy['Skills'].split(', ')
                    # Fetch skill info for each skill
                    enemy_skill_infos = []
                    for skill_name in enemy_skills:
                        skill_data = self.get_skill_info(skill_name)
                        if skill_data:
                            enemy_skill_infos.append(skill_data)

                    enemy_current_mp = attacker['current_mp']

                    # Decision logic
                    enemy_hp_percentage = (attacker['current_hp'] / attacker['total_hp']) * 100
                    healing_skills = [
                        skill for skill in enemy_skill_infos
                        if skill['skill_type'] == 'Healing' and skill['mp_cost'] <= enemy_current_mp
                    ]
                    if enemy_hp_percentage < 50 and healing_skills:
                        # Use healing skill if HP is below 50%
                        skill_info = random.choice(healing_skills)
                        attack_choice = 'skill'
                    else:
                        # Use offensive skill if MP allows
                        offensive_skills = [
                            skill for skill in enemy_skill_infos
                            if skill['skill_type'] == 'Offensive' and skill['mp_cost'] <= enemy_current_mp
                        ]
                        if offensive_skills:
                            skill_info = random.choice(offensive_skills)
                            attack_choice = 'skill'
                        else:
                            # Default to basic attack
                            attack_choice = 'attack'

                # Perform the attack
                if attack_choice == 'skill':
                    # Deduct MP
                    attacker['current_mp'] -= skill_info['mp_cost']
                    enemy['current_mp'] = attacker['current_mp']
                    # Perform skill attack
                    self.perform_attack(ctx, attacker, target, attack_type='skill', skill_info=skill_info,
                                        enemy_data=enemy)
                    # Update enemy's HP after potential healing
                    enemy['current_hp'] = attacker['current_hp']
                else:
                    # Perform basic attack
                    self.perform_attack(ctx, attacker, target, enemy_data=enemy)

                # Update player's HP
                self.player_battle_states[player_name]['player_hp'] = target['current_hp']

                # Check if player was defeated
                if self.player_battle_states[player_name]['player_hp'] <= 0:
                    # Set the player defeated event
                    self.player_battle_states[player_name]['player_defeated_event'].set()
                    return  # Exit the enemy attack task

                # Wait before the next enemy attack turn
                await asyncio.sleep(random.uniform(5, 15))
        except asyncio.CancelledError:
            # Task was cancelled; exit gracefully
            return



    def should_trigger_random_battle(self, current_cell):
        """Determine whether a random battle should be triggered."""
        cell_type = self.game_map.get(current_cell, {}).get("type", "")
        if cell_type == "path":
            return random.random() < 0.9  # 20% chance to trigger a battle on a path
        return False

    async def check_for_battle(self, ctx):
        """Determine if a battle should be triggered based on current cell and start a random battle."""
        player_name = ctx.author.display_name
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        current_cell = c.fetchone()[0]

        if self.should_trigger_random_battle(current_cell):
            await self.random_battle(ctx)
        else:
            # Optionally include logic to handle any boss or special battles here
            await ctx.send("The path is clear... for now.")

    def level_up_check(self, player_name):
        """Check if the player qualifies for a level-up and improve stats."""
        c = self.conn.cursor()
        c.execute(f'''SELECT current_level, experience_points, max_hp, max_mp, attack_power, magic_power, defense, magic_defense, luck 
                      FROM {player_name}_stats WHERE id = 1''')
        (current_level, experience_points, max_hp, max_mp, attack_power, magic_power, defense, magic_defense,
         luck) = c.fetchone()

        # Calculate EXP needed for the next level
        def exp_to_next_level(level):
            base_exp = 100
            level_factor = 1.5
            return int(base_exp * (level_factor ** (level - 1)))

        exp_needed = exp_to_next_level(current_level)

        if experience_points >= exp_needed:
            # Level up the player
            new_level = current_level + 1
            remaining_exp = experience_points - exp_needed

            # Improve stats on level-up
            stat_increase = {
                "max_hp": int(max_hp * 0.1),  # +10% max HP
                "max_mp": int(max_mp * 0.1),  # +10% max MP
                "attack_power": int(attack_power * 0.1),  # +10% attack power
                "magic_power": int(magic_power * 0.1),  # +10% magic power
                "defense": int(defense * 0.1),  # +10% defense
                "magic_defense": int(magic_defense * 0.1),  # +10% magic defense
                "luck": 1  # +1 luck per level
            }

            new_stats = {
                "max_hp": max_hp + stat_increase["max_hp"],
                "max_mp": max_mp + stat_increase["max_mp"],
                "attack_power": attack_power + stat_increase["attack_power"],
                "magic_power": magic_power + stat_increase["magic_power"],
                "defense": defense + stat_increase["defense"],
                "magic_defense": magic_defense + stat_increase["magic_defense"],
                "luck": luck + stat_increase["luck"],
            }

            # Update stats in the database
            c.execute(f'''
                UPDATE {player_name}_stats
                SET current_level = ?, experience_points = ?, exp_to_next_level = ?, 
                    max_hp = ?, max_mp = ?, attack_power = ?, magic_power = ?, 
                    defense = ?, magic_defense = ?, luck = ?
                WHERE id = 1
            ''', (new_level, remaining_exp, exp_to_next_level(new_level),
                  new_stats["max_hp"], new_stats["max_mp"], new_stats["attack_power"],
                  new_stats["magic_power"], new_stats["defense"], new_stats["magic_defense"],
                  new_stats["luck"]))

            self.conn.commit()

            # Notify the player
            print(f"{player_name} leveled up to Level {new_level}!")
            return True
        return False

    async def award_party_exp(self, ctx, party_id, enemies):
        """Award EXP, gold, and item drops to each member of the party after a victorious party battle."""
        state = self.party_battle_states.get(party_id)
        if not state:
            return  # No battle state found

        party_members = self.parties[party_id]
        members_data = state['party_members']

        # Calculate total EXP and gold similarly to single-player logic
        # You can adjust the formula as needed
        total_exp = 0
        total_gold = 0

        # We can use the average level of the party or just pick a reference player
        # For simplicity, let's use the average party level
        avg_level = sum(members_data[m]['level'] for m in party_members) / len(party_members) if party_members else 1

        for enemy in enemies:
            enemy_level = enemy.get('current_level', 1)
            base_exp = 50 + (enemy_level * 10)  # Example base EXP scaling
            exp_multiplier = 1 + ((enemy_level - avg_level) * 0.1)
            exp_reward = max(1, int(base_exp * exp_multiplier))
            total_exp += exp_reward

            gold_reward = random.randint(10, 20) + (enemy_level * 5)  # Example gold scaling
            total_gold += gold_reward

        # Decide how to distribute rewards
        # In this example, every member gets the full total_exp and total_gold
        # If you prefer dividing the loot, do something like:
        # per_member_exp = total_exp // len(party_members)
        # per_member_gold = total_gold // len(party_members)
        # For now, we give each member total_exp and total_gold as is.
        per_member_exp = total_exp
        per_member_gold = total_gold

        dropped_item_type = None

        # Award each member their share
        for member in party_members:
            c = self.conn.cursor()
            c.execute(f'''SELECT current_level, experience_points, inventory_file FROM {member}_stats WHERE id = 1''')
            player_level, current_exp, inventory_file = c.fetchone()

            new_exp = current_exp + per_member_exp
            c.execute(f'''
                UPDATE {member}_stats
                SET experience_points = ?
                WHERE id = 1
            ''', (new_exp,))
            self.conn.commit()

            # Add gold
            c.execute('''SELECT gold FROM players WHERE player_name = ?''', (member,))
            current_gold = c.fetchone()[0]
            new_gold = current_gold + per_member_gold
            c.execute('''UPDATE players SET gold = ? WHERE player_name = ?''', (new_gold, member))
            self.conn.commit()

            # Random item drop logic for each member
            # You can decide if each member gets an item or only one drop for the whole party
            # Below we attempt one random item per member
            random_item_types = ['cons_hp', 'cons_mp', 'armor', 'weapon']  # Example categories
            dropped_item = self.add_random_items(inventory_file, [random.choice(random_item_types)])
            if dropped_item and not dropped_item_type:
                # If you want to show what got dropped only once or show each member's drop
                # For simplicity, we just show one type of item that was dropped to at least one member
                # If you want to aggregate all drops, you'd need to store them and list all after the loop.
                inventories_conn = sqlite3.connect('inventories_db/inventories.db')
                inventories_cursor = inventories_conn.cursor()
                try:
                    item_id = dropped_item[0]
                    inventories_cursor.execute(f'''SELECT item_type FROM {inventory_file} WHERE item_id = ?''',
                                               (item_id,))
                    result = inventories_cursor.fetchone()
                    if result:
                        dropped_item_type = result[0]
                except sqlite3.Error as e:
                    print(f"Error fetching item_type for {item_id}: {e}")
                finally:
                    inventories_conn.close()

            # Check for level-up for each member
            leveled_up = self.level_up_check(member)
            if leveled_up:
                await ctx.send(f"{member} leveled up!")

        # Build the rewards embed for the entire party
        rewards_embed = discord.Embed(
            title="🏆 Battle Rewards!",
            description="Your party triumphed over the enemies! Here are the spoils:",
            color=discord.Color.gold()
        )
        rewards_embed.add_field(name="🌟 Experience Points (each)", value=f"**+{per_member_exp} EXP**", inline=False)
        rewards_embed.add_field(name="💰 Gold (each)", value=f"**+{per_member_gold} gold**", inline=False)

        if dropped_item_type:
            rewards_embed.add_field(
                name="🎁 Item Drop",
                value=f"At least one party member found a **{dropped_item_type}**!",
                inline=False
            )

        rewards_embed.set_footer(text="Congratulations, heroes!")
        await ctx.send(embed=rewards_embed)

        print(
            f"Awarded {per_member_exp} EXP and {per_member_gold} gold (per member) and item '{dropped_item_type or 'none'}' to each party member.")

        # Then place the helper call at the *end*, after awarding loot:
        await self.check_defeated_quest_enemies(ctx, defeated, party_members)

    def build_party_attacker_dict(self, party_id, member_name):
        """Build and return an attacker dictionary for a party member."""
        state = self.party_battle_states[party_id]
        mdata = state['party_members'][member_name]

        attacker = {
            'name': member_name,
            'current_hp': mdata['hp'],
            'total_hp': mdata['max_hp'],
            'attack_power': mdata['attack_power'],
            'magic_power': mdata['magic_power'],
            'luck': mdata['luck'],
            # is_enemy not set or False since this is a party member
        }
        return attacker

    def build_enemy_target_dict(self, enemy):
        """Build and return a target dictionary for an enemy."""
        # Enemies have enemy_sub_type, current_hp, total_hp, etc.
        target = {
            'name': enemy['enemy_name'],
            'current_hp': enemy['current_hp'],
            'total_hp': enemy['total_hp'],
            'defense': enemy.get('phys_def', 0),
            'magic_defense': enemy.get('magic_def', 0),
            'enemy_sub_type': enemy.get('enemy_sub_type', ''),
            # We can set is_enemy=True here if needed
        }
        return target

    def build_party_member_target_dict(self, party_id, member_name):
        """Build and return a target dictionary for a party member being attacked."""
        state = self.party_battle_states[party_id]
        mdata = state['party_members'][member_name]

        target = {
            'name': member_name,
            'current_hp': mdata['hp'],
            'total_hp': mdata['max_hp'],
            'defense': mdata['defense'],
            'magic_defense': mdata['magic_defense'],
            # no enemy_sub_type needed for party members, they are not enemies
        }
        return target

    def decide_enemy_skill(self, enemy, attacker, target):
        """
        Decide which skill (if any) the enemy should use.

        Logic:
        1. If HP < 50%, try to use a healing skill if available and if MP allows.
        2. Else, try to use an offensive skill if MP allows.
        3. If no suitable skill is found, return None (enemy does a basic attack).

        enemy: the enemy dictionary from party_battle_states or player_battle_states
        attacker: dictionary of attacker stats
        target: dictionary of target stats (not always used for decision)
        """
        # If the enemy has no skills, return None
        if not enemy.get('Skills'):
            return None

        enemy_skills = enemy['Skills'].split(', ')
        # Fetch skill info for each skill
        enemy_skill_infos = []
        for skill_name in enemy_skills:
            skill_data = self.get_skill_info(skill_name)
            if skill_data:
                enemy_skill_infos.append(skill_data)

        if not enemy_skill_infos:
            return None

        enemy_current_mp = attacker['current_mp']
        enemy_hp_percentage = (attacker['current_hp'] / attacker['total_hp']) * 100

        # Filter healing and offensive skills
        healing_skills = [
            skill for skill in enemy_skill_infos
            if skill['skill_type'].lower() == 'healing' and skill['mp_cost'] <= enemy_current_mp
        ]
        offensive_skills = [
            skill for skill in enemy_skill_infos
            if skill['skill_type'].lower() == 'offensive' and skill['mp_cost'] <= enemy_current_mp
        ]

        # 1. If HP < 50%, try healing skills first
        if enemy_hp_percentage < 50 and healing_skills:
            return random.choice(healing_skills)

        # 2. Otherwise, try offensive skills
        if offensive_skills:
            return random.choice(offensive_skills)

        # 3. No suitable skill found, return None
        return None



    async def broadcast_message(self, ctx, party_id=None, content=None, embed=None):
        """
        Unified messaging method:
        - If party_id is provided and active, send to the current channel (ctx) and also DM all party members.
        - If no party_id, just send to ctx.
        """
        # If this is a party battle, also DM all party members
        if party_id in self.parties and party_id in self.party_battle_states:
            await self.broadcast_to_party(party_id, message=content, embed=embed)
        else:
            # Send to current channel
            if content and embed:
                await ctx.send(content=content, embed=embed)
            elif embed:
                await ctx.send(embed=embed)
            elif content:
                await ctx.send(content=content)




    async def broadcast_to_party(self, party_id, message=None, embed=None):
        """
        Send a given message or embed to all members of the specified party.
        If a member has DMs disabled, skip them.
        """
        if party_id not in self.parties:
            return

        member_names = self.parties[party_id]
        for member_name in member_names:
            # Fetch discord_id from the database
            c = self.conn.cursor()
            c.execute('SELECT discord_id FROM players WHERE player_name = ?', (member_name,))
            result = c.fetchone()
            if result:
                discord_id = result[0]
                try:
                    user = await self.bot.fetch_user(discord_id)
                    if user:
                        if embed and message:
                            await user.send(content=message, embed=embed)
                        elif embed:
                            await user.send(embed=embed)
                        elif message:
                            await user.send(message)
                except discord.Forbidden:
                    # Can't DM this user, just continue
                    continue


    def build_enemy_attacker_dict(self, enemy):
        """Build and return an attacker dictionary for an enemy."""
        attacker = {
            'name': enemy['enemy_name'],
            'current_hp': enemy['current_hp'],
            'total_hp': enemy['total_hp'],
            'attack_power': enemy['phys_pwr'],
            'magic_power': enemy['magic_pwr'],
            'luck': enemy.get('luck', 0),
            'current_mp': enemy.get('current_mp', enemy.get('total_mp', 0)),
            'total_mp': enemy.get('total_mp', 0),
            'is_enemy': True
        }
        return attacker

    async def award_exp(self, ctx, player_name, enemies):
        """Award dynamic EXP, gold, and a random item drop to the player and check for level-up."""
        # Fetch player stats
        c = self.conn.cursor()
        c.execute(f'''SELECT current_level, experience_points, inventory_file FROM {player_name}_stats WHERE id = 1''')
        player_level, current_exp, inventory_file = c.fetchone()

        total_exp = 0
        total_gold = 0

        # Calculate rewards based on enemies
        for enemy in enemies:
            enemy_level = enemy.get('current_level', 1)  # Default level if not provided
            base_exp = 50 + (enemy_level * 10)  # Example base EXP scaling formula
            exp_multiplier = 1 + ((enemy_level - player_level) * 0.1)
            total_exp += max(1, int(base_exp * exp_multiplier))  # Ensure at least 1 EXP is awarded

            # Gold calculation
            total_gold += random.randint(10, 20) + (enemy_level * 5)  # Example gold scaling

        # Add EXP to player stats
        new_exp = current_exp + total_exp
        c.execute(f'''
            UPDATE {player_name}_stats
            SET experience_points = ?
            WHERE id = 1
        ''', (new_exp,))
        self.conn.commit()

        # Add gold to player in the players table
        c.execute('''UPDATE players SET gold = gold + ? WHERE player_name = ?''', (total_gold, player_name))
        self.conn.commit()

        # Random item drop logic
        random_item_types = ['cons_hp', 'cons_mp', 'armor', 'weapon']  # Example item types
        dropped_item = self.add_random_items(inventory_file, [random.choice(random_item_types)])

        dropped_item_type = None
        if dropped_item:
            # Fetch item type for display
            inventories_conn = sqlite3.connect('inventories_db/inventories.db')
            inventories_cursor = inventories_conn.cursor()
            try:
                item_id = dropped_item[0]
                inventories_cursor.execute(f'''SELECT item_type FROM {inventory_file} WHERE item_id = ?''', (item_id,))
                result = inventories_cursor.fetchone()
                if result:
                    dropped_item_type = result[0]
            except sqlite3.Error as e:
                print(f"Error fetching item_type for {item_id}: {e}")
            finally:
                inventories_conn.close()

        # Check for level-up
        leveled_up = self.level_up_check(player_name)

        # Build the rewards embed
        rewards_embed = discord.Embed(
            title="🏆 Battle Rewards!",
            description=f"You triumphed in battle! Here are your spoils:",
            color=discord.Color.gold()
        )
        rewards_embed.add_field(name="🌟 Experience Points", value=f"**+{total_exp} EXP**", inline=False)
        rewards_embed.add_field(name="💰 Gold", value=f"**+{total_gold} gold**", inline=False)

        if dropped_item_type:
            rewards_embed.add_field(
                name="🎁 Item Drop",
                value=f"You found a **{dropped_item_type}** in the loot!",
                inline=False
            )

        if leveled_up:
            rewards_embed.add_field(
                name="⬆️ Level Up!",
                value="🎉 Congratulations! You've leveled up! Check your stats for updates.",
                inline=False
            )

        rewards_embed.set_footer(text="Keep up the good work, hero! 🚀")
        await ctx.send(embed=rewards_embed)

        # Print to console for debugging/logging
        print(f"Awarded {total_exp} EXP, {total_gold} gold, and item '{dropped_item_type}' to {player_name}.")
        # after awarding the loot, figure out which enemies are actually defeated:
        defeated = [e for e in enemies if e['current_hp'] <= 0]

        # Now call your helper
        await self.check_defeated_quest_enemies(ctx, defeated, player_name)
        return total_exp, leveled_up

    async def display_enemies(self, ctx, player_name):
        # Check if player is in a party
        party_id = None
        for pid, members in self.parties.items():
            if player_name in members:
                party_id = pid
                break

        # If player is in a party and a party battle is active
        if party_id and party_id in self.party_battle_states:
            state = self.party_battle_states[party_id]
            if not state['battle_active']:
                await ctx.send("You are not currently in a battle.")
                return
            enemies = state['enemies']
        else:
            # Single player scenario
            battle_state = self.player_battle_states.get(player_name)
            if not battle_state or not battle_state.get("battle_active"):
                await ctx.send("You are not currently in a battle.")
                return
            enemies = battle_state['enemies']

        # Build the embed with current enemies
        embed = discord.Embed(
            title="Enemies Remaining",
            description="Here are the enemies still in the fight:",
            color=discord.Color.red()
        )

        for enemy in enemies:
            if enemy['current_hp'] > 0:
                enemy_info = (
                    f"**Type:** {enemy['enemy_sub_type']}\n"
                    f"**HP:** {enemy['current_hp']}/{enemy['total_hp']}"
                )
                embed.add_field(name=enemy['enemy_name'], value=enemy_info, inline=False)

        await ctx.send(embed=embed)




    async def throw(self, ctx, player_name, content):
        """
        Handle the throw command during battle.
        Players can throw items from the damage_cons category at enemies.
        """
        battle_state = self.player_battle_states.get(player_name)
        if not battle_state or not battle_state.get("battle_active"):
            await ctx.send("You are not currently in a battle.")
            return

        # Connect to the player's inventory to fetch damage_cons items
        inventory_table = f"{player_name}_inventory"
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()
        c_inventory.execute(
            f"SELECT item_id, item_type, HP_affect FROM {inventory_table} WHERE category = 'damage_cons'"
        )
        damage_items = c_inventory.fetchall()
        conn_inventory.close()

        if not damage_items:
            await ctx.send("You don't have any throwable items in your inventory.")
            return

        # Attempt to match the item based on input content
        matched_item = None
        for item_id, item_type, hp_affect in damage_items:
            if content in item_type.lower():  # Match input with item name (case-insensitive)
                matched_item = {"item_id": item_id, "item_type": item_type, "hp_affect": hp_affect}
                break

        if not matched_item:
            # If no specific item matched, suggest available items
            available_items = ", ".join([item[1] for item in damage_items])
            await ctx.send(f"Specify a valid throwable item. You have: {available_items}")
            return

        # Determine the target enemy
        enemies = battle_state['enemies']
        target_name = None
        target_enemy = None

        if content:
            # Find target enemy by name if provided
            target_name = content.split()[-1]  # Assume the last word is the target name
            target_enemy = next(
                (enemy for enemy in enemies if enemy['enemy_name'].lower() == target_name.lower()),
                None
            )

        if not target_enemy:
            # Default to the weakest enemy if no valid target is provided
            target_enemy = min(
                (enemy for enemy in enemies if enemy['current_hp'] > 0),
                key=lambda e: e['current_hp'],
                default=None
            )

        if not target_enemy or target_enemy['current_hp'] <= 0:
            await ctx.send("No valid target found. All enemies might already be defeated.")
            return

        # Calculate damage
        conn_stats = sqlite3.connect('players_db/players.db')
        c_stats = conn_stats.cursor()
        c_stats.execute(
            f"SELECT attack_power, luck FROM {player_name}_stats WHERE id = 1"
        )
        attack_power, luck = c_stats.fetchone()
        conn_stats.close()

        # Factor player's attack power, luck, and item HP_affect
        is_critical_hit = random.random() < (luck / 100)  # Example: Luck 15 = 15% crit chance
        damage_multiplier = 2 if is_critical_hit else 1
        damage = max(1, int((attack_power + matched_item['hp_affect']) * damage_multiplier - (
                    target_enemy['phys_def'] * 0.5)))

        # Apply damage to the target enemy
        target_enemy['current_hp'] -= damage

        # Remove the thrown item from inventory
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()
        c_inventory.execute(f"DELETE FROM {inventory_table} WHERE item_id = ?", (matched_item['item_id'],))
        conn_inventory.commit()
        conn_inventory.close()

        # Send feedback to the player
        embed = discord.Embed(
            title="Throw Attack",
            description=f"You threw **{matched_item['item_type']}** at {target_enemy['enemy_name']}!",
            color=discord.Color.orange()
        )
        embed.add_field(name="Damage Dealt", value=f"**{damage} damage**!")
        embed.add_field(
            name=target_enemy['enemy_name'],
            value=f"{target_enemy['enemy_sub_type']} (HP: {target_enemy['current_hp']}/{target_enemy['total_hp']})",
            inline=False
        )
        if is_critical_hit:
            embed.set_footer(text="Critical Hit!")

        await ctx.send(embed=embed)

        # Check if the target enemy was defeated
        if target_enemy['current_hp'] <= 0:
            await ctx.send(f"You defeated {target_enemy['enemy_name']}!")
            if all(enemy['current_hp'] <= 0 for enemy in battle_state['enemies']):
                # End the battle if all enemies are defeated
                battle_state['battle_active'] = False
                for task in battle_state['enemy_tasks']:
                    task.cancel()
                self.update_player_hp_mp_in_db(
                    player_name,
                    battle_state['player_hp'],
                    battle_state['player_mp']
                )
                victory_embed = discord.Embed(
                    title="🏆 Victory!",
                    description="You defeated all enemies and emerged victorious!",
                    color=discord.Color.green()
                )
                victory_embed.add_field(
                    name="🎖️ Rewards",
                    value=f"EXP Gained: **{total_exp}**\nGold Gained: **{total_gold}**",
                    inline=False
                )
                if dropped_item_type:
                    victory_embed.add_field(
                        name="🎁 Item Found",
                        value=f"**{dropped_item_type}**",
                        inline=False
                    )
                await ctx.send(embed=victory_embed)

################################### Quests #########################################

    import sqlite3
    import json

    def find_quest_event_by_location(self, player_name, cell, quest_db_path):
        """
        Find a quest event that matches the player's current cell coordinates.
        """
        print(f"[DEBUG] Searching for quest events at cell: {cell}")
        conn = sqlite3.connect(quest_db_path)
        c = conn.cursor()

        # Extract just the coordinates part from the cell (ignore room name if present)
        cell_coords = tuple(cell.split()[0].strip("[]").split(","))
        print(f"[DEBUG] Parsed cell coordinates: {cell_coords}")

        # Fetch all quest tables
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'quest_%'")
        quest_tables = [row[0] for row in c.fetchall()]
        print(f"[DEBUG] Found quest tables: {quest_tables}")

        for qtable in quest_tables:
            try:
                # Query for events in this cell
                print(f"[DEBUG] Checking table: {qtable}")
                c.execute(f"""
                    SELECT 
                        id, description, type, required_id, next_event,
                        gpt_dialogue, event_location
                    FROM {qtable}
                """)
                rows = c.fetchall()
                print(f"[DEBUG] Events found in {qtable}: {rows}")

                for row in rows:
                    # Parse event data
                    (event_id, description, event_type, required_id,
                     next_event, gpt_dialogue, event_location) = row
                    quest_id = int(qtable.split("_")[-1])  # Extract quest ID from table name

                    # Extract coordinates part of event_location
                    event_coords = tuple(event_location.split()[0].strip("[]").split(","))
                    print(
                        f"[DEBUG] Event {event_id} in {qtable} has location: {event_location} (coords: {event_coords})")

                    # Compare just the coordinate parts
                    if cell_coords == event_coords:
                        print(
                            f"[DEBUG] Match found! Event ID={event_id}, Quest ID={quest_id}, Location={event_location}")

                        # Check if the event is relevant
                        if self.is_event_relevant(player_name, quest_id, event_id):
                            print(f"[DEBUG] Event is relevant for player: {player_name}")
                            return {
                                "quest_id": quest_id,
                                "event_id": event_id,
                                "event_type": event_type,
                                "description": description,
                                "required_id": required_id,
                                "next_event": next_event,
                                "gpt_dialogue": gpt_dialogue
                            }
                        else:
                            print(f"[DEBUG] Event is not relevant for player: {player_name}")
                    else:
                        print(
                            f"[DEBUG] Event {event_id} in {qtable} does not match cell {cell} (coords {cell_coords}).")

            except sqlite3.Error as e:
                print(f"[ERROR] Could not read from {qtable}: {e}")
                continue

        conn.close()
        print("[DEBUG] No matching quest event found.")
        return None

    def handle_fetch_event(self, player_name, quest_id, event_id, required_id, next_event_id):
        """
        Ensure that the quest item (item_id == required_id) is placed in the player's current cell.
        We do NOT create a new row in game_item_table; we simply locate that item row by item_id
        and update current_location to the player's cell (similar to drop_item_from_inventory).
        """
        print(f"[DEBUG] handle_fetch_event => quest {quest_id}, event {event_id}, required_id={required_id}")

        # 1) Get the player's current cell
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        row = c.fetchone()
        if not row:
            print(f"[ERROR] handle_fetch_event: No current cell for player {player_name}.")
            return
        current_cell = row[0]

        # 2) Locate the quest item by item_id = required_id in the game_item_table
        conn_item = sqlite3.connect(self.item_db_file)
        c_item = conn_item.cursor()
        c_item.execute('''SELECT item_type, users_inventory, current_location
                          FROM game_item_table
                          WHERE item_id = ?''',
                       (required_id,))
        item_data = c_item.fetchone()

        if not item_data:
            print(f"[ERROR] handle_fetch_event: No item with item_id={required_id} found in game_item_table.")
            conn_item.close()
            return

        item_type, users_inventory, current_location = item_data

        # Check if it's already in this cell
        if current_location == current_cell:
            print(f"[DEBUG] The required item (ID={required_id}, '{item_type}') is already in cell {current_cell}.")
            conn_item.close()
            return

        # 3) Remove any users who might be holding it
        updated_users_inventory = ""
        if users_inventory:
            # Filter out all users (since we want the item in the room, not in someone's inventory)
            # Or if you prefer to keep other players, adapt logic accordingly.
            updated_users_inventory = ','.join(
                user for user in users_inventory.split(',') if not user.strip()
            )  # This basically empties it.

        # 4) Update the item to be in the player's current cell (similar to drop_item_from_inventory)
        try:
            c_item.execute('''
                UPDATE game_item_table
                SET users_inventory = ?,
                    current_location = ?
                WHERE item_id = ?
            ''', (updated_users_inventory, current_cell, required_id))
            conn_item.commit()
            print(
                f"[DEBUG] Placed quest item (ID={required_id}, '{item_type}') in cell {current_cell} for quest {quest_id}.")
        except sqlite3.Error as e:
            print(f"[ERROR] handle_fetch_event DB update failed: {e}")

        conn_item.close()

    import random
    import sqlite3

    async def handle_deliver_event(self, ctx, player_name, quest_id, event_id, required_id, next_event_id):
        """
        Check if the player is carrying the quest event item (item_id == required_id).
        If so, "deliver" it to the NPC indicated by the last two words of the quest's 'description',
        remove the item from the player's inventory, move the item out of the game world
        by putting it in a random 'empty' cell in the map, display the gpt_dialogue,
        and advance the quest.

        Now includes an in-discord notification for the player so they see it happen.
        """
        print(f"[DEBUG] handle_deliver_event => quest {quest_id}, event {event_id}, required_id={required_id}")

        # 1) Validate that the player does indeed exist in 'players' table
        c = self.conn.cursor()
        c.execute("SELECT player_name FROM players WHERE player_name = ?", (player_name,))
        row = c.fetchone()
        if not row:
            print(f"[ERROR] handle_deliver_event: no such player '{player_name}' in database.")
            return

        # 2) Check if the item is in the player's inventory
        player_inventory_table = f"{player_name}_inventory"
        conn_inv = sqlite3.connect('inventories_db/inventories.db')
        c_inv = conn_inv.cursor()
        c_inv.execute(f"SELECT item_id, item_type FROM {player_inventory_table} WHERE item_id = ?", (required_id,))
        fetched_row = c_inv.fetchone()

        if not fetched_row:
            print(f"[DEBUG] handle_deliver_event: item {required_id} not in {player_name}'s inventory. Not delivered.")
            conn_inv.close()
            return

        # The player has the item in inventory
        item_id_in_inv, item_name_in_db = fetched_row
        conn_inv.close()

        # 3) Load the quest event's 'description' and 'gpt_dialogue'
        quest_db_path = f"quests/{self.map_name}_quests.db"
        conn_quest = sqlite3.connect(quest_db_path)
        c_quest = conn_quest.cursor()
        quest_table = f"quest_{quest_id}"

        try:
            c_quest.execute(f"SELECT description, gpt_dialogue FROM {quest_table} WHERE id = ?", (event_id,))
            quest_event_info = c_quest.fetchone()
            if not quest_event_info:
                print(f"[ERROR] handle_deliver_event: No event_id={event_id} in quest_{quest_id}.")
                conn_quest.close()
                return
        except sqlite3.Error as e:
            print(f"[ERROR] handle_deliver_event: cannot read quest_{quest_id}: {e}")
            conn_quest.close()
            return

        description_text, gpt_text = quest_event_info
        conn_quest.close()

        # 4) Figure out the NPC name from the 'description' (last two words).
        #    e.g. "deliver Excalibur to Bob the Merchant" => last two words => "Bob the Merchant"
        words = description_text.strip().split()
        if len(words) < 2:
            event_npc_name = "Unknown NPC"
        else:
            event_npc_name = " ".join(words[-2:])

        # 5) Let the player (and channel) know they handed the item to the NPC
        #    e.g. "Neo handed Bob the Merchant the Excalibur."
        #    (If ctx is not available, you can store or queue messages differently.)
        if ctx:
            await ctx.send(f"**{player_name}** handed **{event_npc_name}** the **{item_name_in_db}**.")
        else:
            print(f"[DEBUG] handle_deliver_event => {player_name} handed {event_npc_name} the {item_name_in_db}.")

        # 6) Remove the item from player's inventory (similar to 'drop' but we do not place it here).
        conn_inv = sqlite3.connect('inventories_db/inventories.db')
        c_inv = conn_inv.cursor()
        c_inv.execute(f"DELETE FROM {player_inventory_table} WHERE item_id = ?", (required_id,))
        conn_inv.commit()
        conn_inv.close()
        print(f"[DEBUG] Removed item {required_id} from {player_name}'s inventory for deliver quest.")

        # 7) Place the item in some random "empty" cell out of the player's reach
        #    so it's effectively gone from the game world
        empty_cells = [cell for cell, data in self.game_map.items() if data.get("type", "") == "empty"]
        if empty_cells:
            new_location = random.choice(empty_cells)
        else:
            # fallback if no empty cells exist
            new_location = "0,0"
            print("[WARN] handle_deliver_event: no empty cells found; using '0,0' fallback")

        # 8) Update game_item_table: set current_location and users_inventory=''
        conn_item = sqlite3.connect(self.item_db_file)
        c_item = conn_item.cursor()
        try:
            c_item.execute('''
                UPDATE game_item_table
                SET current_location = ?,
                    users_inventory = ''
                WHERE item_id = ?
            ''', (new_location, required_id))
            conn_item.commit()
        except sqlite3.Error as e:
            print(f"[ERROR] handle_deliver_event: failed to re-locate quest item in DB: {e}")
        conn_item.close()

        # 9) Display GPT dialogue (if any)
        if gpt_text and gpt_text.strip():
            if ctx:
                await ctx.send(gpt_text)
            else:
                print(f"[DEBUG] GPT dialogue: {gpt_text}")

        # 10) Advance the quest
        await self.advance_quest(ctx, player_name, int(quest_id), int(next_event_id))
        print(f"[DEBUG] handle_deliver_event => advanced quest {quest_id} to event {next_event_id}.")

    def handle_defeat_event(self, ctx, player_name, quest_id, event_id, required_id, next_event_id):
        """
        Handle a 'defeat' event in a quest. This spawns a battle with the enemy whose
        'enemy_id' matches 'required_id' in the bestiary database. Once that enemy is
        fully defeated, we advance the quest to 'next_event_id'.

        Note: Because we want to use the existing single-/party-battle system, we'll
        spawn exactly one enemy (the quest enemy). We'll attach a "quest_tracking"
        dict so that when the enemy is killed, we can call self.advance_quest(...) for
        this quest.
        """
        print(f"[DEBUG] handle_defeat_event => quest {quest_id}, event {event_id}, required_id={required_id}")

        # 1) Load the enemy from {map_name}_bestiary.db by its ID = required_id
        bestiary_db = f"bestiary_dbs/{self.map_name}_bestiary.db"
        conn = sqlite3.connect(bestiary_db)
        c = conn.cursor()
        try:
            c.execute("SELECT * FROM bestiary WHERE enemy_id = ?", (required_id,))
            row = c.fetchone()
            if not row:
                print(f"[ERROR] handle_defeat_event: No enemy found with enemy_id={required_id}")
                conn.close()
                return
            # Format enemy data exactly like format_enemy_data does
            raw_enemy = self.format_enemy_data(row)
        except sqlite3.Error as e:
            print(f"[ERROR] handle_defeat_event: DB error loading enemy_id={required_id}: {e}")
            conn.close()
            return
        conn.close()

        if not raw_enemy:
            print(f"[ERROR] handle_defeat_event: Could not format enemy for ID={required_id}.")
            return

        # 2) Adjust the enemy stats relative to player level, same logic as get_random_enemy
        #    We can copy the code from get_random_enemy, or do something simpler.
        #    For consistency, let's do the "dynamic" approach:
        c = self.conn.cursor()
        c.execute(f"SELECT max_hp, max_mp, current_level FROM {player_name}_stats WHERE id=1")
        pstats = c.fetchone()
        if pstats:
            p_max_hp, p_max_mp, p_level = pstats
        else:
            print(f"[ERROR] handle_defeat_event: player {player_name} not found in stats table.")
            return

        # Example dynamic scaling
        enemy_level_offset = random.randint(-2, 2)
        raw_enemy['current_level'] = max(1, p_level + enemy_level_offset)

        level_factor = raw_enemy['current_level'] / p_level if p_level > 0 else 1
        raw_enemy['total_hp'] = int(p_max_hp * 0.5 * level_factor) + raw_enemy['current_level'] * 10
        raw_enemy['current_hp'] = raw_enemy['total_hp']
        raw_enemy['total_mp'] = int(p_max_mp * 0.3 * level_factor) + raw_enemy['current_level'] * 5
        raw_enemy['current_mp'] = raw_enemy['total_mp']

        raw_enemy['phys_pwr'] = int(raw_enemy['phys_pwr'] * level_factor)
        raw_enemy['magic_pwr'] = int(raw_enemy['magic_pwr'] * level_factor)
        raw_enemy['phys_def'] = int(raw_enemy['phys_def'] * level_factor)
        raw_enemy['magic_def'] = int(raw_enemy['magic_def'] * level_factor)

        # 3) Decide if player is in a party. If so, start a party battle with exactly one enemy.
        #    Otherwise, start a single-player battle. We'll store quest_id/event_id in the battle state
        #    so that once the enemy is defeated, we can do self.advance_quest(...).
        party_id = None
        for pid, members in self.parties.items():
            if player_name in members:
                party_id = pid
                break

        # We'll create a "quest tracking" marker so that once the enemy is fully defeated,
        # we can do self.advance_quest(...)
        raw_enemy["quest_tracking"] = {
            "quest_id": quest_id,
            "event_id": event_id,
            "next_event_id": next_event_id
        }

        # 4) Actually spawn the battle
        single_enemy_list = [raw_enemy]  # A single-enemy list

        # Party scenario
        if party_id is not None and len(self.parties[party_id]) > 1:
            print(
                f"[DEBUG] handle_defeat_event => Starting a party battle for quest {quest_id} with enemy ID={required_id}.")
            # We'll do the same approach as random_battle or start_party_battle
            asyncio.create_task(self.start_party_battle(ctx, party_id, single_enemy_list))

        else:
            # Single-player scenario
            print(
                f"[DEBUG] handle_defeat_event => Starting a single battle for quest {quest_id} with enemy ID={required_id}.")
            asyncio.create_task(self.battle(ctx, single_enemy_list))

        # Done. The actual quest advancement will happen once the enemy is defeated in either
        # the single-battle or the party-battle logic. You can see your existing code in
        # battle(...) or award_party_exp(...) to detect if quest_tracking is set, then call:
        #    self.advance_quest(player_name, quest_id, next_event_id)
        # plus any GPT text, etc.

    def handle_interact_event(self, player_name, quest_id, event_id, required_id, next_event_id):
        """
        On an 'interact' event, we want to ensure the event NPC is spawned in the player's current cell
        so that the player can talk to them. We do NOT automatically advance the quest here;
        we wait for the user to actually talk to the NPC (via !talk).
        """
        print(f"[DEBUG] handle_interact_event => quest {quest_id}, event {event_id}, required_id={required_id}")

        # 1) Get the player's current cell
        c = self.conn.cursor()
        c.execute('''SELECT current_cell FROM players WHERE player_name = ?''', (player_name,))
        row = c.fetchone()
        if not row:
            print(f"[ERROR] handle_interact_event: No current cell for player {player_name}.")
            return
        current_cell = row[0]

        # 2) required_id is assumed to be the NPC's ID we must interact with.
        #    We'll look it up in the npc_table to get its npc_character_name, then add it to the cell's 'npcs' list.
        map_name = os.path.splitext(os.path.basename(self.map_file))[0]
        npc_db_file = f'npc_dbs/{map_name}_npc_table.db'
        conn_npc = sqlite3.connect(npc_db_file)
        c_npc = conn_npc.cursor()

        try:
            c_npc.execute('''SELECT npc_character_name FROM npc_table WHERE id = ?''', (required_id,))
            npc_row = c_npc.fetchone()
            if npc_row:
                event_npc_name = npc_row[0]
            else:
                # If there's no NPC with that ID, just log a warning
                print(f"[WARN] handle_interact_event: No NPC found with ID={required_id} in npc_table.")
                conn_npc.close()
                return
        except sqlite3.Error as e:
            print(f"[ERROR] handle_interact_event: DB error reading npc_table: {e}")
            conn_npc.close()
            return

        conn_npc.close()

        # 3) Add the NPC name to the game_map for this cell if not already present
        cell_data = self.game_map.get(current_cell, {})
        if 'npcs' not in cell_data:
            cell_data['npcs'] = []
        if event_npc_name not in cell_data['npcs']:
            cell_data['npcs'].append(event_npc_name)
            print(
                f"[DEBUG] handle_interact_event: Spawned NPC '{event_npc_name}' in cell {current_cell} for quest {quest_id}.")

        # 4) We do NOT automatically advance the quest here. The player must talk to this NPC
        #    (and our updated talk_to_npc) will handle it. Just provide a hint:
        # Optionally let the player know:
        player_ctx = self.player_context.get(player_name)
        if player_ctx:
            asyncio.ensure_future(player_ctx.send(
                f"**(Interact Event)** An important NPC has appeared here. Use !talk <name> to interact!"
            ))
        else:
            print("[DEBUG] handle_interact_event: no player_ctx found to send a hint.")



    async def check_defeated_quest_enemies(self, ctx, defeated_enemies, player_names):
        """
        Check if any of the 'defeated_enemies' are quest-related (e.g., have 'quest_tracking'
        or if we want to cross-reference the player's quest status).

        'player_names' can be a single name (string) or a list of names (for party).
        We then figure out which quest/event they might be on and whether the enemy
        is the one required to complete it. If so, we advance that quest and show
        dialogue to the relevant player(s).
        """
        # Convert single name to list if needed
        if isinstance(player_names, str):
            player_names = [player_names]

        # We'll do a simple approach:
        # 1) If the enemy has a special "quest_tracking" key,
        #    e.g. enemy["quest_tracking"] = {"quest_id": ..., "next_event_id": ...}
        # 2) Or if you'd prefer to do a DB lookup, you can do that as well.
        # Let's do the straightforward approach where handle_defeat_event or spawn logic
        # sets enemy['quest_tracking'].

        for enemy in defeated_enemies:
            if "quest_tracking" in enemy:
                # Extract quest info
                qid = enemy["quest_tracking"].get("quest_id")
                next_eid = enemy["quest_tracking"].get("next_event_id")
                if not qid or not next_eid:
                    continue  # Not enough data

                # Now for each player in player_names, we check if that quest is active
                # and the current event is the "defeat" event. If so, we do .advance_quest
                for player_name in player_names:
                    # Check if the player is on quest qid
                    c = self.conn.cursor()
                    c.execute(f"SELECT quests, quest_status FROM {player_name}_stats WHERE id = 1")
                    row = c.fetchone()
                    if not row:
                        continue

                    quests_str, quest_status_str = row
                    if not quests_str or str(qid) not in quests_str.split(","):
                        # Player doesn't have that quest active
                        continue

                    # Check current event
                    quest_status = {}
                    if quest_status_str:
                        # parse "1:2, 2:3" => { "1":"2", "2":"3" }
                        for pair in quest_status_str.split(","):
                            parts = pair.split(":")
                            if len(parts) == 2:
                                quest_status[parts[0].strip()] = parts[1].strip()

                    current_event = quest_status.get(str(qid))
                    if not current_event:
                        # Player is not on the relevant event
                        continue

                    # If the enemy's event_id is the same as the player's current_event,
                    # we know they've completed it. So let's finalize
                    if str(enemy["quest_tracking"].get("event_id", 0)) == str(current_event):
                        # Advance the quest
                        await self.advance_quest(ctx, player_name, int(qid), int(next_eid))

                        # Optionally, fetch a short 'reminder' text from the quest table
                        # to refresh them on what to do next
                        quest_db_path = f"quests/{self.map_name}_quests.db"
                        conn_quest = sqlite3.connect(quest_db_path)
                        c_quest = conn_quest.cursor()
                        quest_table = f"quest_{qid}"

                        # next_eid might have an actual 'description' or 'gpt_dialogue'
                        c_quest.execute(f"SELECT description, gpt_dialogue FROM {quest_table} WHERE id = ?",
                                        (next_eid,))
                        row2 = c_quest.fetchone()
                        conn_quest.close()

                        if row2:
                            next_description, next_gpt = row2
                        else:
                            next_description, next_gpt = ("", "")

                        # Tell the player they've completed it
                        if ctx:
                            asyncio.ensure_future(ctx.send(
                                f"**{player_name}**, you have defeated **{enemy['enemy_name']}** and completed that quest event!\n"
                                f"**Next steps** (Event {next_eid}): {next_description}\n{next_gpt or ''}"
                            ))
                        else:
                            print(f"[DEBUG] {player_name} completed quest {qid} (event {current_event} -> {next_eid}).")



    def is_event_relevant(self, player_name, quest_id, event_id):
        print(f"[DEBUG] Checking if event is relevant for player: {player_name}, "
              f"Quest ID: {quest_id}, Event ID: {event_id}")
        c = self.conn.cursor()

        # Fetch the player's active quests and quest status
        try:
            c.execute(f"SELECT quests, quest_status FROM {player_name}_stats WHERE id = 1")
            row = c.fetchone()

            if not row:
                print(f"[DEBUG] No quest data found for player: {player_name}")
                # If no quest data exists, event is relevant only if it's the first event (Quest start).
                return (event_id == 1)

            quests_str, quest_status_str = row
            print(f"[DEBUG] Player {player_name} active quests: {quests_str}, status: {quest_status_str}")

            # Parse active quests
            active_quests = [q.strip() for q in quests_str.split(",") if q.strip()]
            quest_status = {}
            if quest_status_str:
                pairs = quest_status_str.split(",")
                for pair in pairs:
                    qid, eid = pair.split(":")
                    quest_status[qid.strip()] = eid.strip()

            # ─────────────────────────────────────────────────────
            # 1) If this is the STARTING event (event_id == 1),
            #    do NOT re‐offer if the quest is already in active_quests.
            # ─────────────────────────────────────────────────────
            if event_id == 1:
                if str(quest_id) in active_quests:
                    # Already accepted => ignore
                    print(f"[DEBUG] Quest {quest_id} is already active; not re‐offering the start event.")
                    return False
                else:
                    # Not active => relevant for starting
                    print(f"[DEBUG] Offering quest start: quest {quest_id}, event_id=1.")
                    return True

            # ─────────────────────────────────────────────────────
            # 2) Check if quest is active at all
            # ─────────────────────────────────────────────────────
            if str(quest_id) not in active_quests:
                print(f"[DEBUG] Quest ID {quest_id} is not active for player {player_name}")
                return False

            # ─────────────────────────────────────────────────────
            # 3) Check if the player is actually on the correct event
            # ─────────────────────────────────────────────────────
            current_event_id = quest_status.get(str(quest_id))
            if str(event_id) == current_event_id:
                print(f"[DEBUG] Event ID {event_id} is relevant for Quest {quest_id} and player {player_name}")
                return True

            print(f"[DEBUG] Event ID {event_id} is not relevant for player {player_name} "
                  f"(current event: {current_event_id})")
            return False

        except sqlite3.Error as e:
            print(f"[ERROR] SQLite error while checking relevance: {e}")
            return False

    async def advance_quest(self, ctx, player_name, quest_id, next_event_id):
        """
        Advance the player's quest to the next event or handle completion if the quest is finished.
        """
        print(f"[DEBUG] Advancing quest {quest_id} for player {player_name} to event {next_event_id}.")

        # Fetch the total number of events in the quest
        quest_db_path = f"quests/{self.map_name}_quests.db"
        conn = sqlite3.connect(quest_db_path)
        c = conn.cursor()
        try:
            c.execute(f"SELECT COUNT(*) FROM quest_{quest_id}")
            total_events = c.fetchone()[0]
            print(f"[DEBUG] Quest {quest_id} has {total_events} total events.")
        except sqlite3.Error as e:
            print(f"[ERROR] Failed to fetch total events for quest {quest_id}: {e}")
            conn.close()
            return
        conn.close()

        # Handle None for next_event_id
        if next_event_id is None:
            print(f"[DEBUG] Quest {quest_id} is completed for player {player_name}.")
            await self.handle_quest_completion(ctx, player_name, quest_id)
            return

        # Update the player's quest status to the next event
        c = self.conn.cursor()
        c.execute(f"SELECT quest_status FROM {player_name}_stats WHERE id=1")
        row = c.fetchone()

        if not row:
            print(f"[ERROR] No quest status found for player {player_name}.")
            return

        quest_status_str = row[0] or ""
        quest_status = {}
        if quest_status_str:
            pairs = quest_status_str.split(",")
            for pair in pairs:
                qid, eid = pair.split(":")
                quest_status[qid.strip()] = eid.strip()

        # Update the current quest event
        quest_status[str(quest_id)] = str(next_event_id)
        new_status_str = ",".join(f"{k}:{v}" for k, v in quest_status.items())

        # Update the database
        try:
            c.execute(f"""
                UPDATE {player_name}_stats
                SET quest_status = ?
                WHERE id=1
            """, (new_status_str,))
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"[ERROR] Could not update quest status for player {player_name}: {e}")

        print(f"[DEBUG] Advanced quest {quest_id} for player {player_name} to event {next_event_id}.")







    async def quests_command(self, ctx, action=None):
        """
        Handle the !quests command for viewing, accepting, and denying quests.
        """
        player_name = ctx.author.display_name

        print("[DEBUG] Current pending_quests dict:", self.pending_quests)

        if action == "accept":
            if player_name in self.pending_quests:
                quest_id = self.pending_quests.pop(player_name)
                self.start_new_quest_for_player(player_name, quest_id)
                await ctx.send(f"Quest #{quest_id} started! Check your status with !quests.")
            else:
                await ctx.send("You have no pending quests to accept.")
        elif action == "deny":
            if player_name in self.pending_quests:
                quest_id = self.pending_quests.pop(player_name)
                await ctx.send(f"Quest #{quest_id} has been denied.")
            else:
                await ctx.send("You have no pending quests to deny.")
        else:
            # Display current quests from players.db
            c = self.conn.cursor()
            c.execute(f"SELECT quests, quest_status FROM {player_name}_stats WHERE id=1")
            row = c.fetchone()
            if not row or not row[0]:
                await ctx.send("You are not currently engaged in any quests.")
                return

            quests_str, status_str = row
            quests = quests_str.split(",") if quests_str else []
            statuses = status_str.split(",") if status_str else []

            if quests:
                await ctx.send("**Current Quests:**")

                # Make sure to open the quest DB for counting total events
                quest_db_path = f"quests/{self.map_name}_quests.db"
                try:
                    quest_conn = sqlite3.connect(quest_db_path)
                    quest_c = quest_conn.cursor()
                except sqlite3.Error as e:
                    print(f"[ERROR] Could not open quest DB {quest_db_path}: {e}")
                    quest_conn = None
                    quest_c = None

                for q in quests:
                    # The player's "current event ID" for this quest, e.g. "2"
                    eid = next((s.split(":")[1] for s in statuses if s.startswith(f"{q}:")), "Unknown")

                    if eid == "Unknown":
                        await ctx.send(f"Quest #{q}: Current Event Unknown")
                        continue

                    # Now fetch how many total events exist in quest_{q} (quest table) from the quest DB
                    total_events = 0
                    if quest_c:  # Only do this if we successfully connected
                        try:
                            quest_c.execute(f"SELECT COUNT(*) FROM quest_{q}")
                            row_count = quest_c.fetchone()
                            if row_count:
                                total_events = row_count[0]
                        except sqlite3.Error as e:
                            print(f"[ERROR] counting events for quest_{q}: {e}")

                    # Display something like "Quest #4: Current Event 1/10"
                    if total_events > 0 and eid.isdigit():
                        await ctx.send(f"Quest #{q}: Current Event {eid}/{total_events}")
                    else:
                        await ctx.send(f"Quest #{q}: Current Event {eid}")

                if quest_conn:
                    quest_conn.close()

            else:
                await ctx.send("You are not currently engaged in any quests.")



    def start_new_quest_for_player(self, player_name, quest_id):
        """
        Add quest_id to the player's 'quests' and set quest_status to event #1 for that quest
        (assuming the first event is ID=1).
        """
        c = self.conn.cursor()
        # 1) Fetch existing data
        c.execute(f"SELECT quests, quest_status FROM {player_name}_stats WHERE id=1")
        row = c.fetchone()
        if not row:
            return
        existing_quests_str, quest_status_str = row

        # 2) Convert to structures
        existing_quests = []
        if existing_quests_str:
            existing_quests = [q.strip() for q in existing_quests_str.split(",") if q.strip()]
        # We only do single quest_status approach for simplicity, or naive parse for multiple
        status_dict = {}
        if quest_status_str:
            for pair in quest_status_str.split(","):
                qid_eid = pair.split(":")
                if len(qid_eid) == 2:
                    qid, eid = qid_eid
                    status_dict[qid.strip()] = eid.strip()

        # 3) Add this quest if not present
        if str(quest_id) not in existing_quests:
            existing_quests.append(str(quest_id))
        # Set the current event to 1 (assuming quest events start at ID=1)
        status_dict[str(quest_id)] = "2"

        # 4) Build strings back
        new_quests_str = ",".join(existing_quests)
        new_status_str = ",".join(f"{k}:{status_dict[k]}" for k in status_dict)

        # 5) Update
        c.execute(f"""
                    UPDATE {player_name}_stats
                    SET quests = ?, quest_status = ?
                    WHERE id=1
                """, (new_quests_str, new_status_str))
        self.conn.commit()

        print(f"[DEBUG] Player {player_name} started quest {quest_id}")

    def check_for_new_quest_start(self, player_name, cell, quest_db_path):
        """
        Determine if there's a quest whose 'start_npc_id' is in this cell,
        and the player hasn't started it yet.
        Returns a dict with quest_id, quest_name, start_npc_id, or None if no quest.
        """
        # Example: we look up NPCs in this cell, see if any is the 'start_npc_id' in quest_metadata.

        # 1) Which NPCs are in this cell?
        map_name = self.map_name
        npc_db_file = f"npc_dbs/{map_name}_npc_table.db"
        conn_npc = sqlite3.connect(npc_db_file)
        c_npc = conn_npc.cursor()
        c_npc.execute("SELECT id FROM npc_table WHERE spawn_location = ?", (cell,))

        # ^ This depends on how you store the NPC's location in npc_table
        npcs_in_cell = [row[0] for row in c_npc.fetchall()]
        conn_npc.close()

        if not npcs_in_cell:
            return None

        # 2) Connect to quest db => read quest_metadata to see if there's a quest with start_npc_id in npcs_in_cell
        conn_quest = sqlite3.connect(quest_db_path)
        c_quest = conn_quest.cursor()
        try:
            placeholder = ",".join("?" for _ in npcs_in_cell)
            c_quest.execute(f"""
                        SELECT quest_id, quest_name, start_npc_id
                        FROM quest_metadata
                        WHERE start_npc_id IN ({placeholder})
                    """, npcs_in_cell)
            rows = c_quest.fetchall()
        except sqlite3.Error as e:
            print(f"[ERROR] checking quest start: {e}")
            rows = []
        conn_quest.close()

        if not rows:
            return None

        # Potentially multiple matches. We'll pick the first for the example.
        (q_id, q_name, q_npc) = rows[0]

        # 3) Check if the player is already on that quest
        if self.player_already_has_quest(player_name, q_id):
            # If they're already on it, do nothing
            return None

        # Otherwise, we found a brand new quest
        return {
            "quest_id": q_id,
            "quest_name": q_name,
            "start_npc_id": q_npc
        }

    def player_already_has_quest(self, player_name, quest_id):
        """
        Return True if quest_id is in the player's 'quests' column in {player_name}_stats.
        """
        c = self.conn.cursor()
        c.execute(f"SELECT quests FROM {player_name}_stats WHERE id=1")
        row = c.fetchone()
        if not row or not row[0]:
            return False

        active_quests_str = row[0]
        # e.g. "1,2" or JSON
        quests_list = [q.strip() for q in active_quests_str.split(",") if q.strip()]
        return str(quest_id) in quests_list

    def quests_in_cell(self, player_name, current_cell, quest_db_path, player_db_path):
        """
        Check if the specified player has any active quest events
        that match the 'current_cell' location. If so, return details
        of the matching event (quest_id, event_id, event_data).

        :param player_name: str, the player's unique name
        :param current_cell: str, e.g. "12,34 (Library 1)" or "12,34"
        :param quest_db_path: path to the {map_name}_quests.db
        :param player_db_path: path to the players.db
        :return: a list of dictionaries, each describing a quest event
                 that is active at this cell. Example:
                 [
                    {
                        "quest_id": 2,
                        "event_id": 1,
                        "event_type": "interact",
                        "description": "...",
                        "required_id": "...",
                        ...
                    },
                    ...
                 ]
                 If no active quest events found, returns [].
        """
        # 1) Connect to players.db to fetch the player's current quest info
        conn_player = sqlite3.connect(player_db_path)
        c_player = conn_player.cursor()

        # We'll assume {player_name}_stats has columns:
        #    quests TEXT -> e.g. "1,2"
        #    quest_status TEXT -> e.g. "1:3" (quest_id=1, event_id=3) or JSON
        # Make sure these columns exist in your table schema.
        try:
            # Example: if you only allow one quest at a time,
            # quest_status might be something like "2:1"
            # If you allow multiple, you might store them in JSON or parse them differently
            c_player.execute(f"SELECT quests, quest_status FROM {player_name}_stats WHERE id = 1")
            row = c_player.fetchone()
            if not row:
                print(f"[DEBUG] No stats row found for player '{player_name}'.")
                return []

            active_quests_str, quest_status_str = row
            if not active_quests_str:
                # Player isn't on any quests
                print(f"[DEBUG] Player '{player_name}' is not on any quests (quests='' or NULL).")
                return []

            # Convert the active_quests_str into a list (if it's comma-separated).
            # Alternatively, if you store it as JSON, you'd do: json.loads(active_quests_str)
            active_quests = [q.strip() for q in active_quests_str.split(",") if q.strip()]

            # quest_status_str might be something like "2:1" or "1:2,2:3" or a JSON object
            # For simplicity, let's parse the simplest single-quest version: e.g. "2:1"
            # If you have multiple, you'd need a more robust parse or JSON approach
            quest_status = {}
            if quest_status_str:
                # If it's only one quest => "2:1"
                # If multiple => "2:1,3:2", etc.
                # We'll parse for multiple in a naive way:
                pairs = quest_status_str.split(",")
                for pair in pairs:
                    qid_eid = pair.split(":")  # e.g. ["2","1"]
                    if len(qid_eid) == 2:
                        qid, eid = qid_eid
                        quest_status[qid.strip()] = eid.strip()

        except sqlite3.Error as e:
            print(f"[ERROR] SQLite error while fetching {player_name} stats: {e}")
            conn_player.close()
            return []
        conn_player.close()

        # 2) For each quest in 'active_quests', check if there's an event in quest_{quest_id}
        #    whose event_location == current_cell AND whose ID matches the player's current event ID
        #    Because you only want events that the player is "up to" right now.

        matching_events = []

        # Connect to {map_name}_quests.db
        try:
            conn_quest = sqlite3.connect(quest_db_path)
            c_quest = conn_quest.cursor()

            for quest_id_str in active_quests:
                quest_id = quest_id_str.strip()
                if not quest_id.isdigit():
                    continue  # skip invalid

                # The player's current event ID for this quest might be in quest_status dict
                # If it's not found, maybe the player just accepted the quest (start at event 1?)
                current_event_id = quest_status.get(quest_id, None)

                # If you want a more flexible system (player can be in the middle or skip events),
                # you might do a broader search. But let's assume we only care about
                # the EXACT event they're currently on.
                if not current_event_id:
                    # Possibly means they're at event #1 or haven't progressed
                    # We could default to "1" or skip. Let's skip for clarity
                    continue

                # Now we query quest_{quest_id} for a row with:
                # event_location == current_cell AND id == current_event_id
                quest_table = f"quest_{quest_id}"
                try:
                    c_quest.execute(f"""
                                SELECT 
                                    id, description, type, required_id, next_event, 
                                    clues_to_next, expected_reward, event_location, 
                                    event_dialogue, event_preconditions, event_postconditions,
                                    event_faction, event_tags, event_difficulty, event_rewards,
                                    event_scripts, gpt_dialogue
                                FROM {quest_table}
                                WHERE event_location = ?
                                  AND id = ?
                            """, (current_cell, current_event_id))

                    evt = c_quest.fetchone()
                    if evt:
                        # We have an event that matches the player's quest status and location
                        # Convert row to dictionary
                        (eid, description, evt_type, required_id, next_evt,
                         clues_to_next, expected_reward, event_location, event_dialogue,
                         preconds, postconds, faction, tags, difficulty, rewards,
                         scripts, gpt_text) = evt

                        event_data = {
                            "quest_id": int(quest_id),
                            "event_id": eid,
                            "event_type": evt_type,
                            "description": description,
                            "required_id": required_id,
                            "next_event": next_evt,
                            "clues_to_next": clues_to_next,
                            "expected_reward": expected_reward,
                            "event_location": event_location,
                            "event_dialogue": event_dialogue,
                            "event_preconditions": preconds,
                            "event_postconditions": postconds,
                            "event_faction": faction,
                            "event_tags": tags,
                            "event_difficulty": difficulty,
                            "event_rewards": rewards,
                            "event_scripts": scripts,
                            "gpt_dialogue": gpt_text
                        }
                        matching_events.append(event_data)

                except sqlite3.Error as e2:
                    print(f"[ERROR] SQLite error for quest_{quest_id}: {e2}")
                    continue

            conn_quest.close()

        except sqlite3.Error as eq:
            print(f"[ERROR] Could not open quest DB: {eq}")
            return []

        # matching_events might have 0 or more events (if, for example, multiple quests share the same location)
        return matching_events

    def find_any_quest_events_in_cell(self, cell, quest_db_path):
        """
        Return a list of dictionaries describing ALL events found in this cell
        from ANY quest_{id} table in quest_db_path, regardless of whether the
        player has that quest or not.

        Each item in the returned list looks like:
        {
          "quest_id": 1,
          "event_id": 1,
          "event_type": "...",
          "description": "...",
          "gpt_dialogue": "...",
          ...
        }
        """
        results = []
        conn = sqlite3.connect(quest_db_path)
        c = conn.cursor()

        # 1) Get all quest_{id} tables
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'quest_%'")
        quest_tables = [row[0] for row in c.fetchall()]

        # 2) For each quest table, find rows with event_location == cell
        for qtable in quest_tables:
            try:
                c.execute(f"""
                    SELECT
                        id, description, type, required_id, next_event,
                        clues_to_next, expected_reward, event_location,
                        event_dialogue, event_preconditions, event_postconditions,
                        event_faction, event_tags, event_difficulty, event_rewards,
                        event_scripts, gpt_dialogue
                    FROM {qtable}
                    WHERE event_location = ?
                """, (cell,))

                rows = c.fetchall()
                if rows:
                    # Parse quest_id from table name (e.g. "quest_4" -> 4)
                    quest_id_str = qtable.split("_")[-1]
                    quest_id = int(quest_id_str)

                    for row_data in rows:
                        (eid, description, evt_type, required_id, next_evt,
                         clues_to_next, expected_reward, event_location,
                         event_dialogue, preconds, postconds, faction, tags,
                         difficulty, rewards, scripts, gpt_text) = row_data

                        results.append({
                            "quest_id": quest_id,
                            "event_id": eid,
                            "event_type": evt_type,
                            "description": description,
                            "required_id": required_id,
                            "next_event": next_evt,
                            "clues_to_next": clues_to_next,
                            "expected_reward": expected_reward,
                            "event_location": event_location,
                            "event_dialogue": event_dialogue,
                            "event_preconditions": preconds,
                            "event_postconditions": postconds,
                            "event_faction": faction,
                            "event_tags": tags,
                            "event_difficulty": difficulty,
                            "event_rewards": rewards,
                            "event_scripts": scripts,
                            "gpt_dialogue": gpt_text
                        })
            except sqlite3.Error as e:
                print(f"[ERROR] Could not read from {qtable}: {e}")
                continue

        conn.close()
        return results

    async def handle_quest_completion(self, ctx, player_name, quest_id):
        """
        Handle the completion of a quest for a player, ensuring it is finalized.
        """
        print(f"[DEBUG] Completing quest {quest_id} for player {player_name}.")

        c = self.conn.cursor()

        # Fetch the player's current stats
        c.execute(f"SELECT quests, quest_status, experience_points FROM {player_name}_stats WHERE id = 1")
        stats_row = c.fetchone()

        if not stats_row:
            print(f"[ERROR] No stats found for player {player_name}.")
            return

        quests_str, quest_status_str, player_exp = stats_row

        # Parse active quests and quest status
        active_quests = [q.strip() for q in (quests_str or "").split(",") if q.strip()]
        quest_status = {}
        if quest_status_str:
            for pair in quest_status_str.split(","):
                qid, eid = pair.split(":")
                quest_status[qid.strip()] = eid.strip()

        # Remove the quest from the active list and mark it as completed
        if str(quest_id) in active_quests:
            active_quests.remove(str(quest_id))
        quest_status[str(quest_id)] = "Completed"

        # Update the quests and quest_status fields
        updated_quests_str = ",".join(active_quests)
        updated_status_str = ",".join(f"{k}:{v}" for k, v in quest_status.items())

        try:
            c.execute(f"""
                UPDATE {player_name}_stats
                SET quests = ?, quest_status = ?
                WHERE id = 1
            """, (updated_quests_str, updated_status_str))
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"[ERROR] Could not update quest fields: {e}")

        # Fetch rewards from `q_rewards` in metadata_quests
        quest_db_path = f"quests/{self.map_name}_quests.db"
        conn_quest = sqlite3.connect(quest_db_path)
        c_quest = conn_quest.cursor()

        try:
            c_quest.execute("SELECT q_rewards FROM metadata_quests WHERE quest_id = ?", (quest_id,))
            reward_row = c_quest.fetchone()
            if reward_row:
                q_rewards = json.loads(reward_row[0]) if reward_row[0] else {}
                reward_exp = q_rewards.get("exp", 0)
                reward_gold = q_rewards.get("gold", 0)
                reward_items = q_rewards.get("items", [])
            else:
                print(f"[DEBUG] No rewards found for quest {quest_id}. Defaulting to 0.")
                reward_exp, reward_gold, reward_items = 0, 0, []
        except sqlite3.Error as e:
            print(f"[ERROR] Could not fetch rewards for quest {quest_id}: {e}")
            reward_exp, reward_gold, reward_items = 0, 0, []
        finally:
            conn_quest.close()

        # Update player gold and experience points
        try:
            c.execute("SELECT gold FROM players WHERE player_name = ?", (player_name,))
            player_gold = c.fetchone()[0]
            new_gold = player_gold + reward_gold
            new_exp = player_exp + reward_exp

            c.execute("UPDATE players SET gold = ? WHERE player_name = ?", (new_gold, player_name))
            c.execute(f"""
                UPDATE {player_name}_stats
                SET experience_points = ?
                WHERE id = 1
            """, (new_exp,))
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"[ERROR] Could not update player rewards: {e}")

        # Add items to the player's inventory
        try:
            for item_id in reward_items:
                conn_item = sqlite3.connect(f"item_db/{self.map_name}_game_item_table.db")
                c_item = conn_item.cursor()
                c_item.execute("SELECT * FROM game_item_table WHERE item_id = ?", (item_id,))
                item_row = c_item.fetchone()
                conn_item.close()

                if item_row:
                    (
                        item_id, item_type, cell_discovered, current_location, can_be_inventoried,
                        can_be_held, can_be_moved, key_item, item_description, gpt_rewrite,
                        users_inventory, HP_affect, MP_affect, Status_Cure, Attack_PWR, Attack_DEF,
                        Magic_PWR, Magic_Def, Store_Value, INV_Limit, category
                    ) = item_row

                    self.add_item_to_inventory(
                        player_name=player_name,
                        item_id=item_id,
                        item_type=item_type,
                        cell_discovered="quest",
                        current_location="quest_reward",
                        can_be_inventoried=can_be_inventoried,
                        can_be_held=can_be_held,
                        can_be_moved=can_be_moved,
                        key_item=key_item,
                        item_description=item_description,
                        gpt_rewrite=gpt_rewrite,
                        users_inventory=player_name,
                        HP_affect=HP_affect,
                        MP_affect=MP_affect,
                        Status_Cure=Status_Cure,
                        Attack_PWR=Attack_PWR,
                        Attack_DEF=Attack_DEF,
                        Magic_PWR=Magic_PWR,
                        Magic_Def=Magic_Def,
                        Store_Value=Store_Value,
                        INV_Limit=INV_Limit,
                        category=category
                    )
        except sqlite3.Error as e:
            print(f"[ERROR] Could not add items to inventory: {e}")

        # Notify the player
        try:
            item_list = ', '.join(f"Item ID: {item}" for item in reward_items) or "None"
            await ctx.send(
                f"**Quest Completed!**\n"
                f"Gold: {reward_gold}\n"
                f"EXP: {reward_exp}\n"
                f"Items: {item_list}"
            )
        except Exception as e:
            print(f"[ERROR] Could not send quest completion message: {e}")

        print(
            f"[DEBUG] Quest {quest_id} completed for {player_name}. Rewards: {reward_gold} gold, {reward_exp} EXP, items: {reward_items}.")



def is_dm(ctx):
    return isinstance(ctx.channel, discord.DMChannel)


async def check_dm(ctx):
    if not is_dm(ctx):
        await ctx.send("Check your DMs to continue the game!")
        return False
    return True

# Discord bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.dm_messages = True  # Ensure the bot can receive DMs

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')



#@bot.command()
async def party(ctx, action: str = None, target_player: str = None):
    """
    Handle party-related commands.

    Parameters:
    - action: The action to perform (e.g., "create", "join", "leave").
    - target_player: The name of the target player for the action (optional).
    """
    await bot.game_engine.party(ctx, action, target_player)





@bot.command(name="createplayer")
async def create_player(ctx):
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.create_player(ctx)

@bot.command(name="start")
async def start_game(ctx):
    user = ctx.author
    try:
        await user.send("Welcome to the game! Please use the `!createplayer` command to create your player.")
        await ctx.send(f"{user.display_name}, check your DMs to start the game!")
    except discord.Forbidden:
        await ctx.send("I cannot send you a DM. Please check your privacy settings and try again.")

@bot.command(name="pickup")
async def pick_up(ctx, *, item_name: str):
    """Pick up an item if it's in the current cell."""
    game_engine = ctx.bot.game_engine
    await game_engine.pick_up_item(ctx, item_name)


@bot.command(name="equip")
async def equip_command(ctx, *, item_name: str):
    """Equip an item from your inventory."""
    game_engine = ctx.bot.game_engine
    await game_engine.equip(ctx, item_name)


@bot.command(name="unequip")
async def unequip_command(ctx, *, item_name: str):
    """Unequip an item."""
    print("unequip")
    player_name = ctx.author.display_name
    inventory_table = f"{player_name}_inventory"
    stats_table = f"{player_name}_stats"

    try:
        # Connect to the inventory database to find the item by name and get its category
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()

        c_inventory.execute(f'''SELECT item_id, category FROM {inventory_table} WHERE item_type = ?''', (item_name,))
        item_data = c_inventory.fetchone()
        conn_inventory.close()

        if item_data:
            item_id, item_category = item_data
            # Now pass the category to the unequip method
            game_engine = ctx.bot.game_engine
            await game_engine.unequip(ctx, item_id, item_category, item_name)
        else:
            await ctx.send(f"No item named '{item_name}' found in your inventory.")

    except sqlite3.Error as e:
        await ctx.send(f"An error occurred while trying to unequip the item: {e}")

@bot.command(name="learn")
async def learn(ctx, *, input_args: str = None):
    """Command to display or learn skills based on the input."""
    game_engine = ctx.bot.game_engine
    valid_sort_options = ["level", "price", "physical", "healing", "offensive", "support", "utility"]

    # If no input is provided, default to sorting by level and page 1
    if not input_args:
        await game_engine.display_available_skills(ctx, page=1, sort_by="level")
        return

    # Split input to check for sort options, skill name, or page number
    input_args = input_args.strip().lower()
    if input_args.isdigit():  # Check if input is a page number
        page = int(input_args)
        await game_engine.display_available_skills(ctx, page=page, sort_by="level")
    elif input_args in valid_sort_options:  # Sort option provided
        await game_engine.display_available_skills(ctx, page=1, sort_by=input_args)
    else:  # Assume the input is a skill name
        await game_engine.learn_skill(ctx, skill_name=input_args)


@bot.command(name="skills")
async def skills(ctx, page: int = 1):
    """Display the skills the player has learned with pagination."""
    player_name = ctx.author.display_name
    game_engine = ctx.bot.game_engine

    # Path to the player's skills database
    skills_db_file = f'skill_db/{player_name}_skills.db'

    # Check if the player's skills database exists
    if not os.path.exists(skills_db_file):
        await ctx.send(f"{player_name}, you have not learned any skills yet.")
        return

    try:
        # Connect to the player's skills database
        conn_skills = sqlite3.connect(skills_db_file)
        c_skills = conn_skills.cursor()

        # Fetch all skills the player has learned
        c_skills.execute('''SELECT skill_name, skill_type, mp_cost, power, accuracy, cooldown, description 
                             FROM player_skills''')
        learned_skills = c_skills.fetchall()
        conn_skills.close()

        # Check if there are any learned skills
        if not learned_skills:
            await ctx.send(f"{player_name}, you have not learned any skills yet.")
            return

        # Format skills into a table-like structure
        def format_skill(skill):
            skill_name = f"**{skill[0]}**"
            skill_type = skill[1]
            mp_cost = skill[2]
            power = skill[3]
            accuracy = skill[4]
            cooldown = skill[5]
            description = skill[6]

            table = (
                f"Type      | MP Cost | Power  | Accuracy | Cooldown\n"
                f"--------------------------------------------------\n"
                f"{skill_type:<10} | {mp_cost:<7} | {power:<6} | {accuracy:<8}% | {cooldown:<8}\n"
                f"Description: {description}\n"
                f"--------------------------------------------------"
            )
            return f"{skill_name}\n```{table}```"

        # Combine all formatted skills into a list
        skill_lines = [format_skill(skill) for skill in learned_skills]

        # Paginate skills (ensure no skill gets cut off between pages)
        pages = []
        current_page = ""
        for line in skill_lines:
            if len(current_page) + len(line) + 1 > 3750:  # Stay under 3750-character limit
                pages.append(current_page)
                current_page = ""
            current_page += line + "\n"
        if current_page:
            pages.append(current_page)  # Add the last page

        total_pages = len(pages)

        # Validate page number
        if page < 1 or page > total_pages:
            await ctx.send(f"Page {page} does not exist. There are {total_pages} pages of skills.")
            return

        # Display the requested page
        embed = discord.Embed(
            title=f"{player_name}'s Learned Skills (Page {page}/{total_pages})",
            description=pages[page - 1],
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed)

    except sqlite3.Error as e:
        await ctx.send(f"Error retrieving skills: {e}")
        print(f"Error retrieving skills for {player_name}: {e}")


@bot.command(name="buy")
async def buy(ctx, *, item_name: str):
    """Buy an item from a merchant if you have enough gold."""
    game_engine = ctx.bot.game_engine
    await game_engine.buy_item(ctx, item_name)


# Discord bot command to use the sell_item method
@bot.command(name="sell")
async def sell(ctx, *, item_name: str):
    """Sell an item to a merchant."""
    game_engine = ctx.bot.game_engine
    await game_engine.sell_item(ctx, item_name)

# Discord bot command to use the display_merchandise method
@bot.command(name="merch")
async def merch(ctx, page: int = 1):
    """Command to display merchandise in the current store, with optional page input."""
    game_engine = ctx.bot.game_engine
    await game_engine.display_merchandise(ctx, page=page)



@bot.command(name="move")
async def move(ctx, direction: str):
    if not await check_dm(ctx):
        return
    await ctx.send("Can't move that right now.")  # Placeholder for future item movement functionality


@bot.command(name="walk")
async def walk(ctx, direction: str):
    """Walk in a specified direction."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.walk_player(ctx, direction)

@bot.command(name="run")
async def run(ctx, direction: str):
    """Run swiftly in a specified direction."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.run_player(ctx, direction)

@bot.command(name="look")
async def look(ctx, *, target: str = None):
    """Look around or examine a specific item/NPC."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.look(ctx, target)

@bot.command(name="save")
async def save(ctx):
    """Save your current progress."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.save_player(ctx)

@bot.command(name="load")
async def load(ctx):
    """Load your last save."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.load_player(ctx)

@bot.command(name="showmap")
async def show_map(ctx):
    """Display your current map."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.send_map_image(ctx)

# Future command definitions
@bot.command(name="say")
async def say(ctx, *, message: str):
    """Speak to another player in the same cell."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.say(ctx, None, message)


@bot.command(name="drop")
async def drop_item(ctx, *, item_name: str):
    """Drop an item from the player's inventory and place it in the current cell."""
    game_engine = ctx.bot.game_engine
    player_name = ctx.author.display_name

    result_message = game_engine.drop_item_from_inventory(player_name, item_name)
    await ctx.send(result_message)

@bot.command(name="call")
async def call(ctx, player_name: str):
    """Call another player if you both have cell phones."""
    pass  # Implementation will be added later


@bot.command(name="attack")
async def attack(ctx, *, target_name: str = None):
    pass

@bot.command(name="enemy")
async def enemy(ctx):
    game_engine = ctx.bot.game_engine
    player_name = ctx.author.display_name
    await game_engine.display_enemies(ctx, player_name)
@bot.command(name='throw')
async def throw_cmd(ctx, *, args=None):
    # do nothing here, or just pass
    pass

@bot.command(name="skill")
async def skill(ctx, *, target_name: str = None):
    pass

@bot.command(name="magic")
async def magic(ctx, spell_name: str):
    """Cast a powerful magic spell."""
    pass  # Implementation will be added later

@bot.command(name="defend")
async def defend(ctx):
    """Defend against incoming attacks."""
    pass  # Implementation will be added later

@bot.command(name="escape")
async def escape(ctx):
    """Attempt to flee from battle."""
    pass  # Implementation will be added later

@bot.command(name="inventory")
async def inventory(ctx, page: int = 1):
    """Check your current inventory and see equipped items."""
    game_engine = ctx.bot.game_engine
    player_name = ctx.author.display_name
    inventory_table_name = f"{player_name}_inventory"
    stats_table_name = f"{player_name}_stats"

    try:
        # Connect to the inventory database
        conn_inventory = sqlite3.connect('inventories_db/inventories.db')
        c_inventory = conn_inventory.cursor()

        # Fetch all items in the player's inventory
        c_inventory.execute(f'''SELECT * FROM {inventory_table_name}''')
        inventory_items = c_inventory.fetchall()

        # Fetch equipped items from the player's stats
        conn_stats = sqlite3.connect('players_db/players.db')
        c_stats = conn_stats.cursor()
        c_stats.execute(f'''SELECT equipped_weapon, equipped_armor FROM {stats_table_name} WHERE id = 1''')
        equipped_weapon, equipped_armor = c_stats.fetchone()

        # Fetch player's gold
        c = game_engine.conn.cursor()
        c.execute('''SELECT gold FROM players WHERE player_name = ?''', (player_name,))
        player_gold = c.fetchone()[0]

        conn_inventory.close()
        conn_stats.close()

        if not inventory_items:
            await ctx.send("Your inventory is empty.")
            return

        # Build the formatted inventory display
        formatted_inventory = []
        for item in inventory_items:
            (
                item_id, item_type, cell_discovered, current_location, can_be_inventoried,
                can_be_held, can_be_moved, key_item, item_description, gpt_rewrite,
                users_inventory, HP_affect, MP_affect, Status_Cure, Attack_PWR,
                Attack_DEF, Magic_PWR, Magic_Def, Store_Value, INV_Limit, category
            ) = item

            # Combine Attack and Magic Attack; Defense and Magic Defense
            combined_attack = f"{Attack_PWR}/{Magic_PWR}"
            combined_defense = f"{Attack_DEF}/{Magic_Def}"

            # Check if the item is equipped
            equipped_status = ""
            if item_id == equipped_weapon:
                equipped_status = "Equipped as Weapon"
            elif item_id == equipped_armor:
                equipped_status = "Equipped as Armor"

            # Add item details to a single table block
            item_block = (
                f"**{item_type}**\n"
                f"```\n"
                f"{'Type':<15} | {'HP':<5} | {'MP':<5} | {'Atk':<6} | {'Def':<6}\n"
                f"{'-' * 50}\n"
                f"{item_type:<15} | {HP_affect:<5} | {MP_affect:<5} | {combined_attack:<6} | {combined_defense:<6}\n"
                f"{'Category':<15} | {category:<5}\n"
                f"{'Status':<15} | {equipped_status if equipped_status else '-'}\n"
                f"{'-' * 50}\n"
                f"```"
            )
            formatted_inventory.append(item_block)

        # Combine all items into pages
        inventory_str = "\n".join(formatted_inventory)
        pages = [inventory_str[i:i + 5000] for i in range(0, len(inventory_str), 5000)]
        total_pages = len(pages)

        # Validate page number
        if page < 1 or page > total_pages:
            await ctx.send(f"Page {page} does not exist. There are {total_pages} pages in your inventory.")
            return

        # Display the requested page
        embed = discord.Embed(
            title=f"{player_name}'s Inventory (Page {page}/{total_pages})",
            description=f"Gold: {player_gold} coins\n{pages[page - 1]}",
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)

    except sqlite3.Error as e:
        await ctx.send(f"An error occurred while accessing your inventory: {e}")

@bot.command(name="stats")
async def stats(ctx):
    """View your current stats."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    player_name = ctx.author.display_name
    stats_table = f"{player_name}_stats"

    try:
        c = game_engine.conn.cursor()
        c.execute(f'''SELECT hp, max_hp, mp, max_mp, attack_power, magic_power, defense, magic_defense, luck, current_level, experience_points, exp_to_next_level 
                      FROM {stats_table} WHERE id = 1''')
        stats = c.fetchone()

        if not stats:
            await ctx.send("No stats found for your character.")
            return

        (hp, max_hp, mp, max_mp, attack_power, magic_power, defense, magic_defense,
         luck, current_level, experience_points, exp_to_next_level) = stats

        # Calculate EXP progress percentage
        exp_percentage = (experience_points / exp_to_next_level) * 100 if exp_to_next_level > 0 else 0

        # Check for active buffs
        buffs = game_engine.player_battle_states.get(player_name, {}).get('buffs', {})
        active_buffs = ", ".join(
            [f"{buff.capitalize()}: +{details['amount']} ({details['turns_remaining']} turns)"
             for buff, details in buffs.items()]
        ) if buffs else "None"

        # Create embed for stats
        embed = discord.Embed(
            title=f"{player_name}'s Stats",
            color=discord.Color.blue()
        )
        embed.add_field(name="Level", value=current_level, inline=True)
        embed.add_field(name="Experience", value=f"{experience_points}/{exp_to_next_level} ({exp_percentage:.1f}%)", inline=True)
        embed.add_field(name="HP", value=f"{hp}/{max_hp}", inline=True)
        embed.add_field(name="MP", value=f"{mp}/{max_mp}", inline=True)
        embed.add_field(name="Attack Power", value=attack_power, inline=True)
        embed.add_field(name="Magic Power", value=magic_power, inline=True)
        embed.add_field(name="Defense", value=defense, inline=True)
        embed.add_field(name="Magic Defense", value=magic_defense, inline=True)
        embed.add_field(name="Luck", value=luck, inline=True)
        embed.add_field(name="Active Buffs", value=active_buffs, inline=False)

        await ctx.send(embed=embed)

    except sqlite3.Error as e:
        await ctx.send(f"An error occurred while fetching your stats: {e}")






@bot.command(name="quests")
async def quests(ctx, action: str = None):
    """Check your current quests or accept/deny them."""
    # Make sure you supply `action` if you want something like `!quests accept`
    # or `!quests deny`. In Discord, you might need to parse that from the message
    # or define it with extra arguments in the function signature.

    # e.g. if your command usage is "!quests accept"
    args = ctx.message.content.split()
    if len(args) > 1:
        action = args[1]

    await ctx.bot.game_engine.quests_command(ctx, action=action)


@bot.command(name="use")
async def use(ctx, *, item_name: str):
    """Use an item from your inventory."""
    if not await check_dm(ctx):
        return
    game_engine = ctx.bot.game_engine
    await game_engine.use_item(ctx, item_name)

@bot.command(name="examine")
async def examine(ctx, item: str):
    """Examine an item in detail."""
    pass  # Implementation will be added later, this will differ from look in that it will be used for key items only


# Discord bot command to use the talk_to_npc method
@bot.command(name="talk")
async def talk(ctx, *, npc_name: str):
    """Talk to an NPC and get a dialogue response."""
    game_engine = ctx.bot.game_engine
    await game_engine.talk_to_npc(ctx, npc_name)

@bot.command(name="warp")
async def warp(ctx, *, target_cell: str):
    """Warp the player to a specified cell (usage: !warp 15,34)."""
    if not await check_dm(ctx):
        return

    # Validate the target cell format (it should be in the form of x,y)
    if not re.match(r'^\d+,\d+$', target_cell):
        await ctx.send("Invalid cell format. Please use the format: x,y (e.g., 15,34).")
        return

    game_engine = ctx.bot.game_engine
    await game_engine.warp_player(ctx, target_cell)

# Set up the game engine and start the bot
if __name__ == "__main__":
    try:
        game_engine = GameEngine(bot)
        bot.game_engine = game_engine
        bot_token = os.getenv('DISCORD_BOT_TOKEN')
        if bot_token:
            bot.run(bot_token)
        else:
            print("Bot token not found. Please set DISCORD_BOT_TOKEN in your .env file.")
    except KeyboardInterrupt:
        print("Application exited cleanly.")

