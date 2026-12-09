"""Room 1: the kitchen. Most forgiving room (difficulty 1)."""

ROOM = {
    "key": "kitchen",
    "name": "Kitchen",
    # Region of assets/map.png (x, y, w, h) shown when you are in this room.
    "crop": (49, 38, 202, 153),
    "intro": "The kitchen door slams shut behind you. Search the room for anything out of place.",
    "cleared": "The kitchen is done. A door in the hallway clicks open.",
    "games": ["fridge", "stove"],
    "hotspots": [
        {"name": "Fridge", "rect": (72, 62, 26, 60), "game": "fridge",
         "solved": "The fridge hums happily now."},
        {"name": "Stove", "rect": (198, 74, 30, 42), "game": "stove",
         "solved": "The burner glows a steady red."},
        {"name": "Sink", "rect": (117, 75, 80, 42),
         "text": "A dripping tap and empty cabinets. Behind you, the fridge is buzzing oddly."},
        {"name": "Pot rack", "rect": (150, 56, 28, 18),
         "text": "Pots and pans. One pan is still warm, as if someone was about to light the stove."},
        {"name": "Table", "rect": (115, 136, 84, 36),
         "text": "A note on the table: \"Fix what keeps things cold, then what keeps things hot.\""},
    ],
}
