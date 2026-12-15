#!/usr/bin/env python3
"""Terminal companion. No background service and no network access."""
import argparse
import select
import subprocess
import sys
import time
from datetime import datetime

from raspi_chan.web_search import generate

from raspi_chan.mind import create

def active(hour):
    return 9 <= hour < 21


def run(args):
    spoken = []
    def opening():
        if args.style == 'question':
            return generate("友達に聞いてみたいことを日本語で一つだけ短く質問して。")
        text = create(spoken,args.model)
        if text:
            spoken.append(text)
            del spoken[:-24]
        return text
    if args.once:
        print(opening())
        return
    print("9〜21時に自動発話します。返事は任意です。/now 今すぐ  /pause 休止  /resume 再開  /exit 終了", flush=True)
    due = time.monotonic()
    paused = False
    history = []
    while True:
        wait = 60 if paused or not active(datetime.now().hour) else max(0, min(60, due - time.monotonic()))
        ready, _, _ = select.select([sys.stdin], [], [], wait)
        line = None
        if ready:
            raw = sys.stdin.readline()
            if not raw or raw.strip() == "/exit":
                return
            line = raw.strip()
            if line in ("/pause", "/resume"):
                paused = line == "/pause"
                due = time.monotonic() + args.minutes * 60
                print("休止しました。" if paused else "再開しました。", flush=True)
                continue
            if not line:
                continue
        elif paused or time.monotonic() < due or not active(datetime.now().hour):
            continue
        auto = line is None
        try:
            if auto or line == "/now":
                text = opening()
                if auto and (not active(datetime.now().hour) or select.select([sys.stdin], [], [], 0)[0]):
                    continue
                history = []
            else:
                context = " ".join(history[-3:])[-200:]
                message = line[:180]
                prompt = f"直前の会話は「{context}」です。" if context else ""
                text = generate(prompt + message + " あなたはどう思いますか？")
                history.append("相手：" + message)
            if text:
                history.append("自分：" + text)
                history = history[-4:]
                print(f"\n[{datetime.now():%H:%M}] {text}", flush=True)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(f"生成失敗（{type(error).__name__}）", file=sys.stderr)
        finally:
            due = time.monotonic() + args.minutes * 60


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--style", choices=("monologue", "question"), default="monologue",
                        help="自動発話の種類（標準は独り言）")
    parser.add_argument('--model',choices=['0.5','1.5'],default='0.5')
    parser.add_argument("--once", action="store_true", help="時刻に関係なく一度だけ試す")
    parser.add_argument("--minutes", type=int, default=120, help="会話後の待ち時間（分）")
    args = parser.parse_args()
    if args.minutes < 1:
        parser.error("1分以上を指定してください")
    try:
        run(args)
    except KeyboardInterrupt:
        pass
