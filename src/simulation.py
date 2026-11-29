"""
Command line runner for the Music Recommender Simulation.

Run from the project root with:  python -m src.simulation
"""

from src.recommender import load_songs, recommend_songs

# Three "normal" listeners plus three adversarial / edge-case profiles.
PROFILES = {
    "High-Energy Pop": {"genre": "pop", "mood": "happy", "energy": 0.8},
    "Chill Lofi": {"genre": "lofi", "mood": "chill", "energy": 0.35, "likes_acoustic": True},
    "Deep Intense Rock": {"genre": "rock", "mood": "intense", "energy": 0.9, "likes_acoustic": False},
    "Conflicted (high energy + sad)": {"genre": "folk", "mood": "sad", "energy": 0.9},
    "Unknown Genre (k-pop)": {"genre": "k-pop", "mood": "happy", "energy": 0.7},
    "Quiet Acoustic Fan": {"genre": "classical", "mood": "peaceful", "energy": 0.2, "likes_acoustic": True},
}

# Data experiment: double the importance of energy and halve the importance of genre.
EXPERIMENT_WEIGHTS = {"genre": 1.0, "mood": 1.0, "energy": 3.0, "acoustic": 0.5}


def print_recommendations(name, user_prefs, songs, k=5, weights=None):
    """Print a readable top-k list with scores and reasons."""
    prefs_text = ", ".join(f"{key}={value}" for key, value in user_prefs.items())
    print("=" * 72)
    print(f"Profile: {name}  ({prefs_text})")
    print("-" * 72)
    for rank, (song, score, explanation) in enumerate(recommend_songs(user_prefs, songs, k, weights), 1):
        print(f"{rank}. {song['title']} by {song['artist']} [{song['genre']}, {song['mood']}]  Score: {score:.2f}")
        print(f"   Because: {explanation}")
    print()


def main() -> None:
    songs = load_songs("data/songs.csv")
    print(f"Loaded songs: {len(songs)}\n")

    for name, prefs in PROFILES.items():
        print_recommendations(name, prefs, songs)

    print("#" * 72)
    print("EXPERIMENT: energy weight x2 (3.0), genre weight /2 (1.0)")
    print("#" * 72)
    print_recommendations("High-Energy Pop (experiment)", PROFILES["High-Energy Pop"], songs,
                          weights=EXPERIMENT_WEIGHTS)


if __name__ == "__main__":
    main()
