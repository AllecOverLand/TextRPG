import pygame
import json
import random
import tkinter as tk
from tkinter import simpledialog, filedialog, messagebox
import sqlite3
import os
import openai
from dotenv import load_dotenv
from tqdm import tqdm  # For the progress bar
import shutil
import openai
from openai import OpenAI
import time

# Initialize Pygame
pygame.init()

# Load environment variables from .env file
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
openai.api_key = api_key
user_file_path = ""
# Define constants
WINDOW_SIZE = 800
GRID_SIZE = 80
CELL_SIZE = 10
GRID_WIDTH = GRID_SIZE * CELL_SIZE
GRID_HEIGHT = GRID_SIZE * CELL_SIZE
SCROLL_BAR_WIDTH = 20
SCROLL_AREA_HEIGHT = WINDOW_SIZE

WINDOW = pygame.display.set_mode((WINDOW_SIZE + SCROLL_BAR_WIDTH, WINDOW_SIZE + 100), pygame.RESIZABLE)
pygame.display.set_caption("Map Builder")

# Create separate surfaces for grid and tools
grid_surface = pygame.Surface((GRID_WIDTH, GRID_HEIGHT))
tools_surface = pygame.Surface((WINDOW_SIZE, 100))


# Define colors
COLOR_EMPTY = (255, 255, 255)
COLOR_PATH = (0, 0, 0)
COLOR_INDOOR = (128, 0, 128)
COLOR_OUTDOOR = (0, 255, 0)
COLOR_BUTTON = (200, 200, 200)
COLOR_TEXT = (0, 0, 0)
COLOR_SELECTED = (150, 150, 150)
COLOR_INDICATOR = (255, 0, 0)
COLOR_SCROLL_BAR = (180, 180, 180)
COLOR_SCROLL_BAR_BG = (220, 220, 220)
COLOR_START = (0, 0, 255)
COLOR_FINISH = (255, 255, 0)

# Define fonts
FONT = pygame.font.SysFont('Arial', 20)

# Define button positions
BUTTONS = {
    "Path": pygame.Rect(10, WINDOW_SIZE + 10, 100, 30),
    "Indoor": pygame.Rect(120, WINDOW_SIZE + 10, 100, 30),
    "Save": pygame.Rect(230, WINDOW_SIZE + 10, 100, 30),
    "Clear": pygame.Rect(340, WINDOW_SIZE + 10, 100, 30),
    "Zoom": pygame.Rect(10, WINDOW_SIZE + 50, 100, 30),
    "Outdoor": pygame.Rect(120, WINDOW_SIZE + 50, 100, 30),
    "Load": pygame.Rect(230, WINDOW_SIZE + 50, 100, 30),
    "Generate": pygame.Rect(340, WINDOW_SIZE + 50, 100, 30),
    "Player Start": pygame.Rect(450, WINDOW_SIZE + 10, 100, 30),
    "Level End": pygame.Rect(450, WINDOW_SIZE + 50, 100, 30),
    "Populate": pygame.Rect(560, WINDOW_SIZE + 10, 100, 30),
    "Fill Spaces": pygame.Rect(560, WINDOW_SIZE + 50, 100, 30),
    "Generate NPCs": pygame.Rect(670, WINDOW_SIZE + 10, 100, 30),
    "Generate Descriptions": pygame.Rect(670, WINDOW_SIZE + 50, 100, 30),
    "Gen Paths": pygame.Rect(780, WINDOW_SIZE + 10, 100, 30),
    "Clear GPT": pygame.Rect(890, WINDOW_SIZE + 10, 100, 30),
}
BUTTONS.update({
    "Rename Rooms": pygame.Rect(890, WINDOW_SIZE + 50, 100, 30),
})

# Button labels
BUTTON_LABELS = {
    "Path": "Path",
    "Indoor": "Indoor",
    "Save": "Save",
    "Clear": "Clear",
    "Zoom": "Zoom",
    "Outdoor": "Outdoor",
    "Load": "Load",
    "Generate": "Generate",
    "Player Start": "Player Start",
    "Level End": "Level End",
    "Populate": "Pop. Cells",
    "Fill Spaces": "Fill Items",
    "Generate NPCs": "Gen NPCs",
    "Generate Descriptions": "Cell Desc",
    "Gen Paths": "Gen Paths",
    "Clear GPT": "Clr GPT",
}

BUTTON_LABELS.update({
    "Rename Rooms": "Rename Rooms",
})
# Define type limits
INDOOR_TYPE_LIMITS = {
    "family home": 13,
    "business office": 13,
    "library": 2,
    "restaurant": 12,
    "warehouse": 12,
    "store": 14
}

OUTDOOR_TYPE_LIMITS = {
    "garden": 13,
    "forest": 13,
    "field": 13,
    "park": 12,
    "street": 12
}

# Initialize grid and game map
grid = [['empty' for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
game_map = {}

def clear_gpt_map_descriptions():
    """
    Iterates over all cells in game_map and clears the
    gpt_space_description and gpt_cell_description fields.
    """
    for key, cell in game_map.items():
        # Only clear if the cell isn't empty, or if you prefer, you can clear all
        if cell.get("type") != "empty":
            cell["gpt_space_description"] = ""
            cell["gpt_cell_description"] = ""
    print("All GPT-based descriptions have been cleared.")

def rename_gpt_room_names(api_key):
    """
    Regenerate room names for all non-empty cells without modifying existing cell descriptions.
    """
    global user_file_path

    # Ensure the map is saved before renaming rooms
    if not user_file_path:
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("Info", "Please save the map before renaming room names.")
        filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        root.destroy()
        if filename:
            save_map(filename)
        else:
            print("User canceled saving. Cannot proceed with renaming rooms.")
            return

    from openai import OpenAI
    client = OpenAI(api_key=api_key)

    cells_to_rename = [
        (key, cell) for key, cell in game_map.items()
        if cell.get("type") != "empty"
    ]

    if not cells_to_rename:
        print("No rooms to rename. Map is empty or all cells are type=empty.")
        return

    total_cells = len(cells_to_rename)
    print(f"Total rooms to rename: {total_cells}")
    progress_bar = tqdm(total=total_cells, desc="Renaming Rooms")

    for key, cell in cells_to_rename:
        x, y = map(int, key.split(","))
        cell_type = cell.get("type", "Unknown")

        try:
            gpt_space = cell.get("gpt_space_description", "")
            gpt_cell = cell.get("gpt_cell_description", "")

            prompt_name = (
                f"Generate a short, descriptive ROOM NAME for this location.\n"
                f"Theme: a vertical cyberpunk city powered by aging fusion grids.\n"
                f"Keep it under 50 characters.\n\n"
                f"Cell Type: {cell_type}\n"
                f"Coordinates: ({x},{y})\n\n"
                f"Here is the final GPT space description:\n{gpt_space}\n\n"
                f"And here is the final GPT cell description:\n{gpt_cell}\n\n"
                f"Use these to inspire a room name, no placeholders like 'library 1'."
            )
            response_name = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an assistant generating short, descriptive room names "
                            "for a cyberpunk MUD game set in a vertical city."
                        )
                    },
                    {"role": "user", "content": prompt_name}
                ]
            )
            new_room_name = response_name.choices[0].message.content.strip()
            cell["room_name"] = new_room_name or "Unmapped Sector"

            # Save progress after each cell
            save_map(user_file_path, manual_save=0)

        except Exception as e:
            print(f"Error renaming room for cell {key}: {e}")

        progress_bar.update(1)

    progress_bar.close()
    print("Room names renamed successfully.")
    messagebox.showinfo(
        "Rename Rooms",
        "Room names have been renamed successfully without modifying descriptions."
    )


def create_game_item_table(db_file):
    # Ensure the directory exists
    item_dbs_dir = os.path.dirname(db_file)
    if not os.path.exists(item_dbs_dir):
        os.makedirs(item_dbs_dir)
        print(f"Directory '{item_dbs_dir}' created.")

    conn = sqlite3.connect(db_file)
    try:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS game_item_table (
                        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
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
        print(f"Game item table '{db_file}' created successfully.")
    except sqlite3.Error as e:
        print(f"Error creating game item table: {e}")
    finally:
        conn.close()

def insert_unique_item(conn, item_data):
    try:
        c = conn.cursor()
        c.execute('''
            INSERT INTO game_item_table (
                item_type, cell_discovered, current_location, 
                can_be_inventoried, can_be_held, can_be_moved, key_item, 
                item_description, gpt_rewrite, users_inventory, 
                HP_affect, MP_affect, Status_Cure, 
                Attack_PWR, Attack_DEF, Magic_PWR, Magic_Def, 
                Store_Value, INV_Limit, category
            ) VALUES (
                :item_type, :cell_discovered, :current_location, 
                :can_be_inventoried, :can_be_held, :can_be_moved, :key_item, 
                :item_description, :gpt_rewrite, :users_inventory, 
                :HP_affect, :MP_affect, :Status_Cure, 
                :Attack_PWR, :Attack_DEF, :Magic_PWR, :Magic_Def, 
                :Store_Value, :INV_Limit, :category
            )''', item_data)
        conn.commit()
        print(f"Item inserted with ID {c.lastrowid}")
        return c.lastrowid  # Return the ID of the inserted item
    except sqlite3.Error as e:
        print(f"Error inserting unique item: {e}")
        return None

def initialize_game_map():
    global game_map, general_map_data
    game_map = {}
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            game_map[f"{x},{y}"] = {
                "type": "empty",
                "items": [],
                "npcs": [],
                "players": [],
                "space_description": "An empty space.",
                "cell_description": "",
                "adjacent_rooms": [],
                "start_finish": "none",
                "room_name": "empty",
                "cell_id": f"{x},{y}"
            }
    general_map_data = {
        "start_point": None,
        "finish_point": None,
        "game_item_db_file": 'item_db/game_map_game_item_table.db',  # Working item DB
        "npc_db_file": 'npc_dbs/game_map_npc_table.db',               # Working NPC DB
        "saved_game_item_db_file": None,  # Map-specific item DB (will be set when saved)
        "saved_npc_db_file": None         # Map-specific NPC DB (will be set when saved)
    }

    # Create the default working NPC DB file
    npc_db_file = general_map_data["npc_db_file"]
    npc_db_dir = os.path.dirname(npc_db_file)
    os.makedirs(npc_db_dir, exist_ok=True)
    if os.path.exists(npc_db_file):
        os.remove(npc_db_file)
        print(f"{npc_db_file} deleted.")
    create_npc_table(npc_db_file)

    # Create the default working game item DB file
    game_item_db_file = general_map_data["game_item_db_file"]
    item_db_dir = os.path.dirname(game_item_db_file)
    os.makedirs(item_db_dir, exist_ok=True)
    if os.path.exists(game_item_db_file):
        os.remove(game_item_db_file)
        print(f"{game_item_db_file} deleted.")
    create_game_item_table(game_item_db_file)

    # Save the initial map without altering the working DB paths
    save_map('map_files/game_map.json')


# Set default selection
selected_type = "Path"
start_pos = None
zoom_level = 1
zoom_rect = (0, 0, GRID_SIZE - 1, GRID_SIZE - 1)
is_zooming = False
indicator_pos = None
placing_start = False
placing_finish = False

# Scroll offsets
scroll_x = 0
scroll_y = 0

# Create a surface for the grid
grid_surface = pygame.Surface((GRID_WIDTH, GRID_HEIGHT))

def handle_window_resize():
    """Handle window resize events to dynamically adjust grid size."""
    global WINDOW, WINDOW_SIZE
    WINDOW_SIZE = pygame.display.get_window_size()[0]  # Adjust to new window size
    draw_grid()
    draw_scroll_bars()
def draw_grid_surface():
    """Draw the entire grid on the grid_surface."""
    grid_surface.fill(COLOR_EMPTY)
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            color = COLOR_EMPTY
            if grid[x][y] == 'path':
                color = COLOR_PATH
            elif grid[x][y] == 'indoor':
                color = COLOR_INDOOR
            elif grid[x][y] == 'outdoor':
                color = COLOR_OUTDOOR
            if game_map[f"{x},{y}"]["start_finish"] == "start":
                color = COLOR_START
            elif game_map[f"{x},{y}"]["start_finish"] == "finish":
                color = COLOR_FINISH

            # Draw the cell on the grid_surface
            pygame.draw.rect(grid_surface, color, (
                x * CELL_SIZE,
                y * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE
            ))
            # Draw grid lines
            pygame.draw.rect(grid_surface, COLOR_TEXT, (
                x * CELL_SIZE,
                y * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE
            ), 1)


def draw_tools_surface():
    """Draw the toolbox below the grid."""
    tools_surface.fill(COLOR_EMPTY)
    for name, rect in BUTTONS.items():
        color = COLOR_SELECTED if name.lower() == selected_type.lower() else COLOR_BUTTON
        pygame.draw.rect(tools_surface, color, rect)
        text_surface = FONT.render(BUTTON_LABELS[name], True, COLOR_TEXT)
        tools_surface.blit(text_surface, (rect.x + 10, rect.y + 5))

    # Blit the tool surface to the main window
    WINDOW.blit(tools_surface, (0, GRID_HEIGHT))

def draw_grid():
    grid_surface.fill(COLOR_EMPTY)
    zoomed_cell_size = CELL_SIZE * zoom_level
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if not (zoom_rect[0] <= x <= zoom_rect[2] and zoom_rect[1] <= y <= zoom_rect[3]):
                continue
            color = COLOR_EMPTY
            if grid[x][y] == 'path':
                color = COLOR_PATH
            elif grid[x][y] == 'indoor':
                color = COLOR_INDOOR
            elif grid[x][y] == 'outdoor':
                color = COLOR_OUTDOOR
            if game_map[f"{x},{y}"]["start_finish"] == "start":
                color = COLOR_START
            elif game_map[f"{x},{y}"]["start_finish"] == "finish":
                color = COLOR_FINISH
            pygame.draw.rect(grid_surface, color, (
            (x - zoom_rect[0]) * zoomed_cell_size, (y - zoom_rect[1]) * zoomed_cell_size, zoomed_cell_size,
            zoomed_cell_size))
            pygame.draw.rect(grid_surface, COLOR_TEXT, (
            (x - zoom_rect[0]) * zoomed_cell_size, (y - zoom_rect[1]) * zoomed_cell_size, zoomed_cell_size,
            zoomed_cell_size), 1)

def draw_scroll_bars():
    """Draw functional scrollbars for the grid."""
    window_width, window_height = WINDOW.get_size()

    # Horizontal scrollbar
    pygame.draw.rect(tools_surface, COLOR_SCROLL_BAR_BG, (0, window_height - 20, WINDOW_SIZE, 20))
    horizontal_bar_width = WINDOW_SIZE / GRID_SIZE
    pygame.draw.rect(tools_surface, COLOR_SCROLL_BAR, (
        scroll_x * horizontal_bar_width,
        window_height - 20,
        horizontal_bar_width,
        20
    ))

    # Vertical scrollbar
    pygame.draw.rect(tools_surface, COLOR_SCROLL_BAR_BG, (WINDOW_SIZE - 20, 0, 20, WINDOW_SIZE - 100))
    vertical_bar_height = (WINDOW_SIZE - 100) / GRID_SIZE
    pygame.draw.rect(tools_surface, COLOR_SCROLL_BAR, (
        WINDOW_SIZE - 20,
        scroll_y * vertical_bar_height,
        20,
        vertical_bar_height
    ))


def draw_buttons():
    for name, rect in BUTTONS.items():
        color = COLOR_SELECTED if name.lower() == selected_type.lower() else COLOR_BUTTON
        pygame.draw.rect(WINDOW, color, rect)
        text_surface = FONT.render(BUTTON_LABELS[name], True, COLOR_TEXT)
        WINDOW.blit(text_surface, (rect.x + 10, rect.y + 5))

def draw_indicator():
    if not start_pos or not indicator_pos:
        return
    start_x, start_y = start_pos
    end_x, end_y = indicator_pos
    zoomed_cell_size = CELL_SIZE * zoom_level

    if selected_type == "Path":
        for pos in get_line_positions(start_x, start_y, end_x, end_y):
            pygame.draw.rect(grid_surface, COLOR_INDICATOR, (
            (pos[0] - zoom_rect[0]) * zoomed_cell_size, (pos[1] - zoom_rect[1]) * zoomed_cell_size, zoomed_cell_size,
            zoomed_cell_size), 3)
    elif selected_type in ["Indoor", "Outdoor", "Zoom"]:
        x1, y1 = min(start_x, end_x), min(start_y, end_y)
        x2, y2 = max(start_x, end_x), max(start_y, end_y)
        pygame.draw.rect(grid_surface, COLOR_INDICATOR, (
        (x1 - zoom_rect[0]) * zoomed_cell_size, (y1 - zoom_rect[1]) * zoomed_cell_size,
        (x2 - x1 + 1) * zoomed_cell_size, (y2 - y1 + 1) * zoomed_cell_size), 3)


def save_map(filename, manual_save=1):
    global general_map_data, user_file_path

    user_file_path = filename  # Update the global path
    map_name = os.path.splitext(os.path.basename(filename))[0]
    saved_game_item_db_file = f'item_db/{map_name}_game_item_table.db'
    saved_npc_db_file = f'npc_dbs/{map_name}_npc_table.db'

    # Update general_map_data with saved filenames
    general_map_data["saved_game_item_db_file"] = saved_game_item_db_file
    general_map_data["saved_npc_db_file"] = saved_npc_db_file

    data = {
        "game_map": game_map,
        "general_map_data": general_map_data
    }

    # Ensure the 'map_files' directory exists
    map_dir = os.path.dirname(filename)
    if map_dir and not os.path.exists(map_dir):
        os.makedirs(map_dir)
        print(f"Directory '{map_dir}' created.")

    # Save the map file
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)


    # If manual_save is 1, also update the item and NPC databases
    if manual_save == 1:
        print(f"Map saved to '{filename}'.")
        # Ensure the directories for DB files exist
        os.makedirs(os.path.dirname(saved_game_item_db_file), exist_ok=True)
        os.makedirs(os.path.dirname(saved_npc_db_file), exist_ok=True)

        # Copy current working item DB to map-specific item DB
        working_game_item_db_file = general_map_data.get("game_item_db_file")
        if os.path.exists(working_game_item_db_file):
            if os.path.abspath(working_game_item_db_file) != os.path.abspath(saved_game_item_db_file):
                shutil.copy(working_game_item_db_file, saved_game_item_db_file)
                print(f"Item DB copied from '{working_game_item_db_file}' to '{saved_game_item_db_file}'")
        else:
            print(f"Error: '{working_game_item_db_file}' does not exist. Cannot copy item DB.")

        # Copy current working NPC DB to map-specific NPC DB
        working_npc_db_file = general_map_data.get("npc_db_file")
        if os.path.exists(working_npc_db_file):
            if os.path.abspath(working_npc_db_file) != os.path.abspath(saved_npc_db_file):
                shutil.copy(working_npc_db_file, saved_npc_db_file)
                print(f"NPC DB copied from '{working_npc_db_file}' to '{saved_npc_db_file}'")
        else:
            print(f"Error: '{working_npc_db_file}' does not exist. Cannot copy NPC DB.")




def load_map(filename):
    """
    Loads the map from JSON. If a cell is type=indoor/outdoor/path but lacks 'space_type',
    we parse from 'space_description' if possible, else fallback to 'unknown' or 'path'.
    """
    global grid, game_map, general_map_data, user_file_path

    user_file_path = filename
    with open(filename, 'r') as f:
        data = json.load(f)
    game_map = data["game_map"]
    saved_general_map_data = data.get("general_map_data", {})

    # Update general_map_data
    general_map_data["saved_game_item_db_file"] = saved_general_map_data.get("saved_game_item_db_file")
    general_map_data["saved_npc_db_file"] = saved_general_map_data.get("saved_npc_db_file")

    # Keep working DB as is
    general_map_data["game_item_db_file"] = 'item_db/game_map_game_item_table.db'
    general_map_data["npc_db_file"] = 'npc_dbs/game_map_npc_table.db'

    saved_game_item_db_file = general_map_data["saved_game_item_db_file"]
    saved_npc_db_file = general_map_data["saved_npc_db_file"]

    # Copy item DB
    if saved_game_item_db_file and os.path.exists(saved_game_item_db_file):
        working_game_item_db_file = general_map_data["game_item_db_file"]
        shutil.copy(saved_game_item_db_file, working_game_item_db_file)
        print(f"Item DB copied from '{saved_game_item_db_file}' to '{working_game_item_db_file}'")
    else:
        print(f"Error: Game item DB '{saved_game_item_db_file}' not found.")

    # Copy NPC DB
    if saved_npc_db_file and os.path.exists(saved_npc_db_file):
        working_npc_db_file = general_map_data["npc_db_file"]
        shutil.copy(saved_npc_db_file, working_npc_db_file)
        print(f"NPC DB copied from '{saved_npc_db_file}' to '{working_npc_db_file}'")
    else:
        print(f"Error: NPC DB '{saved_npc_db_file}' not found.")

    # Now, fix up the loaded map so every path/indoor/outdoor cell has a space_type
    for key, value in game_map.items():
        x, y = map(int, key.split(','))
        grid[x][y] = value['type']  # update the in-memory grid

        ctype = value.get("type", "empty")
        if ctype in ["path", "indoor", "outdoor"]:
            # If 'space_type' missing, let's attempt to parse from space_description
            if "space_type" not in value:
                # Attempt to parse something from 'space_description'
                desc = value.get("space_description", "")
                if ctype == "path":
                    # Easiest path: set "path"
                    value["space_type"] = "path"
                else:
                    # indoor or outdoor
                    # Attempt naive parse: if desc starts like "A family home with ...", we capture "family home"
                    parsed = parse_space_type_from_description(desc)
                    if parsed:
                        value["space_type"] = parsed
                    else:
                        value["space_type"] = "unknown"

    print(f"Map loaded from '{filename}'")


def parse_space_type_from_description(space_desc):
    """
    Very naive parser: if space_desc starts with "A XXX " or "A XXX.", we grab 'XXX' as space_type.
    E.g. "A family home with a bedroom." -> returns 'family home'
    Otherwise returns None.
    """
    desc = space_desc.strip().lower()
    # e.g. "A family home with a bedroom."
    if desc.startswith("a "):
        # Remove "A "
        remainder = desc[2:].strip()
        # remainder might be "family home with a bedroom."
        # We'll capture up until we hit space or punctuation
        # Let's just read words until we hit ' with ' or '.' or something
        # A quick approach: keep reading until we see " with " or the end of first sentence
        stop_tokens = [" with ", ". ", ", ", " the ", "\n"]
        # Start building
        space_type_candidate = remainder
        for token in stop_tokens:
            idx = space_type_candidate.find(token)
            if idx != -1:
                space_type_candidate = space_type_candidate[:idx]
        # e.g. "family home"
        space_type_candidate = space_type_candidate.strip()
        # If it's not empty, return it
        return space_type_candidate if space_type_candidate else None
    return None




def clear_map():
    global grid
    grid = [['empty' for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    initialize_game_map()
    print("Map cleared")

def handle_scroll(event):
    """Handle scrolling input to navigate the grid."""
    global scroll_x, scroll_y
    if event.type == pygame.KEYDOWN:
        if event.key == pygame.K_w:  # Scroll up
            scroll_y = max(0, scroll_y - 1)
        elif event.key == pygame.K_s:  # Scroll down
            scroll_y = min(GRID_SIZE - (WINDOW_SIZE // CELL_SIZE), scroll_y + 1)
        elif event.key == pygame.K_a:  # Scroll left
            scroll_x = max(0, scroll_x - 1)
        elif event.key == pygame.K_d:  # Scroll right
            scroll_x = min(GRID_SIZE - (WINDOW_SIZE // CELL_SIZE), scroll_x + 1)



def handle_click(x, y, start_pos=None):
    global selected_type, is_zooming, placing_start, placing_finish, general_map_data
    for name, rect in BUTTONS.items():
        if rect.collidepoint(x, y):
            if name == "Gen Paths":
                generate_paths()
            elif name in ["Path", "Indoor", "Outdoor", "Zoom"]:
                selected_type = name
                print(f"Selected tool: {selected_type}")
                is_zooming = False
                placing_start = False
                placing_finish = False
            elif name == "Save":
                root = tk.Tk()
                root.withdraw()
                filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
                root.destroy()
                if filename:
                    save_map(filename)
            elif name == "Load":
                root = tk.Tk()
                root.withdraw()
                filename = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
                root.destroy()
                if filename:
                    load_map(filename)
            elif name == "Clear":
                clear_map()
            elif name == "Generate":
                generate_map()
            elif name == "Populate":
                populate_spaces()
            elif name == "Fill Spaces":
                fill_spaces_with_items()
            elif name == "Generate NPCs":
                # Get the current map filename from the general_map_data
                map_filename = general_map_data.get("game_item_db_file")
                if map_filename:
                    map_filename = map_filename.replace('_game_item_table.db', '.json')
                    generate_npcs_for_map()
                else:
                    print("Error: Map filename not found. Please save the map first.")
            elif name == "Clear GPT":
                clear_gpt_map_descriptions()
                if user_file_path:
                    save_map(user_file_path)
                else:
                    print("No file path set yet. Descriptions cleared, but map not saved.")

            elif name == "Generate Descriptions":
                generate_gpt_map_descriptions(api_key)
            elif name == "Rename Rooms":
                    rename_gpt_room_names(api_key)
            elif name == "Player Start":
                placing_start = not placing_start
                placing_finish = False
            elif name == "Level End":
                placing_finish = not placing_finish
                placing_start = False
            return True  # Indicate that a button was clicked
    return False  # No button was clicked

def edit_cell_data(x, y):
    global game_map
    key = f"{x},{y}"
    if key not in game_map:
        messagebox.showinfo("Info", "This cell is empty and has no data to edit.")
        return

    cell_data = game_map[key]
    root = tk.Tk()
    root.title("Edit Cell Data")

    # Room Name
    tk.Label(root, text="Room Name:").grid(row=0, column=0)
    room_name_var = tk.StringVar(value=cell_data.get("room_name", ""))
    tk.Entry(root, textvariable=room_name_var).grid(row=0, column=1)

    # Coordinates
    tk.Label(root, text=f"Coordinates: {x},{y}").grid(row=1, column=0, columnspan=2)

    # Type
    tk.Label(root, text="Type:").grid(row=2, column=0)
    type_var = tk.StringVar(value=cell_data["type"])
    tk.Entry(root, textvariable=type_var).grid(row=2, column=1)

    # Space Description
    tk.Label(root, text="Space Description:").grid(row=3, column=0)
    space_desc_text = tk.Text(root, wrap=tk.WORD, height=5, width=40)
    space_desc_text.insert(tk.END, cell_data["space_description"])
    space_desc_text.grid(row=3, column=1)
    space_desc_scroll = tk.Scrollbar(root, command=space_desc_text.yview)
    space_desc_scroll.grid(row=3, column=2, sticky='ns')
    space_desc_text.config(yscrollcommand=space_desc_scroll.set)

    # **Add GPT Space Description**
    tk.Label(root, text="GPT Space Description:").grid(row=4, column=0)
    gpt_space_desc_text = tk.Text(root, wrap=tk.WORD, height=5, width=40)
    gpt_space_desc_text.insert(tk.END, cell_data.get("gpt_space_description", ""))
    gpt_space_desc_text.grid(row=4, column=1)
    gpt_space_desc_scroll = tk.Scrollbar(root, command=gpt_space_desc_text.yview)
    gpt_space_desc_scroll.grid(row=4, column=2, sticky='ns')
    gpt_space_desc_text.config(yscrollcommand=gpt_space_desc_scroll.set)

    # Cell Description
    tk.Label(root, text="Cell Description:").grid(row=5, column=0)
    cell_desc_text = tk.Text(root, wrap=tk.WORD, height=5, width=40)
    cell_desc_text.insert(tk.END, cell_data["cell_description"])
    cell_desc_text.grid(row=5, column=1)
    cell_desc_scroll = tk.Scrollbar(root, command=cell_desc_text.yview)
    cell_desc_scroll.grid(row=5, column=2, sticky='ns')
    cell_desc_text.config(yscrollcommand=cell_desc_scroll.set)

    # **Add GPT Cell Description**
    tk.Label(root, text="GPT Cell Description:").grid(row=6, column=0)
    gpt_cell_desc_text = tk.Text(root, wrap=tk.WORD, height=5, width=40)
    gpt_cell_desc_text.insert(tk.END, cell_data.get("gpt_cell_description", ""))
    gpt_cell_desc_text.grid(row=6, column=1)
    gpt_cell_desc_scroll = tk.Scrollbar(root, command=gpt_cell_desc_text.yview)
    gpt_cell_desc_scroll.grid(row=6, column=2, sticky='ns')
    gpt_cell_desc_text.config(yscrollcommand=gpt_cell_desc_scroll.set)

    # Adjust the row indices for the subsequent widgets accordingly
    # Items
    tk.Label(root, text="Items:").grid(row=7, column=0)
    items_listbox = tk.Listbox(root, selectmode=tk.SINGLE, width=50)
    for item in cell_data["items"]:
        items_listbox.insert(tk.END, item)
    items_listbox.grid(row=7, column=1)

    view_button = tk.Button(root, text="View", command=lambda: view_item_details(items_listbox.get(tk.ACTIVE)))
    view_button.grid(row=7, column=2)

    add_button = tk.Button(root, text="Add", command=lambda: add_item_to_cell(key, root, items_listbox))
    add_button.grid(row=8, column=2)

    # NPCs
    tk.Label(root, text="NPCs:").grid(row=8, column=0)
    npcs_var = tk.StringVar(value=", ".join(cell_data["npcs"]))
    tk.Entry(root, textvariable=npcs_var).grid(row=8, column=1)

    # Players
    tk.Label(root, text="Players:").grid(row=9, column=0)
    players_var = tk.StringVar(value=", ".join(cell_data["players"]))
    tk.Entry(root, textvariable=players_var).grid(row=9, column=1)

    # Adjacent Cells
    tk.Label(root, text="Adjacent Cells:").grid(row=10, column=0)
    tk.Label(root, text=", ".join(cell_data["adjacent_rooms"])).grid(row=10, column=1)

    # Start/Finish
    tk.Label(root, text="Start/Finish:").grid(row=11, column=0)
    start_finish_var = tk.StringVar(value=cell_data["start_finish"])
    tk.Entry(root, textvariable=start_finish_var, state='readonly').grid(row=11, column=1)

    def save_changes():
        cell_data["room_name"] = room_name_var.get()
        cell_data["type"] = type_var.get()
        cell_data["space_description"] = space_desc_text.get("1.0", tk.END).strip()
        cell_data["gpt_space_description"] = gpt_space_desc_text.get("1.0", tk.END).strip()
        cell_data["cell_description"] = cell_desc_text.get("1.0", tk.END).strip()
        cell_data["gpt_cell_description"] = gpt_cell_desc_text.get("1.0", tk.END).strip()
        cell_data["items"] = [items_listbox.get(i) for i in range(items_listbox.size())]
        cell_data["npcs"] = [npc.strip() for npc in npcs_var.get().split(",")]
        cell_data["players"] = [player.strip() for player in players_var.get().split(",")]
        game_map[key] = cell_data
        root.destroy()

    tk.Button(root, text="Save", command=save_changes).grid(row=12, column=0, columnspan=2)
    root.mainloop()


import heapq
import random
def group_spaces_by_room_name():
    """Group cells by their room_name into spaces."""
    spaces = {}
    for key, cell in game_map.items():
        room_name = cell.get("room_name", None)
        if room_name:
            if room_name not in spaces:
                spaces[room_name] = []
            x, y = map(int, key.split(","))
            spaces[room_name].append((x, y))
    return spaces

def generate_paths():
    def is_within_bounds(x, y):
        """Check if a cell is within grid boundaries."""
        return 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE

    def is_valid_path_cell(x, y):
        """Check if a cell is valid for path placement."""
        key = f"{x},{y}"
        return (
            is_within_bounds(x, y)
            and game_map[key]["type"] == "empty"
            and key not in invalid_path_cells
        )

    def count_path_neighbors(x, y):
        """Count how many neighboring cells are already paths."""
        neighbors = [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
        return sum(
            1 for nx, ny in neighbors if is_within_bounds(nx, ny) and grid[nx][ny] == "path"
        )

    def get_doorway_candidates(cells):
        """Get empty boundary cells adjacent to the space."""
        candidates = []
        for x, y in cells:
            neighbors = [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
            for nx, ny in neighbors:
                if is_within_bounds(nx, ny) and game_map[f"{nx},{ny}"]["type"] == "empty":
                    candidates.append((nx, ny))
        return list(set(candidates))

    def designate_doorways(candidates):
        """Choose two doorways as far apart as possible."""
        if len(candidates) < 2:
            return candidates
        first_door = random.choice(candidates)
        second_door = max(candidates, key=lambda c: abs(c[0] - first_door[0]) + abs(c[1] - first_door[1]))
        return [first_door, second_door]

    def a_star(start, goal):
        """A* algorithm to find the shortest path between two points."""
        open_set = [start]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: heuristic(start, goal)}

        while open_set:
            current = min(open_set, key=lambda x: f_score.get(x, float("inf")))
            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            open_set.remove(current)
            neighbors = [(current[0] - 1, current[1]), (current[0] + 1, current[1]),
                         (current[0], current[1] - 1), (current[0], current[1] + 1)]
            for neighbor in neighbors:
                if (
                    not is_within_bounds(*neighbor)
                    or not is_valid_path_cell(*neighbor)
                ):
                    continue

                tentative_g_score = g_score[current] + 1
                if tentative_g_score < g_score.get(neighbor, float("inf")):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                    if neighbor not in open_set:
                        open_set.append(neighbor)

        return None

    def heuristic(a, b):
        """Manhattan distance heuristic."""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    # Step 1: Group spaces and assign numbers
    spaces = group_spaces_by_room_name()
    if not spaces:
        print("No spaces found to connect.")
        return

    # Ensure `spaces` is a dictionary of tuples (x, y)
    spaces = {room_name: [cell if isinstance(cell, tuple) else tuple(map(int, cell.split(","))) for cell in cells]
              for room_name, cells in spaces.items()}
    numbered_spaces = {name: index + 1 for index, name in enumerate(spaces.keys())}
    print("Spaces identified and numbered:", numbered_spaces)

    # Step 2: Designate doorways for each space
    space_doorways = {}
    for room_name, cells in spaces.items():
        doorway_candidates = get_doorway_candidates(cells)
        doorways = designate_doorways(doorway_candidates)
        space_doorways[room_name] = doorways
        print(f"Space {numbered_spaces[room_name]} doorways: {doorways}")

    # Step 3: Track invalid path cells and prevent adjacency issues
    invalid_path_cells = {}

    def mark_invalid_cells(path):
        """Mark path cells and their neighbors as invalid."""
        for x, y in path:
            key = f"{x},{y}"
            invalid_path_cells[key] = True
            # Mark neighbors as invalid
            neighbors = [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
            for nx, ny in neighbors:
                if is_within_bounds(nx, ny):
                    n_key = f"{nx},{ny}"
                    invalid_path_cells[n_key] = True

    # Step 4: Build paths step-by-step
    visited_spaces = []
    remaining_spaces = list(numbered_spaces.keys())  # Spaces that need connections

    # Start with the space containing the start point
    current_space = remaining_spaces.pop(0)
    visited_spaces.append(current_space)

    while remaining_spaces:
        # Find the closest unvisited space
        current_doorways = space_doorways[current_space]
        next_space = min(
            remaining_spaces,
            key=lambda space: heuristic(
                current_doorways[1],  # Remaining door of the current space
                space_doorways[space][0]  # Closest door of the next space
            ),
        )

        # Build a path between the remaining door of the current space and the closest door of the next space
        start_point = current_doorways[1]  # Use the remaining door
        end_point = space_doorways[next_space][0]  # Use the first door of the next space

        path = a_star(start_point, end_point)
        if path:
            for px, py in path:
                key = f"{px},{py}"
                game_map[key]["type"] = "path"
                grid[px][py] = "path"
            # Mark the cells in this path and their neighbors as invalid
            mark_invalid_cells(path)
            print(f"Path built: {start_point} -> {end_point}")
        else:
            print(f"Failed to build path: {start_point} -> {end_point}")

        # Mark the next space as visited and move to it
        visited_spaces.append(next_space)
        remaining_spaces.remove(next_space)
        current_space = next_space

    print("Path generation complete.")




status_effects = ["poison", "burn", "freeze", "paralyze", "sleep", "confuse"]

def generate_item_attributes(item_type, category, conn):
    attributes = {
        "HP_affect": 0,
        "MP_affect": 0,
        "Status_Cure": "none",
        "Attack_PWR": 0,
        "Attack_DEF": 0,
        "Magic_PWR": 0,
        "Magic_Def": 0,
        "Store_Value": 0,
        "INV_Limit": 99,
        "category": category
    }

    if category == "weapon" or category == "armor":
        attributes["Attack_PWR"] = random.randint(10, 20)
        attributes["Attack_DEF"] = random.randint(10, 20)
        attributes["Magic_PWR"] = random.randint(10, 20)
        attributes["Magic_Def"] = random.randint(10, 20)
        attributes["Store_Value"] = random.randint(100, 500)

    elif category == "consumable":
        has_hp_affect = random.choice([True, False])
        has_mp_affect = not has_hp_affect or random.choice([True, False])  # Ensures at least one is true

        if has_hp_affect:
            attributes["HP_affect"] = random.randint(100, 400)
        if has_mp_affect:
            attributes["MP_affect"] = random.randint(100, 400)

        # Check if there is already a status cure for this item type
        c = conn.cursor()
        c.execute("SELECT DISTINCT Status_Cure FROM game_item_table WHERE item_type = ? AND Status_Cure != 'none'",
                  (item_type,))
        result = c.fetchone()
        if result:
            attributes["Status_Cure"] = result[0]
        else:
            if random.random() < 0.1:  # 10% chance
                status_cure = random.choice(status_effects)
                attributes["Status_Cure"] = status_cure
                # Ensure all items of the same type get the same status cure
                c.execute("UPDATE game_item_table SET Status_Cure = ? WHERE item_type = ?", (status_cure, item_type))
                conn.commit()

        attributes["Store_Value"] = random.randint(1, 100)

    return attributes

def add_item_to_cell(cell_key, parent_root, items_listbox):
    add_item_window = tk.Toplevel(parent_root)
    add_item_window.title("Add Item to Cell")

    # Ensure 'item_dbs' directory exists
    if not os.path.exists('item_db'):
        os.makedirs('item_db')
        print("Directory 'item_dbs' created.")

    items_db_file = 'item_db/items.db'

    if not os.path.exists(items_db_file):
        print(f"Error: {items_db_file} not found. Please ensure it exists.")
        messagebox.showerror("Error", f"{items_db_file} not found. Please ensure it exists.")
        add_item_window.destroy()
        return

    conn = sqlite3.connect(items_db_file)
    c = conn.cursor()

    tk.Label(add_item_window, text="Item Type:").grid(row=0, column=0)
    tk.Label(add_item_window, text="Item Style:").grid(row=1, column=0)
    tk.Label(add_item_window, text="Location:").grid(row=2, column=0)

    item_type_var = tk.StringVar()
    item_style_var = tk.StringVar()
    location_var = tk.StringVar()

    item_type_menu = tk.OptionMenu(add_item_window, item_type_var, "")
    item_type_menu.grid(row=0, column=1, sticky='ew')

    item_style_menu = tk.OptionMenu(add_item_window, item_style_var, "")
    item_style_menu.grid(row=1, column=1, sticky='ew')

    location_menu = tk.OptionMenu(add_item_window, location_var, "")
    location_menu.grid(row=2, column=1, sticky='ew')

    search_results_listbox = tk.Listbox(add_item_window, selectmode=tk.SINGLE, width=50)  # Adjust width as needed
    search_results_listbox.grid(row=3, column=0, columnspan=3, sticky='ew')

    def update_dropdowns():
        # Clear current options
        item_type_menu["menu"].delete(0, "end")
        item_style_menu["menu"].delete(0, "end")
        location_menu["menu"].delete(0, "end")

        # Build queries based on current selections
        queries = {
            "item_type": "SELECT DISTINCT item_type FROM items WHERE 1=1",
            "item_style": "SELECT DISTINCT item_style FROM items WHERE 1=1",
            "place_found": "SELECT DISTINCT place_found FROM items WHERE 1=1"
        }

        # Populate dropdowns
        for key in queries:
            query_params = []
            if key == "item_style" and item_type_var.get():
                queries[key] += " AND item_type = ?"
                query_params.append(item_type_var.get())
            if key == "place_found" and item_type_var.get():
                queries[key] += " AND item_type = ?"
                query_params.append(item_type_var.get())
            if key == "place_found" and item_style_var.get():
                queries[key] += " AND item_style = ?"
                query_params.append(item_style_var.get())
            if key == "item_type" and location_var.get():
                queries[key] += " AND place_found = ?"
                query_params.append(location_var.get())
            if key == "item_style" and location_var.get():
                queries[key] += " AND place_found = ?"
                query_params.append(location_var.get())

            # print(f"Executing query for {key}: {queries[key]} with params {query_params}")
            try:
                if not query_params:
                    c.execute(queries[key])
                else:
                    c.execute(queries[key], query_params)
            except sqlite3.ProgrammingError as e:
                print(f"Error executing query for {key}: {e}")

            options = [row[0] for row in c.fetchall()]
            for option in options:
                if key == "item_type":
                    item_type_menu["menu"].add_command(label=option, command=lambda opt=option: item_type_var.set(opt))
                elif key == "item_style":
                    item_style_menu["menu"].add_command(label=option,
                                                        command=lambda opt=option: item_style_var.set(opt))
                elif key == "place_found":
                    location_menu["menu"].add_command(label=option, command=lambda opt=option: location_var.set(opt))

    def update_search_results(*args):
        search_results_listbox.delete(0, tk.END)
        query = "SELECT * FROM items WHERE 1=1"
        params = []
        if item_type_var.get():
            query += " AND item_type = ?"
            params.append(item_type_var.get())
        if item_style_var.get():
            query += " AND item_style = ?"
            params.append(item_style_var.get())
        if location_var.get():
            query += " AND place_found = ?"
            params.append(location_var.get())

        # print(f"Executing search query: {query} with params {params}")
        c.execute(query, params)
        results = c.fetchall()
        for result in results:
            search_results_listbox.insert(tk.END,
                                          f"ID: {result[0]}, Type: {result[1]}, Style: {result[4]}, Location: {result[6]}")

    def clear_filters():
        item_type_var.set("")
        item_style_var.set("")
        location_var.set("")
        search_results_listbox.delete(0, tk.END)
        update_dropdowns()

    item_type_var.trace('w', lambda *args: [update_search_results(), update_dropdowns()])
    item_style_var.trace('w', lambda *args: [update_search_results(), update_dropdowns()])
    location_var.trace('w', lambda *args: [update_search_results(), update_dropdowns()])

    update_dropdowns()

    def add_selected_item():
        selected_item_str = search_results_listbox.get(tk.ACTIVE)
        if not selected_item_str:
            messagebox.showinfo("Info", "No item selected.")
            return
        item_id = selected_item_str.split("ID: ")[-1].split(",")[0].strip()
        c.execute("SELECT * FROM items WHERE ID = ?", (item_id,))
        item_data = c.fetchone()
        if item_data:
            conn_game_items = sqlite3.connect(
                general_map_data["game_item_db_file"])  # Use the specific map's game item DB
            category = item_data[2]  # Assuming category is the 3rd column in items.db
            attributes = generate_item_attributes(item_data[1], category, conn_game_items)
            unique_item = {
                "item_type": item_data[1],
                "cell_discovered": cell_key,
                "current_location": cell_key,
                "can_be_inventoried": 0,  # Default to 0
                "can_be_held": 0,  # Default to 0
                "can_be_moved": 0,  # Default to 0
                "key_item": 0,  # Default to 0
                "item_description": f"A unique {item_data[5]}, {item_data[1]} made of {item_data[3]}, in the style of {item_data[4]}.",
                "gpt_rewrite": "none",
                "users_inventory": "none",
                "HP_affect": attributes["HP_affect"],
                "MP_affect": attributes["MP_affect"],
                "Status_Cure": attributes["Status_Cure"],
                "Attack_PWR": attributes["Attack_PWR"],
                "Attack_DEF": attributes["Attack_DEF"],
                "Magic_PWR": attributes["Magic_PWR"],
                "Magic_Def": attributes["Magic_Def"],
                "Store_Value": attributes["Store_Value"],
                "INV_Limit": attributes["INV_Limit"],
                "category": category
            }
            item_id = insert_unique_item(conn_game_items, unique_item)
            conn_game_items.close()
            if item_id:
                game_map[cell_key]["items"].append(f"{item_data[1]} (ID: {item_id})")
                items_listbox.insert(tk.END, f"{item_data[1]} (ID: {item_id})")
                messagebox.showinfo("Info", "Item added successfully.")
                add_item_window.destroy()

    add_item_button = tk.Button(add_item_window, text="Add Item", command=add_selected_item)
    add_item_button.grid(row=4, column=0, columnspan=2)

    clear_button = tk.Button(add_item_window, text="Clear", command=clear_filters)
    clear_button.grid(row=4, column=2)

    add_item_window.mainloop()


def view_item_details(item_str):
    if not item_str:
        messagebox.showinfo("Info", "No item selected.")
        return

    item_id = item_str.split("ID: ")[-1].replace(")", "")
    conn = sqlite3.connect(general_map_data["game_item_db_file"])  # Use the map-specific item DB
    try:
        c = conn.cursor()
        # Fetch specific columns including 'gpt_rewrite'
        c.execute('''
            SELECT item_id, item_type, cell_discovered, current_location, can_be_inventoried,
                   can_be_held, can_be_moved, key_item, item_description, gpt_rewrite
            FROM game_item_table WHERE item_id = ?
        ''', (item_id,))
        item_data = c.fetchone()
        if item_data:
            # Create a new Tkinter window to display item details
            details_window = tk.Toplevel()
            details_window.title(f"Item Details - {item_data[1]} (ID: {item_data[0]})")

            # Item ID
            tk.Label(details_window, text=f"Item ID: {item_data[0]}").grid(row=0, column=0, sticky='w')

            # Type
            tk.Label(details_window, text=f"Type: {item_data[1]}").grid(row=1, column=0, sticky='w')

            # Cell Discovered
            tk.Label(details_window, text=f"Cell Discovered: {item_data[2]}").grid(row=2, column=0, sticky='w')

            # Current Location
            tk.Label(details_window, text=f"Current Location: {item_data[3]}").grid(row=3, column=0, sticky='w')

            # Can Be Inventoried
            tk.Label(details_window, text=f"Can Be Inventoried: {item_data[4]}").grid(row=4, column=0, sticky='w')

            # Can Be Held
            tk.Label(details_window, text=f"Can Be Held: {item_data[5]}").grid(row=5, column=0, sticky='w')

            # Can Be Moved
            tk.Label(details_window, text=f"Can Be Moved: {item_data[6]}").grid(row=6, column=0, sticky='w')

            # Key Item
            tk.Label(details_window, text=f"Key Item: {item_data[7]}").grid(row=7, column=0, sticky='w')

            # Description
            tk.Label(details_window, text="Description:").grid(row=8, column=0, sticky='nw')
            desc_text = tk.Text(details_window, wrap=tk.WORD, height=5, width=50)
            desc_text.insert(tk.END, item_data[8])
            desc_text.config(state='disabled')
            desc_text.grid(row=9, column=0)

            # GPT Rewrite
            tk.Label(details_window, text="GPT Rewrite:").grid(row=10, column=0, sticky='nw')
            gpt_text = tk.Text(details_window, wrap=tk.WORD, height=10, width=50)
            gpt_text.insert(tk.END, item_data[9])
            gpt_text.config(state='disabled')
            gpt_text.grid(row=11, column=0)

            # Close Button
            tk.Button(details_window, text="Close", command=details_window.destroy).grid(row=12, column=0)
        else:
            messagebox.showinfo("Info", "Item not found.")
    except sqlite3.Error as e:
        print(f"Error fetching item details: {e}")
    finally:
        conn.close()



def update_grid(x, y, start_pos=None):
    global game_map, general_map_data, placing_start, placing_finish
    grid_x = zoom_rect[0] + (x // (CELL_SIZE * zoom_level)) - scroll_x
    grid_y = zoom_rect[1] + (y // (CELL_SIZE * zoom_level)) - scroll_y
    if grid_x < GRID_SIZE and grid_y < GRID_SIZE:
        if selected_type == "Path" and start_pos:
            start_x, start_y = start_pos
            for pos in get_line_positions(start_x, start_y, grid_x, grid_y):
                if grid[pos[0]][pos[1]] == selected_type.lower():
                    grid[pos[0]][pos[1]] = 'empty'
                else:
                    grid[pos[0]][pos[1]] = selected_type.lower()
                update_game_map(pos[0], pos[1], grid[pos[0]][pos[1]])
        elif selected_type in ["Indoor", "Outdoor"] and start_pos:
            start_x, start_y = start_pos
            for pos in get_box_positions(start_x, start_y, grid_x, grid_y):
                if grid[pos[0]][pos[1]] == selected_type.lower():
                    grid[pos[0]][pos[1]] = 'empty'
                else:
                    grid[pos[0]][pos[1]] = selected_type.lower()
                update_game_map(pos[0], pos[1], grid[pos[0]][pos[1]])
        elif start_pos is None:  # Single cell click
            if grid[grid_x][grid_y] == selected_type.lower():
                grid[grid_x][grid_y] = 'empty'
            else:
                grid[grid_x][grid_y] = selected_type.lower()
            update_game_map(grid_x, grid_y, grid[grid_x][grid_y])
        if placing_start:
            reset_previous_point(general_map_data["start_point"])
            general_map_data["start_point"] = (grid_x, grid_y)
            grid[grid_x][grid_y] = 'start'
            update_game_map(grid_x, grid_y, 'start')
            placing_start = False  # Deselect after placing start point
        elif placing_finish:
            reset_previous_point(general_map_data["finish_point"])
            general_map_data["finish_point"] = (grid_x, grid_y)
            grid[grid_x][grid_y] = 'finish'
            update_game_map(grid_x, grid_y, 'finish')
            placing_finish = False  # Deselect after placing finish point


def update_game_map(x, y, cell_type):
    """
    Called whenever we paint cells as path/indoor/outdoor/empty, etc.
    We add a new key 'space_type' so that 'path' cells have space_type='path',
    and 'indoor'/'outdoor' cells default to 'unknown' until populate_spaces() overwrites it.
    """
    global game_map
    key = f"{x},{y}"

    if cell_type == 'empty':
        # Fully reset the cell
        game_map[key] = {
            "type": "empty",
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": "An empty space.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "none",
            "room_name": "empty",
            "cell_id": key,
            # No space_type for empty
        }

    elif cell_type == 'start':
        game_map[key] = {
            "type": "path",
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": "A start point.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "start",
            # For 'start' we can consider space_type='path' (or 'start')
            "space_type": "path"
        }

    elif cell_type == 'finish':
        game_map[key] = {
            "type": "path",
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": "A finish point.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "finish",
            "space_type": "path"
        }

    else:
        # For path/indoor/outdoor
        new_cell = {
            "type": cell_type,
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": f"A {cell_type}.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "none"
        }
        if cell_type == "path":
            new_cell["space_type"] = "path"
        elif cell_type in ["indoor", "outdoor"]:
            # We'll set space_type="unknown" now; populate_spaces() can overwrite it
            new_cell["space_type"] = "unknown"

        game_map[key] = new_cell

    update_adjacent_rooms(x, y)

def update_game_map_12_29_24(x, y, cell_type):
    global game_map
    key = f"{x},{y}"

    # Update the cell
    if cell_type == 'empty':
        # Fully reset the cell to its default "empty" state
        game_map[key] = {
            "type": "empty",
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": "An empty space.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "none",
            "room_name": "empty",
            "cell_id": key,
        }
    elif cell_type == 'start':
        game_map[key] = {
            "type": "path",
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": "A start point.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "start"
        }
    elif cell_type == 'finish':
        game_map[key] = {
            "type": "path",
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": "A finish point.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "finish"
        }
    else:
        game_map[key] = {
            "type": cell_type,
            "items": [],
            "npcs": [],
            "players": [],
            "space_description": f"A {cell_type}.",
            "cell_description": "",
            "adjacent_rooms": [],
            "start_finish": "none"
        }

    # Update adjacent rooms for the current cell and neighboring cells
    update_adjacent_rooms(x, y)

def update_adjacent_rooms(x, y):
    global game_map
    key = f"{x},{y}"
    traversable_types = ['path', 'indoor', 'outdoor', 'start', 'finish']

    adjacent_rooms = []
    for nx, ny in [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]:
        if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
            neighbor_key = f"{nx},{ny}"
            if game_map[neighbor_key]["type"] in traversable_types:
                adjacent_rooms.append(neighbor_key)
                # Update the neighbor's adjacent rooms to include this cell
                if key not in game_map[neighbor_key]["adjacent_rooms"]:
                    game_map[neighbor_key]["adjacent_rooms"].append(key)

    game_map[key]["adjacent_rooms"] = adjacent_rooms

def reset_cell(x, y):
    """Reset the cell to its default state."""
    cell_key = f"{x},{y}"
    game_map[cell_key] = {
        "type": "empty",
        "items": [],
        "npcs": [],
        "players": [],
        "space_description": "An empty space.",
        "cell_description": "",
        "adjacent_rooms": [],
        "start_finish": "none",
        "room_name": "empty",
        "cell_id": cell_key,
    }
    grid[x][y] = "empty"
    print(f"Cell {cell_key} reset.")

def update_cell(x, y, cell_type):
    """Update the cell with the selected tool."""
    cell_key = f"{x},{y}"
    game_map[cell_key]["type"] = cell_type
    grid[x][y] = cell_type
    print(f"Cell {cell_key} updated to type: {cell_type}")




def reset_previous_point(point):
    if point:
        x, y = point
        adjacent_types = [game_map[f"{nx},{ny}"]["type"] for nx, ny in [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
                          if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE]
        most_common_type = max(set(adjacent_types), key=adjacent_types.count) if adjacent_types else 'empty'
        grid[x][y] = most_common_type
        update_game_map(x, y, most_common_type)

def get_line_positions(x1, y1, x2, y2):
    positions = []
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    x, y = x1, y1
    sx = -1 if x1 > x2 else 1
    sy = -1 if y1 > y2 else 1
    if dx > dy:
        err = dx / 2.0
        while x != x2:
            positions.append((x, y))
            err -= dy
            if err < 0:
                y += sy
                err += dx
            x += sx
    else:
        err = dy / 2.0
        while y != y2:
            positions.append((x, y))
            err -= dx
            if err < 0:
                x += sx
                err += dy
            y += sy
    positions.append((x, y))
    return positions

def get_box_positions(x1, y1, x2, y2):
    positions = []
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            positions.append((x, y))
    return positions

def handle_zoom(start_pos, end_pos):
    global zoom_level, zoom_rect, is_zooming
    start_x, start_y = start_pos
    end_x, end_y = end_pos
    if start_x != end_x and start_y != end_y:
        zoom_rect = (min(start_x, end_x), min(start_y, end_y), max(start_x, end_x), max(start_y, end_y))
        zoom_level = WINDOW_SIZE // ((zoom_rect[2] - zoom_rect[0] + 1) * CELL_SIZE)
    is_zooming = False

def generate_spaces(size):
    grid = [['empty' for _ in range(size)] for _ in range(size)]

    num_rooms = random.randint(20, 40)

    for _ in range(num_rooms):
        room_type = random.choice(['indoor', 'outdoor'])
        room_size = random.randint(3, 7)
        room_x, room_y = random.randint(0, size - room_size), random.randint(0, size - room_size)

        for x in range(room_x, room_x + room_size):
            for y in range(room_y, room_y + room_size):
                if grid[x][y] == 'empty':
                    grid[x][y] = room_type

    return grid

def generate_map():
    global grid, game_map
    size = GRID_SIZE
    grid = generate_spaces(size)
    for x in range(size):
        for y in range(size):
            cell_type = grid[x][y]
            description = "An empty space."
            if cell_type == 'path':
                description = "A path."
            elif cell_type == 'indoor':
                description = random.choice(["A small, cozy room.", "A large, spacious hall.", "A dimly lit office.",
                                             "A clean, modern kitchen."])
            elif cell_type == 'outdoor':
                description = random.choice(
                    ["A narrow path.", "A wide open field.", "A dense forest.", "A busy street."])
            game_map[f"{x},{y}"] = {
                "type": cell_type,
                "items": [],
                "npcs": [],
                "players": [],
                "space_description": description,
                "cell_description": "",
                "adjacent_rooms": [],
                "start_finish": "none"
            }
    # Update adjacent cells after generation
    for x in range(size):
        for y in range(size):
            update_adjacent_rooms(x, y)
    print("Map generated using WFC")

def populate_spaces():
    """
    Populate the map's indoor/outdoor cells with a space name and layout,
    and also assign 'space_type' to each cell.

    For example, if cell_type is 'indoor' and we randomly pick 'family home',
    then each cell in that cluster gets:
      room_name = "family home 3"
      space_type = "family home"
    """
    indoor_types = {
        "family home": ["bedroom", "bathroom", "kitchen", "living room", "dining room"],
        "business office": ["cubicle", "conference room", "break room", "reception", "office"],
        "library": ["reading room", "book stacks", "computer lab", "study room", "archives"],
        "restaurant": ["dining area", "kitchen", "restroom", "storage room", "bar"],
        "warehouse": ["storage area", "office", "loading dock", "break room", "restroom"],
        "store": ["sales floor", "stockroom", "checkout counter", "office", "restroom"]
    }
    outdoor_types = {
        "garden": ["flower bed", "vegetable patch", "greenhouse", "pond", "lawn"],
        "forest": ["clearing", "dense trees", "stream", "campsite", "trail"],
        "field": ["meadow", "crop area", "hill", "pond", "tree line"],
        "park": ["playground", "pond", "walking path", "picnic area", "sports field"],
        "street": ["sidewalk", "intersection", "storefront", "parked cars", "bus stop"]
    }

    indoor_counts = {k: 0 for k in indoor_types.keys()}
    outdoor_counts = {k: 0 for k in outdoor_types.keys()}

    visited = set()

    def flood_fill(x, y, required_type, chosen_space, room_name):
        """
        BFS from (x,y). All connected cells with the same `required_type` (indoor/outdoor)
        get the same 'room_name' and 'space_type' = chosen_space.
        """
        queue = [(x, y)]
        cluster = []
        while queue:
            cx, cy = queue.pop(0)
            # Skip if visited or doesn't match the required type (e.g., 'indoor')
            if (cx, cy) in visited or game_map[f"{cx},{cy}"]["type"] != required_type:
                continue

            visited.add((cx, cy))
            cluster.append((cx, cy))

            # Assign the same 'room_name' and 'space_type' for all cells in this cluster
            game_map[f"{cx},{cy}"]["room_name"] = room_name
            game_map[f"{cx},{cy}"]["space_type"] = chosen_space

            for nx, ny in [(cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)]:
                if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                    queue.append((nx, ny))

        return cluster

    # Loop over the grid
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) in visited:
                continue

            cell_type = game_map[f"{x},{y}"]["type"]
            if cell_type in ["indoor", "outdoor"]:
                # We pick the "space" (like 'family home' or 'field'),
                # then generate a "room_name" (like 'family home 3') before flood fill
                if cell_type == "indoor":
                    valid_spaces = [k for k, cnt in indoor_counts.items() if cnt < INDOOR_TYPE_LIMITS[k]]
                    if not valid_spaces:
                        continue
                    # Pick a space, e.g. "family home"
                    chosen_space = random.choice(valid_spaces)
                    indoor_counts[chosen_space] += 1
                    # e.g. "family home 4"
                    space_name = f"{chosen_space} {indoor_counts[chosen_space]}"
                    layout = indoor_types[chosen_space]
                else:
                    # 'outdoor'
                    valid_spaces = [k for k, cnt in outdoor_counts.items() if cnt < OUTDOOR_TYPE_LIMITS[k]]
                    if not valid_spaces:
                        continue
                    chosen_space = random.choice(valid_spaces)
                    outdoor_counts[chosen_space] += 1
                    space_name = f"{chosen_space} {outdoor_counts[chosen_space]}"
                    layout = outdoor_types[chosen_space]

                # Flood-fill the cluster of all connected indoor/outdoor cells
                cluster = flood_fill(
                    x, y,
                    required_type=cell_type,       # 'indoor' or 'outdoor'
                    chosen_space=chosen_space,     # e.g. "family home"
                    room_name=space_name           # e.g. "family home 3"
                )

                # Optionally give each cell in 'cluster' a unique sub-room from layout
                for i, (cx, cy) in enumerate(cluster):
                    room = layout[i % len(layout)]
                    game_map[f"{cx},{cy}"]["room_name"] = space_name
                    game_map[f"{cx},{cy}"]["space_type"] = chosen_space
                    game_map[f"{cx},{cy}"]["space_description"] = (
                        f"A {chosen_space} with a {room}."
                    )
                    game_map[f"{cx},{cy}"]["cell_description"] = (
                        f"You are in a {room} of the {chosen_space}."
                    )

    # Update adjacency after populating
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            update_adjacent_rooms(x, y)

    time.sleep(2)
    print("Spaces populated with logical layouts (space_type assigned).")

def populate_spaces_12_29_24():
    indoor_types = {
        "family home": ["bedroom", "bathroom", "kitchen", "living room", "dining room"],
        "business office": ["cubicle", "conference room", "break room", "reception", "office"],
        "library": ["reading room", "book stacks", "computer lab", "study room", "archives"],
        "restaurant": ["dining area", "kitchen", "restroom", "storage room", "bar"],
        "warehouse": ["storage area", "office", "loading dock", "break room", "restroom"],
        "store": ["sales floor", "stockroom", "checkout counter", "office", "restroom"]
    }
    outdoor_types = {
        "garden": ["flower bed", "vegetable patch", "greenhouse", "pond", "lawn"],
        "forest": ["clearing", "dense trees", "stream", "campsite", "trail"],
        "field": ["meadow", "crop area", "hill", "pond", "tree line"],
        "park": ["playground", "pond", "walking path", "picnic area", "sports field"],
        "street": ["sidewalk", "intersection", "storefront", "parked cars", "bus stop"]
    }

    indoor_counts = {key: 0 for key in indoor_types.keys()}
    outdoor_counts = {key: 0 for key in outdoor_types.keys()}

    visited = set()

    def flood_fill(x, y, space_type, room_name):
        queue = [(x, y)]
        cluster = []
        while queue:
            cx, cy = queue.pop(0)
            if (cx, cy) in visited or game_map[f"{cx},{cy}"]["type"] != space_type:
                continue
            visited.add((cx, cy))
            cluster.append((cx, cy))
            game_map[f"{cx},{cy}"]["room_name"] = room_name  # Assign room name
            for nx, ny in [(cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)]:
                if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                    queue.append((nx, ny))
        return cluster

    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in visited:
                cell_type = game_map[f"{x},{y}"]["type"]
                if cell_type in ["indoor", "outdoor"]:
                    space_name = None
                    cluster = flood_fill(x, y, cell_type, space_name)
                    if cell_type == "indoor":
                        space_choices = [key for key, count in indoor_counts.items() if count < INDOOR_TYPE_LIMITS[key]]
                        if not space_choices:
                            continue
                        space = random.choice(space_choices)
                        indoor_counts[space] += 1
                        space_name = f"{space} {indoor_counts[space]}"
                        layout = indoor_types[space]
                    else:
                        space_choices = [key for key, count in outdoor_counts.items() if
                                         count < OUTDOOR_TYPE_LIMITS[key]]
                        if not space_choices:
                            continue
                        space = random.choice(space_choices)
                        outdoor_counts[space] += 1
                        space_name = f"{space} {outdoor_counts[space]}"
                        layout = outdoor_types[space]

                    # Assign room names and descriptions
                    for i, (cx, cy) in enumerate(cluster):
                        room = layout[i % len(layout)]
                        game_map[f"{cx},{cy}"]["room_name"] = space_name
                        game_map[f"{cx},{cy}"]["space_description"] = f"A {space} with a {room}."
                        game_map[f"{cx},{cy}"]["cell_description"] = f"You are in a {room} of the {space}."

    #print("Spaces populated with logical layouts.")
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            update_adjacent_rooms(x, y)
    time.sleep(2)
    print("Spaces populated with logical layouts.")

def fill_spaces_with_items():
    global general_map_data
    if general_map_data.get("game_item_db_file") is None:
        # Prompt the user to save the map first
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("Info", "You must save the map before filling spaces with items.")
        filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        root.destroy()
        if filename:
            save_map(filename)
        else:
            return  # User canceled saving, so we cannot proceed

    items_db_file = 'item_db/items.db'
    game_item_db_file = general_map_data.get("game_item_db_file")
    if not game_item_db_file:
        print("Error: Game item DB file not specified in the map data.")
        return

    os.makedirs(os.path.dirname(game_item_db_file), exist_ok=True)

    if not os.path.exists(items_db_file):
        print(f"Error: '{items_db_file}' not found. Please ensure it exists.")
        messagebox.showerror("Error", f"'{items_db_file}' not found. Please ensure it exists.")
        return

    if not os.path.exists(game_item_db_file):
        print(f"Game item DB file '{game_item_db_file}' not found. Creating it.")
        create_game_item_table(game_item_db_file)

    conn_items = sqlite3.connect(items_db_file)
    conn_game_items = sqlite3.connect(game_item_db_file)
    c_game_items = conn_game_items.cursor()
    c_items = conn_items.cursor()

    c_items.execute("SELECT DISTINCT place_found FROM items")
    place_found_list = [row[0] for row in c_items.fetchall()]

    walkable_types = ['path', 'indoor', 'outdoor', 'start', 'finish']
    walkable_spaces = [key for key, value in game_map.items() if value.get('type') in walkable_types]
    walkable_spaces_for_various = walkable_spaces.copy()
    random.shuffle(walkable_spaces_for_various)

    for key, value in game_map.items():
        space_description = value.get("space_description", "").lower()
        matched_place_found = None
        for place in place_found_list:
            if place.lower() in space_description:
                matched_place_found = place
                break

        if matched_place_found:
            value["items"] = []
            try:
                c_game_items.execute("DELETE FROM game_item_table WHERE current_location = ?", (key,))
                conn_game_items.commit()
            except sqlite3.Error as e:
                print(f"Error deleting items from database for cell {key}: {e}")

            c_items.execute("SELECT * FROM items WHERE place_found = ?", (matched_place_found,))
            items_list = c_items.fetchall()
            random.shuffle(items_list)

            num_items_to_place = random.randint(1, min(5, len(items_list)))

            for item_data in items_list[:num_items_to_place]:
                item_type = item_data[1]
                original_category = item_data[2]
                attributes = generate_item_attributes(item_type, original_category, conn_game_items)

                category = determine_item_category(original_category, attributes)
                key_item_flag = 1 if original_category == 'key_item' else 0

                unique_item = {
                    "item_type": item_type,
                    "cell_discovered": key,
                    "current_location": key,
                    "can_be_inventoried": 0,
                    "can_be_held": 0,
                    "can_be_moved": 0,
                    "key_item": key_item_flag,
                    "item_description": item_data[7],  # Use 'item_description' from items.db
                    "gpt_rewrite": item_data[8],  # Use 'gpt_description' from items.db
                    "users_inventory": "none",
                    "HP_affect": attributes["HP_affect"],
                    "MP_affect": attributes["MP_affect"],
                    "Status_Cure": attributes["Status_Cure"],
                    "Attack_PWR": attributes["Attack_PWR"],
                    "Attack_DEF": attributes["Attack_DEF"],
                    "Magic_PWR": attributes["Magic_PWR"],
                    "Magic_Def": attributes["Magic_Def"],
                    "Store_Value": attributes["Store_Value"],
                    "INV_Limit": attributes["INV_Limit"],
                    "category": category
                }
                item_id = insert_unique_item(conn_game_items, unique_item)
                if item_id:
                    value["items"].append(f"{item_type} (ID: {item_id})")

    c_items.execute("SELECT * FROM items WHERE place_found = ?", ('various',))
    various_items = c_items.fetchall()

    for space_key in walkable_spaces_for_various:
        value = game_map[space_key]
        if "items" in value:
            pass
        else:
            value["items"] = []
            try:
                c_game_items.execute("DELETE FROM game_item_table WHERE current_location = ?", (space_key,))
                conn_game_items.commit()
            except sqlite3.Error as e:
                print(f"Error deleting items from database for cell {space_key}: {e}")

    for item_data in various_items:
        if not walkable_spaces_for_various:
            print("Not enough walkable spaces to place all 'various' items.")
            break

        space_key = walkable_spaces_for_various.pop()
        value = game_map[space_key]
        value.setdefault("items", [])

        item_type = item_data[1]
        original_category = item_data[2]
        attributes = generate_item_attributes(item_type, original_category, conn_game_items)

        category = determine_item_category(original_category, attributes)
        key_item_flag = 1 if original_category == 'key_item' else 0

        unique_item = {
            "item_type": item_type,
            "cell_discovered": space_key,
            "current_location": space_key,
            "can_be_inventoried": 0,
            "can_be_held": 0,
            "can_be_moved": 0,
            "key_item": key_item_flag,
            "item_description": item_data[7],  # Use 'item_description' from items.db
            "gpt_rewrite": item_data[8],  # Use 'gpt_description' from items.db
            "users_inventory": "none",
            "HP_affect": attributes["HP_affect"],
            "MP_affect": attributes["MP_affect"],
            "Status_Cure": attributes["Status_Cure"],
            "Attack_PWR": attributes["Attack_PWR"],
            "Attack_DEF": attributes["Attack_DEF"],
            "Magic_PWR": attributes["Magic_PWR"],
            "Magic_Def": attributes["Magic_Def"],
            "Store_Value": attributes["Store_Value"],
            "INV_Limit": attributes["INV_Limit"],
            "category": category
        }
        item_id = insert_unique_item(conn_game_items, unique_item)
        if item_id:
            value["items"].append(f"{item_type} (ID: {item_id})")

    conn_items.close()
    conn_game_items.close()
    print("Spaces filled with unique items.")



def determine_item_category(original_category, attributes):
    # Determine the new category for consumables and key items
    if original_category == 'consumable':
        if attributes["HP_affect"] > 0:
            return 'cons_hp'
        elif attributes["MP_affect"] > 0:
            return 'cons_mp'
        elif attributes["Status_Cure"] != 'none':
            return 'cons_status'
        else:
            return 'cons_misc'
    elif original_category == 'key_item':
        print("key item found")
        return 'key_item'
    elif original_category == 'cell_phone':
        return 'cell_phone'
    elif original_category == 'damage_cons':
        return 'damage_cons'
    else:
        return original_category






def create_npc_table(db_file):
    # Ensure the directory exists
    npc_dbs_dir = os.path.dirname(db_file)
    if not os.path.exists(npc_dbs_dir):
        os.makedirs(npc_dbs_dir)
        print(f"Directory '{npc_dbs_dir}' created.")

    conn = sqlite3.connect(db_file)
    try:
        c = conn.cursor()
        # Create the npc_table with the complete schema
        c.execute('''CREATE TABLE IF NOT EXISTS npc_table (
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
                        spawn_location TEXT,
                        current_location TEXT,
                        quest_status TEXT DEFAULT 'pending',
                        is_merchant TEXT,
                        npc_story TEXT
                    )''')
        conn.commit()
        print("NPC table created/updated successfully.")
    except sqlite3.Error as e:
        print(f"Error creating/updating NPC table: {e}")
    finally:
        conn.close()

def generate_npcs_for_map():
    global game_map

    # Ensure 'npc_dbs' directory exists
    if not os.path.exists('npc_dbs'):
        os.makedirs('npc_dbs')
        print("Directory 'npc_dbs' created.")

    npc_db_file = 'npc_dbs/npc_table.db'

    # Check if 'npc_table.db' exists
    if not os.path.exists(npc_db_file):
        print(f"Error: {npc_db_file} not found. Please ensure it exists.")
        return

    # Define the map NPC database file path
    map_npc_db_file = 'npc_dbs/game_map_npc_table.db'

    # Delete the existing map NPC database file if it exists
    if os.path.exists(map_npc_db_file):
        os.remove(map_npc_db_file)
        print(f"{map_npc_db_file} deleted.")

    # Load NPCs from the general npc_table.db
    conn = sqlite3.connect(npc_db_file)
    c = conn.cursor()
    c.execute(
        'SELECT npc_character_name, npc_type, appearance, dialogue_topic_1, dialogue_topic_2, dialogue_topic_3, dialogue_topic_4, quest_dialogue, gpt_description, merchandise FROM npc_table')
    npcs = c.fetchall()
    conn.close()

    if not npcs:
        print("No NPCs found in the npc_table.db.")
        return

    # Create a new NPC table specific to the map
    create_npc_table(map_npc_db_file)

    conn = sqlite3.connect(map_npc_db_file)
    c = conn.cursor()

    for npc in npcs:
        npc_data = list(npc)  # This contains all the columns from the original npc_table

        # Ensure npc_data has enough elements by appending None or default values
        required_length = 15
        if len(npc_data) < required_length:
            npc_data.extend([None] * (required_length - len(npc_data)))

        spawn_location = None
        is_merchant = False

        # Find an appropriate location for the NPC
        while not spawn_location:
            x, y = random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1)
            cell_type = game_map.get(f"{x},{y}", {}).get("type")
            if cell_type in ["indoor", "outdoor"]:
                room_name = game_map.get(f"{x},{y}", {}).get("room_name")

                if room_name and room_name.startswith("store"):
                    is_merchant = True
                    npc_data[9] = ", ".join(
                        game_map[f"{x},{y}"]["items"])  # Assign store items to merchant's merchandise

                spawn_location = f"{x},{y}"
                npc_data[10] = spawn_location  # Assign spawn_location
                npc_data[11] = spawn_location  # Assign current_location

                npc_data[12] = "pending"  # Assign quest_status
                npc_data[13] = is_merchant  # Assign is_merchant
                npc_data[14] = None  # Assign npc_story to None (or NULL)
                break

        # Insert the NPC into the map-specific NPC table
        c.execute('''INSERT INTO npc_table (
                        npc_character_name, npc_type, appearance, dialogue_topic_1, dialogue_topic_2, dialogue_topic_3, 
                        dialogue_topic_4, quest_dialogue, gpt_description, merchandise, spawn_location, current_location, 
                        quest_status, is_merchant, npc_story
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', npc_data)
        conn.commit()

        # Add the NPC to the game map
        game_map[spawn_location]["npcs"].append(npc_data[0])  # Using npc_character_name for display in game_map

    conn.close()
    print("NPCs generated and placed on the map.")

def generate_gpt_map_descriptions(api_key):
    """
    For each non-empty cell, we ensure it has GPT-based descriptions for:
      1) gpt_space_description
      2) gpt_cell_description

    Then, we ALWAYS request GPT to generate a new 'room_name'—even if
    the current 'room_name' is already set—so that placeholders like
    'family home 1' or 'library 1' get replaced by a creative GPT name.

    The GPT naming prompt includes the final generated descriptions as context.
    """
    global user_file_path

    # Ensure user_file_path is set
    if not user_file_path:
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("Info", "Please save the map before generating descriptions.")
        filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        root.destroy()
        if filename:
            save_map(filename)
        else:
            print("User canceled saving. Cannot proceed with description generation.")
            return

    from openai import OpenAI
    client = OpenAI(api_key=api_key)

    # We will process every non-empty cell—i.e., type != "empty".
    # If you wanted to skip cells that already have GPT descriptions,
    # you could add logic. Here we proceed with a "force update" approach.
    cells_to_process = [
        (key, cell) for key, cell in game_map.items()
        if cell.get("type") != "empty"
    ]

    if not cells_to_process:
        print("No cells to process. Map is empty or all cells are type=empty.")
        return

    total_cells = len(cells_to_process)
    print(f"Total non-empty cells to process: {total_cells}")
    progress_bar = tqdm(total=total_cells, desc="Generating Map Descriptions")

    for key, cell in cells_to_process:
        x, y = map(int, key.split(","))
        cell_type = cell.get("type", "Unknown")

        # If we already have space/cell text from GPT, we'll reuse them below
        # or regenerate them if you prefer. You can decide policy here.
        old_gpt_space_desc = cell.get("gpt_space_description", "")
        old_gpt_cell_desc = cell.get("gpt_cell_description", "")

        try:
            # 1) Generate or refresh GPT-based space description
            #    (If you always want brand-new text, remove the 'if not ...' check.)
            if not old_gpt_space_desc:
                prompt_space = (
                    f"Rewrite the following space description as a location in a futuristic city of skybridges, crowded markets and repair shops:\n"
                    f"- be vivid, immersive, concise\n"
                    f"- under 500 characters, up to 5 sentences\n\n"
                    f"Cell Type: {cell_type}\n"
                    f"Coordinates: ({x},{y})\n"
                    f"Existing space_description: {cell.get('space_description', '') or 'No existing text'}"
                )
                response_space = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are generating vivid, futuristic cyberpunk space descriptions."
                        },
                        {"role": "user", "content": prompt_space}
                    ]
                )
                new_space_desc = response_space.choices[0].message.content.strip()
                cell["gpt_space_description"] = new_space_desc or "A barren, nondescript place."

            # 2) Generate or refresh GPT-based cell description
            #    (Same logic as above regarding forcibly re-generating or not.)
            if not old_gpt_cell_desc:
                prompt_cell = (
                    f"Rewrite the following cell description as a location in a futuristic city of skybridges, crowded markets and repair shops:\n"
                    f"- be vivid, immersive, concise\n"
                    f"- under 500 characters, up to 5 sentences\n\n"
                    f"Cell Type: {cell_type}\n"
                    f"Coordinates: ({x},{y})\n"
                    f"Existing cell_description: {cell.get('cell_description', '') or 'No existing text'}"
                )
                response_cell = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are generating vivid, futuristic cyberpunk cell descriptions."
                        },
                        {"role": "user", "content": prompt_cell}
                    ]
                )
                new_cell_desc = response_cell.choices[0].message.content.strip()
                cell["gpt_cell_description"] = new_cell_desc or "A small, featureless cell."

            # Now that we have up-to-date GPT space/cell descriptions,
            # we always forcibly rename the room, ignoring any existing name.
            gpt_space = cell.get("gpt_space_description", "")
            gpt_cell = cell.get("gpt_cell_description", "")

            prompt_name = (
                f"Generate a short, descriptive ROOM NAME for this location.\n"
                f"Theme: a vertical cyberpunk city powered by aging fusion grids.\n"
                f"Keep it under 50 characters.\n\n"
                f"Cell Type: {cell_type}\n"
                f"Coordinates: ({x},{y})\n\n"
                f"Here is the final GPT space description:\n{gpt_space}\n\n"
                f"And here is the final GPT cell description:\n{gpt_cell}\n\n"
                f"Use these to inspire a room name, no placeholders like 'library 1'."
            )
            response_name = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an assistant generating short, descriptive room names "
                            "for a cyberpunk MUD game set in a vertical city."
                        )
                    },
                    {"role": "user", "content": prompt_name}
                ]
            )
            forced_new_room_name = response_name.choices[0].message.content.strip()
            if not forced_new_room_name:
                forced_new_room_name = "Unmapped Sector"  # fallback
            cell["room_name"] = forced_new_room_name

            # Save progress after each cell
            save_map(user_file_path, manual_save=0)

        except Exception as e:
            print(f"Error generating GPT data for cell {key}: {e}")

        progress_bar.update(1)

    progress_bar.close()
    print("Map descriptions and room names regenerated successfully.")
    messagebox.showinfo(
        "GPT Map Descriptions",
        "GPT-based descriptions and new room names have been generated."
    )

def handle_mouse_hover(mouse_x, mouse_y):
    """
    Detects the cell under the mouse pointer and retrieves its data.
    """
    global hovered_cell_data
    grid_x = zoom_rect[0] + (mouse_x // (CELL_SIZE * zoom_level)) - scroll_x
    grid_y = zoom_rect[1] + (mouse_y // (CELL_SIZE * zoom_level)) - scroll_y

    if 0 <= grid_x < GRID_SIZE and 0 <= grid_y < GRID_SIZE:
        cell_key = f"{grid_x},{grid_y}"
        hovered_cell_data = {
            "coordinates": (grid_x, grid_y),
            "room_name": game_map[cell_key].get("room_name", "Unknown"),
            "space_type": game_map[cell_key].get("space_type", "Unknown")
        }
    else:
        hovered_cell_data = None


def draw_floating_info():
    """
    Renders a floating text box near the mouse cursor showing cell information.
    """
    if hovered_cell_data and pygame.key.get_mods() & pygame.KMOD_LSHIFT:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        info_text = (f"Coords: {hovered_cell_data['coordinates']} | "
                     f"Room: {hovered_cell_data['room_name']} | "
                     f"Type: {hovered_cell_data['space_type']}")
        text_surface = FONT.render(info_text, True, COLOR_TEXT)
        text_width, text_height = text_surface.get_size()

        # Position the text box slightly offset from the cursor
        text_box_x = mouse_x + 15
        text_box_y = mouse_y + 15

        # Draw background box
        pygame.draw.rect(WINDOW, COLOR_BUTTON, (text_box_x, text_box_y, text_width + 10, text_height + 5))
        pygame.draw.rect(WINDOW, COLOR_TEXT, (text_box_x, text_box_y, text_width + 10, text_height + 5), 2)

        # Draw the text
        WINDOW.blit(text_surface, (text_box_x + 5, text_box_y + 2))
def main():
    global zoom_level, zoom_rect, selected_type, start_pos, is_zooming, indicator_pos, scroll_x, scroll_y, placing_start, placing_finish, hovered_cell_data

    running = True
    hovered_cell_data = None  # Track hovered cell information

    initialize_game_map()
    end_pos = None
    try:
        while running:
            WINDOW.fill(COLOR_EMPTY)
            draw_grid()
            draw_buttons()
            draw_scroll_bars()
            draw_indicator()

            # Blit the grid surface to the main window
            WINDOW.blit(grid_surface, (0, 0),
                        (scroll_x * CELL_SIZE, scroll_y * CELL_SIZE, WINDOW_SIZE, SCROLL_AREA_HEIGHT))

            # Draw floating info box (if shift is held)
            draw_floating_info()

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_x, mouse_y = event.pos
                    if not handle_click(mouse_x, mouse_y):
                        draw_grid()
                        pygame.display.update()
                        if mouse_y <= WINDOW_SIZE:
                            if selected_type == "Zoom" and event.button == 1:  # Left click for zooming
                                is_zooming = True
                                start_pos = (mouse_x // CELL_SIZE, mouse_y // CELL_SIZE)
                            elif event.button == 1 and zoom_level == 1:  # Left click when not zoomed in
                                start_pos = (mouse_x // (CELL_SIZE * zoom_level), mouse_y // (CELL_SIZE * zoom_level))
                            elif event.button == 3:  # Right click
                                if selected_type == "Zoom":
                                    zoom_level = 1
                                    zoom_rect = (0, 0, GRID_SIZE - 1, GRID_SIZE - 1)
                                else:
                                    grid_x = zoom_rect[0] + (mouse_x // (CELL_SIZE * zoom_level)) - scroll_x
                                    grid_y = zoom_rect[1] + (mouse_y // (CELL_SIZE * zoom_level)) - scroll_y
                                    edit_cell_data(grid_x, grid_y)
                            elif event.button == 2:  # Middle click
                                grid_x = zoom_rect[0] + (mouse_x // (CELL_SIZE * zoom_level)) - scroll_x
                                grid_y = zoom_rect[1] + (mouse_y // (CELL_SIZE * zoom_level)) - scroll_y
                                if placing_start:
                                    reset_previous_point(general_map_data["start_point"])
                                    general_map_data["start_point"] = (grid_x, grid_y)
                                    grid[grid_x][grid_y] = 'start'
                                    update_game_map(grid_x, grid_y, 'start')
                                elif placing_finish:
                                    reset_previous_point(general_map_data["finish_point"])
                                    general_map_data["finish_point"] = (grid_x, grid_y)
                                    grid[grid_x][grid_y] = 'finish'
                                    update_game_map(grid_x, grid_y, 'finish')
                                else:
                                    if grid[grid_x][grid_y] == selected_type.lower():
                                        grid[grid_x][grid_y] = 'empty'
                                    else:
                                        grid[grid_x][grid_y] = selected_type.lower()
                                    update_game_map(grid_x, grid_y, grid[grid_x][grid_y])
                elif event.type == pygame.MOUSEBUTTONUP:
                    mouse_x, mouse_y = event.pos
                    if mouse_y <= WINDOW_SIZE and start_pos:
                        if event.button == 1:  # Left click
                            if is_zooming:
                                end_pos = (mouse_x // CELL_SIZE, mouse_y // CELL_SIZE)
                                handle_zoom(start_pos, end_pos)
                                start_pos = None
                            elif zoom_level == 1:  # Only update grid when not zoomed in
                                end_grid_x = zoom_rect[0] + (mouse_x // (CELL_SIZE * zoom_level)) - scroll_x
                                end_grid_y = zoom_rect[1] + (mouse_y // (CELL_SIZE * zoom_level)) - scroll_y
                                if selected_type == "Path":
                                    if start_pos:
                                        update_grid(end_grid_x * CELL_SIZE, end_grid_y * CELL_SIZE, start_pos)
                                elif selected_type in ["Indoor", "Outdoor"]:
                                    if start_pos:
                                        update_grid(end_grid_x * CELL_SIZE, end_grid_y * CELL_SIZE, start_pos)
                                start_pos = None
                elif event.type == pygame.MOUSEMOTION:
                    mouse_x, mouse_y = event.pos
                    handle_mouse_hover(mouse_x, mouse_y)  # Update hovered cell data
                    if start_pos and zoom_level == 1:
                        indicator_pos = (mouse_x // (CELL_SIZE * zoom_level), mouse_y // (CELL_SIZE * zoom_level))
                    elif start_pos and is_zooming:
                        indicator_pos = (mouse_x // CELL_SIZE, mouse_y // CELL_SIZE)
                    else:
                        indicator_pos = None
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_w:
                        scroll_y = max(0, scroll_y - 1)
                    elif event.key == pygame.K_s:
                        scroll_y = min(GRID_SIZE - (WINDOW_SIZE // (CELL_SIZE * zoom_level)), scroll_y + 1)
                    elif event.key == pygame.K_a:
                        scroll_x = max(0, scroll_x - 1)
                    elif event.key == pygame.K_d:
                        scroll_x = min(GRID_SIZE - (WINDOW_SIZE // (CELL_SIZE * zoom_level)), scroll_x + 1)
    except KeyboardInterrupt:
        print("Program interrupted by user.")
    finally:
        pygame.quit()




if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Application exited cleanly.")