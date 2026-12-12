# 🎚️ Intelligent Vocal and Music Mixing Studio

One desktop app with two parts:

- **🎛️ Studio** — import your stems from Audacity, Suno or any DAW (vocals, drums, bass, instruments), analyse each one,
  apply **gentle, natural pitch correction** to the vocal (vibrato and expression kept), and
  compare before/after with an instant **A/B player**. The original mix and stems are
  stored read-only and fingerprinted, so they are never altered.
- **🎧 Mix Mentor** — measures a finished mix and asks Claude for feedback like an experienced
  engineer/producer, compares with your favourite references, and tracks progress across versions.
  Tuned for 90s alternative rock, stripped-back acoustic "unplugged" sessions.

> **Status:** the pitch engine is built and tested. The automatic **mixing engine** (context-aware
> EQ, compression, balance and unmasking) is the next stage — it will be added once the pitch
> engine has been checked on one of your real recordings (see *Test the pitch engine on your own
> recording* below).

---

## Setup on Windows (easiest)

1. **Install Python 3.12** from https://www.python.org/downloads/. In the installer, tick
   **"Add python.exe to PATH"**.
2. **Download this project** (on GitHub: *Code → Download ZIP*) and unzip it, e.g. to
   `Documents\Mixing Studio`.
3. Open the `mix-mentor` folder and **double-click `install_windows.bat`**. It creates a private
   Python environment, installs everything (a few minutes) and puts a **Mixing Studio** shortcut on
   your desktop.
4. *(For the AI feedback tab only)* set your Anthropic API key — see step 4 and 5 of the manual
   setup below. On Windows the permanent way is to open PowerShell and run
   `setx ANTHROPIC_API_KEY "sk-ant-..."`, then restart the studio.
5. **Double-click "Mixing Studio"** on your desktop. It opens in its own window.

The window uses Microsoft Edge WebView2, which is built into Windows 10 and 11. If you see an
error about it, install the "Evergreen" runtime from Microsoft's WebView2 page.

## Using the Studio

1. **Create a project** (one per song).
2. **Import**: drop all the stems in the second box, and optionally your original full mix in the
   first (it is kept untouched as the "before" reference).
   - **From Audacity:** File → Export Audio, set *Export Range* to *Multiple files* and split by
     *Tracks* (older versions: File → Export → Export Multiple). Use WAV. Make sure every track
     starts at 0:00 so the stems stay in sync — the studio warns you if their lengths differ.
     Audacity project files (`.aup3`) can't be opened directly; export them first.
   - Track names like `Lead Vox`, `Ac Gtr`, `BVs`, `Kick`, `Cello` or Suno's `Song (Vocals).wav` are
     recognised automatically; anything else (e.g. `Audio 1`) shows as *other* — fix it in the table.
3. **Analyse all stems** for loudness, peaks, tone and width per stem.
4. **Gentle vocal pitch correction**:
   - *Key*: leave on Auto. It is detected from the instrumental stems (more reliable than the
     vocal). Set it by hand if it is wrong.
   - *Strength* (default 60%): how far each off note moves toward pitch. 50–70% sounds natural;
     100% is tight.
   - *Leave alone if within* (12 cents): notes this close are not touched at all.
   - *Ignore notes further off than* (70 cents): bigger deviations are usually deliberate (slides,
     blue notes) and are left as sung.
   - *Steady wandering pitch* (25%): evens out slow drift on held notes. **Vibrato is never
     changed.**
   - *Note-start ease-in* (70 ms): keeps natural scoops into notes. Lower = more "tuned" sound.
   Click **Analyse vocal pitch**, look at the chart (grey = as sung, blue = corrected, orange =
   target), adjust the sliders (they update instantly), then **Render corrected vocal**.
5. **A/B**: press Play, then switch with the **A/B** buttons or the **Tab** key. Both play in sync,
   so you hear only the difference. Keep *Loudness-match* on so neither version wins just by being
   louder. *In the song* compares the untouched Suno bounce against the stems with your tuned vocal.

### How the pitch engine works

It follows the sung pitch every 12 ms (librosa pYIN, refined with YIN for cent-level accuracy),
splits it into notes, and judges each note by a smoothed pitch line so vibrato doesn't fool it.
It moves each **whole note** toward the nearest note in the key, which keeps vibrato and
expression inside the note exactly as sung, and fades the correction in at the start of each note.
The audio is shifted with PSOLA, which moves pitch without moving the formants, so the voice
keeps its character. Parts that need no correction are passed through bit-for-bit.

Tested on synthetic vocals with known errors (`python -m pytest tests -q`): out-of-tune notes
land within ~1 cent at full strength, in-tune and deliberate notes are untouched, vibrato depth
is kept, level is unchanged, and a 3-minute stereo vocal takes about 15 s.

## Test the pitch engine on your own recording

Before more features are added, try it on a real vocal stem (an Audacity export is fine). From the `mix-mentor` folder,
in PowerShell:

```powershell
.venv\Scripts\activate
python test_my_vocal.py "C:\path\to\Lead Vox.wav" --instrumental "C:\path\to\Full Mix.wav"
```

It never changes your file. It writes a `pitch_test_output` folder next to it containing:
- the tuned vocal;
- `-AB.wav`: alternating 8 s of original, then tuned;
- a note-by-note report;
- an interactive pitch chart.

Listen to the A/B file, then paste the printed summary (and what you heard) back to Claude.

### Where the Studio saves things

`data/projects/<song>/originals/` (read-only copies of what you imported),
`data/projects/<song>/renders/` (tuned vocals; later, mixes) and `project.json`.

---

## Manual setup (Mac, Linux, or Windows by hand)

You only do steps 1–4 once. All commands are typed into a **terminal**:
- **Mac:** open the *Terminal* app (Cmd+Space, type "Terminal").
- **Windows:** open *PowerShell* from the Start menu.

### 1. Install Python

You need Python 3.10 or newer. Check whether you have it:

```bash
python3 --version
```

(On Windows type `python --version` instead.) If it says "not found" or a version below 3.10,
download it from https://www.python.org/downloads/. On Windows, tick **"Add python.exe to PATH"**
in the installer.

You also need **ffmpeg** for MP3 files on some systems (WAV always works):
Mac: `brew install ffmpeg` (needs https://brew.sh) · Windows: `winget install ffmpeg`.

### 2. Get the code and go into its folder

Download or clone this repository, then move into the `mix-mentor` folder. `cd` means
"change directory". For example, if it's in your Downloads folder:

```bash
cd ~/Downloads/SR72-UAV/mix-mentor
```

### 3. Create a virtual environment and install the libraries

A *virtual environment* is a private box of Python libraries just for this app, so it can't clash
with anything else on your computer.

Mac / Linux:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Your prompt now starts with `(.venv)` — that means the box is active. Now install the libraries
listed in `requirements.txt` (takes a few minutes):

```bash
pip install -r requirements.txt
```

**Optional:** Essentia gives a second opinion on key and tempo. It installs on Mac and Linux only;
the app works fine without it.

```bash
pip install essentia
```

### 4. Get an Anthropic API key

1. Go to https://console.anthropic.com, sign up / log in, and add some credit under *Billing*.
2. Open *API keys* → *Create key*, and copy it (it starts with `sk-ant-`).
3. Treat it like a password: don't paste it into chats, emails or code.

### 5. Put the key in an environment variable

An *environment variable* is a named setting your terminal passes to programs. The app reads
the key from one called `ANTHROPIC_API_KEY`, so it never has to be written into the code.

Mac / Linux (this lasts until you close the terminal window):

```bash
export ANTHROPIC_API_KEY="sk-ant-...your key..."
```

Windows PowerShell:

```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-...your key..."
```

To make it permanent so you don't retype it: on Mac add that `export` line to the end of the
file `~/.zshrc`, and on Windows run `setx ANTHROPIC_API_KEY "sk-ant-..."` once and then open a
new PowerShell window.

### 6. Start the app

As a desktop window: `python desktop.py`. Or in your browser:

```bash
streamlit run app.py
```

Your browser opens at http://localhost:8501. To stop the app, click the terminal and press
**Ctrl+C**.

**Next time**, you only need: open a terminal → `cd` into the folder → activate the environment
(`source .venv/bin/activate`, or `.venv\Scripts\Activate.ps1` on Windows) → set the key if you
didn't make it permanent → `streamlit run app.py`.

---

## Using Mix Mentor (AI feedback tab)

1. **Song title + version label**: keep the song title the same for every version so the
   Progress tab can group them (e.g. "Rainwater", then "Mix v1", "Mix v2 – less vocal comp").
2. **Drop your mix** (WAV or MP3), and optionally one-off references for this session.
3. **Favourite references** (sidebar): upload reference tracks once with *Save to library*, then
   tick them under *Use these references* in any session. When you use several, the spectrum chart
   shows their average as a target curve.
4. Click **1 · Analyse**: you get the key numbers, a target check, the spectrum, energy by band,
   loudness over time with the detected sections, and phase correlation.
5. Click **Get feedback**: Claude writes what's working, the top 5 issues ranked by impact,
   specific fixes (EQ, compression, levels, room/reverb), arrangement ideas, the reference comparison
   and a checklist. If the song has an earlier version, it also says what improved.
6. The **Progress** tab shows every version's numbers, loudness and dynamics trends, and all past
   feedback.

### Where things are saved

Everything stays on your computer in the `data/` folder:
- `data/sessions/<song>/…json` – full analysis + feedback per version
- `data/sessions/<song>/…md` – the feedback as a readable document
- `data/references/` – your saved reference tracks (with cached analysis)

Only the **numbers** from the analysis are sent to Claude, never your audio.

### Cost

Each feedback request sends roughly 5–10k tokens and gets a few thousand back: on Claude Opus 5.5
($4 / $20 per million tokens) that's around 10–25 cents at "high" depth. Lower the
*Feedback depth* slider for cheaper, quicker answers.

---

## What the numbers mean

| Measurement | What it tells you | Unplugged-style target |
|---|---|---|
| Integrated loudness (LUFS) | Average perceived loudness of the whole song | −16 to −14 |
| True peak (dBTP) | Highest peak, including between samples | ≤ −1 |
| PLR (dB) | Peak minus loudness. Low = squashed | ≥ 11 |
| Loudness range (LU) | Difference between quiet and loud parts | 6–14 |
| Crest factor | Punch of transients second by second | ≥ 11 dB |
| Spectral tilt (dB/oct) | How fast the highs fall off. Close to 0 = bright and glossy | −5.5 to −3 |
| Focus zones | 100–250 Hz mud/boom, 300–600 Hz boxiness, 2–5 kHz harshness, 5–9 kHz sibilance, in dB relative to the mix's average | Compare with references |
| Phase correlation | +1 = mono, 0 = very wide, below 0 = parts cancel in mono | Stays above ~0.3 |
| Pitch-correction suspicion | How tightly the melody sits on exact semitones | "low" for a natural vocal |

**Honest limits:** the vocal, sibilance and tuning checks are estimated from the full mix (no stem
separation), so a guitar or cello playing the melody can fool them. Section boundaries are a rough
guide. Claude is told this and will say how confident it is. Trust your ears for the final call.

## Customising

- **Genre targets and the engineer's priorities:** `mixmentor/genres.py`. Copy the
  `UNPLUGGED_90S` block to make your own profile.
- **The feedback format:** `SYSTEM_PROMPT` in `mixmentor/feedback.py`.
- **Model:** `MODEL` in `mixmentor/feedback.py` (default `claude-opus-5-5`). The request turns on
  the API's server-side fallback: if a safety check declines it, the API retries on a fallback
  model automatically.

## Troubleshooting

- **"No API key found"**: the key must be set in the *same* terminal you start the app from, before
  `streamlit run app.py`.
- **"The API key was rejected"**: re-copy the key; check you have credit in the console.
- **MP3 won't load**: install ffmpeg (step 1) or convert to WAV.
- **`pip install` fails on essentia**: skip it; it's optional.
- **Analysis is slow**: a 4-minute song takes about 30–90 s; the tuning check is the slowest part.
  Re-analysing the same file is instant (it's cached while the app runs).
