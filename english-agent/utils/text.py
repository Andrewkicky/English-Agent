"""Text processing utilities for English Agent."""

import re
from datetime import datetime


def normalize_text(text: str) -> str:
    """Normalize user input for comparison.
    
    Args:
        text: Raw user input.
        
    Returns:
        Normalized text (lowercase, stripped, extra spaces removed).
    """
    # Convert to lowercase and strip whitespace
    text = text.lower().strip()
    # Remove extra spaces
    text = re.sub(r"\s+", " ", text)
    return text


def parse_word_line(line: str) -> tuple[str, str] | None:
    """Parse a single word line from raw text file.
    
    Args:
        line: Line in format "word - translation" or similar.
        
    Returns:
        Tuple of (english_word, russian_translation) or None if invalid.
    """
    line = line.strip()
    
    # Skip empty lines and comments
    if not line or line.startswith("#"):
        return None
    
    # Try different dash types: -, –, —
    # Split on first occurrence of any dash type
    match = re.split(r"\s*[-–—]\s*", line, maxsplit=1)
    
    if len(match) != 2:
        return None
    
    en_word = match[0].strip()
    ru_translation = match[1].strip()
    
    # Validate both parts are non-empty
    if not en_word or not ru_translation:
        return None
    
    return en_word, ru_translation


def parse_bulk_input(text: str) -> list[tuple[str, str]]:
    """Parse bulk word input from user.
    
    Args:
        text: Multi-line text with words in "word - translation" format.
        
    Returns:
        List of (english_word, russian_translation) tuples.
    """
    words = []
    for line in text.split("\n"):
        parsed = parse_word_line(line)
        if parsed:
            words.append(parsed)
    return words


def generate_word_id(en_word: str, ru_translation: str) -> str:
    """Generate a unique ID for a word entry.
    
    Args:
        en_word: English word.
        ru_translation: Russian translation.
        
    Returns:
        Unique ID in format "{en_word}_{hash_prefix}".
    """
    # Create a simple hash from combined text
    combined = f"{en_word}+{ru_translation}"
    hash_value = hash(combined) & 0xFFFFFFFF  # 32-bit hash
    hash_prefix = f"{hash_value:x}"[:3]  # First 3 hex chars
    
    # Clean the english word for use in ID
    clean_en = re.sub(r"[^a-z0-9]", "_", en_word.lower())
    
    return f"{clean_en}_{hash_prefix}"


def get_today_iso() -> str:
    """Get today's date in ISO format.
    
    Returns:
        Date string in YYYY-MM-DD format.
    """
    return datetime.now().strftime("%Y-%m-%d")


def get_timestamp_iso() -> str:
    """Get current timestamp in ISO format.
    
    Returns:
        Timestamp string in YYYY-MM-DDTHH:MM:SS format.
    """
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
