# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name

**VibeFinder 1.0**

---

## 2. Intended Use

VibeFinder suggests the top 5 songs from a small catalog that best fit one listener's taste profile: a favorite genre, a favorite mood, a target energy level and (optionally) whether they like acoustic music. Every suggestion comes with the reasons it got its score.

It assumes the user can describe their taste with one genre, one mood and one energy level, and that the genre and mood labels in the catalog are correct.

**Intended use:** classroom exploration of how content-based recommenders turn data into predictions, and where they go wrong.

**Not intended for:** real users or a real music app. It should not be used to decide what music people are exposed to, to judge what someone "really" likes, or for any catalog larger than a toy dataset. It has no idea about listening history, lyrics, language or culture.

---

## 3. How the Model Works

Think of it as a judge giving points to every song:

- If the song is the user's favorite **genre**, it gets 2 points.
- If it has the user's favorite **mood**, it gets 1 point.
- It gets up to 1.5 points for **energy**: the closer the song's energy is to what the user wants, the more points. A song with exactly the right energy gets all 1.5; one that is very far away gets almost nothing. Being louder or calmer is not better by itself; being *close* is.
- If the user said whether they like **acoustic** music, the song gets up to 0.5 extra points for matching that.

Then all songs are sorted from most to fewest points and the top 5 are recommended, each with a short explanation like "genre match: pop (+2.00); energy 0.82 vs target 0.80 (+1.47)".

**Changes from the starter:** the starter returned an empty list. I implemented CSV loading (with numbers converted from text), the scoring rule above with reasons, the ranking, the OOP `Recommender` class used by the tests, and fixed the import in `main.py` so `python -m src.main` works.

---

## 4. Data

- **18 songs** in `data/songs.csv`: the 10 starter songs plus 8 I added.
- The starter had pop, lofi, rock, ambient, jazz, synthwave and indie pop, with moods like happy, chill, intense, relaxed, moody and focused. I added songs to cover genres and moods that were missing: hip hop (energetic), classical (peaceful), metal (aggressive), country (nostalgic), EDM (euphoric), R&B (romantic), reggae (relaxed) and folk (sad).
- Each song has genre, mood, energy, tempo, valence, danceability and acousticness.
- **Missing parts of musical taste:** lyrics and language, artist/era, popularity, how songs are actually listened to (skips, replays), and any non-Western genres (no k-pop, reggaeton, afrobeats, flamenco...). Most genres have only **one** song; lofi has 3 and pop 2 (+1 indie pop).

---

## 5. Strengths

- Clear profiles get results that match intuition. **Chill Lofi** gets Library Rain, Midnight Coding and Focus Flow (all lofi), then ambient and jazz with similar low energy. **Deep Intense Rock** gets Storm Runner first, then other loud, non-acoustic songs (Gym Hero, EDM, hip hop, metal).
- Energy closeness works as intended: after the genre/mood matches, the remaining slots are filled with songs of similar intensity, which "feels" right (a rock fan gets loud songs, a classical fan gets quiet ones).
- Every recommendation is explainable: you can see exactly which rule gave which points.

---

## 6. Limitations and Bias

The clearest weakness is that **genre dominates and is an exact text match**, which creates a filter bubble. Genre (2.0) is worth more than mood (1.0) and almost as much as a perfect energy match plus acoustic match together, so a song with the "right" label beats a song with the right feeling. For the High-Energy Pop profile, **Gym Hero** (pop, *intense*) ranks #2 above **Rooftop Lights** (indie pop, *happy*), even though Rooftop Lights is happier and closer in energy, just because "indie pop" ≠ "pop". The same rule hurts users whose favorite genre is rare or missing: the **k-pop** profile gets zero genre points for every song, and the **classical** fan has only one classical song, so positions 2–5 are filled with whatever is quiet (ambient, folk, lofi, jazz). Users of underrepresented genres get a much weaker experience than lofi fans, simply because of how many songs each genre has in the catalog.

A second issue is the **energy gap**: the energy rule is very gentle. Any song within 0.2 of the target still gets 1.2–1.5 points, so the songs competing for the top 5 all get almost the same energy points and energy barely changes their order. It also cannot stop a genre + mood match from winning even when the energy is completely wrong (see the "high energy + sad" profile in Section 7).

---

## 7. Evaluation

I ran `python -m src.main` with six profiles and read the top 5 for each, checking whether the results "felt" right and whether the reasons made sense.

| Profile | Top result | Notes |
|---------|-----------|-------|
| High-Energy Pop (pop, happy, 0.8) | Sunrise City (4.47) | Gym Hero #2 only because of the genre label |
| Chill Lofi (lofi, chill, 0.35, acoustic) | Library Rain (4.93) | Top 3 all lofi, as expected |
| Deep Intense Rock (rock, intense, 0.9, not acoustic) | Storm Runner (4.93) | Only one rock song; rest filled by energy |
| Conflicted (folk, sad, **0.9**) | Last Train Home (3.60) | Slow sad folk song wins despite energy 0.30 vs 0.90 |
| Unknown Genre (k-pop, happy, 0.7) | Rooftop Lights (2.41) | No genre ever matches; ranking driven by mood + energy |
| Quiet Acoustic Fan (classical, peaceful, 0.2, acoustic) | Moonlight Sonata Redux (4.96) | Big drop to #2 (1.84): catalog has one classical song |

**Comparing pairs of profiles:**

- **High-Energy Pop vs Chill Lofi:** the pop profile gets loud, danceable songs (energy 0.75–0.93) while lofi shifts to quiet, acoustic songs (energy 0.28–0.42). They share no songs, which makes sense: they are opposite in both genre and energy.
- **Chill Lofi vs Quiet Acoustic Fan:** both want low energy and acoustic music, so they share several songs (Spacewalk Thoughts, Library Rain, Coffee Shop Stories). The difference is the #1 slot, which is decided only by the genre label (lofi vs classical).
- **Deep Intense Rock vs Conflicted (high energy + sad):** both ask for energy ~0.9, and positions 2–5 are almost the same loud songs (Storm Runner, Gym Hero, Block Party Anthem, Neon Euphoria). But the conflicted user gets a slow sad folk song at #1, because genre + mood (3.0 points) beat a perfect energy match (1.5). The system "chose" the labels over the energy the user asked for.
- **High-Energy Pop vs Unknown Genre (k-pop):** similar mood and energy, but without a genre match the k-pop user's top score is only 2.41 vs 4.47. Rooftop Lights jumps to #1 for k-pop because it is closest in energy, showing how much the ranking depends on that genre bonus.

**Why does Gym Hero keep showing up for people who just want "Happy Pop"?** Because the system sees the word "pop" on it and gives it 2 points, more than it gives for being happy. It does not hear that Gym Hero is an intense workout song; it only reads labels.

**Data experiment (weight shift):** I doubled the energy weight (1.5 → 3.0) and halved genre (2.0 → 1.0) for the High-Energy Pop profile. Rooftop Lights moved from #3 to #2 and Gym Hero dropped from #2 to #3. I think this is *more accurate* for a "happy pop" listener, not just different, because mood and energy describe the feeling of the song better than the genre label. The downside is that genre almost stops mattering: Night Drive Loop (synthwave) and Block Party Anthem (hip hop) get close scores just by having similar energy.

**What surprised me:** how "real" the results feel for clear profiles with only four rules, and how easily one weight (genre) overrode what the user explicitly asked for in the conflicted profile.

---

## 8. Future Work

- Use **partial genre matching** or genre families ("indie pop" and "k-pop" are close to "pop") instead of exact text matches.
- Make the energy rule stricter (e.g. squared difference) so a song with very different energy is actually penalized, and use valence/danceability/tempo too.
- Add a **diversity** rule so the top 5 does not stay inside one genre or artist, and expand the catalog so every genre has several songs.
- Let users have more than one favorite genre or mood.

---

## 9. Personal Reflection

**Biggest learning moment:** seeing the "high energy + sad folk" profile get a slow, quiet song at #1. The code was doing exactly what I wrote, and it was still the wrong answer for that user. The weights are design decisions with consequences, not just numbers.

**How AI helped and when I double-checked:**
<!-- EDITA: describe what Copilot actually suggested in your chats (features, weights, adversarial profiles) and one thing you checked or changed. -->
I used my AI coding assistant to compare collaborative and content-based filtering, to suggest which CSV features to use, to propose point weights and adversarial profiles, and to draft `load_songs`. I double-checked its work by running `python -m src.main` and reading the reasons for each result, and by writing tests. For example, I verified that numeric columns were really converted to numbers (`test_load_songs_converts_numbers`) and that the energy rule rewards closeness instead of just higher energy (`test_closer_energy_scores_higher`). I also had to fix the starter import in `main.py` so `python -m src.main` would run.

**What surprised me:** that a simple sort over a few weighted rules already "feels" like a recommendation. Since the system shows its reasons, it is easy to trust, even when the reasons are only labels.

**What I would try next:** a small collaborative-filtering version with a few fake users' likes, to compare its suggestions with this content-based version, plus a diversity penalty so the top results are not all from the same genre.
