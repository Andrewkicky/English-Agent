"""Main entry point for English Agent CLI."""

import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import get_config, Config
from core.vocabulary import VocabularyManager, QuizDirection
from core.llm_client import LLMClient
from core.quiz import QuizSession
from core.logger import SessionLogger
from utils.text import parse_bulk_input, normalize_text


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class EnglishAgent:
    """Main application class for English Agent CLI."""
    
    def __init__(self, config: Config):
        """Initialize the agent.
        
        Args:
            config: Application configuration.
        """
        self.config = config
        self.vocab_manager = VocabularyManager(config.vocab_file)
        self.llm_client = LLMClient(
            api_base=config.api_base,
            model=config.model,
            api_key=config.api_key,
            mock_mode=config.mock_mode,
        )
        self.session_logger = SessionLogger(config.logs_folder)
        self.current_session: QuizSession | None = None
        self._in_session = False
        # [CHANGE 1] Store persistent direction setting (default to mix)
        self._saved_direction: str = "mix"
    
    def print_welcome(self) -> None:
        """Print welcome message."""
        total_words = self.vocab_manager.get_total_count()
        mode_status = "🔧 MOCK MODE" if self.config.mock_mode else "🌐 LIVE MODE"
        
        print("\n" + "=" * 50)
        print(f"🇬🇧  English Agent - Vocabulary Trainer")
        print("=" * 50)
        print(f"Loaded {total_words} words. Ready for session.")
        print(f"Model: {self.config.model}")
        print(f"Mode: {mode_status}")
        print()
        print("Commands:")
        print("  начать       - Start a new quiz session")
        print("  стоп         - Pause current session")
        print("  завершить    - End session and show summary")
        print("  режим <dir>  - Set direction (en/ru/микс)")
        print("  статус       - Show word counts by status")
        print("  добавить     - Add new words in bulk")
        print("  помощь       - Show this help message")
        print("  выход        - Exit the application")
        print("=" * 50)
    
    def print_help(self) -> None:
        """Print detailed help information."""
        print("\n📖 Help:")
        print()
        print("Quiz Commands:")
        print("  начать       - Start a new quiz session")
        print("  далее        - Get next word")
        print("  стоп         - Pause current session")
        print("  завершить    - End session and show summary")
        print()
        print("Settings:")
        print("  режим en     - Quiz from English to Russian")
        print("  режим ru     - Quiz from Russian to English")
        print("  режим микс   - Mixed mode (default)")
        print()
        print("Management:")
        print("  статус       - Show word counts by status")
        print("  добавить     - Add new words (paste 'word - translation' lines)")
        print()
        print("Other:")
        print("  помощь       - Show this help message")
        print("  выход        - Exit the application")
        print()
    
    def cmd_start(self, direction: QuizDirection = "mix") -> None:
        """Start a new quiz session.
        
        Args:
            direction: Quiz direction.
        """
        if self._in_session:
            print("⚠️  Session already in progress. Use 'завершить' to end it first.")
            return
        
        # [CHANGE 2] Use saved direction if no explicit direction provided
        if direction == "mix":
            direction = self._saved_direction  # type: ignore[assignment]
        
        self.current_session = QuizSession(
            vocab_manager=self.vocab_manager,
            llm_client=self.llm_client,
            direction=direction,
        )
        
        word_count = self.current_session.start()
        self._in_session = True
        self.session_logger.start_session()
        
        print(f"\n✅ Session started! Loaded {word_count} words for review.")
        print(f"Direction: {direction}")
        print("\nType 'далее' to get the first word, or 'завершить' to end session.")
    
    def cmd_next(self) -> None:
        """Get next word in quiz."""
        if not self._in_session or not self.current_session:
            print("⚠️  No active session. Type 'начать' to start.")
            return
        
        word = self.current_session.get_next_word()
        if not word:
            print("\n🎉 No more words ready for review!")
            print("Type 'завершить' to end the session.")
            return
        
        # Determine direction for this word
        if self.current_session.direction == "mix":
            use_direction = word.get("hard_direction", "ru_to_en")
        else:
            use_direction = self.current_session.direction
        
        prompt_text, correct_answer = self.current_session.get_quiz_prompt(word)
        
        # Store context for answer checking
        self._current_quiz_context = {
            "word": word,
            "correct_answer": correct_answer,
            "direction": use_direction,
        }
        
        # [CHANGE 3] Fix mode display to accurately reflect active direction
        direction_label = self._get_direction_label(use_direction)
        print(f"\n[Mode: {direction_label}]")
        print(f"Word: {prompt_text}")
    
    def _get_direction_label(self, direction: str) -> str:
        """Get human-readable label for direction.
        
        Args:
            direction: Direction string (en_to_ru, ru_to_en, mix).
            
        Returns:
            Human-readable label (EN→RU, RU→EN, MIXED).
        """
        if direction == "en_to_ru":
            return "EN→RU"
        elif direction == "ru_to_en":
            return "RU→EN"
        else:
            return "MIXED"
    
    def cmd_answer(self, user_answer: str) -> None:
        """Process user's answer.
        
        Args:
            user_answer: User's translation attempt.
        """
        if not hasattr(self, "_current_quiz_context") or not self._current_quiz_context:
            print("⚠️  No active question. Type 'далее' to get a word.")
            return
        
        context = self._current_quiz_context
        word = context["word"]
        correct_answer = context["correct_answer"]
        direction = context["direction"]
        
        # Check the answer
        is_correct, feedback, example = self.current_session.check_answer(
            user_answer=user_answer,
            correct_answer=correct_answer,
            word=word,
            direction=direction,
        )
        
        # Check if we should show an example
        show_example = False
        if is_correct and example:
            # Only show example on first correct answer for this word
            if not self.current_session.has_example_been_shown(word["id"]):
                show_example = True
        
        # Display result
        if is_correct:
            print(f"{feedback}")
            if show_example and example:
                print(f"💡 Example: {example}")
        else:
            print(f"{feedback}")
            if example:
                print(f"💡 Example: {example}")
            print(f"Correct answer: {correct_answer}")
        
        # Record the result
        self.current_session.record_result(
            word=word,
            correct=is_correct,
            example_shown=show_example,
        )
        
        # Log to session file
        self.session_logger.log_quiz_attempt(
            word_en=word["en"],
            word_ru=word["ru"],
            user_answer=user_answer,
            correct=is_correct,
            feedback=feedback[:100] if feedback else None,
        )
        
        # Clear context
        self._current_quiz_context = None
        
        # Prompt for next action
        # [CHANGE 4] Update hint to mention Enter for next word
        print("\n(Press Enter for next word, or type a command)")
    
    def cmd_end_session(self) -> None:
        """End the current session."""
        if not self._in_session or not self.current_session:
            print("⚠️  No active session to end.")
            return
        
        # Generate and display summary
        summary = self.current_session.end_session()
        print("\n" + summary)
        
        # Save to log
        log_path = self.session_logger.end_session(summary)
        if log_path:
            print(f"\n📝 Session log saved to: {log_path}")
        
        # Reset session state
        self._in_session = False
        self.current_session = None
        if hasattr(self, "_current_quiz_context"):
            self._current_quiz_context = None
    
    def cmd_status(self) -> None:
        """Show word counts by status."""
        counts = self.vocab_manager.get_status_counts()
        total = self.vocab_manager.get_total_count()
        
        print("\n📊 Vocabulary Status:")
        print("-" * 30)
        for status in ["new", "learning", "known", "archived"]:
            count = counts.get(status, 0)
            bar = "█" * min(count, 50)  # Visual bar
            print(f"  {status:10} : {count:4} {bar}")
        print("-" * 30)
        print(f"  {'TOTAL':10} : {total:4}")
        print()
    
    def cmd_add_words(self) -> None:
        """Add new words in bulk."""
        print("\n📝 Add new words")
        print("Paste words in 'word - translation' format.")
        print("Enter empty line when done:")
        print()
        
        try:
            lines = []
            while True:
                line = input("> ")
                if not line.strip():
                    break
                lines.append(line)
            
            text = "\n".join(lines)
            parsed = parse_bulk_input(text)
            
            if not parsed:
                print("⚠️  No valid words found.")
                return
            
            added = self.vocab_manager.add_words_bulk(parsed, source="manual")
            print(f"\n✅ Added {added} new word(s).")
            
            # Log additions
            for en, ru in parsed:
                self.session_logger.log_word_added(en, ru, source="manual")
                
        except KeyboardInterrupt:
            print("\n\n⚠️  Cancelled.")
        except EOFError:
            print("\n\n⚠️  Cancelled.")
    
    def cmd_set_direction(self, direction_str: str) -> None:
        """Set quiz direction.
        
        Args:
            direction_str: Direction string (en/ru/микс).
        """
        direction_map = {
            "en": "en_to_ru",
            "ru": "ru_to_en",
            "микс": "mix",
            "mix": "mix",
        }
        
        direction = direction_map.get(direction_str.lower())
        if not direction:
            print(f"⚠️  Invalid direction: {direction_str}")
            print("Use: en, ru, or микс")
            return
        
        # [CHANGE 5] Save direction persistently for future sessions
        self._saved_direction = direction
        
        # If in session, update it
        if self.current_session:
            self.current_session.direction = direction  # type: ignore[assignment]
        
        print(f"✅ Quiz direction set to: {direction}")
    
    def run(self) -> None:
        """Run the main CLI loop."""
        self.print_welcome()
        
        while True:
            try:
                # Get command
                if self._in_session and hasattr(self, "_current_quiz_context") and self._current_quiz_context:
                    # Waiting for answer
                    user_input = input("Your translation: ").strip()
                    if user_input.lower() in ["стоп", "завершить", "выход"]:
                        # Handle as command
                        self.process_command(user_input.lower())
                    else:
                        self.cmd_answer(user_input)
                elif self._in_session:
                    # [CHANGE 6] In session but no active question - empty input = next word
                    user_input = input("\n> ").strip()
                    if user_input == "":
                        # Empty input treated as "далее" command
                        self.cmd_next()
                    else:
                        self.process_command(user_input.lower())
                else:
                    # Waiting for command (not in session)
                    user_input = input("\n> ").strip()
                    self.process_command(user_input.lower())
                    
            except KeyboardInterrupt:
                print("\n\n⚠️  Interrupted. Type 'выход' to exit.")
            except EOFError:
                print("\n\n👋 Goodbye!")
                break
    
    def process_command(self, command: str) -> None:
        """Process a user command.
        
        Args:
            command: Command string.
        """
        parts = command.split(maxsplit=1)
        if not parts:
            return
        
        cmd = parts[0]
        arg = parts[1] if len(parts) > 1 else ""
        
        if cmd in ["выход", "exit", "quit"]:
            if self._in_session:
                print("⚠️  Ending session before exit...")
                self.cmd_end_session()
            print("\n👋 Goodbye!")
            sys.exit(0)
        
        elif cmd in ["начать", "start"]:
            # [CHANGE 7] Use saved direction by default, allow override via argument
            direction = self._saved_direction  # Default to saved direction
            if arg:
                # Map argument to direction and update saved direction
                arg_lower = arg.lower()
                if arg_lower == "en":
                    direction = "en_to_ru"
                elif arg_lower == "ru":
                    direction = "ru_to_en"
                elif arg_lower in ["микс", "mix"]:
                    direction = "mix"
                # Update saved direction for future sessions
                self._saved_direction = direction
            self.cmd_start(direction)
        
        elif cmd in ["далее", "next", "дальше"]:
            self.cmd_next()
        
        elif cmd in ["стоп", "stop", "пауза"]:
            if self._in_session:
                print("⏸️  Session paused. Type 'далее' to continue or 'завершить' to end.")
            else:
                print("⚠️  No active session to pause.")
        
        elif cmd in ["завершить", "end", "finish"]:
            self.cmd_end_session()
        
        elif cmd == "режим" and arg:
            self.cmd_set_direction(arg)
        
        elif cmd in ["статус", "status"]:
            self.cmd_status()
        
        elif cmd in ["добавить", "add"]:
            self.cmd_add_words()
        
        elif cmd in ["помощь", "help", "?"]:
            self.print_help()
        
        else:
            print(f"⚠️  Unknown command: {cmd}")
            print("Type 'помощь' for available commands.")


def main() -> None:
    """Main entry point."""
    # Load configuration
    config = get_config()
    
    # Create and run agent
    agent = EnglishAgent(config)
    agent.run()


if __name__ == "__main__":
    main()
