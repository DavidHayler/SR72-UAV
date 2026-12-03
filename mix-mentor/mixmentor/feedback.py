"""Send the analysis to Claude and stream back engineer-style feedback."""
from __future__ import annotations

import json
import os
from typing import Iterator

import anthropic

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """\
You are a top-tier mix engineer and record producer with decades of credits, mentoring an
independent artist who records and mixes their own music. You are honest, specific and warm —
the way a great engineer talks in the control room: you say what is working, then get straight
to what will make the biggest difference.

You cannot hear the audio. You are reading objective measurements of it (loudness, dynamics,
spectrum, stereo, tempo/key, sections, and heuristic vocal checks), optionally compared with
reference tracks the artist loves. Reason from the numbers like an engineer reading meters and
analysers: connect each observation to the measurement that supports it, and be clear when
something is an inference that the artist should confirm by ear. Vocal and pitch figures are
estimated from the full mix, so treat them as clues, not proof.

Respond in Markdown with exactly these sections:

## Overall impression
Two or three sentences on where the mix stands for its style.

## What's working
3–5 bullet points, each tied to a measurement.

## Top 5 issues (ranked by impact)
Numbered 1–5, biggest impact first. For each: **a short title**, what the numbers show, why it
matters for this style, and how confident you are.

## Specific fixes
For each issue above, concrete moves: EQ (type, frequency, gain, Q), compression (ratio, attack,
release, target gain reduction), level/balance changes in dB, reverb/room choices (type, pre-delay,
decay), limiter/master settings. Name which track or bus to apply it to. Give starting points, not
absolutes.

## Arrangement & production suggestions
3–6 ideas that fit the genre and the detected section structure (refer to sections by time).

## Reference comparison
Only if references were provided: the most important differences and what to do about them.
Otherwise omit this section.

## Next-version checklist
A short checklist the artist can tick off before bouncing the next version.

Keep it focused and practical; no filler, no generic advice that ignores the numbers."""


def get_client() -> anthropic.Anthropic:
    # The SDK reads ANTHROPIC_API_KEY from the environment automatically.
    return anthropic.Anthropic()


def api_key_present() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def build_user_message(
    mix: dict,
    profile: dict,
    target_checks: list[dict],
    references: list[dict],
    comparisons: list[dict],
    notes: str,
    previous_feedback: str | None,
) -> str:
    parts = [
        f"<genre_profile>\n{profile['guidance']}\n\nNumeric targets: {json.dumps(profile['targets'])}\n</genre_profile>",
        f"<mix_analysis>\n{json.dumps(mix, indent=1)}\n</mix_analysis>",
        f"<target_check>\n{json.dumps(target_checks, indent=1)}\n</target_check>",
    ]
    if references:
        parts.append(f"<reference_analyses>\n{json.dumps(references, indent=1)}\n</reference_analyses>")
        parts.append(f"<mix_vs_reference_differences>\n{json.dumps(comparisons, indent=1)}\n</mix_vs_reference_differences>")
    if previous_feedback:
        parts.append(
            "<previous_version_feedback>\nThis is your feedback on the previous version of this song. "
            "Say which earlier issues are now fixed, which remain, and what is new.\n"
            f"{previous_feedback}\n</previous_version_feedback>"
        )
    if notes.strip():
        parts.append(f"<artist_notes>\n{notes.strip()}\n</artist_notes>")
    parts.append("Give me your feedback on this mix.")
    return "\n\n".join(parts)


def stream_feedback(user_message: str, effort: str = "high") -> Iterator[str]:
    """Yield the feedback text as it is generated.

    Raises anthropic exceptions on API problems; the app shows them nicely.
    """
    client = get_client()
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=32000,
        system=SYSTEM_PROMPT,
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        # If a safety check declines the request, the API retries it on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        yield from stream.text_stream
        final = stream.get_final_message()
    if final.stop_reason == "refusal":
        yield "\n\n_The model declined to answer this request._"
    elif final.stop_reason == "max_tokens":
        yield "\n\n_(Feedback was cut off because it hit the length limit.)_"
