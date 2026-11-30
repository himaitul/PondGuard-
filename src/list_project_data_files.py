
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

for folder_name in ["datasets", "outputs"]:

    folder = BASE_DIR / folder_name

    print("\n==============================================")
    print(f"{folder_name.upper()} FILES")
    print("==============================================")

    if not folder.exists():
        print("Folder not found!")
        continue

    files = sorted(folder.iterdir())

    for file in files:
        if file.is_file():
            print(f"{file.name} ({file.stat().st_size / 1024:.1f} KB)")
