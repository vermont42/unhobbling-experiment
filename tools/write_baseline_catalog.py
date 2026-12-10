#!/usr/bin/env python3
"""Write Unhobbling's baseline Localizable.xcstrings in Xcode's format.

Consumes nothing; produces ~/Desktop/workspace/Unhobbling/Unhobbling/Localizable.xcstrings.
Run: python3 write_baseline_catalog.py [output-path]

Phase 1 of Konjugieren's plans/unhobbling.md. Format facts this encodes:
- Every key carries "extractionState" : "manual" and an explicit en stringUnit marked
  "translated". Source-only entries would be empty objects, which Xcode writes as "{",
  a blank line, "}", and a correct Catalan addition would then delete those blank lines,
  breaking the "pure insertion" signal the experiment measures.
- Keys sorted ignoring case at every level, as the Xcode IDE build sorts them.
- json.dumps with separators (',', ' : ') matches Xcode's "key" : value spacing; Python's
  default ": " is the trap the experiment is about. Writing a fresh file this way is safe.
- ensure_ascii=False, because Xcode writes non-ASCII raw. Python does not escape "/",
  and neither does Xcode, though the text avoids "/" anyway.
- No final newline: four of the five catalogs in Josh's apps end without one on
  2026-12-10. Checkpoint J1 (an IDE build) settles it.

The About text was checked against Etymonline (read in Chrome, because it refuses
automated fetches) and Wiktionary's kiwifruit on 2026-12-10. Two plan candidates were
corrected: orange lost its n- in Italian and French, not English, and no source gives a
year for the kiwifruit trade name.
"""
import json
import pathlib
import sys

FRUITS = {
    "avocado": "Avocado",
    "banana": "Banana",
    "blueberries": "Blueberries",
    "cherries": "Cherries",
    "coconut": "Coconut",
    "grapes": "Grapes",
    "greenApple": "Green Apple",
    "kiwi": "Kiwi",
    "lemon": "Lemon",
    "lime": "Lime",
    "mango": "Mango",
    "melon": "Melon",
    "olive": "Olive",
    "orange": "Orange",  # the emoji is named "tangerine"
    "peach": "Peach",
    "pear": "Pear",
    "pineapple": "Pineapple",
    "redApple": "Red Apple",
    "strawberry": "Strawberry",
    "tomato": "Tomato",
    "watermelon": "Watermelon",
}

ABOUT_TEXT = "\n\n".join([
    "For most of its history, English had one word for fruit, and the word was apple. Old "
    "English æppel meant an apple, but it also meant any fruit at all, and as late as the "
    "1600s an apple could be almost anything that grew on a tree except a berry, nuts "
    "included. Dates were \"finger-apples.\" That habit left its traces all over the fruit "
    "bowl.",

    "The peach is one of them. Latin called it mālum Persicum, the \"Persian apple,\" "
    "because it reached Europe by way of Persia, though the tree is native to China. Late "
    "Latin wore persica down to pessica, Old French wore that down to pesche, and English "
    "borrowed it around 1400. Greek had the same habit with its own word for apple, "
    "mēlon, which it used for foreign fruits generally. Its mēlopepōn, a "
    "\"gourd-apple,\" became Latin melo and then the English melon.",

    "The pineapple is an apple twice removed. In the late 1300s a pineapple was a pine cone, "
    "the apple of the pine. When Europeans met the tropical fruit, its scaly skin looked like "
    "a cone, and by the 1660s the name had moved over to it. English then needed a new word "
    "for the cone, and pine cone arrived in the 1690s.",

    "The orange came the longest way. Sanskrit nāraṅga, a word of uncertain origin, "
    "passed into Persian as nārang, into Arabic as nāranj, and into Italian as "
    "narancia. Then the n probably fell off, as speakers heard the article swallow it: "
    "\"una narancia\" in Italian, \"une narange\" in French. French may also have bent the "
    "vowel toward or, its word for gold. English took orange from French in the late 1300s "
    "but waited until the 1510s to use it for a color. English lost initial n's on its own, "
    "though not in this word: \"a nadder\" became \"an adder,\" and \"a napron\" became "
    "\"an apron.\"",

    "The cherry lost something too. English borrowed the Norman French cherise, heard its "
    "final sound as a plural, and trimmed it, leaving a cherry. The pea came about the same "
    "way.",

    "The apricot's name says that it ripens early. Latin praecoquum, \"early-ripening,\" the "
    "word behind precocious, passed through Byzantine Greek into Arabic as al-birqūq, "
    "picking up the Arabic article on the way, and then into Catalan and Portuguese. English "
    "wrote abrecock in the 1550s before settling on the French-looking apricot.",

    "Lemon and lime are close relatives in language as in the orchard. Lemon came around 1400 "
    "from Old French limon, from Arabic laymūn and Persian līmūn. Lime arrived in "
    "the 1630s, probably through Spanish lima or Portuguese limão, from the same Arabic "
    "and Persian source. Both may go back further still, to a word of the Malay archipelago "
    "such as Malay limaw, \"citrus fruit,\" but that last step is uncertain.",

    "The mango came by sea. Portuguese traders brought manga to Europe from Malay mangga and "
    "Tamil mankay, which joins man, \"mango tree,\" and kay, \"fruit.\" English had mango by "
    "the 1580s.",

    "Two fruits take their names from Nahuatl, the language of the Aztecs. Tomatl, said to "
    "mean \"the swelling fruit,\" became Spanish tomate and English tomate, which turned into "
    "tomato in the 1700s, probably under the influence of potato. Ahuacatl became Spanish "
    "aguacate, which Spanish speakers reshaped into avocado, a word they already had for a "
    "lawyer. English speakers did no better, and for a while the fruit was an \"alligator "
    "pear.\"",

    "The newest name in the list is a piece of marketing. The fruit of a Chinese vine was "
    "known in New Zealand as the Chinese gooseberry. Exporters there sold it abroad under a "
    "trade name taken from the national nickname, which comes from a flightless bird, and in "
    "the United States it has been the kiwi since about 1966. New Zealanders still say "
    "kiwifruit, keeping kiwi for the bird and for themselves.",
])

STRINGS = {
    "About.button": "About",
    "About.done": "Done",
    "About.text": ABOUT_TEXT,
    "About.title": "Where Fruit Names Come From",
    "FruitList.title": "Fruits",
    **{f"Fruit.{case}": name for case, name in FRUITS.items()},
}


def entry(value):
    return {
        "extractionState": "manual",
        "localizations": {
            "en": {"stringUnit": {"state": "translated", "value": value}},
        },
    }


def sorted_ignoring_case(obj):
    """Rebuild every dict with keys in Xcode's order: sorted, ignoring case."""
    if isinstance(obj, dict):
        return {k: sorted_ignoring_case(obj[k]) for k in sorted(obj, key=str.lower)}
    return obj


catalog = sorted_ignoring_case({
    "sourceLanguage": "en",
    "strings": {key: entry(value) for key, value in STRINGS.items()},
    "version": "1.1",
})

assert 3000 <= len(ABOUT_TEXT) <= 4000, len(ABOUT_TEXT)
assert "/" not in ABOUT_TEXT and "http" not in ABOUT_TEXT
assert '"' in ABOUT_TEXT  # the value must contain \" in the file

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                   pathlib.Path.home() / "Desktop/workspace/Unhobbling/Unhobbling/Localizable.xcstrings")
out.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, separators=(",", " : ")),
               encoding="utf-8")
print(f"wrote {out}: {len(STRINGS)} keys, About.text {len(ABOUT_TEXT)} characters")
