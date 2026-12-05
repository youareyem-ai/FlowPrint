
import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText


PROJECT_FOLDER = Path(__file__).resolve().parent
SONGS_FOLDER_NAME = "Yemcarter Songs"
WORD_PATTERN = r"[a-z]+(?:'[a-z]+)*"


def find_songs_folder():
    expected_folder = PROJECT_FOLDER / SONGS_FOLDER_NAME

    if expected_folder.is_dir():
        return expected_folder

    try:
        for item in PROJECT_FOLDER.iterdir():
            if item.is_dir() and item.name.casefold() == SONGS_FOLDER_NAME.casefold():
                return item
    except OSError:
        pass

    return expected_folder


SONGS_FOLDER = find_songs_folder()
song_files = {}


def get_words(text):
    text = text.lower().replace("’", "'")
    return re.findall(WORD_PATTERN, text)


def count_words(words):
    counts = {}

    for word in words:
        counts[word] = counts.get(word, 0) + 1

    return counts


def count_phrases(lyrics):
    counts = {}

    for line in lyrics.splitlines():
        words = get_words(line)

        for i in range(len(words) - 2):
            phrase = " ".join(words[i:i + 3])
            counts[phrase] = counts.get(phrase, 0) + 1

    return counts


def show_results(text):
    results_box.configure(state="normal")
    results_box.delete("1.0", tk.END)
    results_box.insert("1.0", text)
    results_box.configure(state="disabled")


def read_lyrics(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        messagebox.showerror(
            "FlowPrint",
            f"Could not read {path.name}. Check that it is a UTF-8 text file."
        )
        return None


def load_lyrics_into_box(path):
    lyrics = read_lyrics(path)

    if lyrics is not None:
        lyrics_box.delete("1.0", tk.END)
        lyrics_box.insert("1.0", lyrics)
        show_results("")
        status_label.configure(
            text=f"Loaded: {path.stem}. Click Analyze when you're ready."
        )


def load_selected_song(event=None):
    path = song_files.get(first_song.get())

    if path is not None:
        load_lyrics_into_box(path)


def refresh_songs():
    global song_files, SONGS_FOLDER

    current_first = first_song.get()
    current_second = second_song.get()

    SONGS_FOLDER = find_songs_folder()
    song_files = {}

    if SONGS_FOLDER.is_dir():
        try:
            text_files = [
                path for path in SONGS_FOLDER.iterdir()
                if path.is_file() and path.suffix.casefold() == ".txt"
            ]

            text_files.sort(key=lambda path: path.stem.casefold())

            for path in text_files:
                song_files[path.stem] = path

        except OSError as error:
            status_label.configure(
                text=f"Could not read the song folder: {error}"
            )
            return

    song_titles = list(song_files.keys())

    first_song.configure(values=song_titles)
    second_song.configure(values=song_titles)

    if current_first in song_files:
        first_song.set(current_first)
    else:
        first_song.set(
            "Select a song" if song_titles else "No song files found"
        )

    if current_second in song_files:
        second_song.set(current_second)
    else:
        second_song.set(
            "Select a song to compare"
            if song_titles else "No song files found"
        )

    if song_titles:
        status_label.configure(
            text=f"{len(song_titles)} song(s) loaded. Folder: {SONGS_FOLDER}"
        )
    elif SONGS_FOLDER.is_dir():
        status_label.configure(
            text=f"No .txt files found. Add lyrics files here: {SONGS_FOLDER}"
        )
    else:
        status_label.configure(
            text=f"Song folder not found. FlowPrint checked: {SONGS_FOLDER}"
        )


def reset_app():
    refresh_songs()

    lyrics_box.delete("1.0", tk.END)
    show_results("")

    if song_files:
        first_song.set("Select a song")
        second_song.set("Select a song to compare")
        status_label.configure(
            text=f"Ready for a new song or pasted lyrics. "
                 f"{len(song_files)} saved song(s) available."
        )
    else:
        first_song.set("No song files found")
        second_song.set("No song files found")


def open_text_file():
    filename = filedialog.askopenfilename(
        title="Open a lyrics file",
        initialdir=(
            SONGS_FOLDER if SONGS_FOLDER.is_dir() else PROJECT_FOLDER
        ),
        filetypes=[
            ("Text files", "*.txt"),
            ("All files", "*.*")
        ]
    )

    if filename:
        load_lyrics_into_box(Path(filename))


def analyze_lyrics():
    lyrics = lyrics_box.get("1.0", "end-1c").strip()

    if not lyrics:
        show_results(
            "Choose a saved song, open a text file, or paste lyrics first."
        )
        return

    words = get_words(lyrics)
    counts = count_words(words)
    line_count = sum(
        1 for line in lyrics.splitlines() if line.strip()
    )

    output = [
        "Lyric Analysis",
        "",
        f"Lyric lines: {line_count}",
        f"Total words: {len(words)}",
        f"Unique words: {len(counts)}",
        "",
        "Repeated words:"
    ]

    repeated = [
        (word, count)
        for word, count in counts.items()
        if count > 1
    ]

    repeated.sort(key=lambda item: (-item[1], item[0]))

    if repeated:
        for word, count in repeated:
            output.append(f"{word}: {count}")
    else:
        output.append("No repeated words found.")

    show_results("\n".join(output))


def compare_songs():
    first_title = first_song.get()
    second_title = second_song.get()

    if first_title not in song_files or second_title not in song_files:
        show_results("Choose a saved song from each dropdown first.")
        return

    if first_title == second_title:
        show_results("Choose two different songs to compare.")
        return

    first_lyrics = read_lyrics(song_files[first_title])
    second_lyrics = read_lyrics(song_files[second_title])

    if first_lyrics is None or second_lyrics is None:
        return

    first_counts = count_phrases(first_lyrics)
    second_counts = count_phrases(second_lyrics)

    shared = [
        phrase for phrase in first_counts
        if phrase in second_counts
    ]

    shared.sort(
        key=lambda phrase: (
            -(first_counts[phrase] + second_counts[phrase]),
            phrase
        )
    )

    output = [
        "Song Comparison",
        f"{first_title} vs. {second_title}",
        "",
        f"Shared three-word phrases: {len(shared)}",
        "",
        f"Counts shown in order: {first_title}, then {second_title}",
        ""
    ]

    for phrase in shared:
        output.append(
            f'"{phrase}" — {first_counts[phrase]} and {second_counts[phrase]}'
        )

    if not shared:
        output.append("No exact three-word matches found.")

    show_results("\n".join(output))


root = tk.Tk()
root.title("FlowPrint | Lyric Analyzer")
root.geometry("900x740")
root.minsize(600, 520)

main = ttk.Frame(root, padding=12)
main.pack(fill="both", expand=True)
main.columnconfigure(0, weight=1)
main.rowconfigure(4, weight=1)
main.rowconfigure(7, weight=1)

ttk.Label(
    main,
    text="Choose a Yemcarter song",
    font=("Arial", 12, "bold")
).grid(row=0, column=0, pady=(0, 6))

pickers = ttk.Frame(main)
pickers.grid(row=1, column=0, pady=(0, 6))

first_song = ttk.Combobox(
    pickers,
    values=[],
    state="readonly",
    width=27
)
first_song.pack(side="left", padx=4)
first_song.set("Select a song")
first_song.bind("<<ComboboxSelected>>", load_selected_song)

second_song = ttk.Combobox(
    pickers,
    values=[],
    state="readonly",
    width=27
)
second_song.pack(side="left", padx=4)
second_song.set("Select a song to compare")

ttk.Button(
    pickers,
    text="Refresh Songs",
    command=refresh_songs
).pack(side="left", padx=4)

ttk.Button(
    pickers,
    text="Reset App",
    command=reset_app
).pack(side="left", padx=4)

status_label = ttk.Label(
    main,
    text="Checking your song folder...",
    wraplength=850
)
status_label.grid(
    row=2,
    column=0,
    pady=(0, 10),
    sticky="w"
)

ttk.Label(
    main,
    text="Or paste lyrics below"
).grid(row=3, column=0, pady=(0, 4))

lyrics_box = ScrolledText(main, wrap="word", height=12)
lyrics_box.grid(row=4, column=0, sticky="nsew")

buttons = ttk.Frame(main)
buttons.grid(row=5, column=0, pady=8)

ttk.Button(
    buttons,
    text="Open .txt",
    command=open_text_file
).pack(side="left", padx=4)

ttk.Button(
    buttons,
    text="Analyze",
    command=analyze_lyrics
).pack(side="left", padx=4)

ttk.Button(
    buttons,
    text="Compare Songs",
    command=compare_songs
).pack(side="left", padx=4)

ttk.Label(main, text="Results").grid(
    row=6,
    column=0,
    pady=(4, 4),
    sticky="w"
)

results_box = ScrolledText(
    main,
    wrap="word",
    height=12,
    state="disabled"
)
results_box.grid(row=7, column=0, sticky="nsew")

refresh_songs()

root.mainloop()
