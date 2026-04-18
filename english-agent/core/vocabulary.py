"""Vocabulary management for English Agent."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

from utils.text import generate_word_id, get_today_iso, get_timestamp_iso


WordStatus = Literal["new", "learning", "known", "archived"]
QuizDirection = Literal["en_to_ru", "ru_to_en", "mix"]


class VocabularyManager:
    """Manage vocabulary stored in JSON format."""
    
    def __init__(self, vocab_file: Path):
        """Initialize vocabulary manager.
        
        Args:
            vocab_file: Path to the vocabulary JSON file.
        """
        self.vocab_file = vocab_file
        self.words: list[dict] = []
        self._load()
    
    def _load(self) -> None:
        """Load vocabulary from JSON file."""
        if not self.vocab_file.exists():
            self.words = []
            return
        
        try:
            with open(self.vocab_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.words = data.get("words", [])
        except (json.JSONDecodeError, IOError) as e:
            # Backup corrupted file and start fresh
            backup_path = self.vocab_file.with_suffix(".json.bak")
            self.vocab_file.rename(backup_path)
            print(f"⚠️  Vocabulary file was corrupted. Backed up to {backup_path}")
            self.words = []
    
    def _save(self) -> None:
        """Save vocabulary to JSON file."""
        # Ensure parent directory exists
        self.vocab_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.vocab_file, "w", encoding="utf-8") as f:
            json.dump({"words": self.words}, f, indent=2, ensure_ascii=False)
    
    def add_word(
        self,
        en: str,
        ru: str,
        status: WordStatus = "new",
        hard_direction: QuizDirection = "ru_to_en",
        source: str = "manual",
        difficulty: int = 1,
    ) -> dict:
        """Add a new word to the vocabulary.
        
        Args:
            en: English word.
            ru: Russian translation.
            status: Initial status of the word.
            hard_direction: Which direction is harder for the user.
            source: Source of the word (e.g., "podcast", "manual").
            difficulty: Initial difficulty level (1-3).
            
        Returns:
            The created word entry.
        """
        word_id = generate_word_id(en, ru)
        
        # Check if word already exists
        for existing in self.words:
            if existing["id"] == word_id:
                return existing
        
        word = {
            "id": word_id,
            "en": en,
            "ru": ru,
            "status": status,
            "hard_direction": hard_direction,
            "next_review": get_today_iso(),
            "difficulty": difficulty,
            "source": source,
            "added_at": get_timestamp_iso(),
        }
        
        self.words.append(word)
        self._save()
        return word
    
    def add_words_bulk(self, words: list[tuple[str, str]], source: str = "bulk") -> int:
        """Add multiple words at once.
        
        Args:
            words: List of (en, ru) tuples.
            source: Source label for these words.
            
        Returns:
            Number of words actually added (excluding duplicates).
        """
        added_count = 0
        for en, ru in words:
            result = self.add_word(en, ru, source=source)
            # Check if it was newly added (added_at matches now)
            if result["source"] == source:
                added_count += 1
        
        if added_count > 0:
            self._save()
        
        return added_count
    
    def get_word_by_id(self, word_id: str) -> dict | None:
        """Get a word by its ID.
        
        Args:
            word_id: Unique word identifier.
            
        Returns:
            Word entry or None if not found.
        """
        for word in self.words:
            if word["id"] == word_id:
                return word
        return None
    
    def get_eligible_words(
        self,
        direction: QuizDirection = "mix",
        limit: int = 10,
    ) -> list[dict]:
        """Get words eligible for review.
        
        Args:
            direction: Quiz direction filter.
            limit: Maximum number of words to return.
            
        Returns:
            List of word entries ready for review.
        """
        today = get_today_iso()
        eligible = []
        
        for word in self.words:
            # Skip archived words
            if word["status"] == "archived":
                continue
            
            # Check if review is due
            if word["next_review"] > today:
                continue
            
            # Filter by direction if not mix
            if direction != "mix":
                if word.get("hard_direction") != direction:
                    # For mix mode, we still show all, but prioritize hard direction
                    pass
            
            eligible.append(word)
        
        # Sort by difficulty (higher first) and next_review (older first)
        eligible.sort(key=lambda w: (-w.get("difficulty", 1), w.get("next_review", "")))
        
        return eligible[:limit]
    
    def update_word_progress(
        self,
        word_id: str,
        correct: bool,
        session_id: str | None = None,
    ) -> dict | None:
        """Update word progress after a quiz attempt.
        
        Args:
            word_id: Unique word identifier.
            correct: Whether the answer was correct.
            session_id: Optional session identifier for logging.
            
        Returns:
            Updated word entry or None if not found.
        """
        word = self.get_word_by_id(word_id)
        if not word:
            return None
        
        difficulty = word.get("difficulty", 1)
        
        if correct:
            # Decrease difficulty if very high, or mark as known
            if difficulty > 1:
                word["difficulty"] = difficulty - 1
            elif word["status"] == "new":
                word["status"] = "learning"
            
            # Set next review based on difficulty
            interval = self._get_review_interval(word["difficulty"])
            next_date = datetime.now() + timedelta(days=interval)
            word["next_review"] = next_date.strftime("%Y-%m-%d")
        else:
            # Increase difficulty
            word["difficulty"] = min(difficulty + 1, 3)
            word["status"] = "learning"
            # Review again tomorrow
            word["next_review"] = get_today_iso()
        
        self._save()
        return word
    
    def _get_review_interval(self, difficulty: int) -> int:
        """Get review interval in days based on difficulty.
        
        Args:
            difficulty: Difficulty level (1-3).
            
        Returns:
            Number of days until next review.
        """
        intervals = {1: 1, 2: 3, 3: 7}
        return intervals.get(difficulty, 1)
    
    def get_status_counts(self) -> dict[str, int]:
        """Get count of words by status.
        
        Returns:
            Dictionary mapping status to count.
        """
        counts: dict[str, int] = {}
        for word in self.words:
            status = word.get("status", "new")
            counts[status] = counts.get(status, 0) + 1
        return counts
    
    def get_total_count(self) -> int:
        """Get total number of words.
        
        Returns:
            Total word count.
        """
        return len(self.words)
    
    def search_words(self, query: str) -> list[dict]:
        """Search for words matching a query.
        
        Args:
            query: Search query (matched against en and ru fields).
            
        Returns:
            List of matching word entries.
        """
        query_lower = query.lower()
        results = []
        
        for word in self.words:
            if query_lower in word["en"].lower() or query_lower in word["ru"].lower():
                results.append(word)
        
        return results
