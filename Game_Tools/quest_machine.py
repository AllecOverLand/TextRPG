import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sqlite3
import json
import os
from faker import Faker
from dotenv import load_dotenv
import random

# Load environment variables
load_dotenv()
from openai import OpenAI


api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)


# Initialize Faker for generating random names and data
fake = Faker()

class QuestBuilderGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Quest Builder")
        self.map_file = None
        self.npc_db_file = None
        self.item_db_file = None
        self.quest_db_file = None
        self.tree = None
        self.current_quest_id = None
        self.quest_name_var = tk.StringVar(value="No Quest Selected")
        self.quest_selector = None
        self.game_map = None  # We'll store the loaded JSON map data here.

        self.setup_gui()

    def setup_gui(self):
        toolbar = tk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        open_map_button = tk.Button(toolbar, text="Open Map", command=self.load_map)
        open_map_button.pack(side=tk.LEFT, padx=2, pady=2)

        tk.Label(toolbar, text="Number of Events:").pack(side=tk.LEFT, padx=2, pady=2)
        self.num_events_entry = tk.Entry(toolbar, width=5)
        self.num_events_entry.pack(side=tk.LEFT, padx=2, pady=2)
        self.num_events_entry.insert(0, "5")

        generate_quest_button = tk.Button(toolbar, text="Generate Quest", command=self.generate_quest)
        generate_quest_button.pack(side=tk.LEFT, padx=2, pady=2)

        save_button = tk.Button(toolbar, text="Save Quests", command=self.save_quests)
        save_button.pack(side=tk.LEFT, padx=2, pady=2)

        tk.Label(toolbar, text="Quest Name:").pack(side=tk.LEFT, padx=2, pady=2)
        self.quest_name_entry = tk.Entry(toolbar, textvariable=self.quest_name_var, width=30)
        self.quest_name_entry.pack(side=tk.LEFT, padx=2, pady=2)
        self.quest_name_entry.bind("<FocusOut>", self.update_quest_name)

        tk.Label(toolbar, text="Select Quest:").pack(side=tk.LEFT, padx=2, pady=2)
        self.quest_selector = ttk.Combobox(toolbar, state="readonly")
        self.quest_selector.bind("<<ComboboxSelected>>", self.switch_quest)
        self.quest_selector.pack(side=tk.LEFT, padx=2, pady=2)

        self.quest_count_label = tk.Label(toolbar, text="Quests: 0")
        self.quest_count_label.pack(side=tk.LEFT, padx=2, pady=2)

        # Add the GenDiag button
        def on_gen_diag_clicked():
            selected_quest = self.quest_selector.get()
            if not selected_quest:
                messagebox.showerror("Error", "No quest selected.")
                return

            quest_id_str = selected_quest.split(":")[0].strip()
            if not quest_id_str.isdigit():
                messagebox.showerror("Error", "Invalid quest selection.")
                return

            qid = int(quest_id_str)
            self.generate_gpt_dialogue_for_quest(api_key, qid)

        gen_diag_button = tk.Button(toolbar, text="GenDiag", command=on_gen_diag_clicked)
        gen_diag_button.pack(side=tk.LEFT, padx=2, pady=2)

        self.tree = ttk.Treeview(
            self.root,
            columns=(
                "ID", "Description", "Type", "Required ID", "Next Event", "Clues_to_Next", "Expected_Reward",
                "Location", "Dialogue", "Preconditions", "Postconditions", "Faction", "Tags", "Difficulty",
                "Rewards", "Scripts", "gpt_dialogue"
            ),
            show="headings"
        )
        self.tree.heading("ID", text="ID")
        self.tree.heading("Description", text="Description")
        self.tree.heading("Type", text="Type")
        self.tree.heading("Required ID", text="Required ID")
        self.tree.heading("Next Event", text="Next Event")
        self.tree.heading("Clues_to_Next", text="Clues to Next")
        self.tree.heading("Expected_Reward", text="Expected Reward")
        self.tree.heading("Location", text="Location")
        self.tree.heading("Dialogue", text="Dialogue")
        self.tree.heading("Preconditions", text="Preconditions")
        self.tree.heading("Postconditions", text="Postconditions")
        self.tree.heading("Faction", text="Faction")
        self.tree.heading("Tags", text="Tags")
        self.tree.heading("Difficulty", text="Difficulty")
        self.tree.heading("Rewards", text="Rewards")
        self.tree.heading("Scripts", text="Scripts")
        self.tree.heading("gpt_dialogue", text="GPT Dialogue")

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        scroll_y = ttk.Scrollbar(self.root, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

    def load_map(self):
        self.map_file = filedialog.askopenfilename(
            title="Select Map File",
            filetypes=(("JSON Files", "*.json"), ("All Files", "*.*"))
        )

        if not self.map_file:
            messagebox.showerror("Error", "No map file selected.")
            return

        map_name = os.path.splitext(os.path.basename(self.map_file))[0]
        self.npc_db_file = f"npc_dbs/{map_name}_npc_table.db"
        self.item_db_file = f"item_db/{map_name}_game_item_table.db"
        self.quest_db_file = f"quests/{map_name}_quests.db"

        if not os.path.exists(self.npc_db_file) or not os.path.exists(self.item_db_file):
            messagebox.showerror("Error", "NPC or Item database files are missing.")
            return

        # Create or update the quest DB/table if it does not exist
        if not os.path.exists(self.quest_db_file):
            os.makedirs("quests", exist_ok=True)
            conn = sqlite3.connect(self.quest_db_file)
            cursor = conn.cursor()

            # NEW or MODIFIED: Add q_rewards column to metadata_quests
            cursor.execute('''CREATE TABLE IF NOT EXISTS metadata_quests (
                quest_id INTEGER PRIMARY KEY,
                quest_name TEXT,
                start_npc_id INTEGER,
                description TEXT,
                event_chain TEXT,
                starting_location TEXT,
                q_rewards TEXT
            )''')
            conn.commit()
            conn.close()
        else:
            # If the DB exists, ensure q_rewards column is there
            conn = sqlite3.connect(self.quest_db_file)
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(metadata_quests)")
            columns = [row[1] for row in cursor.fetchall()]
            if "q_rewards" not in columns:
                cursor.execute("ALTER TABLE metadata_quests ADD COLUMN q_rewards TEXT")
                conn.commit()
            conn.close()

        # Load the actual map data
        try:
            with open(self.map_file, "r") as f:
                map_data = json.load(f)
                self.game_map = map_data.get("game_map", {})
                if not self.game_map:
                    raise ValueError("Invalid map format: Missing 'game_map' key.")
        except (json.JSONDecodeError, ValueError) as e:
            messagebox.showerror("Error", f"Failed to load map: {str(e)}")
            self.game_map = None
            return

        self.update_quest_selector()
        self.update_quest_count()

        # Optionally load the newest quest
        if os.path.exists(self.quest_db_file):
            conn = sqlite3.connect(self.quest_db_file)
            cursor = conn.cursor()
            cursor.execute("SELECT quest_id FROM metadata_quests ORDER BY quest_id DESC LIMIT 1")
            last_quest = cursor.fetchone()
            if last_quest:
                newest_quest_id = last_quest[0]
                self.load_quest(newest_quest_id)
            conn.close()

    def on_tree_double_click(self, event):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showerror("Error", "No row selected.")
            return

        item_values = self.tree.item(selected_item[0], "values")
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Event")
        edit_window.geometry("600x300")  # Adjust window size as needed

        # Fields to display
        fields_to_display = ["ID", "Description", "Clues_to_Next", "gpt_dialogue"]
        entries = {}

        for idx, field in enumerate(fields_to_display):
            tk.Label(edit_window, text=field, font=("Arial", 10, "bold")).grid(
                row=idx, column=0, padx=5, pady=5, sticky="w"
            )

            if field == "gpt_dialogue":  # Special handling for gpt_dialogue
                frame = tk.Frame(edit_window)
                frame.grid(row=idx, column=1, padx=5, pady=5, sticky="nsew")
                text_widget = tk.Text(frame, wrap="word", height=6, width=60)
                text_widget.insert("1.0", item_values[self.tree["columns"].index(field)])
                text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

                scrollbar = tk.Scrollbar(frame, command=text_widget.yview)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                text_widget.configure(yscrollcommand=scrollbar.set)

                entries[field] = text_widget
            else:
                entry = tk.Entry(edit_window, width=50)
                entry.grid(row=idx, column=1, padx=5, pady=5)
                entry.insert(0, item_values[self.tree["columns"].index(field)])
                entry.config(state="readonly" if field == "ID" else "normal")  # Make ID readonly
                entries[field] = entry

        def save_changes():
            if not self.current_quest_id:
                messagebox.showerror("Error", "No quest is currently loaded.")
                return

            updated_values = {}
            for field in fields_to_display:
                if field == "gpt_dialogue":
                    updated_values[field] = entries[field].get("1.0", "end-1c")  # Retrieve text from Text widget
                else:
                    updated_values[field] = entries[field].get()

            # Update the database
            event_id = updated_values["ID"]
            try:
                conn = sqlite3.connect(self.quest_db_file)
                cursor = conn.cursor()
                cursor.execute(
                    f"UPDATE quest_{self.current_quest_id} "
                    f"SET gpt_dialogue = ?, clues_to_next = ? WHERE id = ?",
                    (updated_values["gpt_dialogue"], updated_values["Clues_to_Next"], event_id)
                )
                conn.commit()
                conn.close()
            except sqlite3.OperationalError as e:
                messagebox.showerror("Error", f"Database error: {e}")
                return

            # Refresh tree display for this row
            self.tree.item(selected_item[0], values=[
                updated_values.get(field, "") if field != "ID" else item_values[0]  # Keep ID unchanged
                for field in self.tree["columns"]
            ])

            edit_window.destroy()
            messagebox.showinfo("Success", "Changes saved successfully!")

        tk.Button(edit_window, text="Save", command=save_changes).grid(
            row=len(fields_to_display), column=0, padx=5, pady=5
        )
        tk.Button(edit_window, text="Cancel", command=edit_window.destroy).grid(
            row=len(fields_to_display), column=1, padx=5, pady=5
        )

        # Configure dynamic resizing
        edit_window.grid_rowconfigure(len(fields_to_display), weight=1)
        edit_window.grid_columnconfigure(1, weight=1)

    # Make sure we have json imported above
    import json  # Ensure the json module is imported

    # Helper functions to load descriptions:
    def load_cell_description(self, cell_name):
        if not self.game_map:
            return "Game map is not loaded or is invalid."

        cell_data = self.game_map.get(cell_name, {})
        return cell_data.get("gpt_cell_description", "No description available.")

    def load_npc_description(self, npc_id):
        # Load npc gpt_description by npc_id from npc_table
        conn_npc = sqlite3.connect(self.npc_db_file)
        c_npc = conn_npc.cursor()
        c_npc.execute("SELECT gpt_description FROM npc_table WHERE id = ?", (npc_id,))
        res = c_npc.fetchone()
        conn_npc.close()
        if res and res[0]:
            return res[0]
        return ""

    def load_item_description(self, item_id):
        # Load item gpt_rewrite by item_id from game_item_table
        conn_item = sqlite3.connect(self.item_db_file)
        c_item = conn_item.cursor()
        c_item.execute("SELECT gpt_rewrite FROM game_item_table WHERE item_id = ?", (item_id,))
        res = c_item.fetchone()
        conn_item.close()
        if res and res[0]:
            return res[0]
        return ""

    def generate_gpt_dialogue_for_quest(self, api_key, quest_id):
        """
        Generate GPT-based in-world dialogue for each event in the specified quest,
        ensuring the GPT sees both the current event location and the *next* event's location
        so it can properly guide the player.
        """
        conn = sqlite3.connect(self.quest_db_file)
        cursor = conn.cursor()

        # 1) Ensure gpt_dialogue column exists
        cursor.execute(f"PRAGMA table_info(quest_{quest_id})")
        columns = [col[1] for col in cursor.fetchall()]
        if "gpt_dialogue" not in columns:
            cursor.execute(f"ALTER TABLE quest_{quest_id} ADD COLUMN gpt_dialogue TEXT")
            conn.commit()

        # 2) Load quest metadata
        cursor.execute(
            "SELECT quest_name, description, event_chain FROM metadata_quests WHERE quest_id = ?",
            (quest_id,)
        )
        row = cursor.fetchone()
        if not row:
            messagebox.showerror("Error", f"No quest found with ID {quest_id}")
            conn.close()
            return

        quest_name, quest_description, event_chain_json = row
        event_chain = json.loads(event_chain_json)

        # 3) Load all events
        cursor.execute(f"""
            SELECT 
                id, description, type, required_id, next_event,
                clues_to_next, expected_reward, event_location, event_dialogue,
                event_preconditions, event_postconditions,
                event_faction, event_tags, event_difficulty,
                event_rewards, event_scripts, gpt_dialogue
            FROM quest_{quest_id}
        """)
        events_data = cursor.fetchall()

        # 4) Convert rows -> list of dicts
        events = []
        for evt in events_data:
            events.append({
                "id": evt[0],
                "description": evt[1],
                "type": evt[2],
                "required_id": evt[3],
                "next_event": evt[4],
                "clues_to_next": evt[5],
                "expected_reward": evt[6],
                "event_location": evt[7],
                "event_dialogue": evt[8],
                "event_preconditions": evt[9],
                "event_postconditions": evt[10],
                "event_faction": evt[11],
                "event_tags": evt[12],
                "event_difficulty": evt[13],
                "event_rewards": evt[14],
                "event_scripts": evt[15],
                "gpt_dialogue": evt[16]
            })

        # 5) Build dict for easy lookup
        events_dict = {e["id"]: e for e in events}

        # 6) Attach next_event_location
        for e in events:
            nxt_id = e["next_event"]
            if nxt_id and nxt_id in events_dict:
                e["next_event_location"] = events_dict[nxt_id]["event_location"]
            else:
                e["next_event_location"] = None

        # 7) Which events need new GPT?
        events_to_update = [e for e in events if not e["gpt_dialogue"]]

        if not events_to_update:
            print("All events already have gpt_dialogue.")
            conn.close()
            return

        # 8) For each event, build context + prompt
        for event in events_to_update:
            current_event_id = event["id"]

            quest_context = {
                "quest_name": quest_name,
                "quest_description": quest_description,
                "events": []
            }

            for e in events:
                quest_context["events"].append({
                    "id": e["id"],
                    "type": e["type"],
                    "description": e["description"],
                    "required_id": e["required_id"],
                    "clues_to_next": e["clues_to_next"],
                    "expected_reward": e["expected_reward"],
                    "event_location": e["event_location"],
                    "next_event_location": e.get("next_event_location", None),
                    "event_faction": e["event_faction"],
                    "event_tags": e["event_tags"],
                    "event_preconditions": e["event_preconditions"],
                    "event_postconditions": e["event_postconditions"],
                })

            system_message = (
                "You are an expert narrative designer for a cyberpunk text-based MUD set in a neon megacity. "
                "Generate cohesive in-world `dialogue` for the specified event, consistent with the quest theme. "
                "Use the data provided, including each event's 'event_location' and the 'next_event_location', "
                "to guide the player. Always give players a clue referencing coordinates and room name when "
                "pointing them to the next event."
            )

            user_message = (
                f"{json.dumps(quest_context, indent=2)}\n\n"
                f"Current Event ID: {current_event_id}\n\n"
                "Instructions:\n"
                "1. Identify the current event by ID and produce a single cohesive `dialogue` that the player sees.\n"
                "2. Maintain the quest's street-level cyberpunk tone.\n"
                "3. Output only the `dialogue` text.\n"
                "4. Include references to the next event's location by room name, if `next_event_location` is not null.\n"
            )

            try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": user_message}
                    ]
                )
                generated_dialogue = response.choices[0].message.content.strip()

                if not generated_dialogue:
                    raise ValueError("GPT did not generate any dialogue.")

                # 11) Update DB
                cursor.execute(
                    f"UPDATE quest_{quest_id} SET gpt_dialogue = ? WHERE id = ?",
                    (generated_dialogue, current_event_id)
                )
                conn.commit()

                print(f"Generated gpt_dialogue for event {current_event_id}: {generated_dialogue[:60]}...")

            except Exception as e:
                print(f"Error generating gpt_dialogue for event {current_event_id}: {e}")

        conn.close()
        messagebox.showinfo(
            "GPT Dialogue Generation",
            f"GPT-based dialogues generated successfully for quest {quest_id}."
        )
        self.load_quest(quest_id)

    from faker import Faker
    fake = Faker()

    def generate_quest(self):
        """
        Generates a quest with exactly `num_events` events. Each event can be:
          - interact
          - fetch
          - deliver
          - defeat
          - explore

        We now filter out any cells that have "type": "path" when picking
        random locations for events. Only "indoor" or "outdoor" cells can be chosen.
        For each chosen cell, we build a string "x,y (room_name)" and store that
        in event_location.

        IMPORTANT: If we generate a fetch event, the very next event in the sequence
        must be a deliver event (has_fetch_open = True).
        """

        # ------------------------------------------------------------
        # 1) Verify we have necessary DB files and read num_events
        # ------------------------------------------------------------
        if not self.npc_db_file or not self.item_db_file:
            messagebox.showerror("Error", "Load a map file first.")
            return

        try:
            num_events = int(self.num_events_entry.get())
        except ValueError:
            messagebox.showerror("Error", "Number of events must be an integer.")
            return

        # ------------------------------------------------------------
        # 2) Load the map JSON
        # ------------------------------------------------------------
        try:
            with open(self.map_file, "r") as map_file:
                map_data = json.load(map_file)
                # This should contain map_data["game_map"]
                game_map = map_data["game_map"]
                map_cells = list(game_map.keys())  # e.g. ["0,0", "1,2", ...]
        except (json.JSONDecodeError, KeyError, FileNotFoundError) as e:
            messagebox.showerror("Error", f"Invalid or missing map file: {e}")
            return

        if not map_cells:
            messagebox.showerror("Error", "No cells found in the map.")
            return

        # Filter out any cell whose type is 'path'
        valid_cells = [
            c for c in map_cells
            if game_map[c].get("type", "empty") in ("indoor", "outdoor")
        ]

        if not valid_cells:
            messagebox.showerror("Error", "No valid (indoor/outdoor) cells available for events.")
            return

        # ------------------------------------------------------------
        # 3) Load NPCs
        # ------------------------------------------------------------
        conn_npc = sqlite3.connect(self.npc_db_file)
        cursor_npc = conn_npc.cursor()
        cursor_npc.execute("SELECT id, npc_character_name FROM npc_table")
        npcs = cursor_npc.fetchall()
        conn_npc.close()

        if not npcs:
            messagebox.showerror("Error", "No NPCs found in the database.")
            return

        # ------------------------------------------------------------
        # 4) Load key items
        # ------------------------------------------------------------
        conn_item = sqlite3.connect(self.item_db_file)
        cursor_item = conn_item.cursor()
        cursor_item.execute("SELECT item_id, item_type FROM game_item_table WHERE key_item = 1")
        key_items = cursor_item.fetchall()
        conn_item.close()

        if not key_items:
            messagebox.showerror("Error", "No key items found for fetch quests.")
            return

        # ------------------------------------------------------------
        # 5) Load enemies from bestiary
        # ------------------------------------------------------------
        bestiary_db_path = "temp_beast.db"  # Adjust if your bestiary DB is elsewhere
        if not os.path.exists(bestiary_db_path):
            messagebox.showerror("Error", f"Bestiary DB not found at {bestiary_db_path}.")
            return

        conn_beast = sqlite3.connect(bestiary_db_path)
        cursor_beast = conn_beast.cursor()
        cursor_beast.execute("SELECT enemy_id, enemy_name FROM bestiary")
        enemies = cursor_beast.fetchall()
        conn_beast.close()

        if not enemies:
            messagebox.showerror("Error", "No enemies found in the bestiary.")
            return

        # Build a dict for quick lookups: {enemy_id: enemy_name}
        enemy_dict = {row[0]: row[1] for row in enemies}

        # ------------------------------------------------------------
        # 6) Choose the starting NPC
        # ------------------------------------------------------------
        starting_npc = fake.random_element(npcs)
        starting_npc_id = starting_npc[0]
        starting_npc_name = starting_npc[1]

        # ------------------------------------------------------------
        # 7) Define helper data & methods
        # ------------------------------------------------------------
        factions = ["Grid Engineers", "Skyline Couriers", "Chrome Syndicate", "Undercity Salvagers"]
        difficulties = ["easy", "medium", "hard"]
        event_tags_map = {
            "interact": ["social", "dialogue"],
            "fetch": ["item", "fetch"],
            "deliver": ["item", "delivery"],
            "defeat": ["combat", "enemy"],
            "explore": ["exploration", "discovery"]
        }

        def generate_dialogue(evt_type, npc_name=None, item_type=None,
                              enemy_name=None, room_name=None, cell_coords=None):
            """
            Basic textual template for each event type,
            using the 'room_name' from the cell's JSON.
            We'll store cell_coords + room_name together
            in the event_location, e.g. "12,34 (Lobby)".
            """
            if evt_type == "interact":
                return (f"You have a conversation with {npc_name} in '{room_name}' at [{cell_coords}]. "
                        f"They hint at your next move.")
            elif evt_type == "fetch":
                return (f"{npc_name} wants you to find a '{item_type}' hidden somewhere in '{room_name}' "
                        f"({cell_coords}).")
            elif evt_type == "deliver":
                return (f"You return to {npc_name} in '{room_name}' at [{cell_coords}] "
                        f"to deliver the {item_type}.")
            elif evt_type == "defeat":
                return (f"A fearsome foe named '{enemy_name}' lurks in '{room_name}' at [{cell_coords}]. "
                        f"You must defeat it!")
            elif evt_type == "explore":
                return (f"Search every corner of '{room_name}' at [{cell_coords}] for hidden secrets or clues.")
            return "You proceed with the event."

        def generate_rewards(evt_type):
            """Simple reward logic for each event type."""
            if evt_type == "fetch":
                return {"exp": random.randint(50, 100), "items": [], "gold": random.randint(20, 50)}
            elif evt_type == "deliver":
                return {"exp": random.randint(60, 120), "gold": random.randint(30, 60)}
            elif evt_type == "defeat":
                return {"exp": random.randint(80, 150), "gold": random.randint(40, 80), "items": []}
            elif evt_type == "explore":
                return {"exp": random.randint(40, 90), "gold": random.randint(10, 40)}
            elif evt_type == "interact":
                return {"exp": random.randint(20, 60), "gold": random.randint(10, 30)}
            return {}

        def make_quest_chat(npc_name, event_type):
            """
            Returns a dictionary with 'give_quest', 'mid_quest', and 'end_quest' text.
            You can expand or integrate GPT calls if desired.
            """
            return {
                "give_quest": f"{npc_name} (give_quest): 'I've got a {event_type} mission for you.'",
                "mid_quest": f"{npc_name} (mid_quest): 'Still working on the {event_type}? Keep going!'",
                "end_quest": f"{npc_name} (end_quest): 'So you've completed the {event_type}? Great job!'"
            }

        # ------------------------------------------------------------
        # 8) Build the list of quest events
        # ------------------------------------------------------------
        quest_events = []

        # ------------------------
        # HELPER: build event_location string
        # ------------------------
        def build_event_location(cell_key: str) -> str:
            """
            Returns a string like "x,y (room_name)".
            If no valid room_name, fallback to 'Unknown'.
            """
            if cell_key not in game_map:
                return cell_key  # fallback
            cell_info = game_map[cell_key]
            room = cell_info.get("room_name", "Unknown")
            return f"{cell_key} ({room})"

        # -- A) Start event (#1)
        start_cell = fake.random_element(valid_cells)  # pick from valid_cells only
        cell_data = game_map[start_cell]
        start_cell_coords = start_cell
        start_room_name = cell_data.get("room_name", "Unknown Room")

        # Build event_location as "x,y (room_name)"
        start_event_location = build_event_location(start_cell)

        quest_events.append({
            "id": 1,
            "description": f"Talk to {starting_npc_name}",
            "type": "interact",
            "required_id": starting_npc_id,
            "next_event": 2 if num_events > 1 else None,
            "clues_to_next": None,
            "expected_reward": None,
            "event_location": start_event_location,
            "event_dialogue": generate_dialogue(
                "interact",
                npc_name=starting_npc_name,
                room_name=start_room_name,
                cell_coords=start_cell_coords
            ),
            "event_preconditions": json.dumps({}),
            "event_postconditions": json.dumps({}),
            "event_faction": random.choice(factions),
            "event_tags": json.dumps(event_tags_map["interact"]),
            "event_difficulty": random.choice(difficulties),
            "event_rewards": json.dumps(generate_rewards("interact")),
            "event_scripts": json.dumps({
                "quest_chat": make_quest_chat(starting_npc_name, "interact")
            })
        })

        # Add starting NPC name to the map's cell data
        if start_cell in game_map:
            if "npcs" in game_map[start_cell]:
                game_map[start_cell]["npcs"].append(starting_npc_name)
            else:
                game_map[start_cell]["npcs"] = [starting_npc_name]
            print(f"Added NPC {starting_npc_name} to cell {start_cell} in the map.")  # Debug flag
        else:
            print(f"Error: Start cell {start_cell} not found in game map.")

        current_event_id = 2
        has_fetch_open = False
        fetch_item = None
        deliver_npc = None

        # -- B) Middle events (#2..#(num_events - 1))
        while current_event_id < num_events:
            # If we had a fetch, the NEXT event must be deliver
            if has_fetch_open:
                evt_type = "deliver"
            else:
                evt_type = random.choice(["fetch", "defeat", "explore", "interact"])

            # Pick the event cell from valid_cells only
            chosen_cell = fake.random_element(valid_cells)
            cell_data = game_map[chosen_cell]
            room_name = cell_data.get("room_name", "Unknown Room")
            event_location = build_event_location(chosen_cell)

            if evt_type == "fetch" and not has_fetch_open:
                # Start a fetch quest
                item = random.choice(key_items)  # (item_id, item_type)
                fetch_item = item
                deliver_npc = fake.random_element(npcs)
                deliver_npc_id = deliver_npc[0]
                deliver_npc_name = deliver_npc[1]

                quest_events.append({
                    "id": current_event_id,
                    "description": f"Retrieve the {item[1]}",
                    "type": "fetch",
                    "required_id": item[0],
                    "next_event": current_event_id + 1 if current_event_id + 1 <= num_events else None,
                    "clues_to_next": f"Now deliver this {item[1]} to {deliver_npc_name}",
                    "expected_reward": None,
                    "event_location": event_location,
                    "event_dialogue": generate_dialogue(
                        "fetch",
                        npc_name=deliver_npc_name,
                        item_type=item[1],
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({}),
                    "event_postconditions": json.dumps({"has_item": item[0]}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["fetch"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("fetch")),
                    "event_scripts": json.dumps({
                        "quest_chat": make_quest_chat(deliver_npc_name, "fetch")
                    })
                })
                current_event_id += 1
                has_fetch_open = True

            elif evt_type == "deliver" and has_fetch_open:
                deliver_npc_id = deliver_npc[0]
                deliver_npc_name = deliver_npc[1]

                quest_events.append({
                    "id": current_event_id,
                    "description": f"Deliver the {fetch_item[1]} to {deliver_npc_name}",
                    "type": "deliver",
                    "required_id": fetch_item[0],
                    "next_event": current_event_id + 1 if current_event_id + 1 <= num_events else None,
                    "clues_to_next": None,
                    "expected_reward": None,
                    "event_location": event_location,
                    "event_dialogue": generate_dialogue(
                        "deliver",
                        npc_name=deliver_npc_name,
                        item_type=fetch_item[1],
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({"has_item": fetch_item[0]}),
                    "event_postconditions": json.dumps({"item_delivered": fetch_item[0]}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["deliver"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("deliver")),
                    "event_scripts": json.dumps({
                        "quest_chat": make_quest_chat(deliver_npc_name, "deliver")
                    })
                })

                # Add deliver NPC name to the map's cell data
                if "npcs" in game_map[chosen_cell]:
                    game_map[chosen_cell]["npcs"].append(deliver_npc_name)
                else:
                    game_map[chosen_cell]["npcs"] = [deliver_npc_name]

                current_event_id += 1
                has_fetch_open = False
                fetch_item = None
                deliver_npc = None

            elif evt_type == "defeat":
                # choose a random enemy from bestiary
                random_enemy_id = random.choice(list(enemy_dict.keys()))
                enemy_name = enemy_dict[random_enemy_id]

                quest_events.append({
                    "id": current_event_id,
                    "description": f"Defeat {enemy_name}",
                    "type": "defeat",
                    "required_id": random_enemy_id,
                    "next_event": current_event_id + 1 if current_event_id + 1 <= num_events else None,
                    "clues_to_next": "A clue left by the defeated enemy.",
                    "expected_reward": None,
                    "event_location": event_location,
                    "event_dialogue": generate_dialogue(
                        "defeat",
                        enemy_name=enemy_name,
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({}),
                    "event_postconditions": json.dumps({"enemy_defeated": random_enemy_id}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["defeat"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("defeat")),
                    "event_scripts": json.dumps({})
                })
                current_event_id += 1

            elif evt_type == "explore":
                quest_events.append({
                    "id": current_event_id,
                    "description": f"Explore the area at {chosen_cell}",
                    "type": "explore",
                    "required_id": chosen_cell,
                    "next_event": current_event_id + 1 if current_event_id + 1 <= num_events else None,
                    "clues_to_next": "You found a clue leading onward.",
                    "expected_reward": "Gold, experience, or an item.",
                    "event_location": event_location,
                    "event_dialogue": generate_dialogue(
                        "explore",
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({}),
                    "event_postconditions": json.dumps({"area_explored": chosen_cell}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["explore"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("explore")),
                    "event_scripts": json.dumps({})
                })
                current_event_id += 1

            elif evt_type == "interact":
                an_npc = fake.random_element(npcs)
                npc_id = an_npc[0]
                npc_name = an_npc[1]

                quest_events.append({
                    "id": current_event_id,
                    "description": f"Interact with {npc_name}",
                    "type": "interact",
                    "required_id": npc_id,
                    "next_event": current_event_id + 1 if current_event_id + 1 <= num_events else None,
                    "clues_to_next": None,
                    "expected_reward": None,
                    "event_location": event_location,
                    "event_dialogue": generate_dialogue(
                        "interact",
                        npc_name=npc_name,
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({}),
                    "event_postconditions": json.dumps({}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["interact"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("interact")),
                    "event_scripts": json.dumps({
                        "quest_chat": make_quest_chat(npc_name, "interact")
                    })
                })

                # Ensure the NPC is added to the map's cell data
                if chosen_cell in game_map:
                    cell_npcs = game_map[chosen_cell].get("npcs", [])
                    if npc_name not in cell_npcs:  # Prevent duplicates
                        cell_npcs.append(npc_name)
                        print(f"cell npcs: {cell_npcs}")
                        game_map[chosen_cell]["npcs"] = cell_npcs
                        print(f"Added NPC {npc_name} to cell {chosen_cell} in the map.")  # Debug flag
                    else:
                        print(f"NPC {npc_name} already exists in cell {chosen_cell}.")  # Debug flag
                else:
                    print(f"Error: Cell {chosen_cell} not found in game_map.")  # Debug flag

                current_event_id += 1

        # -- C) Final event (#num_events) --
        if num_events > 1:
            chosen_cell = fake.random_element(valid_cells)
            cell_data = game_map[chosen_cell]
            room_name = cell_data.get("room_name", "Unknown Room")
            final_evt_location = build_event_location(chosen_cell)

            final_evt_type = random.choice(["defeat", "explore"])
            if final_evt_type == "defeat":
                enemy_id = random.choice(list(enemy_dict.keys()))
                enemy_name = enemy_dict[enemy_id]
                quest_events.append({
                    "id": num_events,
                    "description": f"Defeat {enemy_name} to complete the quest.",
                    "type": "defeat",
                    "required_id": enemy_id,
                    "next_event": None,
                    "clues_to_next": None,
                    "expected_reward": "Gold, experience, or a rare item.",
                    "event_location": final_evt_location,
                    "event_dialogue": generate_dialogue(
                        "defeat",
                        enemy_name=enemy_name,
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({}),
                    "event_postconditions": json.dumps({"quest_completed": True}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["defeat"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("defeat")),
                    "event_scripts": json.dumps({})
                })
            else:
                quest_events.append({
                    "id": num_events,
                    "description": f"Explore '{room_name}' at {chosen_cell} to complete the quest.",
                    "type": "explore",
                    "required_id": chosen_cell,
                    "next_event": None,
                    "clues_to_next": None,
                    "expected_reward": "Gold, experience, or a unique artifact.",
                    "event_location": final_evt_location,
                    "event_dialogue": generate_dialogue(
                        "explore",
                        room_name=room_name,
                        cell_coords=chosen_cell
                    ),
                    "event_preconditions": json.dumps({}),
                    "event_postconditions": json.dumps({"quest_completed": True}),
                    "event_faction": random.choice(factions),
                    "event_tags": json.dumps(event_tags_map["explore"]),
                    "event_difficulty": random.choice(difficulties),
                    "event_rewards": json.dumps(generate_rewards("explore")),
                    "event_scripts": json.dumps({})
                })

        # -- D) Reverse-generate "clues_to_next" (link each event to the next)
        for i in range(len(quest_events) - 2, -1, -1):
            quest_events[i]["clues_to_next"] = f"Leads to: {quest_events[i + 1]['description']}"

        try:
            # Ensure the general_map_data is preserved when saving the map file
            with open(self.map_file, "r") as map_file:
                full_map_data = json.load(map_file)

            # Update only the game_map section
            full_map_data["game_map"] = game_map

            # Save the entire map data back to the file, including general_map_data
            with open(self.map_file, "w") as map_file:
                json.dump(full_map_data, map_file, indent=4)

            print(f"Map successfully updated and saved to {self.map_file}.")
        except Exception as e:
            print(f"Error saving the updated map to file: {e}")

        # -- E) Save and load the newly generated quest
        self.current_quest_id = self.save_generated_quest(
            starting_npc_id, starting_npc_name, quest_events
        )
        self.update_quest_selector()
        self.load_quest(self.current_quest_id)
        self.update_quest_count()

    def display_quests(self, quest_events):
        self.tree.delete(*self.tree.get_children())
        for event in quest_events:
            self.tree.insert("", "end", values=(
                event["id"],
                event["description"],
                event["type"],
                event["required_id"],
                event["next_event"],
                event["clues_to_next"],
                event["expected_reward"],
                event.get("event_location", ""),
                event.get("event_dialogue", ""),
                event.get("event_preconditions", ""),
                event.get("event_postconditions", ""),
                event.get("event_faction", ""),
                event.get("event_tags", ""),
                event.get("event_difficulty", ""),
                event.get("event_rewards", ""),
                event.get("event_scripts", ""),
                event.get("gpt_dialogue", "")
            ))

    # ----------------------------------------------------------------------------
    # Original version (save_generated_quest) now updated to set bigger q_rewards
    # ----------------------------------------------------------------------------
    def save_generated_quest(self, starting_npc_id, starting_npc_name, quest_events):
        """
        Insert new row in metadata_quests (including the new q_rewards column),
        then create a quest_<id> table and insert all events.
        """
        quest_name = fake.sentence(nb_words=4)
        description = f"A quest starting with {starting_npc_name}"
        event_chain = json.dumps([event["id"] for event in quest_events])
        starting_location = (
            quest_events[0]["event_location"].split(" (")[0] if quest_events else "Unknown"
        )

        # NEW or MODIFIED:  Grab all possible item_ids to pick from for q_rewards
        try:
            conn_item = sqlite3.connect(self.item_db_file)
            cursor_item = conn_item.cursor()
            cursor_item.execute("SELECT item_id FROM game_item_table")
            all_items = [row[0] for row in cursor_item.fetchall()]
            conn_item.close()
        except:
            all_items = []

        # Make bigger quest-level rewards
        if all_items:
            # pick random 1-3 distinct items
            q_items = random.sample(all_items, k=min(random.randint(1, 3), len(all_items)))
        else:
            q_items = []

        q_rewards = {
            "exp": random.randint(500, 1000),   # bigger range
            "gold": random.randint(300, 600),   # bigger range
            "items": q_items
        }

        conn = sqlite3.connect(self.quest_db_file)
        cursor = conn.cursor()

        # Insert quest metadata, including q_rewards
        cursor.execute('''INSERT INTO metadata_quests 
                          (quest_name, start_npc_id, description, event_chain, starting_location, q_rewards)
                          VALUES (?, ?, ?, ?, ?, ?)''',
                       (
                           quest_name,
                           starting_npc_id,
                           description,
                           event_chain,
                           starting_location,
                           json.dumps(q_rewards)  # Store as JSON string
                       )
                      )
        quest_id = cursor.lastrowid

        # Create quest-specific table with the new columns
        cursor.execute(f'''CREATE TABLE IF NOT EXISTS quest_{quest_id} (
            id INTEGER PRIMARY KEY,
            description TEXT,
            type TEXT,
            required_id TEXT,
            next_event INTEGER,
            clues_to_next TEXT,
            expected_reward TEXT,
            event_location TEXT,
            event_dialogue TEXT,
            event_preconditions TEXT,
            event_postconditions TEXT,
            event_faction TEXT,
            event_tags TEXT,
            event_difficulty TEXT,
            event_rewards TEXT,
            event_scripts TEXT,
            gpt_dialogue TEXT
        )''')

        for event in quest_events:
            cursor.execute(f'''INSERT INTO quest_{quest_id} 
                              (id, description, type, required_id, next_event, clues_to_next, expected_reward,
                               event_location, event_dialogue, event_preconditions, event_postconditions,
                               event_faction, event_tags, event_difficulty, event_rewards, event_scripts)
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                           (
                               event["id"],
                               event["description"],
                               event["type"],
                               str(event["required_id"]),
                               event["next_event"],
                               event["clues_to_next"],
                               event["expected_reward"],
                               event["event_location"],
                               event["event_dialogue"],
                               event["event_preconditions"],
                               event["event_postconditions"],
                               event["event_faction"],
                               event["event_tags"],
                               event["event_difficulty"],
                               event["event_rewards"],
                               event["event_scripts"]
                           ))

        conn.commit()
        conn.close()
        return quest_id

    # ----------------------------------------------------------------------------

    def switch_quest(self, event=None):
        if not self.quest_db_file:
            messagebox.showerror("Error", "No quest database loaded.")
            return

        selected_id = self.quest_selector.get()
        if not selected_id:
            return

        quest_id = int(selected_id.split(":")[0])
        self.load_quest(quest_id)

    def load_quest(self, quest_id):
        self.current_quest_id = quest_id
        conn = sqlite3.connect(self.quest_db_file)
        cursor = conn.cursor()

        # Ensure gpt_dialogue column
        cursor.execute(f"PRAGMA table_info(quest_{quest_id})")
        columns = [col[1] for col in cursor.fetchall()]
        if "gpt_dialogue" not in columns:
            cursor.execute(f"ALTER TABLE quest_{quest_id} ADD COLUMN gpt_dialogue TEXT")
            conn.commit()

        cursor.execute(f"""SELECT id, description, type, required_id, next_event, clues_to_next, expected_reward,
                                  event_location, event_dialogue, event_preconditions, event_postconditions,
                                  event_faction, event_tags, event_difficulty, event_rewards, event_scripts, gpt_dialogue
                           FROM quest_{quest_id}""")
        events = cursor.fetchall()

        cursor.execute("SELECT quest_name FROM metadata_quests WHERE quest_id = ?", (quest_id,))
        quest_name = cursor.fetchone()[0]

        num_events = len(events)
        self.num_events_entry.delete(0, tk.END)
        self.num_events_entry.insert(0, str(num_events))
        conn.close()

        self.quest_name_var.set(quest_name)

        quest_events = []
        for evt in events:
            quest_events.append({
                "id": evt[0],
                "description": evt[1],
                "type": evt[2],
                "required_id": evt[3],
                "next_event": evt[4],
                "clues_to_next": evt[5],
                "expected_reward": evt[6],
                "event_location": evt[7],
                "event_dialogue": evt[8],
                "event_preconditions": evt[9],
                "event_postconditions": evt[10],
                "event_faction": evt[11],
                "event_tags": evt[12],
                "event_difficulty": evt[13],
                "event_rewards": evt[14],
                "event_scripts": evt[15],
                "gpt_dialogue": evt[16]
            })

        self.display_quests(quest_events)

    def update_quest_selector(self):
        if not self.quest_db_file or not os.path.exists(self.quest_db_file):
            self.quest_selector['values'] = []
            return

        conn = sqlite3.connect(self.quest_db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT quest_id, quest_name FROM metadata_quests")
        quests = cursor.fetchall()
        conn.close()

        self.quest_selector['values'] = [f"{quest[0]}: {quest[1]}" for quest in quests]
        if quests:
            self.quest_selector.current(len(quests) - 1)

    def update_quest_name(self, event):
        if not self.current_quest_id or not self.quest_db_file:
            return

        new_name = self.quest_name_entry.get()
        conn = sqlite3.connect(self.quest_db_file)
        cursor = conn.cursor()
        cursor.execute("UPDATE metadata_quests SET quest_name = ? WHERE quest_id = ?", (new_name, self.current_quest_id))
        conn.commit()
        conn.close()
        self.update_quest_selector()

    def update_quest_count(self):
        if not self.quest_db_file or not os.path.exists(self.quest_db_file):
            self.quest_count_label.config(text="Quests: 0")
            return

        conn = sqlite3.connect(self.quest_db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM metadata_quests")
        count = cursor.fetchone()[0]
        conn.close()

        self.quest_count_label.config(text=f"Quests: {count}")

    def save_quests(self):
        messagebox.showinfo("Save Quests", "Quests saved successfully.")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    try:
        app = QuestBuilderGUI()
        app.run()
    except KeyboardInterrupt:
        print("\nApplication interrupted. Exiting gracefully.")
        try:
            app.root.destroy()
        except Exception:
            pass
