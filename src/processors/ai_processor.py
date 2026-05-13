"""
AI Processor — uses Claude (Anthropic) to:
  1. Summarize regulatory updates in plain language
  2. Assess business impact
  3. Map updates to internal controls
  4. Flag compliance gaps and suggest remediation
"""

import json
import os
from typing import Optional
from anthropic import Anthropic
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
MODEL = "claude-haiku-4-5-20251001"


# ── Prompts ──────────────────────────────────────────────────────────────────

SUMMARY_PROMPT = """\
You are a financial regulatory compliance expert at a Big Four consulting firm.
Analyze the following regulatory update and provide:

1. PLAIN_SUMMARY: A 2-3 sentence plain-language summary of what this regulation says.
2. KEY_CHANGES: Bullet list of the 3-5 most important changes or requirements.
3. AFFECTED_ENTITIES: Which types of financial institutions are affected.
4. IMPLEMENTATION_TIMELINE: Key deadlines if mentioned, or "Not specified".

Respond ONLY in this exact JSON format (no markdown, no code blocks):
{{
  "plain_summary": "...",
  "key_changes": ["...", "..."],
  "affected_entities": ["...", "..."],
  "implementation_timeline": "..."
}}

Regulatory Update:
Title: {title}
Source: {source}
Type: {regulation_type}
Published: {published_date}

Content:
{content}
"""

IMPACT_PROMPT = """\
You are a financial regulatory compliance expert at a Big Four consulting firm.
Given this regulatory update and our internal control library, assess the business impact.

Respond ONLY in this exact JSON format (no markdown, no code blocks):
{{
  "impact_level": "Critical|High|Medium|Low",
  "impact_rationale": "2-3 sentence explanation",
  "primary_risk_areas": ["...", "..."],
  "estimated_effort": "Low (<1 month) | Medium (1-3 months) | High (3-6 months) | Very High (>6 months)",
  "recommended_actions": ["...", "..."]
}}

Regulatory Update:
{regulation_info}
"""

MAPPING_PROMPT = """\
You are a compliance analyst. Map the regulatory update below to the most relevant internal controls.

For each relevant control, provide a relevance score (0.0 to 1.0) and a brief reason.
Only include controls with relevance score >= 0.4.

Respond ONLY in this exact JSON format (no markdown, no code blocks):
{{
  "mappings": [
    {{
      "control_id": "CTR-001",
      "relevance_score": 0.85,
      "reason": "This control directly addresses the capital adequacy requirements in the regulation."
    }}
  ]
}}

Regulatory Update:
{regulation_info}

Internal Controls Library:
{controls_json}
"""

GAP_PROMPT = """\
You are a compliance gap analyst at a Big Four consulting firm.
Analyze whether the mapped controls adequately cover the regulatory requirements.
Identify any gaps and provide remediation recommendations.

Respond ONLY in this exact JSON format (no markdown, no code blocks):
{{
  "gaps": [
    {{
      "control_id": "CTR-001",
      "gap_description": "Specific description of what the control is missing",
      "severity": "Critical|High|Medium|Low",
      "remediation": "Specific, actionable remediation recommendation",
      "estimated_days": 30
    }}
  ],
  "overall_coverage": "Adequate|Partial|Inadequate",
  "coverage_rationale": "Brief explanation of overall coverage assessment"
}}

If no gaps exist, return: {{"gaps": [], "overall_coverage": "Adequate", "coverage_rationale": "All requirements are covered."}}

Regulatory Update:
{regulation_info}

Mapped Controls with Details:
{controls_detail}
"""


# ── Helpers ──────────────────────────────────────────────────────────────────

def _call_claude(prompt: str, max_tokens: int = 1500) -> Optional[dict]:
    """Call Claude and parse JSON response."""
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = response.content[0].text.strip()
        # Strip any accidental markdown fences
        raw = raw.replace("```json", "").replace("```", "").strip()
        # Extract just the first complete JSON object, ignoring anything after it
        start = raw.find("{")
        end   = raw.rfind("}") + 1
        if start == -1 or end == 0:
            logger.error("No JSON object found in Claude response")
            return None
        raw = raw[start:end]
        return json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error from Claude: {e}")
        logger.debug(f"Raw response was: {raw}")
        return None
    except Exception as e:
        logger.error(f"Claude API error: {e}")
        return None


# ── Public API ────────────────────────────────────────────────────────────────

def generate_summary(update: dict) -> Optional[dict]:
    """
    Generate AI summary for a regulatory update.

    Args:
        update: Dict with keys: title, source, regulation_type, published_date, summary, full_text

    Returns:
        Dict with keys: plain_summary, key_changes, affected_entities, implementation_timeline
    """
    content = update.get("full_text") or update.get("summary", "No content available.")
    prompt  = SUMMARY_PROMPT.format(
        title           = update.get("title", ""),
        source          = update.get("source", ""),
        regulation_type = update.get("regulation_type", ""),
        published_date  = str(update.get("published_date", "Unknown")),
        content         = content[:3000],  # Token limit guard
    )
    result = _call_claude(prompt)
    if result:
        logger.info(f"  AI summary generated for: {update.get('title', '')[:60]}...")
    return result


def assess_impact(update: dict) -> Optional[dict]:
    """
    Assess the business impact of a regulatory update.

    Returns:
        Dict with keys: impact_level, impact_rationale, primary_risk_areas,
                        estimated_effort, recommended_actions
    """
    regulation_info = json.dumps({
        "title":           update.get("title"),
        "source":          update.get("source"),
        "regulation_type": update.get("regulation_type"),
        "summary":         (update.get("ai_summary") or update.get("summary", ""))[:1500],
    }, indent=2)

    prompt = IMPACT_PROMPT.format(regulation_info=regulation_info)
    return _call_claude(prompt)


def map_to_controls(update: dict, controls: list[dict]) -> Optional[dict]:
    """
    Map a regulatory update to relevant internal controls using AI.

    Args:
        update: Regulatory update dict
        controls: List of control dicts with keys: control_id, name, description, category, framework

    Returns:
        Dict with key: mappings (list of {control_id, relevance_score, reason})
    """
    if not controls:
        return {"mappings": []}

    regulation_info = json.dumps({
        "title":           update.get("title"),
        "source":          update.get("source"),
        "regulation_type": update.get("regulation_type"),
        "summary":         (update.get("ai_summary") or update.get("summary", ""))[:1500],
    }, indent=2)

    # Trim controls list to avoid token limits
    controls_slim = [{
        "control_id":  c.get("control_id"),
        "name":        c.get("name"),
        "description": (c.get("description") or "")[:200],
        "category":    c.get("category"),
        "framework":   c.get("framework"),
    } for c in controls]

    prompt = MAPPING_PROMPT.format(
        regulation_info = regulation_info,
        controls_json   = json.dumps(controls_slim, indent=2)[:4000],
    )
    return _call_claude(prompt, max_tokens=2000)


def detect_gaps(update: dict, mapped_controls: list[dict]) -> Optional[dict]:
    """
    Detect compliance gaps between a regulation and mapped controls.

    Args:
        update: Regulatory update dict
        mapped_controls: List of controls that were mapped (with full details)

    Returns:
        Dict with keys: gaps (list), overall_coverage, coverage_rationale
    """
    if not mapped_controls:
        return {
            "gaps": [{
                "control_id":       "UNASSIGNED",
                "gap_description":  "No controls mapped to this regulation. Immediate review required.",
                "severity":         "Critical",
                "remediation":      "Assign a control owner and conduct a full gap assessment.",
                "estimated_days":   14,
            }],
            "overall_coverage":  "Inadequate",
            "coverage_rationale": "No controls have been mapped to this regulatory update.",
        }

    regulation_info = json.dumps({
        "title":           update.get("title"),
        "source":          update.get("source"),
        "regulation_type": update.get("regulation_type"),
        "ai_summary":      (update.get("ai_summary") or update.get("summary", ""))[:1500],
        "key_changes":     update.get("key_changes", []),
    }, indent=2)

    controls_detail = json.dumps([{
        "control_id":       c.get("control_id"),
        "name":             c.get("name"),
        "description":      c.get("description"),
        "category":         c.get("category"),
        "framework":        c.get("framework"),
        "relevance_score":  c.get("relevance_score"),
    } for c in mapped_controls], indent=2)[:4000]

    prompt = GAP_PROMPT.format(
        regulation_info = regulation_info,
        controls_detail = controls_detail,
    )
    return _call_claude(prompt, max_tokens=2000)


def run_full_analysis(update: dict, controls: list[dict]) -> dict:
    """
    Run the complete AI pipeline on a single regulatory update.

    Steps:
      1. Generate plain-language summary
      2. Assess business impact
      3. Map to relevant controls
      4. Detect compliance gaps

    Returns enriched update dict plus analysis results.
    """
    logger.info(f"Running full AI analysis: {update.get('title', '')[:80]}")

    result = {**update}

    # Step 1 — Summary
    summary_data = generate_summary(update)
    if summary_data:
        result["ai_summary"]              = summary_data.get("plain_summary", "")
        result["key_changes"]             = summary_data.get("key_changes", [])
        result["affected_entities"]       = summary_data.get("affected_entities", [])
        result["implementation_timeline"] = summary_data.get("implementation_timeline", "")

    # Step 2 — Impact
    impact_data = assess_impact(result)
    if impact_data:
        result["impact_level"]       = impact_data.get("impact_level", "Medium")
        result["impact_rationale"]   = impact_data.get("impact_rationale", "")
        result["primary_risk_areas"] = impact_data.get("primary_risk_areas", [])
        result["estimated_effort"]   = impact_data.get("estimated_effort", "")
        result["recommended_actions"]= impact_data.get("recommended_actions", [])

    # Step 3 — Control Mapping
    mapping_data = map_to_controls(result, controls)
    result["control_mappings"] = mapping_data.get("mappings", []) if mapping_data else []

    # Step 4 — Gap Detection
    matched_controls = []
    if result["control_mappings"] and controls:
        ctrl_by_id = {c["control_id"]: c for c in controls if "control_id" in c}
        for m in result["control_mappings"]:
            cid = m.get("control_id")
            if cid in ctrl_by_id:
                matched_controls.append({
                    **ctrl_by_id[cid],
                    "relevance_score": m.get("relevance_score", 0),
                })

    gap_data = detect_gaps(result, matched_controls)
    result["compliance_gaps"]    = gap_data.get("gaps", []) if gap_data else []
    result["overall_coverage"]   = gap_data.get("overall_coverage", "Unknown") if gap_data else "Unknown"
    result["coverage_rationale"] = gap_data.get("coverage_rationale", "") if gap_data else ""

    logger.info(
        f"  Analysis complete | Impact: {result.get('impact_level')} | "
        f"Controls mapped: {len(result['control_mappings'])} | "
        f"Gaps found: {len(result['compliance_gaps'])}"
    )
    return result