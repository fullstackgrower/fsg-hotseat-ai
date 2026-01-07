"""JSON parsing utilities for LLM output processing.

Provides robust JSON parsing that handles common issues with LLM-generated JSON
such as markdown code blocks, trailing commas, and unterminated strings.
"""

import json
import logging
import re

logger = logging.getLogger(__name__)

__all__ = ["robust_json_parse"]


def robust_json_parse(text: str) -> dict | None:
    """
    Robustly parse JSON from LLM output, handling common issues.

    Handles:
    - Markdown code blocks
    - Trailing commas
    - Unterminated strings
    - Incomplete JSON
    - Control characters

    Args:
        text: Raw text potentially containing JSON

    Returns:
        Parsed dictionary or None if parsing fails
    """
    if not text:
        return None

    # Strip markdown code blocks
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    # Find JSON object
    start = text.find("{")
    end = text.rfind("}")

    if start < 0:
        return None

    # If no closing brace, try to complete it
    if end < start:
        text = text[start:] + "}"
        end = len(text) - 1
    else:
        text = text[start : end + 1]

    # Remove trailing commas before } or ]
    text = re.sub(r",\s*([}\]])", r"\1", text)

    # Remove control characters
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", text)

    # Try parsing
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.debug(f"Initial JSON parse failed: {e}")

    # Try to fix unterminated strings by finding and closing them
    # Look for patterns like "key": "value without closing quote
    try:
        # Simple fix: add closing quotes and braces
        fixed = text.rstrip()
        # Count quotes to see if we need to close one
        quote_count = fixed.count('"') - fixed.count('\\"')
        if quote_count % 2 == 1:
            # Odd number of quotes - add a closing quote
            fixed = fixed + '"'

        # Ensure proper closing braces
        open_braces = fixed.count("{") - fixed.count("}")
        open_brackets = fixed.count("[") - fixed.count("]")

        # Close any open arrays first, then objects
        fixed = fixed + ("]" * open_brackets) + ("}" * open_braces)

        # Try parsing the fixed version
        return json.loads(fixed)
    except json.JSONDecodeError as e:
        logger.debug(f"Fixed JSON parse failed: {e}")

    # Last resort: try to extract just the question field
    try:
        # Look for "question": "..." pattern (complete string)
        match = re.search(r'"question"\s*:\s*"([^"]+)"', text)
        if match:
            return {"question": match.group(1)}

        # Try to extract partial/unterminated question string
        # Match "question": " followed by any content until end or next field
        match = re.search(r'"question"\s*:\s*"([^"]*)', text)
        if match and len(match.group(1)) > 10:  # At least 10 chars for a valid question
            question = match.group(1).rstrip("\\").strip()
            # Clean up any trailing braces/brackets that got included
            question = question.rstrip("{}[]").strip()
            if question:
                # Add ? if truncated and doesn't already end with punctuation
                if question[-1] not in ".?!":
                    question += "?"
                return {"question": question}

        # Or with single quotes
        match = re.search(r'"question"\s*:\s*\'([^\']+)\'', text)
        if match:
            return {"question": match.group(1)}
    except Exception as e:
        logger.debug(f"Question field extraction failed: {e}")

    return None
