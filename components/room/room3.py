"""Room 3: the living room. Difficulty 3."""

ROOM = {
    "key": "living",
    "name": "Living Room",
    "crop": (65, 195, 232, 172),
    "intro": "A cozy living room. Something here is smudged and something is wrinkled.",
    "cleared": "The coat and mirror are spotless. The bathroom door creaks open.",
    "games": ["mirror", "iron"],
    "hotspots": [
        {"name": "Mirror", "rect": (113, 227, 31, 50), "game": "mirror",
         "solved": "The mirror sparkles."},
        {"name": "Coat rack", "rect": (148, 236, 19, 47), "game": "iron",
         "solved": "The coat is pressed and hanging neatly."},
        {"name": "Wall clock", "rect": (196, 217, 16, 16),
         "text": "This little clock has stopped. The grandfather clock upstairs keeps the real time."},
        {"name": "Pet bed", "rect": (182, 262, 45, 19),
         "text": "An empty pet bed and two bowls. No pet in sight."},
        {"name": "Fireplace", "rect": (233, 238, 25, 53),
         "text": "The fire crackles. A coat on the rack nearby is badly wrinkled."},
        {"name": "Cabinet", "rect": (259, 251, 18, 25),
         "text": "The cabinet handle is dusty. So is that tall mirror by the door."},
        {"name": "Sofa", "rect": (157, 283, 50, 30),
         "text": "You find a coin under a cushion. Not what you are looking for."},
        {"name": "Lamp", "rect": (256, 308, 18, 44),
         "text": "Warm light. It shows every smudge on the mirror across the room."},
    ],
}
