# Content Playbook — BrainBounce_yt

## 1. Channel Identity

- **Name:** `BrainBounce_yt` (`@BrainBounce_yt`)
- **Positioning:** Fast, clean, human-made daily brain tests & satisfying ball-escape physics Shorts.
- **Daily Cap:** Up to **3 Shorts/day**, rotated across formats so the feed stays fresh and avoids spam patterns.

---

## 2. Daily Rotation Schedule

| Slot | Format | Goal |
|---|---|---|
| Slot 1 | `QuizOnlyShort` | High comments (users drop `0/3 → 3/3` scores) |
| Slot 2 | `PhysicsOnlyShort` | High completion rate & looping rewatches |
| Slot 3 | `QuizPhysicsShort` (Combined) | Best of both: visual retention + comment trigger |

---

## 3. Hook Rules (First 1.5 Seconds)

- Never start with *"Hello guys"* or *"Welcome back"*.
- Lead with a challenge or tension:
  - *"90% fail #3"*
  - *"Every bounce makes the ball BIGGER"*
  - *"Can it escape before 30 seconds?"*
  - *"Sound ON for the ending"*
- Keep spoken lines tight:
  - `voiceQ`: under **4.0 seconds**
  - `voiceA`: under **2.8 seconds**

---

## 4. Question Bank Schema

Edit `EASY_BANK`, `MEDIUM_BANK`, or `HARD_BANK` in `motion_engine\build_daily_batch.py`:

```python
{
    "uid": "e5",  # unique ID tracked in out/used_log.json
    "question": "4 + 4 × 2 = ?",
    "options": ["16", "12", "8", "10"],
    "correctIndex": 1,  # 0=A, 1=B, 2=C, 3=D
    "explanation": "Multiply first: 4 + 8 = 12",
    "voiceQ": "Easy one. Four plus four times two.",
    "voiceA": "Twelve! Multiply first.",
}
```

### Question Quality Rules
- Every answer must be **100% mathematically or logically unambiguous**.
- Always include at least **1 tempting wrong answer** (e.g., forgetting order of operations).
- Round 3 should feel like a *"Wait—oh!!"* trap that makes viewers comment.

---

## 5. Metadata Template

Every rendered MP4 generates a matching `.txt` file parsed by `upload_youtube.py`:

```text
TITLE: 90% Fail Question #3! (Easy to Hard Quiz)

DESCRIPTION:
Can you solve all 3 levels before the timer runs out?
Comment your score below: 0/3, 1/3, 2/3, or 3/3!

#quiz #brainteaser #mathquiz #trivia #shorts #riddles

PINNED COMMENT:
Be honest — did you get #3 right on your first try? Drop your score!
```

`upload_youtube.py` automatically appends `#Shorts` if missing, trims title to `100` chars, extracts hashtags into API `tags`, and sets `selfDeclaredMadeForKids: false`.
