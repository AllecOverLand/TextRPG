import sqlite3
import os
import time
from dotenv import load_dotenv
from tqdm import tqdm
import tkinter as tk
from tkinter import filedialog
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()

def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [column[1] for column in cursor.fetchall()]
    return column_name in columns

# Add new columns to the game_item_table if they don't already exist
def add_columns_to_game_item_table(db_file):
    conn = sqlite3.connect(db_file)
    try:
        c = conn.cursor()
        if not column_exists(c, 'game_item_table', 'gpt_rewrite'):
            c.execute("ALTER TABLE game_item_table ADD COLUMN gpt_rewrite TEXT")
            print("Column gpt_rewrite added successfully.")
        else:
            print("Column gpt_rewrite already exists.")

        if not column_exists(c, 'game_item_table', 'users_inventory'):
            c.execute("ALTER TABLE game_item_table ADD COLUMN users_inventory TEXT DEFAULT 'None'")
            print("Column users_inventory added successfully.")
        else:
            print("Column users_inventory already exists.")

        conn.commit()
    except sqlite3.Error as e:
        print(f"Error adding columns: {e}")
    finally:
        conn.close()

# Function to query OpenAI's Assistant API for rewriting descriptions
def query_openai_for_rewrites(db_file, api_key):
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
        name="Item Description Rewriter",
        instructions=(
            "You are an assistant that improves item descriptions for a Zork-style cyberpunk text-based game. "
            "Ensure that the description is immersive, concise, and fits well as a response to a 'look' command in the game. "
            "Use code to check that the description is 2 or 3 sentences long and under 500 characters before returning it. "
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

    # Fetch items with missing rewrites
    c.execute("""
        SELECT item_id, item_description
        FROM game_item_table
        WHERE LOWER(TRIM(gpt_rewrite)) = 'none' OR gpt_rewrite IS NULL
    """)
    items_to_rewrite = c.fetchall()

    total_items = len(items_to_rewrite)
    if total_items == 0:
        print("No items to rewrite. All items already have rewrites or none exist.")
        return

    progress_bar = tqdm(total=total_items, desc="Processing items")

    for item in items_to_rewrite:
        item_id, item_description = item

        print(f"Processing item ID: {item_id}")
        try:
            # Create a thread for generating the rewrite
            print(f"Creating thread for item ID: {item_id}")
            thread = client.beta.threads.create()

            print(f"Adding message to thread for item ID: {item_id}")
            client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=(
                    "Rewrite the following item description to be more coherent and detailed. Ensure that the "
                    "description is immersive, concise, and fits well as a response to a 'look' command in a Zork-style cyberpunk text game. "
                    "Use code to check that the description is 2 or 3 sentences long and under 500 characters before returning it. "
                    "Do not start with phrases like 'this item is'; just provide the description.\n\n"
                    f"Original Description: {item_description}"
                )
            )

            print(f"Running assistant for item ID: {item_id}")
            generated_rewrite = None

            # Run the assistant with Code Interpreter
            with client.beta.threads.runs.stream(
                thread_id=thread.id,
                assistant_id=assistant_id
            ) as stream:
                for event in stream:
                    if hasattr(event, "data") and hasattr(event.data, "content"):
                        for block in event.data.content:
                            if block.type == "text":
                                generated_rewrite = block.text.value.strip()

            if not generated_rewrite:
                raise Exception("No rewrite generated")

            print(f"Generated rewrite: {generated_rewrite}")

            # Update the database with the new rewrite
            c.execute(
                "UPDATE game_item_table SET gpt_rewrite = ? WHERE item_id = ?",
                (generated_rewrite, item_id)
            )
            conn.commit()

            progress_bar.update(1)

        except Exception as e:
            print(f"Failed to generate rewrite for item ID {item_id}: {e}")

    progress_bar.close()
    conn.close()
    print("Descriptions rewritten and updated successfully.")

# Main function to execute the process
def main():
    # Open file dialog to select the database file
    root = tk.Tk()
    root.withdraw()
    db_file = filedialog.askopenfilename(
        title="Select the Game Item Database File",
        filetypes=(("SQLite Database Files", "*.db"), ("All Files", "*.*"))
    )
    root.destroy()

    if not db_file:
        print("No database file selected. Exiting.")
        return

    # Get the OpenAI API key from environment variables
    api_key = os.getenv('OPENAI_API_KEY')

    if not api_key:
        print("Please set the OPENAI_API_KEY environment variable in the .env file.")
        return

    add_columns_to_game_item_table(db_file)
    query_openai_for_rewrites(db_file, api_key)

if __name__ == "__main__":
    main()
