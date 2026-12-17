"""Hard time budgets for Gen Zone media work (17/12/2026, publisher #238/#239).

Root cause fixed here: photo search had per-socket timeouts but NO total
deadline, ran twice per article (scheduler preflight + pilot subprocess)
and a subprocess TimeoutExpired aborted the whole edition. Every media
phase now gets a monotonic Deadline; expiry degrades to the next tier
(exact repertory -> category-context repertory -> declared pertinent
illustration), never to an anonymous graphic and never to a dead edition.
"""
import os
import time


class Deadline:
    """Monotonic deadline; remaining()<=0 means the phase must degrade."""

    def __init__(self, seconds, label="media"):
        self.label = label
        self.end = time.monotonic() + max(0.0, float(seconds))

    @classmethod
    def at(cls, end, label="media"):
        obj = cls.__new__(cls)
        obj.label, obj.end = label, float(end)
        return obj

    def remaining(self):
        return self.end - time.monotonic()

    def expired(self, reserve=0.0):
        return self.remaining() <= reserve

    def cap(self, timeout, reserve=0.0):
        """Per-call socket timeout that can never overrun this deadline."""
        left=self.remaining()-reserve
        return max(0.05, min(float(timeout), left)) if left>0 else 0.05

    def child(self, seconds, label=None):
        return Deadline.at(min(self.end, time.monotonic() + float(seconds)),
                           label or self.label)


def env_seconds(name, default, lo, hi):
    try:
        return max(lo, min(hi, float(os.environ.get(name, "") or default)))
    except (TypeError, ValueError):
        return float(default)


# Defaults sized for 11-15 articles inside the 90-minute workflow:
# edition 50m, article <=210s, cover search <=50s, inside <=35s,
# video <=15s, >=45s always reserved for uploads + publish write.
EDITION_BUDGET_S = lambda: env_seconds("GENZONE_EDITION_BUDGET_S", 3000, 300, 4800)
ARTICLE_BUDGET_S = lambda: env_seconds("GENZONE_ARTICLE_BUDGET_S", 180, 60, 300)
COVER_SEARCH_S = lambda: env_seconds("GENZONE_COVER_SEARCH_S", 50, 5, 120)
INSIDE_SEARCH_S = lambda: env_seconds("GENZONE_INSIDE_SEARCH_S", 35, 5, 90)
VIDEO_S = lambda: env_seconds("GENZONE_VIDEO_S", 15, 0, 60)
WRITE_RESERVE_S = 45.0


def article_slice(edition_deadline, placements_left):
    """Fair per-article budget: remaining edition time / articles left,
    clamped so one slow article can neither starve nor block the rest."""
    left = max(1, int(placements_left or 1))
    fair = edition_deadline.remaining() / left
    return max(60.0, min(210.0, fair))
