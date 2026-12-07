"""
Groq API Service for LeetCode Interview Prep.
Analyzes a problem (type, sub-type, difficulty) and the user's submitted code,
then critiques only what the user missed explaining about their code's approach
and provides a crisp 2-3 line Correct Explanation.
"""

import os
import json
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from groq import Groq, GroqError, NotFoundError

load_dotenv()


class GroqServiceError(Exception):
    """Custom exception raised when Groq API calls or JSON parsing fail."""
    pass


def get_groq_client() -> Groq:
    """Initialize and return an authenticated Groq API client from .env."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        raise GroqServiceError(
            "GROQ_API_KEY is not configured in your .env file. "
            "Please add a valid Groq API key from https://console.groq.com/keys"
        )
    return Groq(api_key=api_key)


# Prompt forces the model to analyze the problem metadata + submitted code first,
# describe the GIVEN code's actual approach (even if suboptimal), compare alternatives,
# critique ONLY missing explanation of the approach/why (not problem constraints),
# and write a concise 2-3 line Correct Explanation.
SYSTEM_PROMPT = """You are a strict, practical technical interview coach.
For each LeetCode submission, understand the problem's Topic (type), Subtopic (sub-type), Difficulty (level), and carefully read the candidate's submitted code.
Remember: the submitted code may be brute-force, suboptimal, or optimal — always analyze the GIVEN code honestly as written.

Follow this exact evaluation logic:
1. Understand the problem (type, sub-type, level) and trace what the GIVEN code actually does.
2. In `given_code_approach`, summarize the approach used by the GIVEN code in simple, clear bullet points.
3. In `why_this_data_structure`, explain why the data structure(s) used in the given code fit (or fall short for) this problem.
4. In `time_complexity` and `space_complexity`, state the exact Big-O of the GIVEN code with a short justification.
5. In `alternative_methods`, compare other approaches (e.g., brute-force vs optimal, or better alternatives if the given code is not optimal).
6. In `what_i_missed`, compare the candidate's `my_approach` against the GIVEN code's approach:
   - The candidate ONLY needs to explain THEIR APPROACH and WHY they used it (key logic, steps, and why that data structure/technique works).
   - DO NOT penalize or ask the candidate to repeat the DSA problem statement, input constraints (e.g. array length >= 2, value bounds, 32-bit int guarantees), or problem conditions.
   - Do NOT invent fake edge cases or bugs that the given code already handles naturally.
   - If the candidate already explained their code's approach and why they used it, return `[]`.
   - If their explanation is missing steps, invariants, or the "why" behind their code's approach, list ONLY those missing explanation points clearly.
7. In `correct_explanation`, write a concise 2-3 sentence explanation (simple sentences, NO long paragraphs) showing how to cleanly explain the GIVEN code's approach and why it is used.

Respond with valid JSON ONLY matching this exact schema:
{
  "given_code_approach": [
    "Simple bullet explaining step 1 of the given code's approach",
    "Simple bullet explaining step 2 of the given code's approach"
  ],
  "why_this_data_structure": "Clear explanation of why the chosen data structure(s) are used in the given code.",
  "time_complexity": "Big-O time complexity of the given code with brief reason.",
  "space_complexity": "Big-O auxiliary space complexity of the given code with brief reason.",
  "alternative_methods": [
    {
      "method": "Alternative or Optimal Method Name",
      "time": "O(...)",
      "space": "O(...)",
      "why_not_used": "Trade-off vs the submitted approach (note if this alternative is more optimal)"
    }
  ],
  "what_i_missed": [
    "Specific point about the code's approach or WHY it was used that the candidate forgot to explain"
  ],
  "correct_explanation": "2-3 simple, clear sentences explaining the given code's approach and why it is used."
}

Important Rules:
- Always include at least 1 entry in `alternative_methods`.
- Keep `correct_explanation` strictly to 2-3 short, plain sentences (no markdown, no bullet lists, no long paragraphs).
- Return pure JSON only (no ```json fences or extra text)."""


def _validate_and_sanitize_response(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize the Groq JSON response into the structure expected by templates."""
    sanitized: Dict[str, Any] = {}

    # 1. Given code approach bullets (supports fallback from older 'correct_approach' key)
    gca = data.get("given_code_approach") or data.get("correct_approach") or []
    sanitized["given_code_approach"] = [str(x) for x in gca] if isinstance(gca, list) else [str(gca)]

    # 2. Why this data structure
    sanitized["why_this_data_structure"] = str(data.get("why_this_data_structure", "Not specified."))

    # 3. Time & space complexity of the given code
    sanitized["time_complexity"] = str(data.get("time_complexity", "O(N)"))
    sanitized["space_complexity"] = str(data.get("space_complexity", "O(1)"))

    # 4. Alternative methods comparison table
    alts = data.get("alternative_methods", [])
    valid_alts = []
    if isinstance(alts, list):
        for item in alts:
            if isinstance(item, dict):
                valid_alts.append({
                    "method": str(item.get("method", "Alternative")),
                    "time": str(item.get("time", "N/A")),
                    "space": str(item.get("space", "N/A")),
                    "why_not_used": str(item.get("why_not_used", "Trade-off not specified")),
                })
    sanitized["alternative_methods"] = valid_alts

    # 5. What you missed to explain (about approach & why)
    wm = data.get("what_i_missed", [])
    if isinstance(wm, list):
        sanitized["what_i_missed"] = [str(x) for x in wm if str(x).strip()]
    elif wm:
        sanitized["what_i_missed"] = [str(wm)]
    else:
        sanitized["what_i_missed"] = []

    # 6. Concise 2-3 line Correct Explanation (handles legacy dict format gracefully if needed)
    ce = data.get("correct_explanation", "")
    if isinstance(ce, dict):
        sanitized["correct_explanation"] = str(ce.get("full_spoken_script", "")).strip()
    else:
        sanitized["correct_explanation"] = str(ce).strip()

    return sanitized


def explain(
    problem_no: int,
    title: str,
    code: str,
    my_approach: Optional[str] = None,
    language: Optional[str] = None,
    topic: Optional[str] = None,
    subtopic: Optional[str] = None,
    difficulty: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Call the Groq API to analyze the problem metadata, submitted code, and user explanation.
    Forces JSON output via response_format={"type": "json_object"} and retries once on failure.
    """
    client = get_groq_client()
    configured_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    # Include problem type (topic), sub-type (subtopic), level (difficulty), and language
    meta_parts = []
    if topic:
        meta_parts.append(f"Type (Topic): {topic}")
    if subtopic and subtopic != "General":
        meta_parts.append(f"Sub-type (Pattern): {subtopic}")
    if difficulty:
        meta_parts.append(f"Level (Difficulty): {difficulty}")
    if language:
        meta_parts.append(f"Language: {language}")
    meta_line = (" | ".join(meta_parts) + "\n") if meta_parts else ""

    user_content = f"""LeetCode Problem #{problem_no}: {title}
{meta_line}
[Candidate's Explanation ("my_approach")]:
{my_approach.strip() if my_approach and my_approach.strip() else '(No explanation provided — list what they need to explain about the given code approach and why it is used.)'}

[Candidate's Submitted Code]:
{code.strip() if code and code.strip() else '(No code provided)'}

Evaluate the GIVEN code based on the problem's type, sub-type, and level.
- State the given code's approach in simple bullets (even if it is non-optimal).
- Compare alternative/optimal methods in `alternative_methods`.
- In `what_i_missed`, point out ONLY what is missing in `my_approach` regarding the code's approach and why it was used (do NOT ask for problem statement or input constraints).
- In `correct_explanation`, give a simple 2-3 sentence explanation of the given code's approach and why it is used.
"""

    # Try configured model first; fall back if that model ID is unavailable on the account
    models_to_try = [configured_model]
    for fb in ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]:
        if fb not in models_to_try:
            models_to_try.append(fb)

    last_error = None
    max_retries = 2  # initial attempt + 1 automatic retry

    for attempt in range(max_retries):
        for current_model in models_to_try:
            try:
                response = client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2,
                )

                raw_content = response.choices[0].message.content
                if not raw_content:
                    raise ValueError("Groq returned empty response content.")

                # Strip markdown code fences if a model accidentally wraps the JSON
                clean_json_str = raw_content.strip()
                if clean_json_str.startswith("```json"):
                    clean_json_str = clean_json_str[7:]
                elif clean_json_str.startswith("```"):
                    clean_json_str = clean_json_str[3:]
                if clean_json_str.endswith("```"):
                    clean_json_str = clean_json_str[:-3]

                parsed_json = json.loads(clean_json_str.strip())
                return _validate_and_sanitize_response(parsed_json)

            except NotFoundError as e:
                # Configured model not accessible on this key; try next fallback model
                last_error = e
                continue
            except (json.JSONDecodeError, ValueError) as e:
                last_error = ValueError(f"Invalid JSON returned by model {current_model}: {e}")
                break
            except GroqError as e:
                last_error = e
                break
            except Exception as e:
                last_error = e
                break

        if attempt < max_retries - 1:
            time.sleep(1.2)

    raise GroqServiceError(
        f"Failed to generate explanation after retry. Error: {last_error}"
    )
