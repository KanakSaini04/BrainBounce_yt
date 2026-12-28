# Design System — BrainBounce_yt

Locked visual rules for **zero gradients, zero neon glows, zero AI slop**.

---

## 1. Core Principles

- **Flat solid colors only.** No linear/radial gradients, no glassmorphism, no backdrop blurs.
- **Zero glow effects.** No `drop-shadow` neon halos, no colored `box-shadow` blooms, no glowing text.
- **Instant mobile readability.** Thick crisp borders (`4–8 px solid #111111`), solid hard offset shadows (`0 8px 0 #00267A`), heavy bold uppercase sans-serif (`Arial Black`, `Arial`, `Helvetica`).
- **Shorts safe zone.** Keep essential text and CTA clear of YouTube's bottom title overlay and right-side icon rail.

---

## 2. Format A & C — Quiz Blitz Palette (`QuizOnlyShort`, `QuizPhysicsShort`)

| Token | Hex | Usage |
|---|---|---|
| `BG_BLUE` | `#0057E7` | Full-screen background |
| `DARK_BLUE` | `#0038A8` | Arena floor, timer track, CTA pill |
| `SHADOW_BLUE` | `#00267A` | Hard offset card shadows, header bottom border |
| `HEADER_RED` | `#E60023` | Top game-show banner, Hard pill |
| `GOLD_YELLOW` | `#FFE600` | Progress bar, timer badge, Medium pill, highlight words |
| `CORRECT_GREEN` | `#00C853` | Easy pill, revealed answer card, explanation strip |
| `CARD_WHITE` | `#FFFFFF` | Question card, option buttons, arena ring |
| `INK_BLACK` | `#111111` | Primary text on white/yellow, borders |

Option badge colors: `A` `#E60023` · `B` `#0057E7` · `C` `#FF8C00` · `D` `#00A859`.

---

## 3. Format B — Physics Minimal Palette (`PhysicsOnlyShort`)

| Element | Color | Rule |
|---|---|---|
| Background | `#000000` | Pure solid black |
| Main Ring | `#FFFFFF` | Flashes solid ball color for `6 frames` on bounce; turns `#22C55E` on escape |
| Ball Palette | `#FFE600`, `#EF4444`, `#22C55E`, `#3B82F6`, `#F97316`, `#FFFFFF` | Flat solid fills only |
| Primary Text | `#FFFFFF` | Hook headline & live bounce counter |
| Secondary Text | `#AAAAAA` / `#888888` | Sub-hook & footer labels |
| Highlight Stat | `#FFE600` | Live ball size (`px`) |

---

## 4. Typography & Canvas

- **Canvas:** `1080×1920` (9:16 vertical).
- **Quiz question font:** `104 px` (single-line) / `66 px` (multi-line) on `QuizOnlyShort`; `84 px` / `54 px` on `QuizPhysicsShort`.
- **Options:** `60 px` stacked vertically on `QuizOnlyShort`; `48 px` 2×2 grid on `QuizPhysicsShort`.
- **Physics hook:** `58 px` headline + `34 px` subtitle.
- **Numbers:** Always `fontVariantNumeric: 'tabular-nums'` so timers and counters never jitter.
