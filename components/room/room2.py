"""Room 2: the study. Difficulty 2."""

ROOM = {
    "key": "study",
    "name": "Study",
    "crop": (305, 38, 136, 136),
    "intro": "A quiet study. The clock has stopped, the shelf is a mess and the record player is silent.",
    "cleared": "Music fills the study. You hear a lock turn somewhere downstairs.",
    "games": ["clock", "bookshelf", "record"],
    "hotspots": [
        {"name": "Grandfather clock", "rect": (331, 58, 21, 47), "game": "clock",
         "solved": "Tick, tock. The clock keeps time again."},
        {"name": "Bookshelf", "rect": (374, 57, 46, 48), "game": "bookshelf",
         "solved": "Every book is back where it belongs."},
        {"name": "Record player", "rect": (402, 137, 30, 28), "game": "record",
         "solved": "A soft song is playing."},
        {"name": "Floor lamp", "rect": (422, 56, 15, 49),
         "text": "The lamp flickers. Books are scattered on the floor next to the shelf."},
        {"name": "Side table", "rect": (323, 135, 18, 26),
         "text": "A notepad: \"Wind the clock. Tidy the shelf. Play a song.\""},
        {"name": "Sofa", "rect": (345, 140, 49, 25),
         "text": "Just couch cushions. Nothing hidden underneath."},
    ],
}
