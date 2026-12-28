r"""
Curated high-view YouTube reference library for BrainBounce_yt (@BrainBounce_yt).

Use these channels purely for STYLE & STRUCTURE inspiration (colors, pacing,
hooks, sound timing, difficulty curves). Always generate 100% original code,
questions, audio, and visuals.

Usage:
  python reference.py
  python reference.py --format quiz
  python reference.py --format physics
"""
from __future__ import annotations

import argparse

REFERENCES = [
    # --- QUIZ / BRAIN-TEASER / RIDDLE REFERENCES ---
    {
        "format": "quiz",
        "name": "Quiz Blitz",
        "handle": "@QuizBlitz_",
        "url": "https://www.youtube.com/@QuizBlitz_/videos",
        "benchmark": "2.56M subs · Math Challenge video 1.5M views",
        "steal_style": [
            "Flat solid royal blue (#0057E7) background with zero gradients.",
            "Solid bright red top banner with bold white + yellow uppercase text.",
            "Crisp white question & option cards with black text and hard shadows.",
            "Easy -> Medium -> Hard escalation with instant green reveal.",
        ],
        "make_it_ours": "Jump straight to Q1 in 0.5s, keep Shorts at 30s, pair with Kokoro voiceover.",
    },
    {
        "format": "quiz",
        "name": "BRIGHT SIDE (Riddles)",
        "handle": "@BRIGHTSIDEOFFICIAL",
        "url": "https://www.youtube.com/watch?v=a6FNFmXLa-0",
        "benchmark": "17 Riddles video · 21M views",
        "steal_style": [
            "Strong curiosity hook ('Even the smartest professor fails...').",
            "Clear visual separation between setup and aha-moment answer.",
            "Short, punchy explanation that makes viewers feel smart.",
        ],
        "make_it_ours": "Compress to 1-line text riddles on clean white cards with 6s countdowns.",
    },
    {
        "format": "quiz",
        "name": "Number Observation / Odd-One-Out",
        "handle": "DAILY QUIZ style",
        "url": "https://www.youtube.com/watch?v=1AVaZDcC0MA",
        "benchmark": "Similar DAILY QUIZ video · 495K views",
        "steal_style": [
            "Pure code-generated grid of repeated numbers/letters with 1 odd tile.",
            "Zero stock footage or images required.",
            "Easy -> Medium -> Hard zoom/grid density escalation.",
        ],
        "make_it_ours": "Add a dedicated OddOneOutShort format inside Remotion.",
    },

    # --- SATISFYING PHYSICS / BOUNCING BALL REFERENCES ---
    {
        "format": "physics",
        "name": "RoBounce (Bouncing Ball Escape)",
        "handle": "RoBounce Shorts",
        "url": "https://www.youtube.com/shorts/nVrrIbLBcbE",
        "benchmark": "Viral Shorts format (millions of views across genre)",
        "steal_style": [
            "Pure solid black (#000000) background for maximum contrast.",
            "Single crisp white ring with opening gap.",
            "Ball grows/speeds up with tuned musical note on every single bounce.",
            "Clear visual payoff when the ball finally escapes.",
        ],
        "make_it_ours": "Add geometric bounce chord lines, live bounce & ball-size counters, and new modes (Multiply x2, Concentric Rings).",
    },
    {
        "format": "physics",
        "name": "Pink Simulations",
        "handle": "@PinkSimulations",
        "url": "https://www.youtube.com/@PinkSimulations",
        "benchmark": "High-retention physics Shorts (11K-27K+ on recent clips)",
        "steal_style": [
            "Concrete curiosity titles ('5 kg vs 5 tons', '128 sides vs 35° ramp').",
            "Clean progression from calm start to chaotic climax.",
        ],
        "make_it_ours": "Title every PhysicsOnlyShort with exact bounce count or size rule.",
    },
    {
        "format": "physics",
        "name": "Fubeca's Marble Runs",
        "handle": "@Fubeca",
        "url": "https://www.youtube.com/watch?v=UGVtLG3gHiU",
        "benchmark": "World Cup marble race · 306K views",
        "steal_style": [
            "Elimination/race tension where viewers root for one team/color.",
            "100% 2D physics simulation — easy to randomize daily.",
        ],
        "make_it_ours": "Future v1.2 format: 6-color ball elimination race inside Remotion.",
    },
    {
        "format": "quiz",
        "name": "Monkey Quiz (Odd One Out)",
        "handle": "@MonkeyQuiz",
        "url": "https://www.youtube.com/watch?v=gkttVcST8CA",
        "benchmark": "Find The Odd One Out · 4.1M views (Shorts genre 718K-15M)",
        "steal_style": [
            "Crisp timed spot-the-difference grid with 1 odd character/number.",
            "Strong visual countdown + instant ring highlight on reveal.",
            "Zero AI images needed — pure sharp typography & grid layout.",
        ],
        "make_it_ours": "30s Easy -> Medium -> Hard letter/number odd-one-out grids in flat Quiz Blitz colors.",
    },
    {
        "format": "quiz",
        "name": "quizblitzshorts (Who Has More / Vs)",
        "handle": "@quizblitzshortss",
        "url": "https://m.youtube.com/channel/UCzats2wIEAGbsNs-UjNjEqQ/videos",
        "benchmark": "105 subs channel hitting 27K-37K views/Short on A-vs-B trivia",
        "steal_style": [
            "Two rivals, one question, 10 seconds — instant hook.",
            "Simple comparison framing (Country A vs Country B, Bigger/More).",
            "Fast score challenge driving comments ('Can you get 2/2?').",
        ],
        "make_it_ours": "Add fast A-vs-B trivia rounds with verified facts & zero fluff.",
    },
    {
        "format": "physics",
        "name": "TimoBingmann (Sorting Algorithms)",
        "handle": "Classic Code Visualization",
        "url": "https://www.youtube.com/watch?v=kPRA0W1kECg",
        "benchmark": "29M views",
        "steal_style": [
            "Syncing rising pitch sound effects directly to visual state changes.",
            "Pure minimal dark canvas with zero clutter.",
        ],
        "make_it_ours": "Borrow pitch-escalation audio psychology for our bouncing ball chimes.",
    },
    {
        "format": "physics",
        "name": "Viral #bouncingball Escape / Multiply Genre",
        "handle": "#bouncingball Shorts",
        "url": "https://www.youtube.com/hashtag/bouncingball/shorts",
        "benchmark": "Top Shorts hitting 1.1M-42M views",
        "steal_style": [
            "Escalating rules: Multiply x2 on bounce, Concentric Rings, Shatter Walls.",
            "Instant action in frame 1 — zero intro pause.",
            "Tuned musical melody on each wall impact.",
        ],
        "make_it_ours": "Build multi-mode PhysicsOnlyShort (grow / multiply / concentric rings) with tuned melodies.",
    },
]


def print_references(fmt: str = "all") -> None:
    selected = [r for r in REFERENCES if fmt == "all" or r["format"] == fmt]
    print(f"=== BrainBounce_yt Reference Library ({len(selected)} entries) ===\n")
    for idx, r in enumerate(selected, 1):
        print(f"{idx}. [{r['format'].upper()}] {r['name']} ({r['handle']})")
        print(f"   URL:       {r['url']}")
        print(f"   Benchmark: {r['benchmark']}")
        print("   Style cues:")
        for cue in r["steal_style"]:
            print(f"     - {cue}")
        print(f"   Our twist: {r['make_it_ours']}\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=["all", "quiz", "physics"], default="all")
    args = parser.parse_args()
    print_references(args.format)


if __name__ == "__main__":
    main()
