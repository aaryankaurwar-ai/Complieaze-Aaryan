"""
RCM Utilities - Shared utility functions for RCM analyzers
Consolidates duplicate code from regulatory_rcm_analyzer, sop_rcm_analyzer, and rcm_common_prompt_runner
"""

import re
import json
import logging
from typing import List, Dict, Any
from json import JSONDecodeError

logger = logging.getLogger(__name__)


class JsonResponseParser:
    """Utility class for parsing JSON responses from LLM"""

    @staticmethod
    def extract_json_from_response(text: str) -> str:
        """
        Extract JSON content from AI response with improved error handling.

        Args:
            text: Raw response text from LLM

        Returns:
            Extracted JSON string or empty string if no valid JSON found
        """
        if not text or not text.strip():
            return ""

        text = text.strip()

        # If it's already clean JSON, return it
        if (text.startswith('[') and text.endswith(']')) or (text.startswith('{') and text.endswith('}')):
            try:
                json.loads(text)
                return text
            except JSONDecodeError:
                pass

        # Look for code blocks with json marker first (most reliable)
        json_block_patterns = [
            r'```json\s*([\s\S]*?)\s*```',  # ```json ... ```
            r'```\s*(\[[\s\S]*?\])\s*```',  # ``` [array] ```
            r'```\s*(\{[\s\S]*?\})\s*```',  # ``` {object} ```
        ]

        for pattern in json_block_patterns:
            matches = re.findall(pattern, text, re.MULTILINE | re.DOTALL)
            for match in matches:
                cleaned = match.strip()
                if cleaned and (cleaned.startswith('[') or cleaned.startswith('{')):
                    try:
                        json.loads(cleaned)
                        return cleaned
                    except JSONDecodeError:
                        continue

        # Look for JSON arrays or objects in the text (fallback)
        json_patterns = [
            r'(\[[\s\S]*?\])',  # JSON arrays - non-greedy
            r'(\{[\s\S]*?\})',  # JSON objects - non-greedy
        ]

        for pattern in json_patterns:
            matches = re.findall(pattern, text, re.MULTILINE | re.DOTALL)
            for match in matches:
                cleaned = match.strip()
                if cleaned:
                    if ((cleaned.startswith('[') and cleaned.endswith(']')) or
                        (cleaned.startswith('{') and cleaned.endswith('}'))):
                        try:
                            json.loads(cleaned)
                            return cleaned
                        except JSONDecodeError:
                            continue

        # Last resort: try to find the first { or [ and the last } or ]
        start_char = None
        end_char = None
        start_pos = -1
        end_pos = -1

        for i, char in enumerate(text):
            if char in ['{', '['] and start_pos == -1:
                start_char = char
                start_pos = i
            elif char in ['}', ']']:
                if start_char == '{' and char == '}':
                    end_char = char
                    end_pos = i
                elif start_char == '[' and char == ']':
                    end_pos = i

        if start_pos != -1 and end_pos != -1 and end_pos > start_pos:
            potential_json = text[start_pos:end_pos+1]
            try:
                json.loads(potential_json)
                return potential_json
            except JSONDecodeError:
                pass

        logger.error("extract_json_from_response: no valid JSON detected")
        return ""

    @staticmethod
    def safe_parse_json_array(raw: str, label: str) -> List[Dict]:
        """
        Parse JSON response as array with comprehensive error handling.
        Always returns a list, converting single objects to single-item lists.

        Args:
            raw: Raw JSON string to parse
            label: Label for logging purposes

        Returns:
            List of dictionaries (always returns a list for consistency)
        """
        if not raw or not raw.strip():
            logger.warning(f"{label}: Empty response received")
            return []

        try:
            cleaned_raw = JsonResponseParser.extract_json_from_response(raw)
            if not cleaned_raw:
                logger.warning(f"{label}: No JSON found in response")
                return []

            result = json.loads(cleaned_raw)

            # Ensure result is always a list for consistency
            if isinstance(result, dict):
                # Handle empty dict - should be converted to empty list, not single-item list
                if not result:
                    logger.info(f"{label}: Empty dict converted to empty list")
                    return []
                return [result]
            elif isinstance(result, list):
                return result
            else:
                logger.warning(f"{label}: Unexpected result type {type(result)}")
                return []

        except JSONDecodeError as e:
            logger.error(f"{label} JSON decode failed: {e}")
            logger.error(f"Raw content (first 1000 chars): {raw[:1000]}")
            return []
        except Exception as e:
            logger.error(f"{label} processing failed with exception: {e}")
            logger.error(f"Raw content (first 1000 chars): {raw[:1000]}")
            return []

    @staticmethod
    def safe_parse_json_object(raw: str, label: str, default_response: Dict = None) -> Dict[str, Any]:
        """
        Parse JSON response as object with comprehensive error handling.
        Always returns a dictionary.

        Args:
            raw: Raw JSON string to parse
            label: Label for logging purposes
            default_response: Default response to return on error

        Returns:
            Dictionary object
        """
        if default_response is None:
            default_response = {}

        if not raw or not raw.strip():
            logger.warning(f"{label}: Empty response received")
            return default_response

        try:
            cleaned_raw = JsonResponseParser.extract_json_from_response(raw)
            if not cleaned_raw:
                logger.warning(f"{label}: No JSON found in response")
                return default_response

            obj = json.loads(cleaned_raw)

            if isinstance(obj, dict):
                return obj
            else:
                logger.warning(f"{label}: Unexpected object type {type(obj)}")
                return default_response

        except JSONDecodeError as e:
            logger.error(f"{label} JSON decode failed: {e}")
            logger.error(f"Raw content (first 1000 chars): {raw[:1000]}")
            return default_response
        except Exception as e:
            logger.error(f"{label} processing failed with exception: {e}")
            logger.error(f"Raw content (first 1000 chars): {raw[:1000]}")
            return default_response


class ResponseCache:
    """LRU cache for LLM responses with size limits"""

    def __init__(self, max_size: int = 1000):
        """
        Initialize cache with size limit.

        Args:
            max_size: Maximum number of cached items
        """
        self.max_size = max_size
        self._cache = {}
        self._access_order = []

    def get(self, key: str) -> Any:
        """Get cached value and update access order"""
        if key in self._cache:
            # Move to end (most recently used)
            self._access_order.remove(key)
            self._access_order.append(key)
            logger.debug(f"Cache hit for key: {key[:50]}...")
            return self._cache[key]
        return None

    def set(self, key: str, value: Any):
        """Set cached value with LRU eviction"""
        if key in self._cache:
            # Update existing
            self._access_order.remove(key)
        elif len(self._cache) >= self.max_size:
            # Evict least recently used
            lru_key = self._access_order.pop(0)
            del self._cache[lru_key]
            logger.debug(f"Evicted LRU cache entry: {lru_key[:50]}...")

        self._cache[key] = value
        self._access_order.append(key)

    def __contains__(self, key: str) -> bool:
        """Check if key exists in cache"""
        return key in self._cache

    def __len__(self) -> int:
        """Get current cache size"""
        return len(self._cache)

    def clear(self):
        """Clear all cached items"""
        self._cache.clear()
        self._access_order.clear()


class DatabaseQueryOptimizer:
    """Utility for optimizing database queries"""

    @staticmethod
    def build_batch_page_query(doc_id: str, page_count: int) -> str:
        """
        Build optimized batch query for retrieving page texts.

        Args:
            doc_id: Document ID
            page_count: Number of pages

        Returns:
            SQL query string for batch retrieval
        """
        page_ids = [f"'{doc_id}-{i}'" for i in range(page_count)]
        return f"SELECT id, text FROM doctext WHERE id IN ({','.join(page_ids)});"

    @staticmethod
    def process_batch_results(results: List[Dict], doc_id: str, page_count: int) -> Dict[int, str]:
        """
        Process batch query results into page number -> text mapping.

        Args:
            results: Query results from database
            doc_id: Document ID
            page_count: Number of pages

        Returns:
            Dictionary mapping page numbers (1-indexed) to page text
        """
        text_dict = {result['id']: result['text'] for result in results}

        page_texts = {}
        for i in range(page_count):
            page_id = f"{doc_id}-{i}"
            if page_id in text_dict:
                page_texts[i + 1] = text_dict[page_id]  # 1-indexed

        return page_texts
