import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from faker import Faker
from FantasyNameGenerator.DnD import Warforged, Tabaxi
from FantasyNameGenerator.Pathfinder import Android
global skills_db_path
import os
from dotenv import load_dotenv
import openai
from openai import OpenAI
from tqdm import tqdm
import sqlite3
import time
# Set up OpenAI API key and client
openai.api_key = os.getenv('OPENAI_API_KEY')
#client = OpenAI()
skills_db_path = None  # Initialize as None


# Initialize Faker for name generation
fake = Faker()
# Load environment variables from .env file
load_dotenv()


# Dictionaries for enemy generation
enemy_types = {
    'human': ['Enforcer', 'Grid Operator', 'Spy', 'Transit Broker', 'Worker', 'Rebel', 'Drone Pilot', 'Informer', 'Citizen',
              'Journalist'],
    'animal': ['Rat', 'Dog', 'Cat', 'Bird', 'Insect', 'Snake', 'Wolf', 'Bear', 'Fish', 'Bat'],
    'cyborg': ['Cyber Guard', 'Drone', 'Enforcer 2.0', 'Spy Drone', 'Guard Dog', 'Surveillance Eye', 'Cyber Worker',
               'Neuro-Hacker', 'Techno-Rebel', 'Bionic Soldier'],
    'robot': ['Mech Trooper', 'Security Bot', 'Hunter Bot', 'Scout Drone', 'Patrol Unit', 'Servant Bot',
              'Defense Drone', 'Repair Unit', 'Combat Bot', 'Spy Bot'],
    # Add more types if needed
}

descriptors = {
    'human': ['Loyal', 'Tough', 'Stealthy', 'Intelligent', 'Cunning', 'Brutal', 'Indoctrinated', 'Manipulative',
              'Fierce', 'Disciplined'],
    'animal': ['Ferocious', 'Stealthy', 'Quick', 'Aggressive', 'Cunning', 'Vicious', 'Resilient', 'Silent', 'Deadly',
               'Sly'],
    'cyborg': ['Augmented', 'Cybernetic', 'Advanced', 'Stealthy', 'Intelligent', 'Cold', 'Efficient', 'Brutal',
               'Resistant', 'Heavily Armed'],
    'robot': ['Cold', 'Efficient', 'Indestructible', 'Programmed', 'Unfeeling', 'Lethal', 'Armored', 'Merciless',
              'Silent', 'Automated'],
    # Add more descriptors if needed
}

weaknesses_and_strengths = ['lighting', 'ice', 'fire', 'wind', 'earth', 'physical']

attacks = {
    'human': ['Punch', 'Kick', 'Shoot', 'Stab', 'Shout', 'Throw', 'Strike', 'Grapple', 'Tackle', 'Choke'],
    'animal': ['Bite', 'Claw', 'Pounce', 'Scratch', 'Roar', 'Charge', 'Tear', 'Maul', 'Swarm', 'Sting'],
    'cyborg': ['Laser Shot', 'Punch', 'Kick', 'Electric Shock', 'Hack', 'EMP Pulse', 'Plasma Blast', 'Nano Swarm',
               'Tech Slash', 'Neuro Spike'],
    'robot': ['Laser Beam', 'Crush', 'Smash', 'Missile Strike', 'Grapple', 'Electric Shock', 'Pulse Blast', 'Drill',
              'Blade Swipe', 'Flamethrower'],
    # Add more attack options if needed
}

magics = {
    'human': ['Mind Control', 'Illusion', 'Fireball', 'Ice Spike', 'Lightning Strike', 'Wind Gust', 'Earthquake',
              'Shadow Strike', 'Curse', 'Teleport'],
    'animal': ['Ferocity', 'Cloak', 'Speed Boost', 'Sonic Scream', 'Pack Call', 'Regeneration', 'Vicious Bite',
               'Stealth', 'Rage', 'Camouflage'],
    'cyborg': ['EMP Pulse', 'Hack', 'System Override', 'Plasma Shot', 'Energy Shield', 'Nano Repair', 'Invisibility',
               'Overdrive', 'Cyber Command', 'Neuro Spike'],
    'robot': ['Plasma Beam', 'Energy Shield', 'Hologram', 'EMP Blast', 'Self-Repair', 'Heat Ray', 'Ion Cannon',
              'Magnetic Field', 'Shield Wall', 'Photon Strike'],
    # Add more magic options if needed
}




# Updated name generation function
# Custom name generation based on enemy type
# Updated name generation function to ensure output is a string
def generate_name(enemy_type):
    if enemy_type == 'cyborg':
        return str(Warforged())  # Ensure the result is a string
    elif enemy_type == 'robot':
        return str(Android())  # Ensure the result is a string
    elif enemy_type == 'animal':
        return str(Tabaxi())  # Ensure the result is a string
    else:
        return fake.name()  # Human names are already strings


# Database creation and population

def generate_bestiary():

    num_enemies = int(enemy_count_entry.get())
    conn = sqlite3.connect('temp_beast.db')
    cursor = conn.cursor()

    # Ensure the bestiary table exists
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bestiary (
            enemy_id INTEGER PRIMARY KEY,
            enemy_type TEXT,
            enemy_sub_type TEXT,
            enemy_name TEXT,
            enemy_descriptors TEXT,
            enemy_gpt_description TEXT DEFAULT 'None',
            WEAKNESS TEXT,
            STRENGTH TEXT,
            PHYS_PWR INTEGER,
            Magic_PWR INTEGER,
            PHYS_DEF INTEGER,
            Magic_DEF INTEGER,
            Attacks TEXT,
            Skills TEXT DEFAULT 'None',  -- Ensure Skills column exists by default
            attack_descriptions TEXT DEFAULT 'None',
            skill_descriptions TEXT DEFAULT 'None',
            Total_HP INTEGER DEFAULT 0,
            Current_HP INTEGER DEFAULT 0,
            Total_MP INTEGER DEFAULT 0,
            Current_MP INTEGER DEFAULT 0,
            Current_Level INTEGER DEFAULT 0
        )
    ''')

    # Prompt the user to select the skills database
    skills_db_path = filedialog.askopenfilename(
        title="Select the Skills Database",
        filetypes=[("SQLite Database Files", "*.db"), ("All Files", "*.*")]
    )

    if not skills_db_path:
        messagebox.showerror("Error", "No skills database selected. Bestiary generation canceled.")
        return  # Exit if the user cancels the selection

    # Connect to the selected skills database
    skills_conn = sqlite3.connect(skills_db_path)
    skills_cursor = skills_conn.cursor()

    for i in range(1, num_enemies + 1):
        enemy_type = random.choice(list(enemy_types.keys()))
        enemy_sub_type = random.choice(enemy_types[enemy_type])
        enemy_name = generate_name(enemy_type)
        enemy_descriptor_list = random.sample(descriptors[enemy_type], 5)
        enemy_descriptors = ', '.join(enemy_descriptor_list)

        weakness = random.choice(weaknesses_and_strengths)
        if weakness == 'physical':
            strength = random.choice(weaknesses_and_strengths[:-1])
        else:
            strength = 'physical'

        phys_pwr = random.randint(50, 100)
        magic_pwr = random.randint(50, 100)
        if strength in ['lighting', 'ice', 'fire', 'wind', 'earth']:
            magic_pwr = max(magic_pwr, phys_pwr)
        else:
            phys_pwr = max(phys_pwr, magic_pwr)

        phys_def = random.randint(50, 100)
        magic_def = random.randint(50, 100)
        if weakness in ['lighting', 'ice', 'fire', 'wind', 'earth']:
            magic_def = min(magic_def, phys_def)
        else:
            phys_def = min(phys_def, magic_def)

        attack_list = random.sample(attacks[enemy_type], 5)
        attacks_str = ', '.join(attack_list)

        # Fetch skills randomly from the selected skills.db
        skills_cursor.execute("SELECT skill_name FROM skills ORDER BY RANDOM() LIMIT 5")
        skill_list = [row[0] for row in skills_cursor.fetchall()]
        skills_str = ', '.join(skill_list)

        cursor.execute('''
            INSERT INTO bestiary (enemy_type, enemy_sub_type, enemy_name, enemy_descriptors, WEAKNESS, STRENGTH,
                                  PHYS_PWR, Magic_PWR, PHYS_DEF, Magic_DEF, Attacks, Skills)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (enemy_type, enemy_sub_type, enemy_name, enemy_descriptors, weakness, strength, phys_pwr, magic_pwr,
              phys_def, magic_def, attacks_str, skills_str))

    skills_conn.close()  # Close the skills database connection
    conn.commit()
    conn.close()

    # Load the generated data into the Treeview
    load_bestiary('temp_beast.db')
    messagebox.showinfo("Bestiary", f"{num_enemies} enemies generated successfully!")




# GUI Setup
def open_bestiary():
    filename = filedialog.askopenfilename(filetypes=[("Database Files", "*.db")])
    if filename:
        # Load the chosen database into the Treeview
        load_bestiary(filename)

        # Now copy the selected database into temp_beast.db
        conn = sqlite3.connect(filename)
        backup_conn = sqlite3.connect('temp_beast.db')
        with backup_conn:
            conn.backup(backup_conn)
        backup_conn.close()
        conn.close()



def save_bestiary():
    filename = filedialog.asksaveasfilename(defaultextension=".db", filetypes=[("Database Files", "*.db")])
    if filename:
        try:
            conn = sqlite3.connect('temp_beast.db')
            backup_conn = sqlite3.connect(filename)

            with backup_conn:
                conn.backup(backup_conn, pages=1, progress=None)

            conn.close()
            backup_conn.close()
            messagebox.showinfo("Save Bestiary", "Bestiary saved successfully!")
        except sqlite3.Error as e:
            messagebox.showerror("Save Bestiary", f"Error saving bestiary: {e}")



def load_bestiary(db_path):
    # Clear existing data from the Treeview
    tree.delete(*tree.get_children())

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM bestiary')
    rows = cursor.fetchall()
    conn.close()

    for row in rows:
        tree.insert("", "end", values=row)


def edit_cell(event):
    if tree.selection():
        selected_item = tree.selection()[0]
        col = tree.identify_column(event.x)
        col_num = int(col.replace("#", "")) - 1
        original_value = tree.item(selected_item, "values")[col_num]

        # Create a new top-level window for text editing
        edit_window = tk.Toplevel()
        edit_window.title("Edit Cell")

        # Create a Text widget with word wrap enabled
        text_edit = tk.Text(edit_window, wrap=tk.WORD, width=60, height=20)
        text_edit.pack(expand=True, fill=tk.BOTH)
        text_edit.insert(tk.END, original_value)

        # Function to save the edited text
        def save_edit():
            new_value = text_edit.get("1.0", tk.END).strip()  # Get the text and strip any trailing newlines or spaces
            if new_value:
                tree.item(selected_item, values=[new_value if i == col_num else v for i, v in enumerate(tree.item(selected_item, "values"))])
                edit_window.destroy()

        # Add Save and Cancel buttons
        save_button = tk.Button(edit_window, text="Save", command=save_edit)
        save_button.pack(side=tk.LEFT, padx=10, pady=10)

        cancel_button = tk.Button(edit_window, text="Cancel", command=edit_window.destroy)
        cancel_button.pack(side=tk.RIGHT, padx=10, pady=10)

        edit_window.transient(tree)  # Make the edit window modal
        edit_window.grab_set()
        tree.wait_window(edit_window)
    else:
        return

import os


def clear_table():
    # Clear the Treeview
    tree.delete(*tree.get_children())

    # Delete the temp_beast.db file if it exists
    if os.path.exists('temp_beast.db'):
        os.remove('temp_beast.db')

    # Recreate an empty temp_beast.db
    conn = sqlite3.connect('temp_beast.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bestiary (
            enemy_id INTEGER PRIMARY KEY,
            enemy_type TEXT,
            enemy_sub_type TEXT,
            enemy_name TEXT,
            enemy_descriptors TEXT,
            enemy_gpt_description TEXT DEFAULT 'None',
            WEAKNESS TEXT,
            STRENGTH TEXT,
            PHYS_PWR INTEGER,
            Magic_PWR INTEGER,
            PHYS_DEF INTEGER,
            Magic_DEF INTEGER,
            Attacks TEXT,
            Skills TEXT DEFAULT 'None',
            attack_descriptions TEXT DEFAULT 'None',
            skill_descriptions TEXT DEFAULT 'None',
            Total_HP INTEGER DEFAULT 0,
            Current_HP INTEGER DEFAULT 0,
            Total_MP INTEGER DEFAULT 0,
            Current_MP INTEGER DEFAULT 0,
            Current_Level INTEGER DEFAULT 0
        )
    ''')

    conn.commit()
    conn.close()

    messagebox.showinfo("Clear Table", "Table cleared, and a new empty temporary database was created.")


def sort_by_column(tree, col, descending):
    # Determine if the column is numeric (e.g., enemy_id)
    try:
        # Try converting the first value to an integer
        # If it works, we assume the whole column is numeric
        data = [(int(tree.set(child, col)), child) for child in tree.get_children('')]
    except ValueError:
        # If conversion fails, we treat it as a string column
        data = [(tree.set(child, col), child) for child in tree.get_children('')]

    # Sort the data based on the column value
    data.sort(reverse=descending)

    # Rearrange the items in sorted order
    for index, (val, child) in enumerate(data):
        tree.move(child, '', index)

    # Toggle the sorting order for the next time
    tree.heading(col, command=lambda: sort_by_column(tree, col, not descending))



# Function to check if a column exists
def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [column[1] for column in cursor.fetchall()]
    return column_name in columns

# Function to add a column for GPT-generated enemy descriptions
def add_column_for_gpt_descriptions(db_file):
    conn = sqlite3.connect(db_file)
    try:
        c = conn.cursor()
        if not column_exists(c, 'bestiary', 'enemy_gpt_description'):
            c.execute("ALTER TABLE bestiary ADD COLUMN enemy_gpt_description TEXT DEFAULT 'None'")
            print("Column enemy_gpt_description added successfully.")
        else:
            print("Column enemy_gpt_description already exists.")
        conn.commit()
    except sqlite3.Error as e:
        print(f"Error adding column: {e}")
    finally:
        conn.close()


def generate_enemy_descriptions(db_file, api_key):
    client = OpenAI(api_key=api_key)

    def delete_all_assistants():
        assistants = client.beta.assistants.list(limit=None)
        for assistant in assistants.data:
            try:
                client.beta.assistants.delete(assistant.id)
                print(f"Deleted assistant {assistant.id}")
            except Exception as e:
                print(f"Failed to delete assistant {assistant.id}: {e}")

    # Cleanup before execution
    delete_all_assistants()
    time.sleep(2)

    # Step 1: Create an Assistant with Code Interpreter
    assistant = client.beta.assistants.create(
        name="Enemy Description Generator",
        instructions=(
            "You are an assistant for creating immersive and concise gameplay descriptions for a MUD. "
            "You must ensure descriptions are under 500 characters and no mor than 2 sentences. "
            "Under no circumstances should you provide any exposition, just provide the description that the player will see."
        ),
        model="gpt-4o-mini"#,
        #tools=[{"type": "code_interpreter"}]
    )
    print(f"Assistant Info:\n {assistant}\n")
    assistant_id = assistant.id

    # Connect to the database
    conn = sqlite3.connect(db_file)
    c = conn.cursor()

    # Fetch enemies with missing descriptions
    c.execute("""
        SELECT enemy_id, enemy_type, enemy_sub_type, enemy_name, enemy_descriptors, WEAKNESS, STRENGTH 
        FROM bestiary 
        WHERE enemy_gpt_description = 'None'
    """)
    enemies_to_describe = c.fetchall()

    if not enemies_to_describe:
        print("No enemies to describe. All enemies already have descriptions or none exist.")
        return

    progress_bar = tqdm(total=len(enemies_to_describe), desc="Generating enemy descriptions")

    for enemy in enemies_to_describe:
        enemy_id, enemy_type, enemy_sub_type, enemy_name, enemy_descriptors, weakness, strength = enemy

        #print(f"Processing enemy ID: {enemy_id}, Type: {enemy_type}, Sub-Type: {enemy_sub_type}")

        try:
            # Create a thread for generating the description
            #print(f"Creating thread for enemy ID: {enemy_id}")
            thread = client.beta.threads.create()

            #print(f"Adding message to thread for enemy ID: {enemy_id}")
            client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=(
                    "Generate a description for the following M.U.D. enemy using the provided details. Ensure that the "
                    "description is immersive, concise, and under 500 characters. Use code to check the length of the "
                    "description before returning it. Your output will be displayed directly to the player, so please do not "
                    "include any exposition, just show the description that the player will see.\n\n"
                    f"Enemy Type: {enemy_type}\n"
                    f"Sub-Type: {enemy_sub_type}\n"
                    f"Name: {enemy_name}\n"
                    f"Descriptors: {enemy_descriptors}\n"
                    f"Weakness: {weakness}\n"
                    f"Strength: {strength}"
                )
            )

            #print(f"Running assistant for enemy ID: {enemy_id}")
            description = None

            # Run the assistant with Code Interpreter
            with client.beta.threads.runs.stream(
                thread_id=thread.id,
                assistant_id=assistant_id
            ) as stream:
                for event in stream:
                    if hasattr(event, "data") and hasattr(event.data, "content"):
                        for block in event.data.content:
                            if block.type == "text":
                                description = block.text.value.strip()

            if not description:
                raise Exception("No description generated")

            #print(f"Generated description: {description}")

            # Wrap the description with markers
            formatted_description = f"####\n{description}\n****"

            # Update the database with the formatted description
            c.execute(
                "UPDATE bestiary SET enemy_gpt_description = ? WHERE enemy_id = ?",
                (formatted_description, enemy_id)
            )
            conn.commit()

            progress_bar.update(1)

        except Exception as e:
            print(f"Failed to generate description for enemy ID {enemy_id}: {e}")

    progress_bar.close()
    conn.close()
    # Refresh the Treeview to reflect the changes
    load_bestiary('temp_beast.db')
    print("Enemy descriptions generated and updated successfully.")

def parse_descriptions(description_text):
    descriptions = []
    parts = description_text.split('####\n')
    for part in parts:
        if part.strip():
            desc = part.strip().split('\n****')[0]
            descriptions.append(desc.strip())
    return descriptions

def generate_enemy_descriptions_bak(db_file, api_key):
    client = OpenAI(api_key=api_key)

    def delete_all_assistants():
        assistants = client.beta.assistants.list(limit=None)
        for assistant in assistants.data:
            try:
                client.beta.assistants.delete(assistant.id)
                print(f"Deleted assistant {assistant.id}")
            except Exception as e:
                print(f"Failed to delete assistant {assistant.id}: {e}")

    # Cleanup before execution
    delete_all_assistants()
    time.sleep(2)

    # Step 1: Create an Assistant with Code Interpreter
    assistant = client.beta.assistants.create(
        name="Enemy Description Generator",
        instructions="You are an assistant for creating immersive and concise gameplay descriptions for a MUD. "
                     "You must ensure descriptions are under 500 characters using the Code Interpreter tool.",
        model="gpt-4o-mini",
        tools=[{"type": "code_interpreter"}]
    )
    print(f"Assistant Info:\n {assistant}\n")
    assistant_id = assistant.id

    # Connect to the database
    conn = sqlite3.connect(db_file)
    c = conn.cursor()

    # Fetch enemies with missing descriptions
    c.execute("""
        SELECT enemy_id, enemy_type, enemy_sub_type, enemy_name, enemy_descriptors, WEAKNESS, STRENGTH 
        FROM bestiary 
        WHERE enemy_gpt_description = 'None'
    """)
    enemies_to_describe = c.fetchall()

    if not enemies_to_describe:
        print("No enemies to describe. All enemies already have descriptions or none exist.")
        return

    progress_bar = tqdm(total=len(enemies_to_describe), desc="Generating enemy descriptions")

    for enemy in enemies_to_describe:
        enemy_id, enemy_type, enemy_sub_type, enemy_name, enemy_descriptors, weakness, strength = enemy

        print(f"Processing enemy ID: {enemy_id}, Type: {enemy_type}, Sub-Type: {enemy_sub_type}")

        try:
            # Create a thread for generating the description
            #print(f"Creating thread for enemy ID: {enemy_id}")
            thread = client.beta.threads.create()

            print(f"Adding message to thread for enemy ID: {enemy_id}")
            client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=f"""
Generate a description for the following M.U.D. enemy using the provided details. Ensure that the description is immersive, concise, and under 500 characters. Use code to check the length of the description before returning it. Your output will be displayed directly to the player, so please do not include any exposition, just show the description that the player will see. 

Enemy Type: {enemy_type}
Sub-Type: {enemy_sub_type}
Name: {enemy_name}
Descriptors: {enemy_descriptors}
Weakness: {weakness}
Strength: {strength}
"""
            )

            #print(f"Running assistant for enemy ID: {enemy_id}")
            description = None

            # Run the assistant with Code Interpreter
            with client.beta.threads.runs.stream(
                thread_id=thread.id,
                assistant_id=assistant_id
            ) as stream:
                for event in stream:
                    if hasattr(event, "data") and hasattr(event.data, "content"):
                        for block in event.data.content:
                            if block.type == "text":
                                description = block.text.value.strip()

            if not description:
                raise Exception("No description generated")

            print(f"Generated description: {description}")

            # Update the database with the generated description
            c.execute("UPDATE bestiary SET enemy_gpt_description = ? WHERE enemy_id = ?", (description, enemy_id))
            conn.commit()

            progress_bar.update(1)

        except Exception as e:
            print(f"Failed to generate description for enemy ID {enemy_id}: {e}")

    progress_bar.close()
    conn.close()
    # Refresh the Treeview to reflect the changes
    load_bestiary('temp_beast.db')
    print("Enemy descriptions generated and updated successfully.")
# Function to query OpenAI's GPT-4 API for generating enemy descriptions

def generate_attack_skill_descriptions(db_file, skills_db_file, api_key):
    client = OpenAI(api_key=api_key)

    def delete_all_assistants():
        assistants = client.beta.assistants.list(limit=None)
        for assistant in assistants.data:
            try:
                client.beta.assistants.delete(assistant.id)
                print(f"Deleted assistant {assistant.id}")
            except Exception as e:
                print(f"Failed to delete assistant {assistant.id}: {e}")

    # Cleanup before execution
    delete_all_assistants()
    time.sleep(2)

    # Step 1: Create an Assistant with Code Interpreter
    assistant = client.beta.assistants.create(
        name="Attack and Skill Description Generator",
        instructions=(
            "You are an assistant for creating immersive and concise gameplay descriptions for a cyberpunk M.U.D."
            " Set the encounter in a vertical city where scavengers rebuild discarded drones and trade in spare parts. "
            "You must ensure descriptions are under 500 characters by keeping descriptions no more than 3 sentences. Under "
            "no circumstances should you provide any exposition, the output you provide will be used without "
            "any edits so just provide the description."
        ),
        model="gpt-4o-mini",
        #tools=[{"type": "code_interpreter"}]
    )
    print(f"Assistant Info:\n {assistant}\n")
    assistant_id = assistant.id

    # Connect to the databases
    conn = sqlite3.connect(db_file)
    skills_conn = sqlite3.connect(skills_db_file)
    c = conn.cursor()
    skills_cursor = skills_conn.cursor()

    # Fetch enemies with missing descriptions
    c.execute("""
        SELECT enemy_id, enemy_name, enemy_sub_type, enemy_gpt_description, Attacks, Skills 
        FROM bestiary 
        WHERE attack_descriptions = 'None' OR skill_descriptions = 'None'
    """)
    enemies_to_describe = c.fetchall()

    if not enemies_to_describe:
        print("No enemies to describe. All enemies already have descriptions or none exist.")
        return

    progress_bar = tqdm(total=len(enemies_to_describe), desc="Generating attack and skill descriptions")

    for enemy in enemies_to_describe:
        enemy_id, enemy_name, enemy_sub_type, enemy_gpt_description, attacks, skills = enemy
        attack_descriptions = []
        skill_descriptions = []

        #print(f"Processing enemy ID {enemy_id} - {enemy_name} ({enemy_sub_type})")
        #print(f"Attacks: {attacks}, Skills: {skills}")

        # Process each attack
        for attack in attacks.split(', '):
            try:
                #print(f"Creating thread for attack: {attack}")
                thread = client.beta.threads.create()

                #print(f"Adding message to thread for attack: {attack}")
                client.beta.threads.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=(
                        "Describe the following attack. Remember, under no circumstances should you provide any "
                        "exposition, the output you provide will be used without any edits so just provide the "
                        "description. Ensure it is immersive and under 500 characters and no more than 3 sentences:\n"
                        f"Enemy Name: {enemy_name}\n"
                        f"Sub-Type: {enemy_sub_type}\n"
                        f"Attack: {attack}\n"
                        f"Enemy Description: {enemy_gpt_description}"
                    )
                )

                #print(f"Running assistant for attack: {attack}")
                description = None

                with client.beta.threads.runs.stream(
                    thread_id=thread.id,
                    assistant_id=assistant_id
                ) as stream:
                    for event in stream:
                        if hasattr(event, "data") and hasattr(event.data, "content"):
                            for block in event.data.content:
                                if block.type == "text":
                                    description = block.text.value.strip()

                if not description:
                    raise Exception("No description generated")

                # Append the formatted attack description with markers
                attack_descriptions.append(f"####\n{attack}: {description}\n****")

            except Exception as e:
                print(f"Failed to generate description for attack '{attack}' on enemy ID {enemy_id}: {e}")

        # Process each skill
        for skill in skills.split(', '):
            try:
                #print(f"Creating thread for skill: {skill}")
                thread = client.beta.threads.create()

                #print(f"Adding message to thread for skill: {skill}")
                client.beta.threads.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=(
                        "Describe the following skill. Remember, under no circumstances should you provide any "
                        "exposition, the output you provide will be used without any edits so just provide the "
                        "description. Ensure it is immersive, no more than three sentences and under 500 characters:\n"
                        f"Enemy Name: {enemy_name}\n"
                        f"Sub-Type: {enemy_sub_type}\n"
                        f"Skill: {skill}\n"
                        f"Enemy Description: {enemy_gpt_description}"
                    )
                )

                #print(f"Running assistant for skill: {skill}")
                description = None

                with client.beta.threads.runs.stream(
                    thread_id=thread.id,
                    assistant_id=assistant_id
                ) as stream:
                    for event in stream:
                        if hasattr(event, "data") and hasattr(event.data, "content"):
                            for block in event.data.content:
                                if block.type == "text":
                                    description = block.text.value.strip()

                if not description:
                    raise Exception("No description generated")

                # Append the formatted skill description with markers
                skill_descriptions.append(f"####\n{skill}: {description}\n****")

            except Exception as e:
                print(f"Failed to generate description for skill '{skill}' on enemy ID {enemy_id}: {e}")

        attack_descriptions_str = '\n'.join(attack_descriptions)
        skill_descriptions_str = '\n'.join(skill_descriptions)

        # Update the database with the formatted descriptions
        c.execute(
            "UPDATE bestiary SET attack_descriptions = ?, skill_descriptions = ? WHERE enemy_id = ?",
            (attack_descriptions_str, skill_descriptions_str, enemy_id)
        )
        conn.commit()

        progress_bar.update(1)

    progress_bar.close()
    conn.close()
    skills_conn.close()
    # Refresh the Treeview to reflect the changes
    load_bestiary('temp_beast.db')
    print("Attack and skill descriptions generated and updated successfully.")


def generate_attack_skill_descriptions_bak(db_file, skills_db_file, api_key):
    client = OpenAI(api_key=api_key)

    def delete_all_assistants():
        assistants = client.beta.assistants.list(limit=None)
        for assistant in assistants.data:
            try:
                client.beta.assistants.delete(assistant.id)
                print(f"Deleted assistant {assistant.id}")
            except Exception as e:
                print(f"Failed to delete assistant {assistant.id}: {e}")

    # Cleanup before execution
    delete_all_assistants()
    time.sleep(2)

    # Step 1: Create an Assistant with Code Interpreter
    assistant = client.beta.assistants.create(
        name="Attack and Skill Description Generator",
        instructions="You are an assistant for creating immersive and concise gameplay descriptions for a MUD. "
                     "You must ensure descriptions are under 500 characters using the Code Interpreter tool. Under "
                     "no circumstances should you provide any exposition, the output you provide will be used without "
                     "any edits so just provide the description.",
        model="gpt-4o-mini",
        tools=[{"type": "code_interpreter"}]
    )
    print(f"Assistant Info:\n {assistant}\n")
    assistant_id = assistant.id

    # Connect to the databases
    conn = sqlite3.connect(db_file)
    skills_conn = sqlite3.connect(skills_db_file)
    c = conn.cursor()
    skills_cursor = skills_conn.cursor()

    # Fetch enemies with missing descriptions
    c.execute("""
        SELECT enemy_id, enemy_name, enemy_sub_type, enemy_gpt_description, Attacks, Skills 
        FROM bestiary 
        WHERE attack_descriptions = 'None' OR skill_descriptions = 'None'
    """)
    enemies_to_describe = c.fetchall()

    if not enemies_to_describe:
        print("No enemies to describe. All enemies already have descriptions or none exist.")
        return

    progress_bar = tqdm(total=len(enemies_to_describe), desc="Generating attack and skill descriptions")

    for enemy in enemies_to_describe:
        enemy_id, enemy_name, enemy_sub_type, enemy_gpt_description, attacks, skills = enemy
        attack_descriptions = []
        skill_descriptions = []

        print(f"Processing enemy ID {enemy_id} - {enemy_name} ({enemy_sub_type})")
        print(f"Attacks: {attacks}, Skills: {skills}")

        # Process each attack
        for attack in attacks.split(', '):
            try:
                #print(f"Creating thread for attack: {attack}")
                thread = client.beta.threads.create()

                print(f"Adding message to thread for attack: {attack}")
                client.beta.threads.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=f"Describe the following attack. Remember, uder no circumstances should you provide any "
                            f"exposition, the output you provide will be used without any edits so just provide the "
                            f"description. Ensure it is immersive and under 500 characters:\n"
                            f"Enemy Name: {enemy_name}\n"
                            f"Sub-Type: {enemy_sub_type}\n"
                            f"Attack: {attack}\n"
                            f"Enemy Description: {enemy_gpt_description}"
                )

                #print(f"Running assistant for attack: {attack}")
                description = None

                with client.beta.threads.runs.stream(
                    thread_id=thread.id,
                    assistant_id=assistant_id
                ) as stream:
                    for event in stream:
                        if hasattr(event, "data") and hasattr(event.data, "content"):
                            for block in event.data.content:
                                if block.type == "text":
                                    description = block.text.value.strip()

                if not description:
                    raise Exception("No description generated")

                attack_descriptions.append(f"{attack}: {description}")

            except Exception as e:
                print(f"Failed to generate description for attack '{attack}' on enemy ID {enemy_id}: {e}")

        # Process each skill
        for skill in skills.split(', '):
            try:
                #print(f"Creating thread for skill: {skill}")
                thread = client.beta.threads.create()

                print(f"Adding message to thread for skill: {skill}")
                client.beta.threads.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=f"Describe the following skill. Remember, under no circumstances should you provide any exposition, the output you provide will be used without any edits so just provide the description. Ensure it is immersive and under 500 characters:\n"
                            f"Enemy Name: {enemy_name}\n"
                            f"Sub-Type: {enemy_sub_type}\n"
                            f"Skill: {skill}\n"
                            f"Enemy Description: {enemy_gpt_description}"
                )

                #print(f"Running assistant for skill: {skill}")
                description = None

                with client.beta.threads.runs.stream(
                    thread_id=thread.id,
                    assistant_id=assistant_id
                ) as stream:
                    for event in stream:
                        if hasattr(event, "data") and hasattr(event.data, "content"):
                            for block in event.data.content:
                                if block.type == "text":
                                    description = block.text.value.strip()

                if not description:
                    raise Exception("No description generated")

                skill_descriptions.append(f"{skill}: {description}")

            except Exception as e:
                print(f"Failed to generate description for skill '{skill}' on enemy ID {enemy_id}: {e}")

        attack_descriptions_str = '\n'.join(attack_descriptions)
        skill_descriptions_str = '\n'.join(skill_descriptions)

        # Update the database with attack and skill descriptions
        c.execute("UPDATE bestiary SET attack_descriptions = ?, skill_descriptions = ? WHERE enemy_id = ?",
                  (attack_descriptions_str, skill_descriptions_str, enemy_id))
        conn.commit()

        progress_bar.update(1)

    progress_bar.close()
    conn.close()
    skills_conn.close()
    # Refresh the Treeview to reflect the changes
    load_bestiary('temp_beast.db')
    print("Attack and skill descriptions generated and updated successfully.")




def check_and_prompt_skills_db_path():
    global skills_db_path
    if not skills_db_path:
        skills_db_path = filedialog.askopenfilename(
            title="Select the Skills Database",
            filetypes=[("SQLite Database Files", "*.db"), ("All Files", "*.*")]
        )
        if not skills_db_path:
            messagebox.showerror("Error", "No skills database selected.")
            raise ValueError("Skills database path is not set.")
    return skills_db_path
#
def initialize_temp_bestiary():
    if os.path.exists('temp_beast.db'):
        os.remove('temp_beast.db')  # Delete existing file to ensure it's fresh

    # Create an empty temp_beast.db
    conn = sqlite3.connect('temp_beast.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bestiary (
            enemy_id INTEGER PRIMARY KEY,
            enemy_type TEXT,
            enemy_sub_type TEXT,
            enemy_name TEXT,
            enemy_descriptors TEXT,
            enemy_gpt_description TEXT DEFAULT 'None',
            WEAKNESS TEXT,
            STRENGTH TEXT,
            PHYS_PWR INTEGER,
            Magic_PWR INTEGER,
            PHYS_DEF INTEGER,
            Magic_DEF INTEGER,
            Attacks TEXT,
            Skills TEXT DEFAULT 'None',
            attack_descriptions TEXT DEFAULT 'None',
            skill_descriptions TEXT DEFAULT 'None',
            Total_HP INTEGER DEFAULT 0,
            Current_HP INTEGER DEFAULT 0,
            Total_MP INTEGER DEFAULT 0,
            Current_MP INTEGER DEFAULT 0,
            Current_Level INTEGER DEFAULT 0
        )
    ''')

    conn.commit()
    conn.close()


def setup_gui():
    global tree, enemy_count_entry, skills_db_path
    root = tk.Tk()
    root.title("Cyberpunk Bestiary")

    toolbar = tk.Frame(root)
    toolbar.pack(side=tk.TOP, fill=tk.X)

    open_button = tk.Button(toolbar, text="Open Bestiary", command=open_bestiary)
    open_button.pack(side=tk.LEFT, padx=2, pady=2)

    save_button = tk.Button(toolbar, text="Save Bestiary", command=save_bestiary)
    save_button.pack(side=tk.LEFT, padx=2, pady=2)

    clear_button = tk.Button(toolbar, text="Clear Table", command=clear_table)
    clear_button.pack(side=tk.LEFT, padx=2, pady=2)

    tk.Label(toolbar, text="Number of Enemies:").pack(side=tk.LEFT, padx=2, pady=2)
    enemy_count_entry = tk.Entry(toolbar, width=5)
    enemy_count_entry.pack(side=tk.LEFT, padx=2, pady=2)
    enemy_count_entry.insert(0, "100")  # Default value

    generate_button = tk.Button(toolbar, text="Generate Bestiary", command=generate_bestiary)
    generate_button.pack(side=tk.LEFT, padx=2, pady=2)

    gpt_button = tk.Button(toolbar, text="GPT Bestiary",
                           command=lambda: generate_enemy_descriptions('temp_beast.db', os.getenv('OPENAI_API_KEY')))
    gpt_button.pack(side=tk.LEFT, padx=2, pady=2)

    gpt_attack_button = tk.Button(toolbar, text="GPT Attacks",
                                  command=lambda: generate_attack_skill_descriptions('temp_beast.db', check_and_prompt_skills_db_path(), os.getenv('OPENAI_API_KEY')))
    gpt_attack_button.pack(side=tk.LEFT, padx=2, pady=2)

    columns = [
        "enemy_id", "enemy_type", "enemy_sub_type", "enemy_name", "enemy_descriptors",
        "enemy_gpt_description", "WEAKNESS", "STRENGTH", "PHYS_PWR", "Magic_PWR",
        "PHYS_DEF", "Magic_DEF", "Attacks", "Skills", "attack_descriptions", "skill_descriptions", "Total_HP",
        "Current_HP", "Total_MP", "Current_MP", "Current_Level"
    ]

    tree = ttk.Treeview(root, columns=columns, show='headings', height=25)

    # Create Scrollbars
    vscroll = ttk.Scrollbar(root, orient="vertical", command=tree.yview)
    vscroll.pack(side=tk.RIGHT, fill=tk.Y)
    tree.configure(yscrollcommand=vscroll.set)

    hscroll = ttk.Scrollbar(root, orient="horizontal", command=tree.xview)
    hscroll.pack(side=tk.BOTTOM, fill=tk.X)
    tree.configure(xscrollcommand=hscroll.set)

    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # Configure the column headings to allow sorting
    for col in columns:
        tree.heading(col, text=col, command=lambda c=col: sort_by_column(tree, c, False))

    tree.bind("<Double-1>", edit_cell)

    root.mainloop()



if __name__ == "__main__":
    try:
        initialize_temp_bestiary()  # Ensure temp_bestiary.db is fresh
        setup_gui()
    except KeyboardInterrupt:
        print("Application exited cleanly.")
