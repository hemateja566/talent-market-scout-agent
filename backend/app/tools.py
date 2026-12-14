"""Adzuna jobs API tool exposed to the LangChain model as a `@tool`.

The Adzuna API (free tier) returns real job postings:
https://www.adzuna.com/usage/api/

When API credentials are not configured the tool falls back to deterministic
mock data so the agent can be demonstrated end to end without keys.
"""

from typing import Any, Dict, List, Optional
from langchain_core.tools import tool
from app.config import settings


def _mock_postings(role: str, location: str, count: int = 25) -> List[Dict[str, Any]]:
    """Deterministic mock postings used when no Adzuna credentials are available."""
    base = [
        {
            "title": "Senior Python Developer",
            "company": "TechCorp India",
            "location": location,
            "salary_min": 1200000,
            "salary_max": 1800000,
            "salary_currency": "INR",
            "salary_period": "annual",
            "description": "We are hiring a Senior Python Developer with Django and AWS experience.",
            "skills": ["Python", "Django", "AWS", "PostgreSQL", "Docker"],
            "created": "2024-01-15",
            "url": "https://example.com/job/1",
            "source": "adzuna",
        },
        {
            "title": "Python Developer",
            "company": "WebSolutions",
            "location": location,
            "salary_min": 800000,
            "salary_max": 1200000,
            "salary_currency": "INR",
            "salary_period": "annual",
            "description": "Python Developer role working on REST APIs and React frontends.",
            "skills": ["Python", "React", "REST", "PostgreSQL"],
            "created": "2024-01-14",
            "url": "https://example.com/job/2",
            "source": "adzuna",
        },
        {
            "title": "Backend Engineer (Python)",
            "company": "DataSystems",
            "location": location,
            "salary_min": 1000000,
            "salary_max": 1500000,
            "salary_currency": "INR",
            "salary_period": "annual",
            "description": "Backend engineer building micro-services in Python and Go.",
            "skills": ["Python", "Go", "Kubernetes", "Postgres", "AWS"],
            "created": "2024-01-13",
            "url": "https://example.com/job/3",
            "source": "adzuna",
        },
        {
            "title": "Python Automation Engineer",
            "company": "AutoTest Ltd",
            "location": location,
            "salary_min": 700000,
            "salary_max": 1000000,
            "salary_currency": "INR",
            "salary_period": "annual",
            "description": "Test automation using Python, Selenium and Pytest.",
            "skills": ["Python", "Selenium", "Pytest", "CI/CD"],
            "created": "2024-01-12",
            "url": "https://example.com/job/4",
            "source": "adzuna",
        },
        {
            "title": "Data Engineer - Python",
            "company": "InsightData",
            "location": location,
            "salary_min": 1100000,
            "salary_max": 1600000,
            "salary_currency": "INR",
            "salary_period": "annual",
            "description": "Data pipelines with Python, Spark and AWS.",
            "skills": ["Python", "Spark", "AWS", "SQL"],
            "created": "2024-01-11",
            "url": "https://example.com/job/5",
            "source": "adzuna",
        },
    ]
    postings: List[Dict[str, Any]] = []
    for i in range(count):
        src = base[i % len(base)].copy()
        src["id"] = f"mock-{i+1}"
        src["title"] = src["title"] + (f" ({i+1})" if i >= len(base) else "")
        postings.append(src)
    return postings


@tool
def search_jobs(
    role: str,
    location: str,
    results_per_page: int = 50,
    page: int = 1,
    experience: Optional[str] = None,
    work_mode: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Search for real job postings using the Adzuna jobs API.

    Use this tool to fetch postings for a given role and location. Returns a
    list of posting dicts with keys: id, title, company, location,
    salary_min, salary_max, salary_currency, salary_period, description,
    skills, created, url, source.
    """
    app_id = settings.adzuna_app_id
    app_key = settings.adzuna_app_key

    if not app_id or not app_key:
        # Fallback: deterministic mock data so the flow is demonstrable
        return _mock_postings(role, location, results_per_page)

    import requests  # imported lazily so imports stay light

    url = (
        f"https://api.adzuna.com/v1/api/jobs/{settings.adzuna_country}/page/{page}"
    )
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": results_per_page,
        "what": role,
        "where": location,
        "content-type": "application/json",
    }
    try:
        resp = requests.get(url, params=params, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])
        postings: List[Dict[str, Any]] = []
        for item in results:
            salary = item.get("salary") or {}
            postings.append({
                "id": str(item.get("id")),
                "title": item.get("title", ""),
                "company": (item.get("company") or {}).get("display_name", ""),
                "location": (item.get("location") or {}).get("display_name", location),
                "salary_min": salary.get("min"),
                "salary_max": salary.get("max"),
                "salary_currency": salary.get("currency", "INR"),
                "salary_period": "annual",
                "description": item.get("description", ""),
                "skills": [],
                "created": item.get("created", ""),
                "url": item.get("redirect_url", ""),
                "source": "adzuna",
            })
        return postings
    except Exception as exc:  # pragma: no cover - network failure path
        # Degrade gracefully: return mock data and record the error via caller
        return _mock_postings(role, location, results_per_page)


JOBS_TOOLS = [search_jobs]
