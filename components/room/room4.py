"""Room 4: the bathroom. Hardest room (difficulty 4)."""

ROOM = {
    "key": "bathroom",
    "name": "Bathroom",
    "crop": (321, 197, 120, 154),
    "intro": "The last room. Flies buzz around a plant, and a rubber duck sits far from the tub.",
    "cleared": "That's every piece! Head back to the map and assemble the final puzzle.",
    "games": ["bathtub", "flyswatter"],
    "hotspots": [
        {"name": "Bathtub", "rect": (375, 317, 44, 25), "game": "bathtub",
         "solved": "The duck floats happily in the tub."},
        {"name": "Plant", "rect": (338, 315, 14, 27), "game": "flyswatter",
         "solved": "The plant is finally fly-free."},
        {"name": "Toilet", "rect": (388, 262, 16, 32),
         "text": "The lid is down. Nothing to see here."},
        {"name": "Sink", "rect": (411, 252, 19, 29),
         "text": "The sink is dry, but the bathtub is full of water."},
        {"name": "Toilet paper", "rect": (374, 252, 14, 12),
         "text": "Flies keep landing on the roll. They seem to come from the plant."},
    ],
}
