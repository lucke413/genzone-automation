"""Date-effective editorial topic targets; never force unapproved articles."""
from genzone_edition_policy import effective
ROTATING = (
    ("musica", "amore-vita", "game-tech"),
    ("trend-viral", "cinema-tv", "beauty"),
    ("manga-libri", "lifestyle", "quiz-curiosita"),
)


def edition_topics(day):
    first, second, third = ROTATING[day.toordinal() % len(ROTATING)]
    if effective(day):
        return ("people-gossip", "reality-talent", "moda", "people-gossip", first,
                "reality-talent", "people-gossip", "moda", "reality-talent", "people-gossip")
    return (
        "people-gossip", "reality-talent", "moda", "people-gossip", first,
        "reality-talent", "people-gossip", second, "reality-talent", "people-gossip",
        "moda", "people-gossip", "reality-talent", third, "people-gossip",
    )
