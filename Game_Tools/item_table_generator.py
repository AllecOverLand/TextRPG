import sqlite3
import os
import random

def create_database_bakup(db_file):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file)
        print(f"Successfully connected to database {db_file}")
    except sqlite3.Error as e:
        print(f"Error connecting to database {db_file}: {e}")
    return conn

def create_items_table_bakup(conn):
    """Create the items table if it does not exist."""
    try:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS items (
                        id INTEGER PRIMARY KEY,
                        item_type TEXT,
                        category TEXT,
                        cons_material TEXT,
                        item_style TEXT,
                        color TEXT,
                        place_found TEXT
                    )''')
        conn.commit()
        print("Items table created successfully.")
    except sqlite3.Error as e:
        print(f"Error creating items table: {e}")

def create_database(db_file):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file)
        print(f"Successfully connected to database {db_file}")
    except sqlite3.Error as e:
        print(f"Error connecting to database {db_file}: {e}")
    return conn

def create_items_table(conn):
    """Create the items table if it does not exist."""
    try:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS items (
                        id INTEGER PRIMARY KEY,
                        item_type TEXT,
                        category TEXT,
                        cons_material TEXT,
                        item_style TEXT,
                        color TEXT,
                        place_found TEXT
                    )''')
        conn.commit()
        print("Items table created successfully.")
    except sqlite3.Error as e:
        print(f"Error creating items table: {e}")

# New dictionaries for key_item, damage_cons, and cell_phone categories
key_items = {
    "golden key": "unlocks special doors",
    "mysterious amulet": "used for a magical quest",
    "ancient scroll": "contains hidden knowledge",
    "secret map": "leads to a treasure",
    "encrypted disk": "holds critical information",
}

damage_consumables = {
    "grenade": "explodes on impact",
    "molotov cocktail": "burns targets within range",
    "throwing knife": "pierces enemies from a distance",
    "dynamite stick": "causes significant damage",
    "acid vial": "corrodes armor and deals damage",
}

cell_phones = {
    "basic cellphone": "a simple model for communication",
    "smartphone": "equipped with modern features",
    "rugged phone": "durable and resistant to damage",
    "satellite phone": "works in remote areas",
    "flip phone": "classic design with basic functionality",
}


# Definitions for item types, materials, styles, and colors
item_definitions = {
    "bed": {"category": "environment", "place_found": "bedroom"},
    "lamp": {"category": "environment", "place_found": "various"},
    "computer": {"category": "environment", "place_found": "cubicle"},
    "chair": {"category": "environment", "place_found": "various"},
    "desk": {"category": "environment", "place_found": "various"},
    "sofa": {"category": "environment", "place_found": "living room"},
    "bookshelf": {"category": "environment", "place_found": "various"},
    "table": {"category": "environment", "place_found": "various"},
    "shower": {"category": "environment", "place_found": "bathroom"},
    "sink": {"category": "environment", "place_found": "various"},
    "mirror": {"category": "environment", "place_found": "bathroom"},
    "towel rack": {"category": "environment", "place_found": "bathroom"},
    "toilet": {"category": "environment", "place_found": "bathroom"},
    "stove": {"category": "environment", "place_found": "kitchen"},
    "refrigerator": {"category": "environment", "place_found": "kitchen"},
    "wardrobe": {"category": "environment", "place_found": "bedroom"},
    "coffee table": {"category": "environment", "place_found": "living room"},
    "TV": {"category": "environment", "place_found": "living room"},
    "file cabinet": {"category": "environment", "place_found": "cubicle"},
    "whiteboard": {"category": "environment", "place_found": "conference room"},
    "projector": {"category": "environment", "place_found": "conference room"},
    "microwave": {"category": "environment", "place_found": "break room"},
    "waiting chair": {"category": "environment", "place_found": "reception"},
    "magazine rack": {"category": "environment", "place_found": "reception"},
    "book stacks": {"category": "environment", "place_found": "library"},
    "ladder": {"category": "environment", "place_found": "library"},
    "campfire": {"category": "environment", "place_found": "campsite"},
    "rock": {"category": "environment", "place_found": "outdoors"},
    "bridge": {"category": "environment", "place_found": "outdoors"},
    "tent": {"category": "environment", "place_found": "campsite"},
    "sign": {"category": "environment", "place_found": "trail"},
    "flower": {"category": "environment", "place_found": "garden"},
    "plant": {"category": "environment", "place_found": "various"},
    "bench": {"category": "environment", "place_found": "various"},
    "water": {"category": "environment", "place_found": "pond"},
    "fish": {"category": "environment", "place_found": "pond"},
    "tree": {"category": "environment", "place_found": "various"},
    "grass": {"category": "environment", "place_found": "various"},
    "bush": {"category": "environment", "place_found": "various"},
    "fallen log": {"category": "environment", "place_found": "forest"},
    "path": {"category": "environment", "place_found": "trail"},
    "door": {"category": "environment", "place_found": "building"},
    "window": {"category": "environment", "place_found": "building"},
    "car": {"category": "environment", "place_found": "parking"},
    "parking meter": {"category": "environment", "place_found": "parking"},
    "shelter": {"category": "environment", "place_found": "bus stop"},
    "crate": {"category": "environment", "place_found": "storage"},
    "glass": {"category": "environment", "place_found": "bar"},
    "bar counter": {"category": "environment", "place_found": "bar"},
    "stool": {"category": "environment", "place_found": "bar"},
    "forklift": {"category": "environment", "place_found": "warehouse"},
    "pallet": {"category": "environment", "place_found": "warehouse"},
    "swing": {"category": "environment", "place_found": "playground"},
    "slide": {"category": "environment", "place_found": "playground"},
    "goalpost": {"category": "environment", "place_found": "sports field"},
    "fence": {"category": "environment", "place_found": "sports field"},
    "traffic light": {"category": "environment", "place_found": "intersection"},
    "crosswalk": {"category": "environment", "place_found": "intersection"},
    "display window": {"category": "environment", "place_found": "storefront"},
    "potted plant": {"category": "environment", "place_found": "various"},
    "fire extinguisher": {"category": "environment", "place_found": "various"},
    "vending machine": {"category": "environment", "place_found": "various"},
    "water cooler": {"category": "environment", "place_found": "office"},
    "toolbox": {"category": "environment", "place_found": "garage"},
    "workbench": {"category": "environment", "place_found": "garage"},
    "speaker": {"category": "environment", "place_found": "living room"},
    "backpack": {"category": "armor", "place_found": "store"},
    "laptop": {"category": "environment", "place_found": "office"},
    "headphones": {"category": "armor", "place_found": "store"},
    "water bottle": {"category": "consumable", "place_found": "store"},
    "first aid kit": {"category": "consumable", "place_found": "store"},
    "snack": {"category": "consumable", "place_found": "store"},
    "energy bar": {"category": "consumable", "place_found": "store"},
    "soda can": {"category": "consumable", "place_found": "store"},
    "bandage": {"category": "consumable", "place_found": "store"},
    "painkillers": {"category": "consumable", "place_found": "store"},
    "antidote": {"category": "consumable", "place_found": "store"},
    "med kit": {"category": "consumable", "place_found": "store"},
    "adrenaline shot": {"category": "consumable", "place_found": "store"},
    "potion": {"category": "consumable", "place_found": "store"},
    "sword": {"category": "weapon", "place_found": "store"},
    "knife": {"category": "weapon", "place_found": "store"},
    "dagger": {"category": "weapon", "place_found": "store"},
    "axe": {"category": "weapon", "place_found": "store"},
    "machete": {"category": "weapon", "place_found": "store"},
    "bat": {"category": "weapon", "place_found": "store"},
    "bow": {"category": "weapon", "place_found": "store"},
    "crossbow": {"category": "weapon", "place_found": "store"},
    "gun": {"category": "weapon", "place_found": "store"},
    "rifle": {"category": "weapon", "place_found": "store"},
    "shotgun": {"category": "weapon", "place_found": "store"},
    "grenade": {"category": "damage_cons", "place_found": "store"},
    "molotov": {"category": "damage_cons", "place_found": "store"},
    "arrow": {"category": "weapon", "place_found": "store"},
    "shield": {"category": "armor", "place_found": "store"},
    "helmet": {"category": "armor", "place_found": "store"},
    "jacket": {"category": "armor", "place_found": "store"},
    "boots": {"category": "armor", "place_found": "store"},
    "armor vest": {"category": "armor", "place_found": "store"},
    "gloves": {"category": "armor", "place_found": "store"},
    "pants": {"category": "armor", "place_found": "store"},
    #"backpack": {"category": "armor", "place_found": "store"},
    #"headphones": {"category": "armor", "place_found": "store"},
    "goggles": {"category": "armor", "place_found": "store"},
    "mask": {"category": "armor", "place_found": "store"},
    "shin guards": {"category": "armor", "place_found": "store"},
    "elbow pads": {"category": "armor", "place_found": "store"},
    "tactical belt": {"category": "armor", "place_found": "store"},
    "key_item": {"category": "key_item", "place_found": "various"},
    "damage_cons": {"category": "damage_cons", "place_found": "store"},
    "cell_phone": {"category": "cell_phone", "place_found": "store"},
    # Cell Phones
    "old nokia 2100": {"category": "cell_phone", "place_found": "store"},
    "burner phone": {"category": "cell_phone", "place_found": "various"},
    "hacked smartphone": {"category": "cell_phone", "place_found": "store"},
    "encrypted pager": {"category": "cell_phone", "place_found": "store"},
    "vintage flip phone": {"category": "cell_phone", "place_found": "store"},
    "satellite phone": {"category": "cell_phone", "place_found": "various"},
    "prototype communicator": {"category": "cell_phone", "place_found": "various"},
    "disposable communicator": {"category": "cell_phone", "place_found": "store"},
    "encrypted wrist device": {"category": "cell_phone", "place_found": "store"},
    "holographic projector phone": {"category": "cell_phone", "place_found": "various"},

    # Damage Consumables
    "set of throwing knives": {"category": "damage_cons", "place_found": "store"},
    "molotov cocktail": {"category": "damage_cons", "place_found": "various"},
    "grenade": {"category": "damage_cons", "place_found": "various"},
    "smoke bomb": {"category": "damage_cons", "place_found": "various"},
    "flashbang": {"category": "damage_cons", "place_found": "store"},
    "EMP grenade": {"category": "damage_cons", "place_found": "various"},
    "poison dart": {"category": "damage_cons", "place_found": "various"},
    "acid vial": {"category": "damage_cons", "place_found": "store"},
    "explosive charge": {"category": "damage_cons", "place_found": "various"},
    "incendiary device": {"category": "damage_cons", "place_found": "various"},

    # Key Items
    "Dot Matrix Treasure Map": {"category": "key_item", "place_found": "various"},
    "ancient artifact": {"category": "key_item", "place_found": "various"},
    "encrypted USB drive": {"category": "key_item", "place_found": "various"},
    "mysterious keycard": {"category": "key_item", "place_found": "various"},
    "golden compass": {"category": "key_item", "place_found": "various"},
    "prototype microchip": {"category": "key_item", "place_found": "various"},
    "secret dossier": {"category": "key_item", "place_found": "various"},
    "hacker's toolkit": {"category": "key_item", "place_found": "store"},
    "ancient tome": {"category": "key_item", "place_found": "various"},
    "family heirloom": {"category": "key_item", "place_found": "various"},

    # Additional Armor Items
    "kevlar sleeves": {"category": "armor", "place_found": "store"},
    "tactical gloves": {"category": "armor", "place_found": "store"},
    "armored hoodie": {"category": "armor", "place_found": "store"},
    "riot shield": {"category": "armor", "place_found": "store"},
    "night vision goggles": {"category": "armor", "place_found": "store"},

    # Additional Damage Consumables
    "sticky bomb": {"category": "damage_cons", "place_found": "various"},
    "shrapnel mine": {"category": "damage_cons", "place_found": "various"},
    "concussion grenade": {"category": "damage_cons", "place_found": "various"},
    "laser tripwire": {"category": "damage_cons", "place_found": "various"},
    "remote detonator": {"category": "damage_cons", "place_found": "store"},

    # Additional Cell Phones
    "encrypted smartwatch": {"category": "cell_phone", "place_found": "store"},
    "quantum communicator": {"category": "cell_phone", "place_found": "various"},
    "neural interface device": {"category": "cell_phone", "place_found": "various"},
    "wearable terminal": {"category": "cell_phone", "place_found": "store"},
    "antique rotary phone": {"category": "cell_phone", "place_found": "various"},

    # Additional Key Items
    "coded journal": {"category": "key_item", "place_found": "various"},
    "rare gemstone": {"category": "key_item", "place_found": "various"},
    "blueprint plans": {"category": "key_item", "place_found": "various"},
    "ancient coin": {"category": "key_item", "place_found": "various"},
    "alien relic": {"category": "key_item", "place_found": "various"},
}
environment_materials = [
    "wood",
    "metal",
    "glass",
    "plastic",
    "concrete",
    "ceramic",
    "fabric",
    "stone",
    "leather",
    "synthetic"
]

weapon_armor_materials = [
    "steel",
    "iron",
    "carbon fiber",
    "kevlar",
    "titanium",
    "aluminum",
    "bronze",
    "composite",
    "alloy",
    "hardened plastic"
]

consumable_materials = [
    "plastic",
    "glass",
    "aluminum",
    "paper",
    "synthetic",
    "biodegradable",
    "recyclable",
    "waxed paper",
    "ceramic",
    "stainless steel"
]

key_item_materials = ["gold", "silver", "parchment", "metal", "leather"]
damage_cons_materials = ["explosive", "flammable", "sharp", "chemical", "volatile"]
cell_phone_materials = ["plastic", "metal", "glass", "composite", "carbon fiber"]

styles = {
    "bed": ["king size", "queen size", "twin", "opulent", "dirty mattress on the floor"],
    "lamp": ["table", "floor", "ceiling", "wall-mounted"],
    "computer": ["desktop", "laptop", "tablet"],
    "chair": ["rocking", "dining", "office", "lounge"],
    "desk": ["study", "office", "corner", "adjustable"],
    "sofa": ["sectional", "loveseat", "recliner"],
    "bookshelf": ["tall", "short", "wall-mounted", "free-standing"],
    "table": ["round", "rectangular", "square", "oval"],
    "shower": ["walk-in", "bathtub combo", "corner"],
    "sink": ["single bowl", "double bowl", "farmhouse"],
    "mirror": ["round", "rectangular", "oval", "square"],
    "towel rack": [
        "wall-mounted", "free-standing", "heated", "double bar", "ring", "swing arm", "ladder style",
        "over-the-door", "suction cup", "rustic wooden", "stainless steel", "antique bronze", "minimalist design",
        "with shelf", "standing valet", "hook style", "multi-tiered", "bamboo", "modern chrome", "ornate iron"
    ],
    "toilet": [
        "modern", "classic", "wall-mounted", "high-tank pull chain", "low-flow", "smart bidet", "one-piece",
        "two-piece", "composting", "urinal", "squat", "eco-friendly", "touchless flush", "tankless", "corner",
        "elongated bowl", "round bowl", "dual-flush", "decorative", "wooden seat"
    ],
    "stove": [
        "gas", "electric", "induction", "wood-burning", "convection", "double oven", "range cooker", "portable cooktop",
        "glass top", "cast iron", "retro style", "professional-grade", "smart stove", "solar-powered", "propane",
        "coal stove", "steam oven", "brick oven", "ceramic hob", "grill top"
    ],
    "refrigerator": [
        "double door", "single door", "mini", "side-by-side", "bottom freezer", "top freezer", "French door",
        "compact", "wine cooler", "smart fridge", "stainless steel", "retro style", "built-in", "counter-depth",
        "glass door", "chest freezer", "quad door", "drawer style", "energy-efficient", "transparent"
    ],
    "wardrobe": [
        "sliding doors", "hinged doors", "walk-in", "mirrored", "armoire", "open frame", "corner", "freestanding",
        "built-in", "vintage", "modern minimalist", "loft style", "rustic wooden", "modular", "multi-compartment",
        "fabric covered", "portable", "with drawers", "industrial metal", "glass-front"
    ],
    "coffee table": [
        "rectangular", "round", "square", "oval", "lift-top", "nesting", "glass top", "wooden", "metal frame",
        "storage drawers", "mid-century modern", "industrial style", "rustic", "mirrored", "acrylic", "pallet style",
        "stone top", "sculptural", "convertible", "trunk"
    ],
    "TV": [
        "flat screen", "curved screen", "OLED", "QLED", "LED", "smart TV", "4K UHD", "8K UHD", "plasma",
        "projector screen", "mirror TV", "outdoor TV", "frameless", "transparent display", "3D TV", "retro CRT",
        "portable", "wall-mounted", "art frame TV", "rollable display"
    ],
    "file cabinet": [
        "vertical", "lateral", "mobile pedestal", "fireproof", "wooden", "metal", "locking", "open shelf", "multi-drawer",
        "card catalog", "antique", "glass-front", "colorful", "vintage", "compact", "modular", "industrial", "stackable",
        "combination safe", "decorative"
    ],
    "whiteboard": [
        "magnetic", "non-magnetic", "glass", "mobile", "wall-mounted", "flip chart", "calendar grid", "music staff lines",
        "double-sided", "dry-erase paint wall", "interactive smart board", "lapboard", "pivoting", "chalkboard combo",
        "corkboard combo", "rolling stand", "height-adjustable", "frameless", "custom-shaped", "projector-friendly"
    ],
    "projector": [
        "ceiling-mounted", "tabletop", "portable mini", "short-throw", "ultra short-throw", "laser", "LED", "4K UHD",
        "smart projector", "pico projector", "home theater", "outdoor", "battery-powered", "interactive", "holographic",
        "360-degree projection", "3D projector", "wireless", "waterproof", "HDR compatible"
    ],
    "microwave": [
        "countertop", "built-in", "over-the-range", "drawer style", "convection", "grill microwave", "smart microwave",
        "retro design", "compact", "commercial", "steam microwave", "sensor cooking", "combination oven",
        "stainless steel", "inverter technology", "rotisserie function", "touchless door", "voice-controlled",
        "double oven microwave", "air fryer combo"
    ],
    "waiting chair": [
        "stackable", "non-stackable", "cushioned", "bench seating", "linked seats", "ergonomic", "reclining", "swivel",
        "mesh back", "wooden", "metal frame", "leather upholstery", "modern design", "armchair", "rocking", "lounge style",
        "foldable", "transparent acrylic", "vintage", "with tablet arm"
    ],
    "magazine rack": [
        "wall-mounted", "free-standing", "tabletop", "rotating", "ladder style", "pocket", "mesh", "wooden", "metal",
        "acrylic", "hanging", "basket", "tree-shaped", "floor-standing", "stackable", "modern design", "vintage",
        "with wheels", "tiered", "multi-compartment"
    ],
    "book stacks": [
        "tall", "short", "wall-mounted", "free-standing", "ladder bookshelf", "corner shelf", "modular cubes",
        "floating shelves", "barrister", "library wall", "revolving", "tree-shaped", "geometric", "asymmetrical",
        "glass shelves", "industrial pipe", "built-in", "hidden door bookshelf", "minimalist", "zigzag"
    ],
    "ladder": [
        "rolling", "fixed", "telescopic", "step ladder", "extension", "multi-position", "platform", "attic",
        "library ladder", "folding", "tripod", "rope ladder", "fire escape", "orchard ladder", "fiberglass", "aluminum",
        "wooden", "decorative", "combination ladder", "hooked top"
    ],
    "campfire": [
        "open", "fire pit", "portable", "stone ring", "metal bowl", "chiminea", "built-in grill", "in-ground",
        "log cabin style", "teepee style", "star fire lay", "Dakota fire hole", "smokeless", "propane-fueled", "ceramic",
        "biofuel", "glass-enclosed", "camp stove", "fire column", "tabletop"
    ],
    "rock": [
        "granite boulder", "limestone", "sandstone", "moss-covered", "volcanic", "quartz crystal", "geode", "slate",
        "stacked stones", "pebble", "monolith", "meteorite", "fossilized", "glacial erratic", "gemstone", "stalactite",
        "stalagmite", "polished", "painted", "petrified wood"
    ],
    "bridge": [
        "small", "large", "suspension", "stone arch", "wooden footbridge", "rope bridge", "covered bridge", "drawbridge",
        "cantilever", "truss", "beam", "cable-stayed", "aqueduct", "viaduct", "natural rock", "log bridge", "zigzag",
        "garden ornamental", "ornate iron", "floating pontoon"
    ],
    "tent": [
        "dome", "tunnel", "geodesic", "teepee", "bell", "cabin", "pop-up", "inflatable", "backpacking", "beach",
        "roof-top", "yurt", "bivy sack", "canopy", "swag", "expedition", "multi-room", "bug net", "camouflage",
        "emergency shelter"
    ],
    "sign": [
        "directional", "informational", "warning", "street", "neon", "billboard", "wooden placard", "digital display",
        "metal plaque", "LED screen", "chalkboard", "sandwich board", "banner", "traffic", "monument", "engraved stone",
        "hand-painted", "holographic", "interactive", "vintage marquee"
    ],
    "flower": [
        "rose", "tulip", "daisy", "sunflower", "orchid", "lily", "hibiscus", "lotus", "lavender", "cherry blossom",
        "wildflower", "cactus bloom", "peony", "iris", "poppy", "marigold", "hydrangea", "azalea", "gardenia", "daffodil"
    ],
    "plant": [
        "ferns", "succulents", "bamboo", "bonsai", "palm", "ivy", "cactus", "moss", "aloe vera", "snake plant",
        "philodendron", "money tree", "spider plant", "air plant", "rubber tree", "herbs", "carnivorous plant",
        "hanging basket", "topiary", "orchid"
    ],
    "bench": [
        "park", "garden", "picnic", "memorial", "storage", "backless", "with backrest", "metal", "wooden", "stone",
        "concrete", "swinging", "tree bench", "log bench", "modern design", "antique wrought iron", "recycled plastic",
        "upholstered", "rustic", "minimalist"
    ],
    "water": [
        "pond", "lake", "river", "stream", "waterfall", "fountain", "ocean", "swimming pool", "hot spring", "marsh",
        "lagoon", "canal", "estuary", "glacier", "rain puddle", "whirlpool", "geyser", "bay", "harbor", "cave pool"
    ],
    "fish": [
        "goldfish", "koi", "trout", "salmon", "bass", "catfish", "clownfish", "betta", "carp", "piranha", "anglerfish",
        "shark", "dolphin", "jellyfish", "eel", "seahorse", "stingray", "lionfish", "octopus", "whale"
    ],
    "tree": [
        "oak", "pine", "maple", "willow", "birch", "cherry blossom", "palm", "redwood", "cypress", "baobab", "bonsai",
        "weeping willow", "fir", "cedar", "olive", "apple", "mangrove", "sequoia", "spruce", "magnolia"
    ],
    "grass": [
        "lawn", "meadow", "tall grass", "savanna", "wheat field", "wildflowers", "clover patch", "bamboo grove",
        "prairie", "marsh grass", "ornamental grass", "turf", "mossy ground", "grass with dew", "dry grass",
        "swaying in wind", "flowering grass", "grass with insects", "with stones", "with fallen leaves"
    ],
    "bush": [
        "boxwood", "azalea", "hydrangea", "rose bush", "holly", "juniper", "lavender", "rhododendron", "butterfly bush",
        "forsythia", "camellia", "lilac", "sagebrush", "hibiscus", "berry bush", "thorny shrub", "evergreen",
        "flowering shrub", "topiary shapes", "wild shrub"
    ],
    "fallen log": [
        "moss-covered", "hollow", "rotting", "fungus-infested", "overgrown with vines", "broken", "gnarled",
        "partially submerged", "burnt", "animal den", "carved initials", "branching", "lichen-covered", "split",
        "covered in mushrooms", "ancient", "crossing a stream", "overgrown", "insect-infested", "nesting area"
    ],
    "path": [
        "dirt", "gravel", "paved", "cobblestone", "wooden boardwalk", "stone steps", "brick", "sand", "forest trail",
        "mountain trail", "garden path", "overgrown", "muddy", "snow-covered", "stepping stones", "riverbank",
        "meandering", "straight", "railroad tracks", "hidden"
    ],
    "door": [
        "wooden", "metal", "glass", "sliding", "revolving", "arched", "double", "French", "barn", "hidden bookcase",
        "trapdoor", "portcullis", "ornate", "carved", "stained glass", "rusty", "reinforced", "automatic", "screen door",
        "gate"
    ],
    "window": [
        "small", "large", "bay window", "stained glass", "arched", "casement", "sliding", "picture", "double-hung",
        "skylight", "porthole", "French", "lattice", "frosted", "shuttered", "curtained", "blinds", "bulletproof",
        "broken", "decorative grille"
    ],
    "car": [
        "sedan", "SUV", "truck", "sports car", "convertible", "hatchback", "classic", "electric", "luxury", "compact",
        "limousine", "pickup", "minivan", "muscle car", "off-road", "taxi", "police car", "ambulance", "fire truck",
        "motorcycle"
    ],
    "parking meter": [
        "mechanical", "digital", "solar-powered", "smart meter", "credit card", "coin-operated", "expired", "broken",
        "vintage", "multi-space", "pay-and-display", "app-controlled", "hidden", "decorated", "overgrown", "rusted",
        "ornate", "double-headed", "with sign", "with graffiti"
    ],
    "shelter": [
        "enclosed", "open", "gazebo", "bus stop", "pavilion", "lean-to", "tent", "cabin", "treehouse", "bunker", "igloo",
        "cave", "overhang", "shed", "greenhouse", "barn", "hut", "storm shelter", "canopy", "umbrella"
    ],
    "crate": [
        "wooden", "plastic", "metal", "barrel", "sealed", "open", "stacked", "broken", "marked 'fragile'",
        "shipping container", "decorative", "animal cage", "wine crate", "fruit crate", "military", "rusty", "painted",
        "hidden compartment", "cracked", "used as seat"
    ],
    "glass": [
        "pint", "wine", "cocktail", "mug", "shot glass", "champagne flute", "tumbler", "martini", "beer stein",
        "whiskey snifter", "mason jar", "highball", "lowball", "Collins glass", "goblet", "plastic cup", "crystal",
        "etched", "stained", "broken"
    ],
    "bar counter": [
        "rectangular", "round", "L-shaped", "U-shaped", "wooden", "marble top", "granite", "glass top", "metallic",
        "rustic", "modern", "backlit", "island bar", "outdoor", "portable", "with shelves", "with sink", "antique",
        "with stools", "tiki bar"
    ],
    "stool": [
        "bar", "counter", "swivel", "backless", "with backrest", "adjustable height", "wooden", "metal", "cushioned",
        "folding", "industrial", "saddle seat", "tripod", "stackable", "antique", "modern", "transparent", "piano stool",
        "ornate", "rustic"
    ],
    "forklift": [
        "electric", "diesel", "gasoline", "stand-up", "sit-down", "pallet jack", "reach truck", "telescopic handler",
        "rough terrain", "narrow aisle", "order picker", "side loader", "articulated", "walkie stacker", "manual",
        "counterbalance", "automated", "with cage", "attachment-equipped", "vintage"
    ],
    "pallet": [
        "wooden", "plastic", "metal", "stacked", "loaded", "empty", "broken", "heat-treated", "euro pallet", "stringer",
        "block", "custom size", "collapsible", "recycled", "painted", "weathered", "nestable", "with crates",
        "color-coded", "disposable"
    ],
    "swing": [
        "single", "double", "tire swing", "porch swing", "hammock", "rope swing", "glider", "nest swing", "disc swing",
        "toddler bucket", "platform", "saucer", "canopy swing", "bench swing", "freestanding", "tree swing", "metal frame",
        "wooden", "hanging chair", "playground set"
    ],
    "slide": [
        "straight", "curved", "spiral", "tunnel", "wave", "tube", "freestanding", "inflatable", "water slide",
        "pool slide", "double", "toddler", "metal", "plastic", "covered", "with ladder", "playset combo", "giant",
        "bumpy", "backyard"
    ],
    "goalpost": [
        "soccer", "football", "rugby", "field hockey", "lacrosse", "adjustable size", "portable", "pop-up", "professional",
        "practice", "backyard", "mini", "with net", "steel frame", "aluminum", "foldable", "youth size", "training",
        "inflatable", "homemade"
    ],
    "fence": [
        "chain-link", "wooden", "picket", "privacy", "wrought iron", "vinyl", "barbed wire", "electric", "bamboo",
        "stone wall", "hedge", "lattice", "split-rail", "decorative metal", "livestock", "palisade", "log fence",
        "gabion", "glass", "perimeter security"
    ],
    "traffic light": [
        "single", "double", "triple", "LED", "solar-powered", "hanging", "pole-mounted", "pedestrian signals",
        "countdown timer", "decorative", "portable", "smart sensor", "broken", "flashing", "vintage", "temporary",
        "with camera", "with signs", "overhead gantry", "with speaker"
    ],
    "crosswalk": [
        "painted", "brick", "zebra", "pelican crossing", "toucan crossing", "puffin crossing", "raised", "textured",
        "illuminated", "3D optical illusion", "with signals", "decorative", "scramble crossing", "audio signals",
        "interactive", "with bollards", "wide", "narrow", "faded", "with signage"
    ],
    "display window": [
        "small", "large", "bay", "curved glass", "mannequin display", "digital screen", "interactive", "themed decor",
        "holiday display", "merchandise showcase", "shadowbox", "bulletproof", "antique", "arched", "revolving",
        "double-sided", "lighted", "with decals", "pop-up shop", "minimalist"
    ],
    "potted plant": [
        "small", "large", "hanging", "bonsai", "succulent", "flowering", "cactus", "herb garden", "indoor tree", "orchid",
        "topiary", "self-watering", "ceramic pot", "terracotta", "metal planter", "woven basket", "glass terrarium",
        "modern planter", "painted pot", "clustered arrangement"
    ],
    "fire extinguisher": [
        "small", "large", "ABC type", "CO2", "water", "foam", "dry powder", "wet chemical", "wheeled", "mounted",
        "vintage brass", "stainless steel", "disposable", "rechargeable", "with hose", "automatic", "ceiling-mounted",
        "ball type", "antique", "training model"
    ],
    "vending machine": [
        "snack", "drink", "combo", "coffee", "frozen food", "healthy options", "electronics", "ticketing", "ice cream",
        "sandwich", "hot food", "gumball", "book vending", "touchscreen", "cashless", "solar-powered", "interactive",
        "retro", "capsule toy", "custom-branded"
    ],
    "water cooler": [
        "hot and cold", "cold only", "room temperature", "bottleless", "top-loading", "bottom-loading", "countertop",
        "stainless steel", "ceramic", "porcelain", "with filtration", "sparkling water", "touchless", "smart", "compact",
        "retro design", "with fridge", "portable", "energy-efficient", "with cup dispenser"
    ],
    "toolbox": [
        "small", "large", "portable", "rolling", "metal", "plastic", "cantilever", "stackable", "drawer chest", "soft bag",
        "belt pouch", "waterproof", "lockable", "wall-mounted", "organizer tray", "multi-compartment", "foldable",
        "decorated", "vintage", "customizable"
    ],
    "workbench": [
        "wooden", "metal", "folding", "adjustable height", "with vise", "portable", "heavy-duty", "wall-mounted",
        "garage", "industrial", "with drawers", "L-shaped", "mobile", "anti-static", "welding", "garden potting",
        "artistic", "jewelry making", "mechanic's", "multi-level"
    ],
    "speaker": [
        "small", "large", "Bluetooth", "smart", "wireless", "floor-standing", "bookshelf", "subwoofer", "soundbar",
        "portable", "outdoor", "waterproof", "vintage", "multi-room", "surround sound", "in-wall", "ceiling-mounted",
        "studio monitor", "retro design", "with light effects"
    ],
    "backpack": [
        "small", "large", "hiking", "laptop", "school", "travel", "hydration pack", "tactical", "anti-theft", "rolling",
        "convertible", "waterproof", "drawstring", "fashion", "camera bag", "diaper bag", "mesh", "leather",
        "solar-powered", "reflective"
    ],
    "laptop": [
        "small", "large", "ultrabook", "gaming", "2-in-1 convertible", "touchscreen", "rugged", "netbook", "chromebook",
        "workstation", "vintage", "solar-powered", "holographic display", "foldable screen", "AI-integrated",
        "detachable", "transparent", "dual-screen", "wooden case", "custom-built"
    ],
    "headphones": ["over-ear", "in-ear"],
    "water bottle": ["basic", "sports", "insulated", "collapsible", "glass", "metal"],
    "first aid kit": ["compact", "deluxe", "travel", "emergency", "family", "military"],
    "snack": ["granola bar", "protein bar", "chips", "cookies", "fruit snack", "trail mix"],
    "energy bar": ["protein-packed", "low-calorie", "gluten-free", "high-fiber", "chocolate-flavored", "nutty"],
    "soda can": ["cola", "lemon-lime", "orange", "grape", "root beer", "energy drink"],
    "bandage": ["adhesive strip", "gauze roll", "elastic wrap", "hydrocolloid", "butterfly closure", "compression"],
    "painkillers": ["aspirin", "ibuprofen", "acetaminophen", "naproxen", "codeine", "morphine"],
    "antidote": ["poison neutralizer", "anti-venom", "detoxifier", "neutralizing agent", "antiserum", "charcoal"],
    "med kit": ["small", "medium", "large", "trauma", "travel", "tactical"],
    "adrenaline shot": ["single dose", "double dose", "pre-loaded syringe", "vial and syringe", "auto-injector", "pen injector"],
    "potion": ["healing", "stamina", "strength", "speed", "magic", "luck"],
    "sword": ["long", "short", "curved", "straight", "double-edged", "single-edged"],
    "knife": ["combat", "hunting", "throwing", "folding", "fixed-blade", "tactical"],
    "dagger": ["double-edged", "ceremonial", "combat", "throwing", "stealth", "curved"],
    "axe": ["battle", "hand", "throwing", "double-headed", "tactical", "wood-cutting"],
    "machete": ["bush", "combat", "tactical", "survival", "jungle", "curved"],
    "bat": ["wooden", "metal", "spiked", "taped", "weighted", "customized"],
    "bow": ["longbow", "recurve", "compound", "crossbow", "shortbow", "takedown"],
    "crossbow": ["pistol", "rifle", "repeating", "compound", "tactical", "mini"],
    "gun": ["pistol", "revolver", "semi-automatic", "automatic", "tactical", "compact"],
    "rifle": ["assault", "sniper", "hunting", "bolt-action", "semi-automatic", "tactical"],
    "shotgun": ["pump-action", "semi-automatic", "double-barrel", "sawed-off", "tactical", "hunting"],
    "grenade": ["frag", "flashbang", "smoke", "concussion", "incendiary", "EMP"],
    "molotov": ["gasoline", "alcohol", "chemical", "oil-based", "napalm", "improvised"],
    "arrow": ["broadhead", "field point", "flu-flu", "target", "hunting", "explosive"],
    "shield": ["round", "kite", "tower", "buckler", "heater", "ballistic"],
    "helmet": ["combat", "tactical", "riot", "motorcycle", "bicycle", "sports"],
    "jacket": ["leather", "denim", "kevlar", "tactical", "bomber", "hooded"],
    "boots": ["combat", "hiking", "tactical", "motorcycle", "steel-toe", "ankle"],
    "armor vest": ["bulletproof", "stab-proof", "tactical", "concealable", "heavy-duty", "lightweight"],
    "gloves": ["tactical", "leather", "combat", "motorcycle", "fingerless", "full-finger"],
    "pants": ["cargo", "tactical", "combat", "reinforced", "lightweight", "heavy-duty"],
    "goggles": ["night vision", "thermal", "swim", "safety", "tactical", "aviator"],
    "mask": ["gas", "surgical", "dust", "paintball", "tactical", "balaclava"],
    "shin guards": ["soccer", "hockey", "motorcycle", "tactical", "combat", "sports"],
    "elbow pads": ["tactical", "sports", "skateboarding", "motorcycle", "combat", "hiking"],
    "tactical belt": ["utility", "military", "survival", "combat", "duty", "reinforced"],

    # Cell Phones
    "old nokia 2100": ["classic", "scratched", "vintage", "hacked", "modified antenna", "custom ringtone", "prepaid",
                       "black", "blue", "gray"],
    "burner phone": ["disposable", "basic", "prepaid", "untraceable", "cheap plastic", "anonymous", "locked",
                     "flip phone", "candy bar", "minimalist"],
    "hacked smartphone": ["modified OS", "jailbroken", "rooted", "encrypted", "custom firmware", "dual SIM",
                          "black market", "unlocked", "secure", "stealth mode"],
    "encrypted pager": ["secure", "military-grade", "retro", "encrypted messages", "stealth", "long-range", "compact",
                        "silent mode", "vibration alert", "LED display"],
    "vintage flip phone": ["retro", "chrome finish", "limited edition", "antenna-equipped", "monochrome display",
                           "keypad", "clamshell", "metallic", "collector's item", "hinged"],
    "satellite phone": ["rugged", "antenna", "long-range", "water-resistant", "military-grade", "GPS-enabled",
                        "heavy-duty", "encrypted", "global coverage", "emergency use"],
    "prototype communicator": ["experimental", "holographic interface", "wearable", "voice-activated", "beta version",
                               "unreleased", "developer model", "sleek design", "limited functionality",
                               "cutting-edge"],
    "disposable communicator": ["paper-thin", "biodegradable", "single-use", "self-destructing", "minimalist", "covert",
                                "untraceable", "credit card-sized", "prepaid", "anonymous"],
    "encrypted wrist device": ["smartwatch", "holographic display", "touchscreen", "stealth mode", "secure messaging",
                               "biometric lock", "fitness tracker", "voice command", "tactical", "waterproof"],
    "holographic projector phone": ["3D display", "gesture control", "transparent", "foldable", "high-resolution",
                                    "voice-activated", "sleek design", "wearable", "augmented reality", "advanced AI"],
    "encrypted smartwatch": ["biometric lock", "touchscreen", "voice command", "stealth mode", "GPS-enabled",
                             "secure messaging", "holographic display", "fitness tracker", "waterproof",
                             "AI assistant"],
    "quantum communicator": ["instantaneous", "secure", "experimental", "compact", "unlimited range",
                             "energy-efficient", "encrypted", "wireless", "prototype", "alien technology"],
    "neural interface device": ["brainwave-controlled", "implantable", "headset", "non-invasive", "AI-assisted",
                                "wireless", "experimental", "augmented reality", "biofeedback", "cerebral link"],
    "wearable terminal": ["forearm-mounted", "holographic display", "touchscreen", "voice-activated", "tactical",
                          "multi-functional", "encrypted", "rugged design", "biometric access", "sleek"],
    "antique rotary phone": ["brass", "wooden", "classic black", "wall-mounted", "tabletop", "ornate design", "vintage",
                             "dial-operated", "cloth cord", "collector's item"],

    # Damage Consumables
    "set of throwing knives": ["balanced", "carbon steel", "ceramic", "stealth", "poison-tipped", "engraved", "folding",
                               "lightweight", "titanium", "double-edged"],
    "molotov cocktail": ["glass bottle", "rag wick", "flammable liquid", "improvised", "gasoline-filled",
                         "chemical mixture", "incendiary", "homemade", "shatter-on-impact", "explosive"],
    "grenade": ["fragmentation", "smoke", "flashbang", "concussion", "EMP", "incendiary", "sticky", "pineapple",
                "timed", "impact-detonated"],
    "smoke bomb": ["colored smoke", "quick-release", "long-lasting", "compact", "canister", "thermal", "chemical",
                   "remote-activated", "grenade-style", "distraction"],
    "flashbang": ["stun", "disorientation", "non-lethal", "compact", "tactical", "high-decibel", "bright-flash",
                  "impact-triggered", "multi-use", "grenade-type"],
    "EMP grenade": ["short-range", "pulse-based", "disruptive", "non-lethal", "tactical", "device-disabling", "compact",
                    "timed", "remote-activated", "radius effect"],
    "poison dart": ["blowgun", "needle-tip", "curare-laced", "paralytic", "stealth", "silent", "coated", "concealable",
                    "fast-acting", "reusable"],
    "acid vial": ["glass container", "corrosive", "splash effect", "throwable", "volatile", "highly acidic",
                  "secure cap", "chemical", "single-use", "transparent"],
    "explosive charge": ["C4", "plastic explosive", "remote-detonated", "timed", "high-yield", "shaped charge",
                         "breaching", "sticky", "compact", "concealable"],
    "incendiary device": ["napalm-based", "phosphorus", "thermal", "timer-equipped", "remote-activated", "grenade-like",
                          "sticky", "aerosol", "flammable", "chemical ignition"],
    "sticky bomb": ["adhesive", "plastic explosive", "remote-detonated", "timed", "compact", "triggered",
                    "grenade-like", "magnetic", "disguised", "high-yield"],
    "shrapnel mine": ["pressure-activated", "proximity sensor", "camouflaged", "anti-personnel", "fragmentation",
                      "concealable", "tripwire", "remote-activated", "steel casing", "high-explosive"],
    "concussion grenade": ["non-lethal", "stun effect", "impact-detonated", "timed fuse", "compact", "tactical",
                           "disorientation", "flash effect", "high-decibel", "cylindrical"],
    "laser tripwire": ["invisible beam", "motion sensor", "alarm-triggered", "explosive-linked", "compact",
                       "battery-powered", "adjustable", "infrared", "portable", "wireless"],
    "remote detonator": ["wireless", "frequency-coded", "multi-channel", "handheld", "encrypted signal", "long-range",
                         "touchscreen", "button-activated", "timer display", "fail-safe"],

    # Key Items
    "Dot Matrix Treasure Map": ["old printout", "faded ink", "binary code", "encrypted", "torn edges", "coordinates",
                                "ASCII art", "multi-page", "cryptic symbols", "antique paper"],
    "ancient artifact": ["golden", "engraved", "stone", "ceremonial", "mysterious symbols", "cursed", "ornate",
                         "weathered", "inlaid gems", "historical"],
    "encrypted USB drive": ["secure", "fingerprint lock", "password-protected", "self-destructing", "hidden partition",
                            "steel casing", "high-capacity", "micro size", "camouflaged", "military-grade encryption"],
    "mysterious keycard": ["magnetic stripe", "chip-embedded", "holographic image", "unmarked", "access code",
                           "biometric", "scratch-resistant", "encrypted data", "multi-layered", "transparent"],
    "golden compass": ["ornate", "engraved", "antique", "jeweled", "mechanical", "self-orienting", "secret compartment",
                       "chain-attached", "polished", "intricate design"],
    "prototype microchip": ["nano-sized", "experimental", "quantum computing", "AI-enabled", "unlabeled", "fragile",
                            "high-capacity", "bio-integrated", "encrypted", "circuitry exposed"],
    "secret dossier": ["manila folder", "classified", "stamped", "redacted", "typed pages", "photographs included",
                       "top-secret", "bound", "encrypted files", "thin"],
    "hacker's toolkit": ["portable", "USB devices", "lockpicks", "code snippets", "wireless scanner",
                         "encrypted laptop", "signal jammer", "multi-tool", "backdoor access keys", "flash drives"],
    "ancient tome": ["leather-bound", "dusty", "handwritten", "arcane symbols", "gold-leaf pages", "locked",
                     "illustrated", "aged parchment", "ornate cover", "mystical"],
    "family heirloom": ["locket", "ring", "pendant", "watch", "brooch", "handed down", "engraved initials", "antique",
                        "silver", "sentimental value"],
    "coded journal": ["handwritten", "leather-bound", "cipher text", "invisible ink", "lockable", "aged pages",
                      "cryptic symbols", "illustrated margins", "personal notes", "puzzle-filled"],
    "rare gemstone": ["sapphire", "emerald", "ruby", "diamond", "opal", "iridescent", "uncut", "flawless", "radiant",
                      "ancient"],
    "blueprint plans": ["rolled-up", "detailed", "architectural", "engineering schematics", "classified", "annotated",
                        "hand-drawn", "digital copy", "prototype design", "folded"],
    "ancient coin": ["gold", "silver", "bronze", "worn edges", "engraved", "roman", "greek", "rare minting",
                     "collector's item", "historical"],
    "alien relic": ["glowing", "unknown material", "floating", "mysterious symbols", "organic texture", "emits sound",
                    "levitates", "energy field", "shapeshifting", "unearthly"],
}

colors = [
    "red", "blue", "green", "yellow", "black", "white", "brown", "gray", "orange",
    "purple", "pink", "silver", "gold", "beige", "maroon", "navy", "teal", "lime",
    "olive", "coral"
]

def populate_items_table(conn):
    """Populate the items table with item data."""
    try:
        c = conn.cursor()
        for item_type, attributes in item_definitions.items():
            category = attributes["category"]
            place_found = attributes["place_found"]

            # Select appropriate material list based on category
            if category == "consumable":
                materials = consumable_materials
            elif category == "key_item":
                materials = key_item_materials
            elif category == "damage_cons":
                materials = damage_cons_materials
            elif category == "cell_phone":
                materials = cell_phone_materials
            elif category in ["weapon", "armor"]:
                materials = weapon_armor_materials
            else:
                materials = environment_materials

            # Generate 10 of each item type
            for _ in range(10):
                cons_material = random.choice(materials)
                if category == "key_item":
                    item_style = random.choice(list(key_items.keys()))
                    description = key_items[item_style]
                elif category == "damage_cons":
                    item_style = random.choice(list(damage_consumables.keys()))
                    description = damage_consumables[item_style]
                elif category == "cell_phone":
                    item_style = random.choice(list(cell_phones.keys()))
                    description = cell_phones[item_style]
                else:
                    item_style = random.choice(styles.get(item_type, ["various"]))
                    description = "A general item"

                color = random.choice(colors)
                item = {
                    "item_type": item_type,
                    "category": category,
                    "cons_material": cons_material,
                    "item_style": item_style,
                    "color": color,
                    "place_found": place_found
                }
                c.execute('''INSERT INTO items (item_type, category, cons_material, item_style, color, place_found)
                             VALUES (:item_type, :category, :cons_material, :item_style, :color, :place_found)''', item)
        conn.commit()
        print("Items table populated successfully.")
    except sqlite3.Error as e:
        print(f"Error populating items table: {e}")

def populate_items_table_bakup(conn):
    """Populate the items table with item data."""
    try:
        c = conn.cursor()
        for item_type, attributes in item_definitions.items():
            category = attributes["category"]
            place_found = attributes["place_found"]

            # Select appropriate material list based on category
            if category == "consumable":
                materials = consumable_materials
            elif category in ["weapon", "armor"]:
                materials = weapon_armor_materials
            else:
                materials = environment_materials

            for _ in range(10):  # Generate 10 of each item type
                cons_material = random.choice(materials)
                item_style = random.choice(styles.get(item_type, ["various"]))
                color = random.choice(colors)
                item = {
                    "item_type": item_type,
                    "category": category,
                    "cons_material": cons_material,
                    "item_style": item_style,
                    "color": color,
                    "place_found": place_found
                }
                c.execute('''INSERT INTO items (item_type, category, cons_material, item_style, color, place_found)
                             VALUES (:item_type, :category, :cons_material, :item_style, :color, :place_found)''', item)
        conn.commit()
        print("Items table populated successfully.")
    except sqlite3.Error as e:
        print(f"Error populating items table: {e}")

def main():
    db_file = 'item_db/items_test.db'
    if os.path.exists(db_file):
        os.remove(db_file)  # Delete existing database file if it exists

    conn = create_database(db_file)
    if conn:
        create_items_table(conn)
        populate_items_table(conn)
        conn.close()

def main_bak():
    db_file = 'item_db/items_test.db'
    if os.path.exists(db_file):
        os.remove(db_file)  # Delete existing database file if it exists

    conn = create_database(db_file)
    if conn:
        create_items_table(conn)
        populate_items_table(conn)
        conn.close()

if __name__ == "__main__":
    main()

