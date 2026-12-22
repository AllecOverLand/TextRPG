import sqlite3
import random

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

# Define other randomizable elements
alignments = ["Good", "Neutral", "Evil"]
affiliations = ["None", "Villagers", "Traders Guild", "Blacksmiths", "Gang", "Corporation", "Rebellion"]
statuses = ["Active", "Inactive"]


# Function to generate a random NPC

# Create the database
conn = sqlite3.connect('npc_dbs/npc_table.db')
c = conn.cursor()

# Create the NPC table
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
        gpt_description TEXT,
        merchandise TEXT,
        spawn_location TEXT
    )
''')

# Generate 10 unique NPCs
for _ in range(100):
    npc_type = random.choice(npc_types)
    first_name = random.choice(first_names)
    last_name = random.choice(last_names)
    npc_character_name = f"{first_name} {last_name}"
    appearance = random.choice(appearances)
    dialogue_topics_selected = random.sample(dialogue_topics, 4)
    quest_dialogue = random.choice(dialogue_topics)
    gpt_description = f"A detailed description of {npc_character_name}, {npc_type}. {appearance}"
    merchandise = None # random.choice(["None", "Basic Mods", "Rare Artifacts", "Weaponry", "Cybernetic Enhancements"])
    spawn_location = None #f"{random.randint(0, 50)},{random.randint(0, 50)}"  # Random spawn location

    # Insert the NPC into the database
    c.execute('''
        INSERT INTO npc_table (npc_character_name, npc_type, appearance, dialogue_topic_1, dialogue_topic_2, dialogue_topic_3, dialogue_topic_4, quest_dialogue, gpt_description, merchandise, spawn_location)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (npc_character_name, npc_type, appearance, dialogue_topics_selected[0], dialogue_topics_selected[1], dialogue_topics_selected[2], dialogue_topics_selected[3], quest_dialogue, gpt_description, merchandise, spawn_location))

# Commit and close the connection
conn.commit()
conn.close()

print("NPC table generated successfully.")
