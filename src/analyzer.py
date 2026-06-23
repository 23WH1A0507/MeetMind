"""
Meeting analysis using Mistral AI via LangChain LCEL.
Extracts: summary, action items, key decisions, open questions, meeting tone.
"""

import os
import json
import re
from typing import Any

from langchain_mistralai import ChatMistralAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


ANALYSIS_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an expert meeting analyst. Your job is to extract structured information from meeting transcripts.

Always respond with ONLY a valid JSON object (no markdown, no extra text) with this exact structure:
{{
  "summary": "3-5 bullet points summarising the meeting (use • bullet character)",
  "action_items": [
    {{"task": "description", "owner": "person name or TBD", "deadline": "date or timeframe or TBD"}},
    ...
  ],
  "key_decisions": ["decision 1", "decision 2", ...],
  "open_questions": ["question 1", "question 2", ...],
  "meeting_tone": "Brief description of the overall tone and dynamics of the meeting"
}}

Be specific and accurate. Extract actual names from the transcript where possible."""
    ),
    (
        "human",
        "Analyse this meeting transcript and return the JSON:\n\n{transcript}"
    )
])


def analyze_meeting(transcript: str, api_key: str) -> dict[str, Any]:
    """
    Analyse a meeting transcript and extract structured insights.

    Args:
        transcript: Full meeting transcript text.
        api_key: Mistral AI API key.

    Returns:
        Dictionary with summary, action_items, key_decisions, open_questions, meeting_tone.
    """
    os.environ["MISTRAL_API_KEY"] = api_key

    # Truncate very long transcripts to stay within token limits
    max_chars = 28_000
    if len(transcript) > max_chars:
        transcript = transcript[:max_chars] + "\n\n[Transcript truncated due to length]"

    llm = ChatMistralAI(
        model="mistral-large-latest",
        temperature=0.1,
        max_tokens=2000,
    )

    chain = ANALYSIS_PROMPT | llm | StrOutputParser()

    raw = chain.invoke({"transcript": transcript})

    # Parse JSON from response
    return _parse_json(raw)


def _parse_json(raw: str) -> dict[str, Any]:
    """Safely parse JSON from model output, with fallback."""
    # Strip markdown fences
    cleaned = re.sub(r"```(?:json)?", "", raw).strip().strip("`").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to extract JSON substring
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

    # Fallback: return raw as summary
    return {
        "summary": raw[:1000] if raw else "Analysis failed.",
        "action_items": [],
        "key_decisions": [],
        "open_questions": [],
        "meeting_tone": "Could not determine.",
    }
