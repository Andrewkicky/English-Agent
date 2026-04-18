"""LLM client for LM Studio API integration."""

import json
import logging
from dataclasses import dataclass
from typing import Any

import requests

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Response from LLM validation."""
    
    accepted: bool
    feedback: str
    example: str | None = None
    raw_response: str | None = None


class LLMClient:
    """Client for LM Studio API with mock mode support."""
    
    def __init__(
        self,
        api_base: str,
        model: str,
        api_key: str = "local-only",
        mock_mode: bool = False,
    ):
        """Initialize LLM client.
        
        Args:
            api_base: Base URL for LM Studio API.
            model: Model name to use.
            api_key: API key (not used for local, but required by some clients).
            mock_mode: If True, return predefined responses without API calls.
        """
        self.api_base = api_base.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.mock_mode = mock_mode
        self._available = True  # Track API availability
    
    def validate_translation(
        self,
        word_en: str,
        word_ru: str,
        user_answer: str,
        direction: str,
    ) -> LLMResponse:
        """Validate a user's translation answer.
        
        Args:
            word_en: English word.
            word_ru: Russian translation.
            user_answer: User's attempted answer.
            direction: Quiz direction ("en_to_ru" or "ru_to_en").
            
        Returns:
            LLMResponse with validation result.
        """
        if self.mock_mode:
            return self._mock_validate(word_en, word_ru, user_answer, direction)
        
        if not self._available:
            # Fallback to exact-match-only mode
            logger.warning("LLM API unavailable, using exact-match-only mode")
            return LLMResponse(
                accepted=False,
                feedback="Exact match required (LLM unavailable)",
                example=None,
            )
        
        try:
            response = self._call_api(word_en, word_ru, user_answer, direction)
            return self._parse_response(response, word_en, word_ru)
        except requests.exceptions.RequestException as e:
            logger.warning(f"LLM API call failed: {e}")
            self._available = False
            return LLMResponse(
                accepted=False,
                feedback="LLM unavailable, trying exact match",
                example=None,
            )
    
    def _call_api(
        self,
        word_en: str,
        word_ru: str,
        user_answer: str,
        direction: str,
    ) -> dict[str, Any]:
        """Make API call to LM Studio.
        
        Args:
            word_en: English word.
            word_ru: Russian translation.
            user_answer: User's answer.
            direction: Quiz direction.
            
        Returns:
            Raw JSON response from API.
            
        Raises:
            requests.exceptions.RequestException: If API call fails.
        """
        # Determine which is the target word based on direction
        if direction == "en_to_ru":
            target = word_ru
            prompt = (
                f"Word: '{word_en}'. Correct translation: '{word_ru}'. "
                f"User answer: '{user_answer}'. "
                "Is this semantically correct? If yes, accept and praise briefly. "
                "If no, correct gently and give ONE example sentence."
            )
        else:  # ru_to_en
            target = word_en
            prompt = (
                f"Word: '{word_ru}'. Correct translation: '{word_en}'. "
                f"User answer: '{user_answer}'. "
                "Is this semantically correct? If yes, accept and praise briefly. "
                "If no, correct gently and give ONE example sentence."
            )
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a concise English learning assistant. "
                        "Validate translations, accept synonyms/descriptions, "
                        "give ONE example sentence if correcting. "
                        "Keep responses under 3 short sentences."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 150,
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        url = f"{self.api_base}/chat/completions"
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        return response.json()
    
    def _parse_response(
        self,
        api_response: dict[str, Any],
        word_en: str,
        word_ru: str,
    ) -> LLMResponse:
        """Parse API response into LLMResponse.
        
        Args:
            api_response: Raw API response.
            word_en: English word (for context).
            word_ru: Russian translation (for context).
            
        Returns:
            Parsed LLMResponse.
        """
        try:
            content = api_response["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            logger.warning(f"Unexpected API response format: {api_response}")
            return LLMResponse(
                accepted=False,
                feedback="Could not parse LLM response",
                example=None,
                raw_response=str(api_response),
            )
        
        # Simple heuristic to determine acceptance
        # Look for positive indicators
        content_lower = content.lower()
        accepted_indicators = [
            "correct",
            "yes",
            "good",
            "well done",
            "nice",
            "✓",
            "✅",
            "accept",
        ]
        rejected_indicators = [
            "incorrect",
            "no",
            "try",
            "should be",
            "correct:",
            "actually",
            "not quite",
            "❌",
        ]
        
        # Check for rejection first (more specific)
        accepted = True
        for indicator in rejected_indicators:
            if indicator in content_lower:
                accepted = False
                break
        
        # Extract example sentence if present
        example = None
        if "example:" in content_lower:
            parts = content.split("Example:")
            if len(parts) > 1:
                example = parts[1].strip().rstrip(".")
                if example:
                    example = example.capitalize()
                    if not example.endswith("."):
                        example += "."
        elif "example :" in content_lower:
            parts = content.split("Example :")
            if len(parts) > 1:
                example = parts[1].strip().rstrip(".")
                if example:
                    example = example.capitalize()
                    if not example.endswith("."):
                        example += "."
        
        # Clean up feedback
        feedback = content.strip()
        if example:
            # Remove example from feedback to avoid duplication
            feedback = feedback.replace(f"Example: {example}", "").strip()
            feedback = feedback.replace(f"Example : {example}", "").strip()
        
        return LLMResponse(
            accepted=accepted,
            feedback=feedback,
            example=example,
            raw_response=content,
        )
    
    def _mock_validate(
        self,
        word_en: str,
        word_ru: str,
        user_answer: str,
        direction: str,
    ) -> LLMResponse:
        """Return mock validation response for testing.
        
        Args:
            word_en: English word.
            word_ru: Russian translation.
            user_answer: User's answer.
            direction: Quiz direction.
            
        Returns:
            Mock LLMResponse.
        """
        # Simple mock logic for testing
        # Accept answers that contain part of the correct word
        if direction == "en_to_ru":
            target = word_ru.lower()
        else:
            target = word_en.lower()
        
        answer_lower = user_answer.lower()
        
        # Mock: accept if answer matches exactly or contains most of the target
        # This simulates semantic acceptance
        if answer_lower == target or (len(target) >= 3 and target in answer_lower):
            return LLMResponse(
                accepted=True,
                feedback="Good description!",
                example=None,
                raw_response="mock_accepted",
            )
        elif len(answer_lower) > 0 and any(c.isalpha() for c in answer_lower):
            # If user typed something alphabetic but wrong, give correction
            return LLMResponse(
                accepted=False,
                feedback=f"Try '{target}'",
                example=f"This is an example sentence with {target}.",
                raw_response="mock_rejected",
            )
        else:
            # Empty or non-alphabetic input
            return LLMResponse(
                accepted=False,
                feedback=f"The correct answer is '{target}'",
                example=f"Example: {target} is the word you're looking for.",
                raw_response="mock_rejected",
            )
    
    def generate_session_summary(
        self,
        reviewed: int,
        learned: int,
        challenging: list[str],
    ) -> str:
        """Generate a session summary using LLM.
        
        Args:
            reviewed: Number of words reviewed.
            learned: Number of words learned/mastered.
            challenging: List of challenging words.
            
        Returns:
            Summary text.
        """
        if self.mock_mode:
            return (
                f"📊 Session complete:\n"
                f"- Reviewed: {reviewed} words\n"
                f"- Learned: {learned}\n"
                f"- Challenging: {len(challenging)} (prioritized for next session)\n"
                f"- Tip: Review these words again tomorrow"
            )
        
        if not self._available:
            # Fallback to simple summary
            return (
                f"📊 Session complete:\n"
                f"- Reviewed: {reviewed} words\n"
                f"- Learned: {learned}\n"
                f"- Challenging: {len(challenging)}"
            )
        
        try:
            prompt = (
                f"Generate a brief motivational summary for an English learning session. "
                f"Stats: {reviewed} words reviewed, {learned} mastered. "
                f"Challenging words: {', '.join(challenging[:5]) if challenging else 'none'}. "
                f"Keep it under 4 short sentences, encouraging, with one practical tip."
            )
            
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a supportive language learning coach. Keep feedback brief and encouraging.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.5,
                "max_tokens": 200,
            }
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            }
            
            url = f"{self.api_base}/chat/completions"
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            content = response.json()["choices"][0]["message"]["content"]
            return content.strip()
            
        except Exception as e:
            logger.warning(f"Failed to generate LLM summary: {e}")
            # Return fallback summary
            return (
                f"📊 Session complete:\n"
                f"- Reviewed: {reviewed} words\n"
                f"- Learned: {learned}\n"
                f"- Challenging: {len(challenging)}"
            )
    
    def check_availability(self) -> bool:
        """Check if LM Studio API is available.
        
        Returns:
            True if API is reachable, False otherwise.
        """
        if self.mock_mode:
            return True
        
        try:
            # Try a simple request to check availability
            url = f"{self.api_base}/models"
            response = requests.get(url, timeout=5)
            self._available = response.status_code == 200
        except Exception:
            self._available = False
        
        return self._available
