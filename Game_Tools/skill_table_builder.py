import sqlite3
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from faker import Faker
import os
from dotenv import load_dotenv
from tqdm import tqdm
import openai
from openai import OpenAI
import shutil
import time
# Load environment variables from .env file
load_dotenv()

# Initialize Faker for name generation
fake = Faker()

# Skill categories and types
skill_types = ['Offensive', 'Defensive', 'Support', 'Healing', 'Utility']
skill_categories = ['Physical', 'Magic', 'Special']
elements = ['Fire', 'Water', 'Earth', 'Air', 'Lightning', 'Ice', 'Light', 'Dark', 'Physical', 'None']
elemental_effects = {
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
effects = ['Burn', 'Freeze', 'Poison', 'Stun', 'Paralyze', 'Sleep', 'Confuse', 'Blind', 'Silence', 'Heal', 'Shield', 'Buff', 'Debuff']

# Skill descriptors for generating random descriptions
skill_descriptors = ['Powerful', 'Swift', 'Deadly', 'Healing', 'Mysterious', 'Ancient', 'Legendary', 'Silent', 'Shadowy',
                     'Blazing', 'Frozen', 'Thunderous', 'Enlightening', 'Cursed', 'Blessed', 'Whirling', 'Piercing',
                     'Divine', 'Arcane', 'Stealthy', 'Energetic', 'Explosive', 'Vicious', 'Gentle', 'Radiant', 'Darkened']

# Dictionaries for skill name generation
skill_names = {
    'Offensive': ['Strike', 'Blast', 'Shot', 'Slash', 'Pierce', 'Flame', 'Frost', 'Thunder', 'Quake', 'Gust'],
    'Defensive': ['Guard', 'Barrier', 'Shield', 'Wall', 'Aegis', 'Cloak', 'Armor', 'Deflect', 'Absorb', 'Reflect'],
    'Support': ['Boost', 'Haste', 'Fortify', 'Inspire', 'Focus', 'Recover', 'Revive', 'Cleanse', 'Protect', 'Empower'],
    'Healing': ['Heal', 'Cure', 'Restore', 'Refresh', 'Regenerate', 'Rejuvenate', 'Mend', 'Renew', 'Vitality', 'Purify'],
    'Utility': ['Stealth', 'Teleport', 'Scan', 'Dispel', 'Illuminate', 'Enhance', 'Disable', 'Charm', 'Reveal', 'Manipulate'],
}

# Database creation and population
def generate_skill_table():
    num_skills = int(skill_count_entry.get())
    conn = sqlite3.connect('temp_skills.db')
    cursor = conn.cursor()

    # Ensure the AoE column exists
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS skills (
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
            description TEXT DEFAULT 'None',
            gpt_description TEXT DEFAULT 'None',
            level_requirement INTEGER,
            aoe INTEGER DEFAULT 0
        )
    ''')

    # Generate the specified number of skills
    for i in range(1, num_skills + 1):
        skill_type = random.choice(skill_types)
        skill_category = random.choice(skill_categories)

        # Generate the skill name and element
        skill_name, element = generate_skill_name(skill_type, skill_category)

        # Adjust logic for healing skills
        if skill_type == 'Healing':
            element = random.choice(['Light', 'None'])  # Limit elements for healing
            effect = 'Heal'  # Only allow 'Heal' effect
            aoe = 1 if random.random() < 0.3 else 0  # 20% chance for AoE healing skills
        else:
            # Assign effect based on element or skill type
            if element in elemental_effects and elemental_effects[element] != 'None':
                effect = elemental_effects[element]
            else:
                if skill_type == 'Support':
                    effect = random.choice(['Buff', 'Shield'])
                elif skill_type == 'Defensive':
                    effect = random.choice(['Shield', 'Reflect'])
                else:
                    effect = random.choice(effects)

            # Determine if the skill is AoE
            aoe = 1 if skill_type in ['Offensive', 'Support'] and random.random() < 0.6 else 0  # Increase probability to 40%

        mp_cost = random.randint(5, 50)
        power = random.randint(10, 100)
        accuracy = random.randint(70, 100)
        cooldown = random.randint(0, 5)
        level_requirement = random.randint(1, 20)

        # Generate a description
        descriptor_list = random.sample(skill_descriptors, 3)  # Select 3 descriptors
        description = ', '.join(descriptor_list)

        # Insert the skill into the database
        cursor.execute('''
            INSERT INTO skills (skill_name, skill_type, skill_category, element, mp_cost, power, accuracy, cooldown, effect, description, level_requirement, aoe)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (skill_name, skill_type, skill_category, element, mp_cost, power, accuracy, cooldown, effect, description, level_requirement, aoe))

    conn.commit()
    conn.close()

    # Load the generated data into the Treeview
    load_skill_table('temp_skills.db')
    messagebox.showinfo("Skill Table", f"{num_skills} skills generated successfully!")





# Function to generate a skill name based on skill type and category
def generate_skill_name(skill_type, skill_category):
    base_name = random.choice(skill_names[skill_type])

    # Determine possible elements based on skill type and category
    if skill_category == 'Magic':
        possible_elements = elements[:-2]  # Exclude 'Physical' and 'None'
    elif skill_category == 'Physical':
        possible_elements = ['Physical']
    else:
        possible_elements = elements

    element = random.choice(possible_elements)

    # Ensure the element aligns with the skill name
    if skill_type == 'Healing':
        suffix = ' ' + random.choice(['Touch', 'Aura', 'Wave', 'Light', 'Breeze'])
        skill_name = base_name + suffix
    else:
        if element != 'None' and element != 'Physical':
            skill_name = f"{base_name} of {element}"
        else:
            skill_name = base_name

    return skill_name, element

# GUI Setup
def open_skill_table():
    filename = filedialog.askopenfilename(filetypes=[("Database Files", "*.db")])
    if filename:
        # Copy the loaded database to temp_skills.db
        current_db_file = filename  # Update the current database file path
        root.title(f"Cyberpunk Skill Table Builder - {os.path.basename(current_db_file)}")
        try:
            shutil.copyfile(filename, 'temp_skills.db')
            print(f"Copied {filename} to temp_skills.db")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy database: {e}")
            return

        # Load the copied database into the TreeView
        load_skill_table('temp_skills.db')

def save_skill_table():
    # Ask the user if they want to overwrite the original file or save as a new file
    response = messagebox.askyesnocancel("Save Skill Table", "Do you want to overwrite the original file? Click 'Yes' to overwrite, 'No' to save as a new file, or 'Cancel' to abort.")
    if response is None:
        return  # User cancelled

    if response:
        # Overwrite the original file
        original_file = filedialog.askopenfilename(title="Select Original File to Overwrite", filetypes=[("Database Files", "*.db")])
        if original_file:
            try:
                shutil.copyfile('temp_skills.db', original_file)
                messagebox.showinfo("Save Skill Table", f"Skill table saved successfully to {original_file}!")
            except Exception as e:
                messagebox.showerror("Save Skill Table", f"Error saving skill table: {e}")
    else:
        # Save as a new file
        filename = filedialog.asksaveasfilename(defaultextension=".db", filetypes=[("Database Files", "*.db")])
        if filename:
            try:
                shutil.copyfile('temp_skills.db', filename)
                messagebox.showinfo("Save Skill Table", f"Skill table saved successfully to {filename}!")
            except Exception as e:
                messagebox.showerror("Save Skill Table", f"Error saving skill table: {e}")



def load_skill_table(db_path):
    """Load a skill table and ensure all rows have the 'AoE' column."""
    # Clear existing data from the TreeView
    tree.delete(*tree.get_children())

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Update AoE column for missing rows
    cursor.execute('SELECT skill_id, element, AoE FROM skills WHERE AoE IS NULL OR AoE NOT IN (0, 1)')
    rows_to_update = cursor.fetchall()

    for skill_id, element, _ in rows_to_update:
        if element in ['Fire', 'Ice', 'Poison', 'Lightning', 'Earth']:
            aoe = random.choice([0, 1])  # Some elemental skills are AoE
        else:
            aoe = 0  # Default to single-target for non-elemental skills
        cursor.execute('UPDATE skills SET AoE = ? WHERE skill_id = ?', (aoe, skill_id))

    conn.commit()

    # Load the skill table into the TreeView
    cursor.execute('SELECT * FROM skills')
    rows = cursor.fetchall()
    conn.close()

    for row in rows:
        tree.insert("", "end", values=row)

    print("Skill table loaded successfully.")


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
        text_edit = tk.Text(edit_window, wrap=tk.WORD, width=60, height=10)
        text_edit.pack(expand=True, fill=tk.BOTH)
        text_edit.insert(tk.END, original_value)

        # Function to save the edited text
        def save_edit():
            new_value = text_edit.get("1.0", tk.END).strip()
            if new_value:
                tree.item(selected_item, values=[new_value if i == col_num else v for i, v in enumerate(tree.item(selected_item, "values"))])
                edit_window.destroy()

        # Add Save and Cancel buttons
        save_button = tk.Button(edit_window, text="Save", command=save_edit)
        save_button.pack(side=tk.LEFT, padx=10, pady=10)

        cancel_button = tk.Button(edit_window, text="Cancel", command=edit_window.destroy)
        cancel_button.pack(side=tk.RIGHT, padx=10, pady=10)

        edit_window.transient(tree)
        edit_window.grab_set()
        tree.wait_window(edit_window)
    else:
        return

def clear_table():
    # Clear the Treeview
    tree.delete(*tree.get_children())

    # Delete the temp_skills.db file if it exists
    if os.path.exists('temp_skills.db'):
        os.remove('temp_skills.db')
        messagebox.showinfo("Clear Table", "Table and temporary database cleared successfully!")
    else:
        messagebox.showinfo("Clear Table", "Table cleared. No temporary database found.")

def sort_by_column(tree, col, descending):
    # Determine if the column is numeric
    try:
        data = [(int(tree.set(child, col)), child) for child in tree.get_children('')]
    except ValueError:
        data = [(tree.set(child, col), child) for child in tree.get_children('')]

    # Sort the data
    data.sort(reverse=descending)

    # Rearrange items in sorted order
    for index, (val, child) in enumerate(data):
        tree.move(child, '', index)

    # Toggle the sorting order for the next time
    tree.heading(col, command=lambda: sort_by_column(tree, col, not descending))

# Function to check if a column exists
def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [column[1] for column in cursor.fetchall()]
    return column_name in columns

# Function to add a column for GPT-generated skill descriptions
def add_column_for_gpt_descriptions(db_file):
    conn = sqlite3.connect(db_file)
    try:
        c = conn.cursor()
        if not column_exists(c, 'skills', 'gpt_description'):
            c.execute("ALTER TABLE skills ADD COLUMN gpt_description TEXT DEFAULT 'None'")
            print("Column gpt_description added successfully.")
        else:
            print("Column gpt_description already exists.")
        conn.commit()
    except sqlite3.Error as e:
        print(f"Error adding column: {e}")
    finally:
        conn.close()

# Function to query OpenAI's GPT-4 API for generating skill descriptions

def generate_skill_descriptions(api_key):
    db_file = 'temp_skills.db'  # Use temp_skills.db
    client = OpenAI(api_key=api_key)

    # Function to delete all existing assistants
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
        name="Skill Description Generator",
        instructions=(
            "You are an assistant generating skill descriptions and new short names for a MUD set in a vertical city, "
            "a cyberpunk RPG with drone couriers and black-market implants. The skill theme should reflect a dystopian, cyberpunk feel.\n\n"
            "Requirements:\n"
            "- Generate a short, interesting, thematic skill name (1-3 words) that fits a high-tech urban setting.\n"
            "- Generate a concise, immersive description for the skill (under 500 chars), no labels, just the in-game flavor text.\n"
            "- Output format:\n"
            "Name: <New Skill Name>\n"
            "Description: <Skill Description>\n\n"
            "Do not include extra commentary, just produce the two lines as above. Use code to verify character count if needed."
        ),
        model="gpt-4o"#,
        #tools=[{"type": "code_interpreter"}]
    )
    print(f"Assistant Info:\n {assistant}\n")
    assistant_id = assistant.id
 #
    # Connect to the database
    conn = sqlite3.connect(db_file)
    c = conn.cursor()

    # Fetch skills with missing gpt_description
    c.execute("""
        SELECT skill_id, skill_name, skill_type, skill_category, element, effect, description
        FROM skills
        WHERE LOWER(TRIM(gpt_description)) = 'none'
    """)
    skills_to_describe = c.fetchall()

    # Build the dictionary of previously generated skill names
    previously_generated_names = {row[1] for row in skills_to_describe if row[1] and row[1].strip().lower() != "none"}

    total_skills = len(skills_to_describe)
    if total_skills == 0:
        print("No skills to describe. All skills already have descriptions or none exist.")
        return

    from tqdm import tqdm
    progress_bar = tqdm(total=total_skills, desc="Generating skill descriptions")

    for skill in skills_to_describe:
        skill_id, skill_name, skill_type, skill_category, element, effect, description = skill

        print(f"Processing skill ID: {skill_id}, Name: {skill_name}")

        try:
            # Create a thread for generating the description
            thread = client.beta.threads.create()

            # Updated prompt includes instructions to rename the skill and format output
            client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=(
                    f"Generate a new name and description for the following skill. Follow the format strictly:\n\n"
                    f"Name: <New Skill Name>\n"
                    f"Description: <In-Game Description>\n\n"
                    f"Constraints:\n"
                    f"- New Name: short (1-3 words), thematic (near-future cyberpunk tone), no numbers.\n"
                    f"- Do not use any of these names or similar names or words found in this list in the name you "
                    f"generate: {', '.join(previously_generated_names)}\n"
                    f"- Description: Under 500 chars, immersive, no labels, just flavor text. Pay attention to:\n\n"
                    f"--- the skill type, support/healing skills shouldn't read like attacks. Offensive skills\n"
                    f"--- shouldn't sound like healing skills, they should be attack-type descriptions.\n\n"
                    f"--- Absolutely do not use any name similar to or words found on th is list. Also do not use the word veil\n"
                    f"Details:\n"
                    f"Original Skill Name: {skill_name}\n"
                    f"Skill Type: {skill_type}\n"
                    f"Skill Category: {skill_category}\n"
                    f"Element: {element}\n"
                    f"Effect: {effect}\n"
                    f"Descriptors: {description}\n\n"
                    f"Do not include extra explanations. Just produce the two lines as per format."
                )
            )

            generated_text = None

            # Run the assistant
            with client.beta.threads.runs.stream(
                thread_id=thread.id,
                assistant_id=assistant_id
            ) as stream:
                for event in stream:
                    if hasattr(event, "data") and hasattr(event.data, "content"):
                        for block in event.data.content:
                            if block.type == "text":
                                # Capture the entire response at once
                                generated_text = block.text.value.strip()

            if not generated_text:
                raise Exception("No response generated by assistant")

            print(f"Raw generated text:\n{generated_text}\n")
            print(f"Off Limits Names: {previously_generated_names}")
            # Parse the generated text
            # Expecting format:
            # Name: NewName
            # Description: The in-game flavor text...
            lines = generated_text.split('\n')
            new_name = ""
            new_desc = ""
            for line in lines:
                line = line.strip()
                if line.lower().startswith("name:"):
                    new_name = line[len("Name:"):].strip()
                elif line.lower().startswith("description:"):
                    new_desc = line[len("Description:"):].strip()

            if not new_name or not new_desc:
                raise Exception("Failed to parse new name or description from response")

            # Update the skill name in the database
            c.execute(
                "UPDATE skills SET skill_name = ? WHERE skill_id = ?",
                (new_name, skill_id)
            )
            previously_generated_names.add(new_name)
            # Update the gpt_description field in the database
            c.execute(
                "UPDATE skills SET gpt_description = ? WHERE skill_id = ?",
                (new_desc, skill_id)
            )

            conn.commit()

            # Update the TreeView with the new name and description
            for item in tree.get_children():
                item_values = tree.item(item, "values")
                if int(item_values[0]) == skill_id:
                    item_values = list(item_values)
                    skill_name_index = tree["columns"].index("skill_name")
                    gpt_description_index = tree["columns"].index("gpt_description")
                    item_values[skill_name_index] = new_name
                    item_values[gpt_description_index] = new_desc
                    tree.item(item, values=item_values)
                    break

        except Exception as e:
            print(f"Failed to generate description for skill ID {skill_id}: {e}")

        progress_bar.update(1)

    progress_bar.close()
    conn.close()
    print("Skill descriptions and names generated and updated successfully.")


def generate_skill_descriptions_bak_working_12_12_24(api_key):
    db_file = 'temp_skills.db'  # Use temp_skills.db
    client = OpenAI(api_key=api_key)

    # Function to delete all existing assistants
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
        name="Skill Description Generator",
        instructions=(
            "You are an assistant generating skill descriptions for a MUD set in a city of stacked transit decks and rooftop markets. "
            "Your descriptions will be used as content the player sees in-game. "
            "Ensure that the description is immersive, concise, and under 500 characters. "
            "Use code to check the length of the description before returning it. "
            "Do not include any labels or exposition; just provide the description."
        ),
        model="gpt-4o",
        tools=[{"type": "code_interpreter"}]
    )
    print(f"Assistant Info:\n {assistant}\n")
    assistant_id = assistant.id

    # Connect to the database
    conn = sqlite3.connect(db_file)
    c = conn.cursor()

    # Fetch skills with missing descriptions
    c.execute("""
        SELECT skill_id, skill_name, skill_type, skill_category, element, effect, description
        FROM skills
        WHERE LOWER(TRIM(gpt_description)) = 'none'
    """)
    skills_to_describe = c.fetchall()

    total_skills = len(skills_to_describe)
    if total_skills == 0:
        print("No skills to describe. All skills already have descriptions or none exist.")
        return

    progress_bar = tqdm(total=total_skills, desc="Generating skill descriptions")

    for skill in skills_to_describe:
        skill_id, skill_name, skill_type, skill_category, element, effect, description = skill

        print(f"Processing skill ID: {skill_id}, Name: {skill_name}")

        try:
            # Create a thread for generating the description
            print(f"Creating thread for skill ID: {skill_id}")
            thread = client.beta.threads.create()

            print(f"Adding message to thread for skill ID: {skill_id}")
            client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=(
                    "Generate a description for the following skill using the provided details. Ensure that the "
                    "description is immersive, concise, and under 500 characters. Use code to check the length of the "
                    "description before returning it. Your output will be displayed directly to the player, so please do not "
                    "include any labels or exposition; just provide the description.\n\n"
                    f"Skill Name: {skill_name}\n"
                    f"Skill Type: {skill_type}\n"
                    f"Skill Category: {skill_category}\n"
                    f"Element: {element}\n"
                    f"Effect: {effect}\n"
                    f"Descriptors: {description}"
                )
            )

            print(f"Running assistant for skill ID: {skill_id}")
            generated_description = None

            # Run the assistant with Code Interpreter
            with client.beta.threads.runs.stream(
                thread_id=thread.id,
                assistant_id=assistant_id
            ) as stream:
                for event in stream:
                    if hasattr(event, "data") and hasattr(event.data, "content"):
                        for block in event.data.content:
                            if block.type == "text":
                                generated_description = block.text.value.strip()

            if not generated_description:
                raise Exception("No description generated")

            print(f"Generated description: {generated_description}")

            # Wrap the description with markers
            formatted_description = f"####\n{generated_description}\n****"

            # Update the database with the formatted description
            c.execute(
                "UPDATE skills SET gpt_description = ? WHERE skill_id = ?",
                (formatted_description, skill_id)
            )
            conn.commit()

            # Update the TreeView with the new description
            for item in tree.get_children():
                item_values = tree.item(item, "values")
                if int(item_values[0]) == skill_id:
                    # Update the gpt_description field in the TreeView
                    item_values = list(item_values)
                    gpt_description_index = tree["columns"].index("gpt_description")
                    item_values[gpt_description_index] = formatted_description
                    tree.item(item, values=item_values)
                    break

        except Exception as e:
            print(f"Failed to generate description for skill ID {skill_id}: {e}")

        progress_bar.update(1)

    progress_bar.close()
    conn.close()
    print("Skill descriptions generated and updated successfully.")


def setup_gui():
    global tree, skill_count_entry, root, current_db_file
    root = tk.Tk()
    root.title("Cyberpunk Skill Table Builder")
    current_db_file = 'temp_skills.db'
    # Bind the on_closing function to the window's close event
    root.protocol("WM_DELETE_WINDOW", on_closing)

    toolbar = tk.Frame(root)
    toolbar.pack(side=tk.TOP, fill=tk.X)

    open_button = tk.Button(toolbar, text="Open Skill Table", command=open_skill_table)
    open_button.pack(side=tk.LEFT, padx=2, pady=2)

    save_button = tk.Button(toolbar, text="Save Skill Table", command=save_skill_table)
    save_button.pack(side=tk.LEFT, padx=2, pady=2)

    clear_button = tk.Button(toolbar, text="Clear Table", command=clear_table)
    clear_button.pack(side=tk.LEFT, padx=2, pady=2)

    tk.Label(toolbar, text="Number of Skills:").pack(side=tk.LEFT, padx=2, pady=2)
    skill_count_entry = tk.Entry(toolbar, width=5)
    skill_count_entry.pack(side=tk.LEFT, padx=2, pady=2)
    skill_count_entry.insert(0, "100")  # Default value

    generate_button = tk.Button(toolbar, text="Generate Skills", command=generate_skill_table)
    generate_button.pack(side=tk.LEFT, padx=2, pady=2)

    gpt_button = tk.Button(toolbar, text="GPT Skill Descriptions",
                           command=lambda: generate_skill_descriptions(os.getenv('OPENAI_API_KEY')))

    gpt_button.pack(side=tk.LEFT, padx=2, pady=2)

    # Updated column list to include 'AoE'
    columns = [
        "skill_id", "skill_name", "skill_type", "skill_category", "element", "mp_cost",
        "power", "accuracy", "cooldown", "effect", "description", "gpt_description", "level_requirement", "AoE"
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

    # Adjust column width for readability
    for col in columns:
        tree.column(col, width=100)

    tree.bind("<Double-1>", edit_cell)

    root.mainloop()
def on_closing():
    clear_table()
    print("Application exited cleanly.")
    root.destroy()


if __name__ == "__main__":
    try:
        setup_gui()
    except KeyboardInterrupt:
        clear_table()
        print("Application exited cleanly.")
