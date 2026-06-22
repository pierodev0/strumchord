PITCH_CLASS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

PREFERRED_SPELLING_MAP = {
    'Bb': 'A#', 'Db': 'C#', 'Eb': 'D#', 'Gb': 'F#', 'Ab': 'G#',
}

QUALITY_LIST = [
    'min', 'maj', 'dim', 'aug', 'min6', 'maj6', 'min7', 'minmaj7',
    'maj7', '7', 'dim7', 'hdim7', 'sus2', 'sus4',
]


def idx2voca_chord():
    mapping = {}
    for root_idx in range(12):
        default_name = PITCH_CLASS[root_idx]
        root = PREFERRED_SPELLING_MAP.get(default_name, default_name)
        for qi, quality in enumerate(QUALITY_LIST):
            idx = root_idx * 14 + qi
            mapping[idx] = root if quality == 'maj' else f"{root}:{quality}"
    mapping[168] = "X"
    mapping[169] = "N"
    return mapping


def format_chord_label(label: str) -> str:
    if label in ("X", "N"):
        return label
    return label.replace(":min", "m").replace(":maj", "").replace(":dim", "dim").replace(":aug", "aug")
