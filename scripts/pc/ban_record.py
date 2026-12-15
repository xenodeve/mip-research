"""The recorded `code ban` events of one answer that its kept text still holds, by sample position (pb40b_ban_replay.py's record check).

A ban event records `at`, the sample position in the text as it stood then, and `ids`, how many token ids it banned. A later event that
cuts or rewrites the text from a position at or before that `at` (an answer rewind, an answer close, any event with `cut_tokens`)
removes the token the ban was for: the position now holds other text (the rewound reply's new draw, the close's cue), so that ban is
stale and is not compared. Of several kept bans at one position the latest stands (the text there is the one it was made for)."""

TEXT_CUTS = ('answer rewind', 'answer close')   # the answer acts that cut back and write from their `at`


def kept_bans(events, kind='code ban'):
    """({position: banned ids count} of the bans the kept text holds, the number of stale bans)."""
    kept, stale = {}, 0
    events = list(events or ())
    for i, e in enumerate(events):
        if e.get('kind') != kind or not isinstance(e.get('ids'), int):
            continue
        p = int(e['at'])
        if any((later.get('cut_tokens') or later.get('kind') in TEXT_CUTS) and int(later.get('at', p + 1)) <= p
               for later in events[i + 1:]):
            stale += 1
            continue
        kept[p] = int(e['ids'])
    return kept, stale
