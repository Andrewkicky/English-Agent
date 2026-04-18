"""Migration script to convert raw TXT files to vocabulary JSON."""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.text import parse_word_line, generate_word_id, get_timestamp_iso
from core.vocabulary import VocabularyManager


def migrate_txt_files(raw_folder: Path, vocab_file: Path) -> int:
    """Migrate all TXT files in raw folder to vocabulary JSON.
    
    Args:
        raw_folder: Folder containing raw TXT files.
        vocab_file: Path to output vocabulary JSON file.
        
    Returns:
        Number of words migrated.
    """
    if not raw_folder.exists():
        print(f"⚠️  Raw folder does not exist: {raw_folder}")
        print("Creating empty vocabulary file.")
        vocab_mgr = VocabularyManager(vocab_file)
        return 0
    
    # Collect all words from TXT files
    all_words: list[tuple[str, str, str]] = []  # (en, ru, source)
    
    txt_files = list(raw_folder.glob("*.txt"))
    if not txt_files:
        print(f"⚠️  No TXT files found in {raw_folder}")
        print("Creating empty vocabulary file.")
        vocab_mgr = VocabularyManager(vocab_file)
        return 0
    
    print(f"📂 Found {len(txt_files)} TXT file(s) to process")
    
    for txt_file in txt_files:
        source = txt_file.stem  # Use filename as source
        print(f"  Processing: {txt_file.name}")
        
        try:
            with open(txt_file, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    parsed = parse_word_line(line)
                    if parsed:
                        en, ru = parsed
                        all_words.append((en, ru, source))
                    elif line.strip() and not line.strip().startswith("#"):
                        # Non-empty, non-comment line that couldn't be parsed
                        print(f"    ⚠️  Line {line_num}: Could not parse: {line.strip()[:50]}")
        except IOError as e:
            print(f"    ❌ Error reading file: {e}")
            continue
    
    if not all_words:
        print("ℹ️  No valid words found in TXT files.")
        vocab_mgr = VocabularyManager(vocab_file)
        return 0
    
    print(f"\n✅ Parsed {len(all_words)} word entries")
    
    # Initialize vocabulary manager
    vocab_mgr = VocabularyManager(vocab_file)
    
    # Check for existing words
    existing_ids = {word["id"] for word in vocab_mgr.words}
    
    added_count = 0
    skipped_count = 0
    
    for en, ru, source in all_words:
        word_id = generate_word_id(en, ru)
        
        if word_id in existing_ids:
            skipped_count += 1
            continue
        
        vocab_mgr.add_word(
            en=en,
            ru=ru,
            status="new",
            hard_direction="ru_to_en",  # Default to RU→EN as harder direction
            source=source,
            difficulty=1,
        )
        added_count += 1
    
    print(f"\n📊 Migration complete:")
    print(f"   Added: {added_count} words")
    print(f"   Skipped (duplicates): {skipped_count} words")
    print(f"   Total in vocabulary: {vocab_mgr.get_total_count()} words")
    print(f"\n💾 Saved to: {vocab_file}")
    
    return added_count


def main() -> None:
    """Main entry point for migration script."""
    # Determine paths
    base_dir = Path(__file__).parent.parent
    raw_folder = base_dir / "raw"
    vocab_file = base_dir / "data" / "vocabulary.json"
    
    print("🚀 English Agent - TXT to JSON Migration")
    print("=" * 40)
    print(f"Raw folder: {raw_folder}")
    print(f"Output file: {vocab_file}")
    print()
    
    # Run migration
    migrated = migrate_txt_files(raw_folder, vocab_file)
    
    if migrated == 0:
        print("\nℹ️  No words were migrated.")
        print("   Add .txt files to the 'raw' folder with format:")
        print("   word - translation")
    else:
        print(f"\n✅ Successfully migrated {migrated} words!")
        print("\n🎯 Next steps:")
        print("   1. Copy .env.example to .env and configure if needed")
        print("   2. Run: python main.py")


if __name__ == "__main__":
    main()
