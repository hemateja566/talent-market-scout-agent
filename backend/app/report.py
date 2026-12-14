"""Market brief generation: JSON + Markdown with confidence tags and run notes."""

from typing import Any, Dict, List
from datetime import datetime, timezone

from app.schemas import MarketBrief, ReportInsight
from app.analysis import assess_hiring_difficulty


def _confidence_for_volume(posting_count: int, high: int = 30, medium: int = 10) -> str:
    if posting_count >= high:
        return "High"
    if posting_count >= medium:
        return "Medium"
    return "Low"


def build_insights(analysis: Dict[str, Any]) -> List[ReportInsight]:
    """Turn analysis into insights, each with a confidence tag and posting count."""
    insights: List[ReportInsight] = []

    demand = analysis["demand"]
    comp = analysis["compensation"]
    skills = analysis["skills"]

    # Demand insight
    insights.append(ReportInsight(
        text=f"{demand['relevant_posting_count']} relevant postings found, "
             f"{demand['recent_posting_count']} posted in the last 30 days.",
        confidence=_confidence_for_volume(demand["relevant_posting_count"]),
        posting_count=demand["relevant_posting_count"],
    ))

    # Top employers
    if demand["top_employers"]:
        top = demand["top_employers"][0]
        insights.append(ReportInsight(
            text=f"Top hiring employer: {top['company']} with {top['count']} open posting(s).",
            confidence="Medium",
            posting_count=top["count"],
        ))

    # Salary insight
    if comp["median"] is not None:
        insights.append(ReportInsight(
            text=f"Median salary {comp['currency']} {comp['median']:,.0f} "
                 f"(middle 50%: {comp['q1']:,.0f} - {comp['q3']:,.0f}). "
                 f"Pay disclosed in {comp['disclosure_share']*100:.0f}% of postings.",
            confidence=_confidence_for_volume(comp["posting_count_with_salary"]),
            posting_count=comp["posting_count_with_salary"],
        ))
    else:
        insights.append(ReportInsight(
            text="No salary data disclosed in the collected postings.",
            confidence="Low",
            posting_count=0,
        ))

    # Top skills
    if skills:
        top_skills = skills[:5]
        names = ", ".join(s["name"] for s in top_skills)
        insights.append(ReportInsight(
            text=f"Most-requested skills: {names}.",
            confidence=_confidence_for_volume(demand["relevant_posting_count"]),
            posting_count=demand["relevant_posting_count"],
        ))

    return insights


def build_summary(role: str, location: str, analysis: Dict[str, Any]) -> str:
    demand = analysis["demand"]
    comp = analysis["compensation"]
    skills = analysis["skills"]
    skill_list = ", ".join(s["name"] for s in skills[:3]) if skills else "no clear skills"
    salary_part = (
        f"median {comp['currency']} {comp['median']:,.0f}"
        if comp["median"] is not None else "salary not disclosed"
    )
    return (
        f"The {role} market in {location} shows {demand['relevant_posting_count']} "
        f"relevant opening(s), {demand['recent_posting_count']} posted recently. "
        f"{salary_part}. Leading skills include {skill_list}."
    )


def build_recommendations(
    role: str,
    analysis: Dict[str, Any],
    hiring_outlook: Dict[str, str],
) -> Dict[str, Any]:
    skills = analysis["skills"]
    comp = analysis["compensation"]
    top_skills = [s["name"] for s in skills[:5]]
    salary_band = None
    if comp["q1"] is not None and comp["q3"] is not None:
        salary_band = f"{comp['currency']} {comp['q1']:,.0f} - {comp['q3']:,.0f}"
    elif comp["median"] is not None:
        salary_band = f"around {comp['currency']} {comp['median']:,.0f}"

    return {
        "suggested_title": role,
        "salary_band": salary_band or "Not enough salary data",
        "top_skills": top_skills,
        "skills_to_lead_with": top_skills[:3],
    }


def generate_brief(
    role: str,
    location: str,
    analysis: Dict[str, Any],
    run_notes: Dict[str, Any],
    currency: str = "INR",
) -> MarketBrief:
    """Produce the validated Pydantic market brief."""
    outlook = assess_hiring_difficulty(analysis, [])
    insights = build_insights(analysis)
    summary = build_summary(role, location, analysis)
    recommendations = build_recommendations(role, analysis, outlook)

    # Overall confidence: weakest link among key insights
    confidences = [i.confidence for i in insights] or ["Low"]
    rank = {"High": 3, "Medium": 2, "Low": 1}
    overall = min(confidences, key=lambda c: rank[c])

    brief = MarketBrief(
        role=role,
        location=location,
        summary=summary,
        insights=insights,
        recommendations=recommendations,
        hiring_outlook=outlook["hiring_outlook"],
        outlook_reason=outlook["outlook_reason"],
        run_notes=run_notes,
        confidence=overall,
        generated_at=datetime.now(timezone.utc),
        market_analysis=analysis,
    )
    return brief


def brief_to_markdown(brief: MarketBrief) -> str:
    """Render the brief as readable Markdown."""
    lines: List[str] = []
    lines.append(f"# Talent Market Brief: {brief.role} in {brief.location}")
    lines.append(f"Generated: {brief.generated_at.strftime('%Y-%m-%d %H:%M UTC')}")
    lines.append(f"Overall confidence: **{brief.confidence}**")
    lines.append("")
    lines.append("## Summary")
    lines.append(brief.summary)
    lines.append("")
    lines.append("## Insights")
    for i, ins in enumerate(brief.insights, 1):
        lines.append(
            f"{i}. {ins.text}  \n   Confidence: {ins.confidence} "
            f"(postings: {ins.posting_count})"
        )
    lines.append("")
    lines.append("## Recommendations")
    rec = brief.recommendations
    lines.append(f"- Suggested job title: {rec.get('suggested_title', brief.role)}")
    lines.append(f"- Salary band: {rec.get('salary_band', 'N/A')}")
    lines.append(f"- Top skills: {', '.join(rec.get('top_skills', []))}")
    lines.append(f"- Skills to lead the JD with: {', '.join(rec.get('skills_to_lead_with', []))}")
    lines.append("")
    lines.append("## Hiring Outlook")
    lines.append(f"- **{brief.hiring_outlook}** — {brief.outlook_reason}")
    lines.append("")
    lines.append("## Run Notes")
    for k, v in brief.run_notes.items():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("> This brief is a market estimate based on collected job postings, "
                 "not a proven prediction of candidate availability or time-to-hire.")
    return "\n".join(lines)
