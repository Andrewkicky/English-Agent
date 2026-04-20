"""Session logging for English Agent."""

import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class SessionLogger:
    """Log session events to markdown files."""
    
    def __init__(self, logs_folder: Path):
        """Initialize session logger.
        
        Args:
            logs_folder: Folder to store log files.
        """
        self.logs_folder = logs_folder
        self.logs_folder.mkdir(parents=True, exist_ok=True)
        self._current_log_file: Path | None = None
        self._session_events: list[str] = []
    
    def start_session(self) -> str:
        """Start a new session log.
        
        Returns:
            Session ID (date-based).
        """
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        self._current_log_file = self.logs_folder / log_filename
        
        # Write header
        header = [
            f"# English Agent Session Log",
            f"",
            f"**Started:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"",
            f"---",
            f"",
        ]
        
        with open(self._current_log_file, "w", encoding="utf-8") as f:
            f.write("\n".join(header))
        
        self._session_events = []
        logger.info(f"Started session log: {self._current_log_file}")
        return session_id
    
    def log_event(self, event_type: str, details: str) -> None:
        """Log a session event.
        
        Args:
            event_type: Type of event (e.g., "quiz", "add_word", "command").
            details: Event details.
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        event_line = f"- [{timestamp}] **{event_type}**: {details}"
        self._session_events.append(event_line)
    
    def log_quiz_attempt(
        self,
        word_en: str,
        word_ru: str,
        user_answer: str,
        correct: bool,
        feedback: str | None = None,
    ) -> None:
        """Log a quiz attempt.
        
        Args:
            word_en: English word.
            word_ru: Russian translation.
            user_answer: User's answer.
            correct: Whether the answer was correct.
            feedback: Optional feedback provided.
        """
        status = "✓" if correct else "✗"
        details = f"{status} **{word_en}** → {word_ru} | Answer: {user_answer}"
        if feedback:
            details += f" | {feedback}"
        
        self.log_event("quiz", details)
    
    def log_word_added(self, en: str, ru: str, source: str = "manual") -> None:
        """Log a newly added word.
        
        Args:
            en: English word.
            ru: Russian translation.
            source: Source of the word.
        """
        self.log_event("add_word", f"+ **{en}** → {ru} (source: {source})")
    
    def end_session(self, summary: str) -> Path | None:
        """End the session and write summary.
        
        Args:
            summary: Session summary text.
            
        Returns:
            Path to log file, or None if no session was started.
        """
        if not self._current_log_file:
            return None
        
        # Write events and summary
        content = [
            "\n## Session Events\n",
            *self._session_events,
            "\n---\n",
            "## Summary\n",
            "",
            summary,
            "",
            f"**Ended:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        ]
        
        with open(self._current_log_file, "a", encoding="utf-8") as f:
            f.write("\n".join(content))
        
        logger.info(f"Ended session log: {self._current_log_file}")
        return self._current_log_file
    
    def get_recent_logs(self, limit: int = 5) -> list[Path]:
        """Get paths to recent session logs.
        
        Args:
            limit: Maximum number of logs to return.
            
        Returns:
            List of log file paths, sorted by modification time (newest first).
        """
        if not self.logs_folder.exists():
            return []
        
        log_files = list(self.logs_folder.glob("session_*.md"))
        log_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        
        return log_files[:limit]
