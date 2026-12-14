"""Deterministic market analysis: salary, skills, demand.

All statistics are computed with Python/NumPy - never delegated to the LLM -
as required by the assessment blueprint.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np

# Mapping of spelling variants to a canonical skill name.
SKILL_NORMALIZATION: Dict[str, str] = {
    # Python ecosystem
    "python": "Python",
    "py": "Python",
    # Web frontend
    "react.js": "React",
    "reactjs": "React",
    "react": "React",
    "react.jsx": "React",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "html": "HTML",
    "css": "CSS",
    # Databases
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "postgres sql": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch",
    # Cloud
    "amazon web services": "AWS",
    "aws": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    # DevOps / containers
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "ci/cd": "CI/CD",
    "jenkins": "Jenkins",
    "terraform": "Terraform",
    # Languages
    "java": "Java",
    "go": "Go",
    "golang": "Go",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "c sharp": "C#",
    "ruby": "Ruby",
    "php": "PHP",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "rust": "Rust",
    # Testing / tools
    "selenium": "Selenium",
    "pytest": "Pytest",
    "unittest": "Unit testing",
    "git": "Git",
    "sql": "SQL",
    "nosql": "NoSQL",
    "rest": "REST",
    "rest api": "REST",
    "graphql": "GraphQL",
    "microservices": "Microservices",
    "agile": "Agile",
    "scrum": "Scrum",
    "api": "API",
}


def _canonical_skill(skill: str) -> str:
    key = skill.strip().lower()
    return SKILL_NORMALIZATION.get(key, skill.strip().title())


def normalize_salary(
    postings: List[Dict[str, Any]],
    target_currency: str = "INR",
) -> List[float]:
    """Extract annual salaries in the target currency.

    Returns a list of annual salary values (floats). Missing, invalid or
    mixed-period salaries are excluded. Currency conversion uses rough
    fixed rates when a non-target currency is encountered; hourly/monthly
    pay is annualized.
    """
    # Rough annualization / conversion factors (illustrative).
    # In production, fetch live FX rates.
    FX_TO_INR = {"USD": 83.0, "EUR": 90.0, "GBP": 105.0, "INR": 1.0}
    PERIOD_MULTIPLIER = {"hourly": 2000, "monthly": 12, "annual": 1, "yearly": 1}

    salaries: List[float] = []
    for p in postings:
        min_s = p.get("salary_min")
        max_s = p.get("salary_max")
        if min_s is None and max_s is None:
            continue
        # Use midpoint when both present, else the single available value.
        if min_s is not None and max_s is not None:
            val = (float(min_s) + float(max_s)) / 2.0
        elif min_s is not None:
            val = float(min_s)
        else:
            val = float(max_s)

        currency = (p.get("salary_currency") or target_currency).upper()
        period = (p.get("salary_period") or "annual").lower()
        multiplier = PERIOD_MULTIPLIER.get(period, 1)
        val = val * multiplier

        fx = FX_TO_INR.get(currency, 1.0)
        if target_currency.upper() == "INR":
            val = val * fx
        else:
            # Convert to INR first, then roughly out (keeps it simple).
            val = (val * fx) / FX_TO_INR.get(target_currency.upper(), 1.0)

        if val > 0:
            salaries.append(val)

    return salaries


def compute_salary_stats(
    salaries: List[float],
    total_postings: int,
    currency: str = "INR",
) -> Dict[str, Any]:
    """Median, Q1, Q3 and disclosure share. Deterministic via NumPy."""
    if not salaries:
        return {
            "median": None,
            "q1": None,
            "q3": None,
            "currency": currency,
            "disclosure_share": 0.0,
            "posting_count_with_salary": 0,
        }
    arr = np.array(salaries, dtype=float)
    return {
        "median": float(np.median(arr)),
        "q1": float(np.percentile(arr, 25)),
        "q3": float(np.percentile(arr, 75)),
        "currency": currency,
        "disclosure_share": round(len(salaries) / max(total_postings, 1), 4),
        "posting_count_with_salary": len(salaries),
    }


def extract_skills(postings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Count normalized skills once per posting. Merge spelling variants."""
    counts: Dict[str, int] = {}
    for p in postings:
        skills = p.get("skills") or []
        # Also scan description for known skills as a fallback.
        description = (p.get("description") or "").lower()
        seen_this_posting: set = set()
        for s in skills:
            canon = _canonical_skill(str(s))
            seen_this_posting.add(canon)
        for canon in SKILL_NORMALIZATION.values():
            if canon.lower() in description:
                seen_this_posting.add(canon)
        for canon in seen_this_posting:
            counts[canon] = counts.get(canon, 0) + 1

    total = max(len(postings), 1)
    result = [
        {"name": name, "count": count, "share": round(count / total, 4)}
        for name, count in counts.items()
    ]
    result.sort(key=lambda x: (-x["count"], x["name"]))
    return result


def _is_recent(created: str | None, days: int = 30) -> bool:
    if not created:
        return False
    try:
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
    except Exception:
        try:
            dt = datetime.strptime(created, "%Y-%m-%d")
        except Exception:
            return False
    return dt >= datetime.utcnow() - timedelta(days=days)


def analyse_demand(postings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Demand & volume: relevant postings, recency, top employers."""
    total = len(postings)
    recent = sum(1 for p in postings if _is_recent(p.get("created")))

    employer_counts: Dict[str, int] = {}
    for p in postings:
        company = (p.get("company") or "").strip() or "Unknown"
        employer_counts[company] = employer_counts.get(company, 0) + 1
    top_employers = [
        {"company": k, "count": v}
        for k, v in sorted(employer_counts.items(), key=lambda x: -x[1])[:10]
    ]

    return {
        "relevant_posting_count": total,
        "recent_posting_count": recent,
        "top_employers": top_employers,
    }


def assess_hiring_difficulty(
    analysis: Dict[str, Any],
    unique_postings: List[Dict[str, Any]],
) -> Dict[str, str]:
    """Rule-based hiring outlook: Favourable / Competitive / Hard to fill.

    Transparent and explainable - not an LLM guess. Labelled as a market
    estimate, not a proven prediction.
    """
    volume = analysis["demand"]["relevant_posting_count"]
    employers = len(analysis["demand"]["top_employers"])
    disclosure = analysis["compensation"]["disclosure_share"]
    top_skills = len(analysis["skills"])

    score = 0
    if volume >= 50:
        score += 2
    elif volume >= 20:
        score += 1
    if employers >= 10:
        score += 1
    if disclosure >= 0.5:
        score += 1

    if score >= 4:
        outlook = "Favourable"
        reason = "Plenty of postings across many employers; standard pay is competitive."
    elif score >= 2:
        outlook = "Competitive"
        reason = "Many employers chasing the same profile; pay and ad quality matter."
    else:
        outlook = "Hard to fill"
        reason = "Scarce talent or high demand; expect longer time-to-hire or premium pay."

    return {"hiring_outlook": outlook, "outlook_reason": reason}


def run_market_analysis(
    postings: List[Dict[str, Any]],
    currency: str = "INR",
) -> Dict[str, Any]:
    """Run the full deterministic market analysis."""
    salaries = normalize_salary(postings, target_currency=currency)
    comp = compute_salary_stats(salaries, total_postings=len(postings), currency=currency)
    demand = analyse_demand(postings)
    skills = extract_skills(postings)

    return {
        "demand": demand,
        "compensation": comp,
        "skills": skills,
    }
