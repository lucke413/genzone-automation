"""Target positions for a fifteen-story edition, in Italian local time."""
ROTATING = (
    ("musica", "amore-vita", "game-tech"),
    ("trend-viral", "cinema-tv", "beauty"),
    ("manga-libri", "lifestyle", "quiz-curiosita"),
)


def edition_topics(day):
    first, second, third = ROTATING[day.toordinal() % len(ROTATING)]
    return (
        "people-gossip", "reality-talent", "moda", "people-gossip", first,
        "reality-talent", "people-gossip", second, "reality-talent", "people-gossip",
        "moda", "people-gossip", "reality-talent", third, "people-gossip",
    )
