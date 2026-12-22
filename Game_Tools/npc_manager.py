import sqlite3
import random
import tkinter as tk  # Import tkinter and alias it as tk
from tkinter import ttk, filedialog, messagebox
from faker import Faker
from tqdm import tqdm
import openai
import os
from dotenv import load_dotenv

# Load environment variables from .env file for OpenAI API
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

# Initialize Faker for additional name variety
fake = Faker()

# Define NPC attributes


# Define NPC types
npc_types = [
    "Old Man", "Mysterious Stranger", "Merchant", "Farmer", "Blacksmith",
    "Hacker", "Street Doctor", "Gang Leader", "Cyber-Priest", "Informant",
    "Street Kid", "Corporate Exec", "Rebel Leader", "Cybernetics Dealer", "Bartender",
    "Techie", "Smuggler", "Nomad", "Street Samurai", "Drone Operator"
]

# Define appearance descriptions
appearances = [
    "A frail old man with cybernetic eyes and a worn trench coat.",
    "A shadowy figure clad in a long, dark coat, face obscured by a hood.",
    "A portly merchant with a digital visor and a wide grin.",
    "A sturdy farmer with augmented arms and a weathered face.",
    "A muscular blacksmith with glowing tattoos and a robotic arm.",
    "A wiry hacker with neon hair and a VR headset permanently attached.",
    "A tired street doctor with bloodstained gloves and a stoic expression.",
    "A menacing gang leader with a scarred face and a gold-plated cyber arm.",
    "A serene cyber-priest with glowing eyes and a calm demeanor.",
    "A shifty informant with darting eyes and a data pad in hand.",
    "A scrappy street kid with a mischievous grin and quick fingers.",
    "A sleek corporate exec in a tailored suit, with a cold, calculating gaze.",
    "A fiery rebel leader with a battle-worn appearance and a determined stance.",
    "A shady cybernetics dealer with a briefcase full of illegal mods.",
    "A jovial bartender with a robotic arm for mixing drinks.",
    "A techie with a belt full of tools and an inquisitive expression.",
    "A cunning smuggler with a quick wit and a faster blaster.",
    "A rugged nomad with dust-covered clothes and a distant look.",
    "A disciplined street samurai with a katana strapped to their back.",
    "A focused drone operator with a remote control device in hand.",
    "A grizzled veteran with a cybernetic leg and a face full of battle scars.",
    "A cloaked figure with a mechanical eye that constantly scans the surroundings.",
    "A sleek, tall android with a polished chrome finish and emotionless expression.",
    "A young rebel with a mohawk and a jacket adorned with resistance symbols.",
    "A sly pickpocket with nimble fingers and a mischievous glint in their eye.",
    "A wealthy aristocrat with a cyber-enhanced pet perched on their shoulder.",
    "A grim bounty hunter with a visor that displays the latest targets.",
    "A silent assassin with a matte black body suit and retractable blades.",
    "A flamboyant street performer with neon tattoos that change patterns.",
    "A stoic bodyguard with a face tattoo of their loyalty to a corporate overlord.",
    "A mysterious woman with a mask covering her face and a soft, but firm, voice.",
    "A gruff mechanic with a heavy tool belt and oil-stained overalls.",
    "A street artist with a spray can that doubles as a flamethrower.",
    "A tech-savvy teenager with a DIY drone hovering nearby.",
    "A charismatic cult leader with glowing eyes and a voice that draws people in.",
    "A battle-hardened ex-soldier with a mechanical arm and a haunted look.",
    "A flamboyant DJ with a holographic turntable spinning tracks in mid-air.",
    "A weary miner with dirt-smeared clothes and a helmet with a cracked visor.",
    "A slick gambler with cybernetic fingers for counting cards.",
    "A young courier with a messenger bag full of secret packages.",
    "A street preacher with a cyber-bible and a voice that echoes through the alleys.",
    "A cyber-detective with a trench coat full of hidden gadgets.",
    "A nervous engineer with a toolkit full of strange, experimental devices.",
    "A scavenger with a backpack full of scrap and a wary look in their eyes.",
    "A cyber-artist with body mods that display living, moving art pieces."

]

# Define dialogue topics
dialogue_topics = [
    "Local rumors", "Recent heist", "Underground market", "Cybernetic upgrades",
    "Faction wars", "Corporate espionage", "Black market deals", "Street gang politics",
    "Rebellion plans", "Hidden treasures", "Secret labs", "Urban legends",
    "Cyberpsychosis incidents", "Old world relics", "High-tech weapons",
    "AI threats", "Smuggling routes", "Illegal races", "Drug trade", "Street racing",
    "Forgotten technologies", "AI uprising", "Corporate takeovers", "Street art culture",
    "Black market cybernetics", "Rival hacker gangs", "Hidden safe houses", "Underground fighting rings",
    "Cyber-enhanced animals", "Secret government projects", "Illegal biohacking", "Outlaw motorcycle gangs",
    "Ancient artifacts", "Virtual reality addiction", "Clandestine cults", "Cyber-mystics and prophets",
    "Neon districts and nightlife", "Radioactive zones", "Synthetic drug epidemics", "Underground music scenes"

]


# Define 100 first names and 100 last names for NPCs
first_names = ["Aiden", "Bex", "Cade", "Dax", "Elara", "Finn", "Gideon", "Hale", "Ivy", "Jax",
               "Kael", "Lara", "Milo", "Nash", "Orin", "Pax", "Quinn", "Rhea", "Sloane", "Tess",
               "Uri", "Vera", "Wren", "Xan", "Yara", "Zane", "Axel", "Bran", "Cyra", "Dex",
               "Eli", "Faye", "Gav", "Hana", "Iden", "Jade", "Kade", "Lyra", "Mira", "Nova",
               "Oren", "Pia", "Ryn", "Sage", "Tara", "Una", "Vale", "West", "Xara", "Yuri",
               "Zara", "Ansel", "Blaire", "Cal", "Devin", "Ezra", "Flynn", "Gwen", "Hawk",
               "Indy", "Joss", "Keir", "Luna", "Mara", "Nico", "Onyx", "Piper", "Rory",
               "Sky", "Talon", "Uma", "Vaughn", "Wolf", "Xyla", "Yuna", "Zeke", "Aria",
               "Beck", "Cass", "Dara", "Ewan", "Finn", "Greer", "Holt", "Ira", "Jay",
               "Kian", "Lex", "Mara", "Nyx", "Otto", "Pax", "Reed", "Seth", "Trey",
               "Ula", "Vex", "Wynn", "Xane", "Yves", "Zia"]

last_names = ["Black", "Stone", "Steel", "Cruz", "Knight", "Blaze", "Ash", "Wolf", "Viper",
              "Hawk", "Storm", "Frost", "Reed", "Graves", "Shade", "Hunter", "Cross",
              "Blade", "Jett", "Storm", "Raven", "Shadow", "Locke", "Flame", "Knox",
              "Drake", "Wilde", "Blitz", "Rayne", "Thorn", "Shade", "Hale", "Ryder",
              "Kane", "Ash", "Vale", "Stone", "Black", "Gage", "Fox", "Knight",
              "Cade", "Frost", "Stark", "Voss", "Wild", "Draven", "Rayne", "Fang",
              "Shade", "Rogue", "Cross", "Blaze", "Locke", "Talon", "Steel", "Fox",
              "Hawk", "Black", "Jet", "Storm", "Grimm", "Thorne", "Flint", "Quinn",
              "Ryder", "Vale", "Wolf", "Stone", "Shade", "Voss", "Reed", "Blaze",
              "Locke", "Jet", "Hawk", "Storm", "Fang", "Blaze", "Frost", "Wilde",
              "Reed", "Grimm", "Knox", "Viper", "Raven", "Knight", "Hale", "Vale",
              "Fox", "Cross", "Shade", "Wilde", "Stone", "Hawk", "Flint", "Ryder",
              "Frost", "Shade", "Rogue"]


# Ensure the database directory exists
db_dir = 'npc_dbs'
db_file = os.path.join(db_dir, 'npc_table.db')
if not os.path.exists(db_dir):
    os.makedirs(db_dir)


# Connect to the database
conn = sqlite3.connect(db_file)
c = conn.cursor()
#
# Create the NPC table if it doesn't exist
c.execute('''
    CREATE TABLE IF NOT EXISTS npc_table (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        npc_character_name TEXT,
        npc_type TEXT,
        appearance TEXT,
        dialogue_topic_1 TEXT,
        dialogue_topic_2 TEXT,
        dialogue_topic_3 TEXT,
        dialogue_topic_4 TEXT,
        quest_dialogue TEXT,
        gpt_description TEXT DEFAULT 'No description',
        merchandise TEXT,
        spawn_location TEXT
    )
''')

# Function to generate a random NPC without GPT descriptions
def generate_npc():
    npc_type = random.choice(npc_types)
    npc_character_name = f"{random.choice(first_names)} {random.choice(last_names)}"
    appearance = random.choice(appearances)
    dialogue_topics_selected = random.sample(dialogue_topics, 4)
    quest_dialogue = random.choice(dialogue_topics)
    merchandise = random.choice(["None", "Basic Mods", "Rare Artifacts", "Weaponry", "Cybernetic Enhancements"])
    spawn_location = f"{random.randint(0, 50)},{random.randint(0, 50)}"

    return (
        npc_character_name, npc_type, appearance, *dialogue_topics_selected, quest_dialogue, "No description",
        merchandise, spawn_location
    )

# Function to populate the TreeView with NPC data
def load_npcs():
    tree.delete(*tree.get_children())
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM npc_table")
    rows = cursor.fetchall()
    conn.close()
    for row in rows:
        tree.insert("", "end", values=row)

# Function to insert new NPCs into the database
def generate_npcs():
    num_npcs = int(npc_count_entry.get())
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    for _ in range(num_npcs):
        npc_data = generate_npc()
        cursor.execute('''
            INSERT INTO npc_table (npc_character_name, npc_type, appearance, dialogue_topic_1, dialogue_topic_2,
            dialogue_topic_3, dialogue_topic_4, quest_dialogue, gpt_description, merchandise, spawn_location)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', npc_data)
    conn.commit()
    conn.close()
    load_npcs()
    messagebox.showinfo("NPC Generator", f"{num_npcs} NPCs generated successfully!")


def generate_npc_descriptions(db_file, api_key):
    from openai import OpenAI
    client = OpenAI(api_key=api_key)

    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()

    # Select NPCs
    cursor.execute("""
        SELECT id, npc_character_name, npc_type, appearance, 
               dialogue_topic_1, dialogue_topic_2, dialogue_topic_3, 
               dialogue_topic_4, quest_dialogue 
        FROM npc_table
    """)
    npcs = cursor.fetchall()

    progress_bar = tqdm(total=len(npcs), desc="Generating NPC descriptions")

    for npc in npcs:
        npc_id, name, npc_type, appearance, dialogue1, dialogue2, dialogue3, dialogue4, quest_dialogue = npc

        try:
            # Generate gpt_description based on appearance using gpt-4o-mini
            prompt_description = (
                f"Create a vivid and immersive description for {name}, a {npc_type}. Their appearance is: {appearance}"
            )
            response_description = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an assistant creating detailed character descriptions for a cyberpunk MUD game set in a neon megacity."},
                    {"role": "user", "content": prompt_description}
                ]
            )
            gpt_description = response_description.choices[0].message.content.strip()
            if not gpt_description:
                raise ValueError("No NPC description generated.")

            # Generate dialogues for each dialogue topic using gpt-4o-mini
            dialogues = []
            for topic in [dialogue1, dialogue2, dialogue3, dialogue4]:
                prompt_dialogue = (
                    f"As {name}, a {npc_type}, create a dialogue about '{topic}' that the player will see when interacting with you. "
                    "Be in-character, thematically cyberpunk, and immersive."
                )
                response_dialogue = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a character in a cyberpunk MUD game set in a vertical city, generating in-character dialogue based on the given topic."},
                        {"role": "user", "content": prompt_dialogue}
                    ]
                )
                dialogue_text = response_dialogue.choices[0].message.content.strip()
                if not dialogue_text:
                    raise ValueError("No dialogue generated for a topic.")
                dialogues.append(dialogue_text)

            # Generate quest dialogue using gpt-4o-mini
            prompt_quest = (
                f"As {name}, a {npc_type}, create a quest dialogue about '{quest_dialogue}' that the player will see when interacting with you. "
                "Be in-character, thematically cyberpunk, and immersive."
            )
            response_quest = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a character in a cyberpunk MUD game set in a vertical city, generating quest-related dialogue based on the given topic."},
                    {"role": "user", "content": prompt_quest}
                ]
            )
            quest_dialogue_text = response_quest.choices[0].message.content.strip()
            if not quest_dialogue_text:
                raise ValueError("No quest dialogue generated.")

            # Update the database with the GPT-generated content
            cursor.execute("""
                UPDATE npc_table
                SET gpt_description = ?, dialogue_topic_1 = ?, dialogue_topic_2 = ?, 
                    dialogue_topic_3 = ?, dialogue_topic_4 = ?, quest_dialogue = ?
                WHERE id = ?
            """, (gpt_description, dialogues[0], dialogues[1], dialogues[2], dialogues[3], quest_dialogue_text, npc_id))
            conn.commit()

            # Update TreeView with new values if displayed
            for item in tree.get_children():
                item_values = list(tree.item(item, "values"))
                if int(item_values[0]) == npc_id:
                    item_values[9] = gpt_description      # gpt_description index
                    item_values[4] = dialogues[0]         # dialogue_topic_1 index
                    item_values[5] = dialogues[1]         # dialogue_topic_2 index
                    item_values[6] = dialogues[2]         # dialogue_topic_3 index
                    item_values[7] = dialogues[3]         # dialogue_topic_4 index
                    item_values[8] = quest_dialogue_text  # quest_dialogue index
                    tree.item(item, values=item_values)
                    break

        except Exception as e:
            print(f"Error generating description for NPC ID {npc_id}: {e}")

        progress_bar.update(1)

    progress_bar.close()
    conn.close()
    messagebox.showinfo("GPT NPCs", "NPC descriptions and dialogues generated successfully.")

def generate_npc_descriptions_bak(db_file, api_key):
    openai.api_key = api_key
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()

    # Select NPCs
    cursor.execute("""
        SELECT id, npc_character_name, npc_type, appearance, 
               dialogue_topic_1, dialogue_topic_2, dialogue_topic_3, 
               dialogue_topic_4, quest_dialogue 
        FROM npc_table
    """)
    npcs = cursor.fetchall()

    progress_bar = tqdm(total=len(npcs), desc="Generating NPC descriptions")

    for npc in npcs:
        npc_id, name, npc_type, appearance, dialogue1, dialogue2, dialogue3, dialogue4, quest_dialogue = npc

        # Generate GPT descriptions for each field
        try:
            # Generate gpt_description based on appearance
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",  # or 'gpt-4' if available
                messages=[
                    {"role": "system", "content": "You are an assistant creating detailed character descriptions for a cyberpunk MUD game set in a neon megacity."},
                    {"role": "user", "content": f"Create a vivid and immersive description for {name}, a {npc_type}. Their appearance is: {appearance}"}
                ]
            )
            gpt_description = response.choices[0].message['content'].strip()

            # Generate dialogues for each dialogue topic
            dialogues = []
            dialogue_topics = [dialogue1, dialogue2, dialogue3, dialogue4]
            for idx, topic in enumerate(dialogue_topics, start=1):
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a character in a cyberpunk MUD game set in a neon megacity. Generate in-character dialogue based on the given topic. The dialogue should be something the NPC would say to the player about the topic."},
                        {"role": "user", "content": f"As {name}, a {npc_type}, create a dialogue about '{topic}' that the player will see when interacting with you."}
                    ]
                )
                dialogue = response.choices[0].message['content'].strip()
                dialogues.append(dialogue)

            # Generate quest dialogue
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a character in a cyberpunk MUD game set in a neon megacity. Generate quest-related dialogue based on the given topic. The dialogue should be something the NPC would say to the player when giving or discussing a quest."},
                    {"role": "user", "content": f"As {name}, a {npc_type}, create a quest dialogue about '{quest_dialogue}' that the player will see when interacting with you."}
                ]
            )
            quest_dialogue_text = response.choices[0].message['content'].strip()

            # Update the database with the GPT-generated content
            cursor.execute("""
                UPDATE npc_table
                SET gpt_description = ?, dialogue_topic_1 = ?, dialogue_topic_2 = ?, 
                    dialogue_topic_3 = ?, dialogue_topic_4 = ?, quest_dialogue = ?
                WHERE id = ?
            """, (gpt_description, dialogues[0], dialogues[1], dialogues[2], dialogues[3], quest_dialogue_text, npc_id))
            conn.commit()

            # Update TreeView with new values if displayed
            for item in tree.get_children():
                item_values = list(tree.item(item, "values"))
                if int(item_values[0]) == npc_id:
                    item_values[9] = gpt_description  # gpt_description is at index 9
                    item_values[4] = dialogues[0]     # dialogue_topic_1 at index 4
                    item_values[5] = dialogues[1]     # dialogue_topic_2 at index 5
                    item_values[6] = dialogues[2]     # dialogue_topic_3 at index 6
                    item_values[7] = dialogues[3]     # dialogue_topic_4 at index 7
                    item_values[8] = quest_dialogue_text  # quest_dialogue at index 8
                    tree.item(item, values=item_values)
                    break

        except Exception as e:
            print(f"Error generating description for NPC ID {npc_id}: {e}")

        progress_bar.update(1)

    progress_bar.close()
    conn.close()
    messagebox.showinfo("GPT NPCs", "NPC descriptions and dialogues generated successfully.")


# Tkinter GUI setup
def setup_gui():
    global tree, npc_count_entry

    root = tk.Tk()
    root.title("NPC Database Manager")

    toolbar = tk.Frame(root)
    toolbar.pack(side=tk.TOP, fill=tk.X)

    open_button = tk.Button(toolbar, text="Load NPCs", command=load_npcs)
    open_button.pack(side=tk.LEFT, padx=2, pady=2)

    save_button = tk.Button(toolbar, text="Save NPCs", command=lambda: messagebox.showinfo("Save", "NPCs saved!"))
    save_button.pack(side=tk.LEFT, padx=2, pady=2)

    tk.Label(toolbar, text="Number of NPCs:").pack(side=tk.LEFT, padx=2, pady=2)
    npc_count_entry = tk.Entry(toolbar, width=5)
    npc_count_entry.pack(side=tk.LEFT, padx=2, pady=2)
    npc_count_entry.insert(0, "10")  # Default value

    generate_button = tk.Button(toolbar, text="Generate NPCs", command=generate_npcs)
    generate_button.pack(side=tk.LEFT, padx=2, pady=2)

    gpt_npc_button = tk.Button(toolbar, text="GPT NPCs",
                               command=lambda: generate_npc_descriptions('npc_dbs/npc_table.db',
                                                                         os.getenv('OPENAI_API_KEY')))
    gpt_npc_button.pack(side=tk.LEFT, padx=2, pady=2)

    # TreeView for displaying NPCs
    columns = [
        "id", "npc_character_name", "npc_type", "appearance", "dialogue_topic_1",
        "dialogue_topic_2", "dialogue_topic_3", "dialogue_topic_4", "quest_dialogue",
        "gpt_description", "merchandise", "spawn_location"
    ]

    tree = ttk.Treeview(root, columns=columns, show='headings', height=20)
    for col in columns:
        tree.heading(col, text=col)

    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # Scrollbars
    vscroll = ttk.Scrollbar(root, orient="vertical", command=tree.yview)
    vscroll.pack(side=tk.RIGHT, fill=tk.Y)
    tree.configure(yscrollcommand=vscroll.set)

    hscroll = ttk.Scrollbar(root, orient="horizontal", command=tree.xview)
    hscroll.pack(side=tk.BOTTOM, fill=tk.X)
    tree.configure(xscrollcommand=hscroll.set)

    root.mainloop()

if __name__ == "__main__":
    setup_gui()