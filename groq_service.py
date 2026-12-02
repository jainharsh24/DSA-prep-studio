"""
Groq API Service for LeetCode Interview Prep.
Calls Groq with strict JSON output to act as a rigorous technical interview coach.
"""

import os
import json
import time
from typing import Dict, Any
from dotenv import load_dotenv
from groq import Groq, GroqError, NotFoundError

load_dotenv()


class GroqServiceError(Exception):
    """Custom exception for Groq API service failures."""
    pass


def get_groq_client() -> Groq:
    """Initialize and return a Groq API client."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        raise GroqServiceError(
            "GROQ_API_KEY is not configured in your .env file. "
            "Please add a valid Groq API key from https://console.groq.com/keys"
        )
    return Groq(api_key=api_key)


SYSTEM_PROMPT = """You are a strict, top-tier FAANG/Big Tech technical interview coach.
Your job is to critically evaluate a candidate's LeetCode problem solution and their explained approach in their own words.
Be constructively rigorous, precise with Big-O time and space complexity, and directly point out missing edge cases, inefficient data structure choices, or gaps in intuition.

You must respond with valid JSON ONLY conforming to this exact schema:
{
  "correct_approach": [
    "Step-by-step bullet point explaining optimal strategy",
    "Key algorithm / technique identification"
  ],
  "why_this_data_structure": "Clear explanation of why this specific data structure was chosen over alternatives.",
  "time_complexity": "Big-O notation with detailed breakdown (e.g. O(N) time because...)",
  "space_complexity": "Big-O notation with detailed breakdown of auxiliary space (e.g. O(1) space because...)",
  "alternative_methods": [
    {
      "method": "Brute Force / Alternative Technique name",
      "time": "O(...)",
      "space": "O(...)",
      "why_not_used": "Why this method is suboptimal or inappropriate for an interview bar"
    }
  ],
  "what_i_missed": [
    "Critique point comparing candidate's stated approach with optimal approach",
    "Missing edge cases (null inputs, empty arrays, duplicates, overflows)",
    "Any flaws or omissions in candidate's reasoning"
  ],
  "what_i_got_right": [
    "Strengths in candidate's reasoning or code implementation",
    "Correct intuition or good patterns identified"
  ],
  "pseudo_code": "Clean, structured pseudo-code showing the optimal implementation logic"
}

Important Instructions:
- If the candidate's explained approach is empty, vague, or sparse, explicitly state in 'what_i_missed' that the candidate failed to articulate their thought process or trade-offs before coding.
- Always provide at least one alternative method in 'alternative_methods' (e.g. brute force vs optimal).
- Return pure JSON only. Do not wrap in markdown code blocks like ```json. Do not include commentary outside the JSON object."""


REQUIRED_KEYS = [
    "correct_approach",
    "why_this_data_structure",
    "time_complexity",
    "space_complexity",
    "alternative_methods",
    "what_i_missed",
    "what_i_got_right",
    "pseudo_code",
]


def _validate_and_sanitize_response(data: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure the parsed JSON contains all required fields with expected formats."""
    sanitized = {}

    # correct_approach
    ca = data.get("correct_approach", [])
    sanitized["correct_approach"] = ca if isinstance(ca, list) else [str(ca)]

    # why_this_data_structure
    sanitized["why_this_data_structure"] = str(data.get("why_this_data_structure", "Not specified."))

    # time_complexity & space_complexity
    sanitized["time_complexity"] = str(data.get("time_complexity", "O(N)"))
    sanitized["space_complexity"] = str(data.get("space_complexity", "O(1)"))

    # alternative_methods
    alts = data.get("alternative_methods", [])
    valid_alts = []
    if isinstance(alts, list):
        for item in alts:
            if isinstance(item, dict):
                valid_alts.append({
                    "method": str(item.get("method", "Alternative")),
                    "time": str(item.get("time", "N/A")),
                    "space": str(item.get("space", "N/A")),
                    "why_not_used": str(item.get("why_not_used", "Suboptimal"))
                })
    sanitized["alternative_methods"] = valid_alts

    # what_i_missed
    wm = data.get("what_i_missed", [])
    sanitized["what_i_missed"] = wm if isinstance(wm, list) else [str(wm)]

    # what_i_got_right
    wr = data.get("what_i_got_right", [])
    sanitized["what_i_got_right"] = wr if isinstance(wr, list) else [str(wr)]

    # pseudo_code
    sanitized["pseudo_code"] = str(data.get("pseudo_code", ""))

    return sanitized


def explain(problem_no: int, title: str, code: str, my_approach: str = None) -> Dict[str, Any]:
    """
    Calls Groq API to analyze the candidate's solution and explained approach.
    Forces JSON output using response_format={"type": "json_object"}.
    Handles API errors and invalid JSON with automatic 1-time retry.
    """
    client = get_groq_client()
    configured_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    user_content = f"""LeetCode Problem #{problem_no}: {title}

[Candidate's Explained Approach]:
{my_approach.strip() if my_approach and my_approach.strip() else '(No explanation provided by candidate)'}

[Candidate's Submitted Code]:
{code.strip() if code and code.strip() else '(No code provided)'}
"""

    models_to_try = [configured_model]
    # If the configured model is not available or 404s, provide fallback models
    fallback_models = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
    for fb in fallback_models:
        if fb not in models_to_try:
            models_to_try.append(fb)

    last_error = None
    max_retries = 2  # initial attempt + 1 retry

    for attempt in range(max_retries):
        for current_model in models_to_try:
            try:
                response = client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_content}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2,
                )

                raw_content = response.choices[0].message.content
                if not raw_content:
                    raise ValueError("Groq returned empty response content.")

                # Clean any stray markdown fencing if present
                clean_json_str = raw_content.strip()
                if clean_json_str.startswith("```json"):
                    clean_json_str = clean_json_str[7:]
                elif clean_json_str.startswith("```"):
                    clean_json_str = clean_json_str[3:]
                if clean_json_str.endswith("```"):
                    clean_json_str = clean_json_str[:-3]
                clean_json_str = clean_json_str.strip()

                parsed_json = json.loads(clean_json_str)
                return _validate_and_sanitize_response(parsed_json)

            except NotFoundError as e:
                # Model doesn't exist on this account, try next model in models_to_try
                last_error = e
                continue
            except (json.JSONDecodeError, ValueError) as e:
                last_error = ValueError(f"Invalid JSON returned by model {current_model}: {e}")
                break  # Break inner loop to trigger attempt retry
            except GroqError as e:
                last_error = e
                break  # Break inner loop to trigger attempt retry
            except Exception as e:
                last_error = e
                break

        # If we failed the first attempt, wait briefly and retry once
        if attempt < max_retries - 1:
            time.sleep(1.2)

    # If both attempts failed:
    raise GroqServiceError(
        f"Failed to generate explanation after retry. Error: {last_error}"
    )
