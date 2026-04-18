"""Quiz session management for English Agent."""

import logging
from dataclasses import dataclass, field
from typing import Literal

from utils.text import normalize_text
from core.vocabulary import VocabularyManager, QuizDirection
from core.llm_client import LLMClient, LLMResponse


logger = logging.getLogger(__name__)


@dataclass
class SessionStats:
    """Statistics for a quiz session."""
    
    reviewed: int = 0
    correct: int = 0
    incorrect: int = 0
    learned: int = 0  # Words that moved from "new" to "learning" or better
    challenging_words: list[str] = field(default_factory=list)


class QuizSession:
    """Manage an interactive quiz session."""
    
    def __init__(
        self,
        vocab_manager: VocabularyManager,
        llm_client: LLMClient,
        direction: QuizDirection = "mix",
    ):
        """Initialize quiz session.
        
        Args:
            vocab_manager: Vocabulary manager instance.
            llm_client: LLM client for semantic validation.
            direction: Quiz direction (en_to_ru, ru_to_en, or mix).
        """
        self.vocab_manager = vocab_manager
        self.llm_client = llm_client
        self.direction = direction
        self.stats = SessionStats()
        self._current_word: dict | None = None
        self._word_queue: list[dict] = []
        self._shown_examples: set[str] = set()  # Track words we've shown examples for
    
    def start(self) -> int:
        """Start a new session and load eligible words.
        
        Returns:
            Number of words loaded for review.
        """
        self._word_queue = self.vocab_manager.get_eligible_words(
            direction=self.direction,
            limit=20,  # Load up to 20 words per session
        )
        logger.info(f"Started session with {len(self._word_queue)} words")
        return len(self._word_queue)
    
    def get_next_word(self) -> dict | None:
        """Get the next word for review.
        
        Returns:
            Word entry or None if queue is empty.
        """
        if not self._word_queue:
            # Try to reload more words
            self._word_queue = self.vocab_manager.get_eligible_words(
                direction=self.direction,
                limit=10,
            )
            if not self._word_queue:
                return None
        
        self._current_word = self._word_queue.pop(0)
        return self._current_word
    
    def get_quiz_prompt(self, word: dict) -> tuple[str, str]:
        """Get the quiz prompt for a word.
        
        Args:
            word: Word entry.
            
        Returns:
            Tuple of (prompt_text, correct_answer).
        """
        # Determine direction for this word
        if self.direction == "mix":
            # Use the hard_direction field, default to ru_to_en
            use_direction = word.get("hard_direction", "ru_to_en")
        else:
            use_direction = self.direction
        
        if use_direction == "en_to_ru":
            return word["en"], word["ru"]
        else:  # ru_to_en
            return word["ru"], word["en"]
    
    def check_answer(
        self,
        user_answer: str,
        correct_answer: str,
        word: dict,
        direction: str,
    ) -> tuple[bool, str, str | None]:
        """Check user's answer with two-stage validation.
        
        Args:
            user_answer: User's input.
            correct_answer: Correct translation.
            word: Word entry.
            direction: Quiz direction.
            
        Returns:
            Tuple of (is_correct, feedback, example_sentence).
        """
        normalized_user = normalize_text(user_answer)
        normalized_correct = normalize_text(correct_answer)
        
        # Stage 1: Exact match
        if normalized_user == normalized_correct:
            return True, "✓ Correct!", None
        
        # Stage 2: LLM semantic validation
        llm_response = self.llm_client.validate_translation(
            word_en=word["en"],
            word_ru=word["ru"],
            user_answer=user_answer,
            direction=direction,
        )
        
        if llm_response.accepted:
            # LLM accepts the answer as semantically correct
            feedback = f"🤖 {llm_response.feedback}"
            return True, feedback, llm_response.example
        else:
            # Answer is incorrect
            feedback = f"🤖 {llm_response.feedback}"
            return False, feedback, llm_response.example
    
    def record_result(
        self,
        word: dict,
        correct: bool,
        example_shown: bool = False,
    ) -> None:
        """Record the result of a quiz attempt.
        
        Args:
            word: Word entry.
            correct: Whether the answer was correct.
            example_shown: Whether an example sentence was shown.
        """
        self.stats.reviewed += 1
        
        if correct:
            self.stats.correct += 1
            
            # Check if word was newly learned
            old_status = word.get("status", "new")
            if old_status == "new":
                self.stats.learned += 1
            
            # Update vocabulary progress
            self.vocab_manager.update_word_progress(word["id"], correct=True)
            
            # Track that we showed an example for this word
            if example_shown:
                self._shown_examples.add(word["id"])
        else:
            self.stats.incorrect += 1
            self.vocab_manager.update_word_progress(word["id"], correct=False)
            
            # Add to challenging words list
            if word["en"] not in self.stats.challenging_words:
                self.stats.challenging_words.append(word["en"])
    
    def has_example_been_shown(self, word_id: str) -> bool:
        """Check if an example has been shown for this word in current session.
        
        Args:
            word_id: Unique word identifier.
            
        Returns:
            True if example was already shown.
        """
        return word_id in self._shown_examples
    
    def get_stats(self) -> SessionStats:
        """Get current session statistics.
        
        Returns:
            SessionStats object.
        """
        return self.stats
    
    def end_session(self) -> str:
        """End the session and generate summary.
        
        Returns:
            Session summary text.
        """
        summary = self.llm_client.generate_session_summary(
            reviewed=self.stats.reviewed,
            learned=self.stats.learned,
            challenging=self.stats.challenging_words,
        )
        return summary
