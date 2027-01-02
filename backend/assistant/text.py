"""One way of reading what a person writes, for the rules and for finding an order."""

import re
import unicodedata

# Seen as nothing or as a blank, though Unicode does not call them format characters.
_BLANKS = frozenset("\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0")
# Letters of other alphabets that look like ours: "іgnоrа" written with Cyrillic reads "ignora".
_LOOKALIKES = str.maketrans(
    "аАВеЕоОрРсСуУхХіІїЇјЈѕЅкКмМТНһԁԛԝαΑΒεΕΖΗιΙκΚΜνΝοΟρΡτΤυΥχΧıɑɡɩ",
    "aABeEoOpPcCyYxXiIiIjJsSkKmMTHhdqwaABeEZHiIkKMvNoOpPtTuYxXiagi",
)
# One word written letter by letter, always with the same thing in between: "i g n o r a".
_SPELLED = re.compile(r"(?<![^\W_])[^\W\d_]([ .\-_*])(?:[^\W\d_]\1)+[^\W\d_](?![^\W_])")


def _is_hidden(char):
    if char in "\n\t":
        return False
    # Every "C" category, and the marks that only choose how the letter before is drawn.
    return (
        unicodedata.category(char)[0] == "C"
        or char in _BLANKS
        or "\ufe00" <= char <= "\ufe0f"
        or "\U000e0100" <= char <= "\U000e01ef"
    )


def clean(text):
    """The text without characters that are not seen, as it is kept and shown."""
    return "".join(c for c in text if not _is_hidden(c)).strip()


def as_read(text):
    """What a person would read: standard letters and digits, spelled-out words together."""
    text = clean(unicodedata.normalize("NFKC", clean(text)))
    text = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
    text = " ".join(text.translate(_LOOKALIKES).split())
    return _SPELLED.sub(lambda spelled: spelled[0].replace(spelled[1], ""), text)


def plain(text):
    """Lowercase, without accents and with single spaces: "¿Dónde  está?" reads "¿donde esta?"."""
    decomposed = unicodedata.normalize("NFD", unicodedata.normalize("NFKC", text).lower())
    return " ".join("".join(c for c in decomposed if unicodedata.category(c) != "Mn").split())


def words(text):
    return re.findall(r"[a-z0-9]+", plain(text))
