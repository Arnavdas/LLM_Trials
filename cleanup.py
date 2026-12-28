"""Delete the generated data files once the email has been sent."""
from pathlib import Path

# Only files listed here are deleted
GENERATED_FILES = [
    Path("data/latest.json"),
    Path("rag_results.csv"),
]


def main():
    """Remove each generated file, skipping any that don't exist."""
    for path in GENERATED_FILES:
        if path.exists():
            path.unlink()
            print(f"Deleted {path}")


if __name__ == "__main__":
    main()