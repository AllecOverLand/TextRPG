import sqlite3
import random
import tkinter as tk
from tkinter import filedialog


# Function to open file dialog and select the database file
def open_database_file():
    root = tk.Tk()
    root.withdraw()  # Hide the root window
    file_path = filedialog.askopenfilename(
        title="Select the Bestiary Database File",
        filetypes=(("SQLite Database Files", "*.db"), ("All Files", "*.*"))
    )
    root.destroy()
    return file_path


# Function to update Total_HP and Total_MP
def update_hp_mp(file_path):
    if not file_path:
        print("No file selected. Exiting.")
        return

    # Connect to the selected database file
    conn = sqlite3.connect(file_path)
    cursor = conn.cursor()

    # Generate random Total_HP and Total_MP, and set Current_HP and Current_MP accordingly
    cursor.execute('SELECT enemy_id FROM bestiary')
    enemy_ids = cursor.fetchall()

    for enemy_id in enemy_ids:
        total_hp = random.randint(100, 200)
        total_mp = random.randint(100, 200)

        current_hp = total_hp  # Set current HP equal to total HP
        current_mp = total_mp  # Set current MP equal to total MP

        cursor.execute('''
            UPDATE bestiary
            SET Total_HP = ?, Current_HP = ?, Total_MP = ?, Current_MP = ?
            WHERE enemy_id = ?
        ''', (total_hp, current_hp, total_mp, current_mp, enemy_id[0]))

    # Commit the changes and close the connection
    conn.commit()
    conn.close()

    print(f"Total_HP and Total_MP updated successfully in {file_path}.")


# Main script execution
if __name__ == "__main__":
    db_file = open_database_file()
    update_hp_mp(db_file)
