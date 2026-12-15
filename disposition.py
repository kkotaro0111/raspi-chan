"""Time-based preferences and mood for the HDMI companion."""
import json
from private_io import save_json
import math
import random
import sys
from pathlib import Path
from personality import expression

STATE = Path(__file__).with_name('disposition.json')
MOODS = ('穏やか', 'ごきげん', '好奇心')
HALF_LIFE = 3 * 3600
MOOD_SECONDS = 180


class Disposition:
    def __init__(self, interests, path=STATE):
        self.interests = interests
        self.path = path
        try:
            data = json.loads(path.read_text())
            self.updated = float(data['updated'])
            self.scores = {key: min(6.,max(0.,float(data['scores'].get(key,0))))
                           for key in interests}
            self.mood = MOODS.index(data['mood'])
            self.until = float(data['until'])
            self.recent = [key for key in data['recent'] if key in interests][-4:]
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            self.updated = self.until = self.mood = 0
            self.scores = dict.fromkeys(interests,0.)
            self.recent = []

    def decay(self, now):
        factor = 0.5 ** (max(0, now-self.updated)/HALF_LIFE)
        self.scores = {k: v*factor for k,v in self.scores.items()}
        self.updated = now
        if now >= self.until:
            self.mood = 0

    def observe(self, text, now):
        self.decay(now)
        hits = [key for key, words in self.interests.items()
                if key in text or any(w in text for w in words)]
        for key in hits:
            gain = 1.5 if key in text else 1 / len(hits)
            self.scores[key] = min(6., self.scores[key]+gain)
        reaction = expression(text)
        if not reaction and any(w in text for w in ('見つけ','初めて','きらり','ひらめ','どきどき')):
            reaction = 2
        if not reaction and any(w in text for w in ('心地よ','やさし','嬉し','ほっと','きれい','きらきら')):
            reaction = 1
        if reaction:
            self.mood = reaction
            self.until = now + MOOD_SECONDS

    def plan(self, now):
        self.decay(now)
        options = [k for k in self.interests if k not in self.recent]
        # Sometimes follow a less familiar subject instead of reinforcing past output.
        explore = random.random() < (.45 if self.mood == 2 else .25)
        weights = [(1/(1+self.scores[k]) if explore else 1+self.scores[k]) for k in options]
        focus = random.choices(options,weights)[0]
        self.recent = (self.recent+[focus])[-4:]
        try:
            save_json(self.path, dict(updated=now, scores=self.scores, mood=MOODS[self.mood],
                                      until=self.until, recent=self.recent))
        except OSError as exc:
            print('disposition:',exc,file=sys.stderr)
        return dict(focus=focus, mood=MOODS[self.mood], scores=self.scores.copy())


def motion(t, mood):
    # Slow, bounded motion. Gaze rests between short glances.
    phase = t % 12
    glance = max(0., min(1., (phase-2)*3, (4.5-phase)*3))
    side = 1 if int(t//12)%2 == 0 else -1
    gaze = round(side * glance * (12 if mood==2 else 8))
    angle = round((5,9,7)[mood]*math.sin(2*math.pi*t/(5.6,3.8,4.8)[mood]))
    bob = round((3,6,4)[mood]*math.sin(2*math.pi*t/4.8))
    return gaze,angle,bob
