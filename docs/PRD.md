# Product Requirements Document (PRD) — BrainBounce_yt

| Field | Value |
|---|---|
| **Product** | BrainBounce_yt Automated YouTube Shorts Engine |
| **Channel** | `BrainBounce_yt` (`@BrainBounce_yt`) |
| **Owner** | Kanak Saini |
| **Status** | v1.0 — Production Ready (First private upload verified) |
| **Last Updated** | 2026-12-28 |

---

## 1. Vision & Problem Statement

Most automated YouTube "AI video" tools rely on paid APIs (stock footage, TTS credits, cloud renders), produce repetitive generic visuals ("AI slop"), and break down when scaling to multiple uploads per day.

**BrainBounce_yt** solves this with a **100% free, 100% offline, unlimited local pipeline** on a standard laptop that generates crisp, human-looking vertical Shorts—combining **fast-paced quizzes** and **satisfying bouncing-ball physics**—and publishes directly to YouTube via the Data API v3.

---

## 2. Goals & Non-Goals

### Goals
- **\$0 operating cost:** Zero paid APIs, stock libraries, or cloud rendering.
- **High-volume output:** Up to **3 unique Shorts/day** on local hardware (`RTX 2050 4 GB` / CPU).
- **Zero "AI slop" look:** Flat, bold, high-contrast human-made visual styles inspired by proven YouTube formats (**Quiz Blitz** and **RoBounce / ViralBalls**).
- **Non-repeating content:** Track every used question ID and physics seed across runs.
- **Automated publishing:** Upload straight from laptop to `@BrainBounce_yt` with title, description, tags, `#Shorts`, and privacy/schedule control.

### Non-Goals
- No documentary/stock-footage essay pipeline (requires paid footage & human editors).
- No local generative AI video models (infeasible on 4 GB VRAM).
- No multi-user SaaS dashboard or cloud deployment.
- No scraping or copying copyrighted music, footage, or thumbnails.

---

## 3. Target Audience

- **Primary:** English-speaking **US & global YouTube Shorts viewers** (ages 13–44) scrolling mobile feeds.
- **Psychographic hook:** Quick mental challenges (*"Can I solve this before 0s?"*) and hypnotic physics loops (*"Will the ball escape?"*).

---

## 4. Product Formats

### Format A — `QuizOnlyShort`
- **Inspiration:** Quiz Blitz (`@QuizBlitz_`).
- **Structure:** Short hook → Easy → Medium → Hard (with A/B/C/D vertical cards, countdown bar, reveal + 1-line explanation).
- **Audio:** Offline Kokoro-82M US voiceover (`am_michael`), card pops, 3s countdown ticks, victory chord, ducked ambient bed.

### Format B — `PhysicsOnlyShort`
- **Inspiration:** RoBounce / ViralBalls satisfying ball-in-circle simulations.
- **Structure:** Minimal top hook → full-screen white rotating ring → ball grows & speeds up on every bounce → geometric bounce chord lines → escape explosion with 44 particles.
- **Audio:** Frame-synced ascending pentatonic marimba chimes + escape burst chord.

### Format C — `QuizPhysicsShort` (Combined)
- **Structure:** Quiz Blitz flat cards on top + bouncing ball escape arena below, timed so the ball escapes as the answer reveals.

---

## 5. Success Metrics (KPIs)

| Metric | Early Target (30 Days) | Scale Target (90 Days) |
|---|---|---|
| Publishing cadence | 2–3 Shorts/day | 3 Shorts/day consistently |
| Viewed vs. Swiped Away | ≥ 65% viewed | ≥ 75% viewed |
| Average Percentage Viewed | ≥ 75% (22s+ of 30s) | ≥ 90%+ (looping) |
| Comment engagement | ≥ 1 comment / 100 views | ≥ 2 comments / 100 views |
| Operating cost | \$0/month | \$0/month |

---

## 6. Roadmap

- **v1.0 (Current):** Offline Quiz, Physics, and Combined Shorts; non-repeating `used_log.json`; metadata `.txt` generator; working YouTube Data API v3 uploader (`6ktXYiSaNOs` verified Private).
- **v1.1 (Next — Retention Polish):**
  - Jump straight into Question 1 in `0.5s` (cut 2.2s intro card on `QuizOnlyShort`).
  - Expand question bank from 12 to **50+ questions** (math traps, riddles, number sequences, odd-one-out grids).
- **v1.2 (Physics Variety):**
  - Add modes: *Multiply ×2*, *Concentric Rings*, *Shatter Segments*, and *Recognizable Bounce Melodies*.
  - Micro screen-shake on escape impact.
- **v1.3 (Full Automation):**
  - Add `--publish` flag & Windows Task Scheduler trigger for unattended daily builds + scheduled uploads (`publishAt`).
