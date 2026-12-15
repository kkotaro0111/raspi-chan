#!/usr/bin/env python3
import argparse
import fcntl
import math
import random
import signal
import sys
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from raspi_chan.settings import Settings, load_settings
from raspi_chan.private_io import prepare_data
from raspi_chan.keyword_search import KeywordText
from raspi_chan.mind import recall, remember, valid
from raspi_chan.curiosity import next_thought, INTERESTS
from raspi_chan.disposition import Disposition, motion
from raspi_chan.kms import private_display

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'assets'))
from PIL import Image, ImageChops, ImageDraw, ImageFont

FONT = ROOT / 'assets/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
INK = '#102d36'
PAPER = '#fff8e4'
SIZE = (1280, 720)
STOP = Event()


def lines(text):
    # Balance the lines, preferring breaks after punctuation.
    if len(text) <= 10:
        return [text]
    n = (len(text)+9)//10
    cuts = [i for i in range(max(1, len(text)-10*(n-1)), 11)
            if text[i] not in '、。！？っゃゅょー」…' and text[i-1] not in '「']
    i = min(cuts, key=lambda k: abs(k-len(text)/n) - 3*(text[k-1] in '、。')) if cuts else 10
    return [text[:i]] + lines(text[i:])


def face(blink, mood, gaze, angle):
    img = Image.new('RGB',(400,540),INK)
    sprout = Image.new('RGBA',(164,120))
    leaf = ImageDraw.Draw(sprout)
    leaf.line((82,115,82,60),'#90e8bf',10)
    leaf.ellipse((26,36,82,75),'#90e8bf')
    leaf.ellipse((82,21,141,71),'#f4c86a')
    sprout = sprout.rotate(angle,center=(82,98),resample=Image.Resampling.BILINEAR)
    img.paste(sprout,(136,130),sprout)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((52,220,388,503), 112, '#90e8bf')
    for center in (151,289):
        x = center + gaze
        if blink:
            d.rounded_rectangle((x-21,348,x+21,358), 5, INK)
        elif mood == 1:
            d.arc((x-24,334,x+24,384),180,360,INK,10)
        else:
            d.rounded_rectangle((x-15,318,x+15,376), 15, INK)
            d.ellipse((x-7,326,x+3,336), PAPER)
        cx = center + (26 if center>220 else -26)
        d.rounded_rectangle((cx-22,399,cx+22,414), 8, '#fb9682')
    if mood == 2:
        d.ellipse((205,391,235,423),INK)
    else:
        d.arc((184,357,256,420),18,162,INK,10)
    return img.crop((0,110,400,540))


DOT_POS = (SIZE[0]-96, SIZE[1]-52)


def indicator(phase):
    tile = Image.new('RGB', (60, 16), INK)
    draw = ImageDraw.Draw(tile)
    for i in range(3):
        strength = (1 + math.cos(math.tau * (phase / 18 - i / 3))) / 2
        color = tuple(round(a+(b-a)*strength) for a,b in zip((53,83,89),(137,198,179)))
        x = 10 + 20*i
        draw.ellipse((x-5,3,x+5,13), color)
    return tile


def background(text):
    img = Image.new('RGB',SIZE,INK)
    if not text:
        return img
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((455,122,1235,598), 72, PAPER)
    d.polygon([(402,370),(474,318),(474,390)],PAPER)
    rows = lines(text)
    font = ImageFont.truetype(str(FONT), 68)
    for j,row in enumerate(rows):
        d.text((500,360+(j-(len(rows)-1)/2)*98),row,font=font,fill=INK,
               anchor='lm',stroke_width=1)
    return img


def render(text, blink=False, mood=0, phase=None):
    img = background(text)
    img.paste(face(blink,mood,0,0),(0 if text else 420,110))
    if phase is not None:
        img.paste(indicator(phase),DOT_POS)
    return img


def packed(img):
    r,g,b = img.split()
    lo = ImageChops.add(b.point(lambda x:x>>3),g.point(lambda x:(x&28)<<3))
    hi = ImageChops.add(r.point(lambda x:x&248),g.point(lambda x:x>>5))
    return Image.merge('LA',(lo,hi))


def rgb565(img):
    return packed(img).tobytes()


def active(hour, settings):
    return settings.wake_hour <= hour < settings.sleep_hour


def show(present, seconds, model, online, settings=Settings()):
    history = recall()
    indicators = [packed(indicator(i)) for i in range(18)]
    traits = Disposition(INTERESTS)
    if not traits.updated:
        for item in history[-8:]:
            traits.observe(item, time.time())
    pool = ThreadPoolExecutor(max_workers=1)

    def submit(budget):
        plan = traits.plan(time.time())
        plan['name'] = settings.name
        return pool.submit(next_thought, history.copy(), model, budget, STOP,
                           online, plan, settings.search_interval_minutes * 60)

    last = None
    future = None
    started = time.monotonic()
    previous = None
    while not STOP.is_set():
        now = time.monotonic()
        hour = time.localtime().tm_hour
        awake = active(hour, settings)
        if awake != last:
            last = awake
            due = now
            text = history[-1] if awake and history else ''
            base = packed(background(text))
            previous = None
            blink_at = now+random.uniform(3,6)
            closed = not awake
            future = submit(55) if awake else None
        if awake and due <= now and future.done():
            try:
                candidate = future.result()
            except Exception as exc:
                print(type(exc).__name__,flush=True)
                candidate = ''
            practical = isinstance(candidate, KeywordText)
            if candidate and valid(candidate, history, hour, practical):
                text = candidate
                remember(history,text)
                traits.observe(text,time.time())
                base = packed(background(text))
                previous = None
                status = '[keyword]' if practical else '[displayed]'
            else:
                status = '[held]' if text else '[silent]'
            print(time.strftime('%H:%M:%S'), model, status, flush=True)
            due = now+seconds
            future = submit(min(55,max(12,seconds-1)))
        if awake and now >= blink_at:
            closed = not closed
            blink_at = now + (0.18 if closed else random.uniform(3,6))
        t = now-started
        mood = traits.mood if awake and time.time()<traits.until else 0
        gaze, angle, bob = motion(t,mood) if awake else (0,0,0)
        dots = int(t*10)%18 if awake and not future.done() else -1
        pose = (closed,mood,gaze,angle,dots,bob)
        if pose != previous:
            frame = base.copy()
            frame.paste(packed(face(*pose[:4])),(0 if text else 420,110+bob))
            if dots >= 0:
                frame.paste(indicators[dots], DOT_POS)
            present(frame.tobytes())
            previous = pose
        STOP.wait(max(.01, .1-(time.monotonic()-now)) if awake else 2)


def parse_options(argv=None):
    parser = argparse.ArgumentParser()
    try:
        settings = load_settings()
    except (OSError, ValueError):
        parser.error('config.toml の形式・値・権限を確認してください')
    parser.add_argument('--seconds',type=int,default=settings.interval_seconds)
    parser.add_argument('--model',choices=['0.5','1.5'],default=settings.model)
    web = parser.add_mutually_exclusive_group()
    web.add_argument('--offline', dest='web', action='store_false')
    parser.set_defaults(web=settings.enabled)
    web.add_argument('--web',action='store_true',help='自動Web検索を有効にする')
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args(argv)
    if args.seconds < 5:
        parser.error('5秒以上を指定してください')
    return args, settings


def main():
    args, settings = parse_options()
    if args.preview:
        preview = ROOT / 'local/preview'
        preview.mkdir(mode=0o700, parents=True, exist_ok=True)
        render(next(iter(reversed(recall())),'')).save(preview/'preview.png')
        return
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:STOP.set())
    with open('/dev/fb0','rb',buffering=0) as dev:
        fcntl.flock(dev,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prepare_data()
        with private_display() as present:
            show(present,args.seconds,args.model,args.web,settings)


if __name__ == '__main__':
    main()
