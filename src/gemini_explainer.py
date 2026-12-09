"""Optional Gemini explanation layer for PondGuard.

This module is deliberately read-only: it explains an existing Agent decision
and never changes warning state, publishes MQTT messages, or controls the aerator.
"""
from typing import Any, Mapping


def build_explanation_prompt(context: Mapping[str, Any]) -> str:
    """Build a bounded, explicit prompt from one already-computed Agent result."""
    allowed = (
        "timestamp",
        "dissolved_oxygen",
        "temperature",
        "turbidity",
        "ph",
        "nitrate",
        "warning_state",
        "warning_triggered",
        "agent_action",
        "decision_reason",
        "virtual_aerator_on",
        "processing_status",
        "ammonia_control_policy",
        "hardware_status",
    )
    lines = [f"{key}: {context.get(key, 'Not available')}" for key in allowed]
    return (
        "You are the PondGuard pond-monitoring explanation assistant. "
        "Explain the supplied, already-computed PondGuard Agent result in "
        "clear concise language. Separate observed sensor values from the "
        "Agent's rule-based decision. State uncertainty and avoid claiming "
        "fish health, physical pond recovery, or real hardware operation. "
        "Ammonia is not an input to aerator control. Do not invent sensor "
        "values, thresholds, or actions. You are advisory only: never propose "
        "overriding the deterministic Agent or directly operating equipment. "
        "Give a short explanation, the reason for the current action, and "
        "one cautious monitoring recommendation.\n\n"
        "PONDGUARD CONTEXT\n" + "\n".join(lines)
    )


def explain_pondguard_decision(
    api_key: str,
    context: Mapping[str, Any],
    model: str = "gemini-3.8-flash",
) -> str:
    """Call Gemini on demand and return an explanation; no control side effects."""
    if not api_key or not api_key.strip():
        raise ValueError("GEMINI_API_KEY is not configured.")

    from google import genai

    prompt = build_explanation_prompt(context)
    with genai.Client(api_key=api_key.strip()) as client:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
        )

    explanation = getattr(response, "text", None)
    if not explanation or not explanation.strip():
        raise RuntimeError("Gemini returned an empty explanation.")
    return explanation.strip()
