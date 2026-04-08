"""
Grant Genius - Proposal Generation Engine
Generates grant proposals aligned with funding agency priorities.
"""

import json
import os
import re
from datetime import datetime
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# Load agency data
# ---------------------------------------------------------------------------
_AGENCY_FILE = os.path.join(os.path.dirname(__file__), "agencies.json")

with open(_AGENCY_FILE, "r", encoding="utf-8") as _f:
    _AGENCY_DATA: List[Dict] = json.load(_f)["agencies"]

AGENCIES: Dict[str, Dict] = {a["id"]: a for a in _AGENCY_DATA}


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _score_alignment(text: str, keywords: List[str]) -> int:
    """Return a rough keyword-alignment score (0-100)."""
    text_lower = text.lower()
    matched = sum(1 for kw in keywords if kw.lower() in text_lower)
    return min(100, int((matched / max(len(keywords), 1)) * 100))


def _highlight_alignment(text: str, keywords: List[str]) -> List[str]:
    """Return list of keywords found in the text."""
    text_lower = text.lower()
    return [kw for kw in keywords if kw.lower() in text_lower]


def _format_list(items: List[str], indent: int = 0) -> str:
    prefix = " " * indent
    return "\n".join(f"{prefix}• {item}" for item in items)


# ---------------------------------------------------------------------------
# Section generators — each returns a (title, body) tuple
# ---------------------------------------------------------------------------

def _gen_executive_summary(data: Dict, agency: Dict) -> str:
    org = data.get("organization", "the applicant organization")
    pi = data.get("pi_name", "the Principal Investigator")
    title = data.get("project_title", "the proposed project")
    duration = data.get("duration", "36")
    amount = data.get("budget_total", "500,000")
    desc = data.get("project_description", "")

    tone_phrases = {
        "academic": "This proposal presents a rigorous investigation into",
        "clinical": "This proposal outlines a comprehensive research initiative to address",
        "technical": "This proposal presents a technically innovative approach to",
        "bold": "This proposal presents a revolutionary breakthrough strategy for",
        "community-focused": "This proposal outlines a community-driven initiative to address",
        "impact-driven": "This proposal presents a high-impact, scalable solution to address",
    }
    opener = tone_phrases.get(agency.get("tone", "academic"),
                              "This proposal presents an initiative to address")

    emphasis = agency.get("proposal_emphasis", {})
    emphasis_keys = list(emphasis.keys())
    primary_emphasis = emphasis.get(emphasis_keys[0], "") if emphasis_keys else ""

    aligned_kws = _highlight_alignment(desc, agency["keywords"])
    alignment_note = ""
    if aligned_kws:
        alignment_note = (f" This project is particularly well-aligned with {agency['name']}'s "
                          f"focus on {', '.join(aligned_kws[:3])}.")

    return f"""{opener} {title}.

{org}, under the leadership of {pi}, respectfully requests ${amount} over {duration} months
to conduct this critical work. {primary_emphasis}.{alignment_note}

This project directly addresses the following {agency['name']} priority areas:
{_format_list(agency['priorities'][:3])}

The expected outcomes include transformative contributions to the field and measurable
benefits for the communities and stakeholders served."""


def _gen_problem_statement(data: Dict, agency: Dict) -> str:
    problem = data.get("problem_statement", "")
    if not problem:
        problem = f"There exists a critical gap in {data.get('research_area', 'the target field')} that, if unaddressed, will continue to have negative consequences for key stakeholders."

    priority_context = "\n".join(
        f"• {p}" for p in agency["priorities"][:4]
    )

    return f"""{problem}

This challenge aligns directly with {agency['name']}'s stated priorities:
{priority_context}

Existing approaches have proven insufficient because they fail to account for the
interdependent factors that this project specifically targets. The gap represents
both a scientific opportunity and a pressing societal need that {agency['name']} is
uniquely positioned to help address."""


def _gen_objectives(data: Dict, agency: Dict) -> str:
    raw_objectives = data.get("objectives", "")
    obj_list = [o.strip() for o in raw_objectives.split("\n") if o.strip()]

    if not obj_list:
        obj_list = [
            f"Objective 1: Establish the theoretical and empirical foundations for {data.get('project_title', 'this project')}",
            "Objective 2: Develop and validate innovative methods and tools",
            "Objective 3: Disseminate findings and translate outcomes into practice",
        ]

    emphasis = agency.get("proposal_emphasis", {})
    emphasis_text = " and ".join(emphasis.keys()) if emphasis else "core deliverables"

    formatted = "\n".join(
        f"  {i+1}. {obj}" for i, obj in enumerate(obj_list)
    )

    return f"""The specific aims of this project are:

{formatted}

Each objective is designed to advance {emphasis_text}, ensuring rigorous alignment
with {agency['name']}'s mission to {agency['description'].lower()}

Collectively, these objectives will produce evidence, tools, and capacity that extend
well beyond the grant period."""


def _gen_methodology(data: Dict, agency: Dict) -> str:
    approach = data.get("methodology", "")
    if not approach:
        approach = "a mixed-methods approach combining quantitative data analysis with qualitative case studies"

    duration = int(data.get("duration", "36") or 36)
    phases = []
    phase_size = max(1, duration // 3)

    phases.append(
        f"Phase 1 (Months 1–{phase_size}): Foundation & Setup\n"
        "   • Establish project infrastructure and team coordination\n"
        "   • Conduct baseline assessments and literature synthesis\n"
        "   • Finalize protocols and obtain necessary approvals"
    )
    phases.append(
        f"Phase 2 (Months {phase_size+1}–{phase_size*2}): Implementation & Data Collection\n"
        "   • Execute core research activities per approved protocols\n"
        "   • Collect, manage, and analyze primary data\n"
        "   • Conduct mid-project evaluation and adjust as needed"
    )
    phases.append(
        f"Phase 3 (Months {phase_size*2+1}–{duration}): Analysis, Translation & Dissemination\n"
        "   • Complete comprehensive data analysis and interpretation\n"
        "   • Develop and refine deliverables and products\n"
        "   • Disseminate findings through publications, conferences, and stakeholder briefings"
    )

    agency_method_note = ""
    emp = agency.get("proposal_emphasis", {})
    if "methodology" in emp:
        agency_method_note = f"\n\n{emp['methodology']}."
    elif "approach" in emp:
        agency_method_note = f"\n\n{emp['approach']}."
    elif "technical_merit" in emp:
        agency_method_note = f"\n\n{emp['technical_merit']}."

    return f"""This project employs {approach}.

Project Timeline:
{chr(10).join(phases)}{agency_method_note}

Potential challenges have been anticipated, and contingency plans are in place to
ensure project continuity and milestone achievement."""


def _gen_team(data: Dict, agency: Dict) -> str:
    pi = data.get("pi_name", "Principal Investigator")
    org = data.get("organization", "the applicant organization")
    collaborators = data.get("collaborators", "")

    collab_section = ""
    if collaborators:
        collab_section = f"""
Partner Organizations & Collaborators:
{_format_list([c.strip() for c in collaborators.split(',') if c.strip()], indent=2)}
"""

    team_emphasis = agency.get("proposal_emphasis", {}).get("team", "")
    team_note = f"\n{team_emphasis}." if team_emphasis else ""

    return f"""{pi} ({org}) will serve as Principal Investigator, providing overall
scientific leadership and administrative oversight for this project.{team_note}

The project team brings together complementary expertise spanning research design,
data science, stakeholder engagement, and translational application — precisely the
interdisciplinary strengths required to execute this proposal successfully.
{collab_section}
Team members have a strong track record of productive collaboration, with prior joint
publications and funded projects demonstrating the partnership's capacity to deliver."""


def _gen_impact(data: Dict, agency: Dict) -> str:
    impact = data.get("expected_impact", "")
    if not impact:
        impact = (f"This project will produce significant advances in "
                  f"{data.get('research_area', 'the target field')} with lasting "
                  f"societal benefits.")

    priorities_addressed = "\n".join(
        f"  ✓ {p}" for p in agency["priorities"]
    )

    score = _score_alignment(
        str(data.get("project_description", "")) + " " + str(data.get("expected_impact", "")),
        agency["keywords"]
    )

    return f"""{impact}

Alignment with {agency['name']} Strategic Priorities (Alignment Score: {score}/100):
{priorities_addressed}

Short-Term Outcomes (Years 1–2):
  • Peer-reviewed publications in high-impact journals
  • Presentations at national and international conferences
  • Open-access datasets and tools released to the community

Long-Term Outcomes (Years 3–5+):
  • Policy adoption and practice change informed by findings
  • Follow-on funding and self-sustaining research programs
  • Trained workforce pipeline contributing to the field
  • Measurable improvement in outcomes for target populations"""


def _gen_budget_narrative(data: Dict, agency: Dict) -> str:
    total = data.get("budget_total", "500,000")
    duration = data.get("duration", "36")
    org = data.get("organization", "the applicant organization")

    try:
        total_float = float(str(total).replace(",", ""))
        personnel_pct = 0.55
        indirect_pct = 0.15
        supplies_pct = 0.10
        travel_pct = 0.08
        other_pct = 0.12

        personnel = f"{total_float * personnel_pct:,.0f}"
        indirect = f"{total_float * indirect_pct:,.0f}"
        supplies = f"{total_float * supplies_pct:,.0f}"
        travel = f"{total_float * travel_pct:,.0f}"
        other = f"{total_float * other_pct:,.0f}"
    except (ValueError, TypeError):
        personnel = indirect = supplies = travel = other = "see detailed budget"

    return f"""Total Budget Request: ${total} over {duration} months

Budget Summary:
  • Personnel (55%): ${personnel}
    Salaries and fringe benefits for PI, Co-I, graduate students, and research staff
  • Indirect Costs (15%): ${indirect}
    Facilities and administrative costs at {org}'s negotiated rate
  • Supplies & Materials (10%): ${supplies}
    Research consumables, lab materials, software licenses
  • Travel (8%): ${travel}
    Domestic and international conference travel, site visits, team meetings
  • Other Direct Costs (12%): ${other}
    Subcontracts, consultants, participant incentives, publication fees

All costs are necessary, reasonable, and allocable to the proposed project. The
budget has been carefully constructed to maximize research output while maintaining
responsible stewardship of {agency['name']} funds."""


def _gen_data_management(data: Dict, agency: Dict) -> str:
    return f"""Data Management and Sharing Plan

All data generated under this award will be managed in accordance with {agency['name']}'s
data management requirements and FAIR data principles (Findable, Accessible, Interoperable, Reusable).

Data Types and Collection:
  • Quantitative research data stored in secure, encrypted repositories
  • Qualitative data (interviews, focus groups) de-identified and securely stored
  • All instruments and protocols documented and version-controlled

Storage and Security:
  • Primary storage on institutional servers with automated backups
  • Sensitive data encrypted with AES-256 and access controlled via role-based permissions
  • Data retention for minimum 10 years post-project per federal requirements

Sharing and Access:
  • Aggregated, de-identified datasets deposited in publicly accessible repositories
  • Analysis code released open-source under MIT license via GitHub
  • Publications submitted to open-access or pre-print servers within 12 months"""


# ---------------------------------------------------------------------------
# Main proposal generator
# ---------------------------------------------------------------------------

SECTION_GENERATORS = {
    "Executive Summary":      _gen_executive_summary,
    "Project Summary":        _gen_executive_summary,
    "Vision Statement":       _gen_executive_summary,
    "Impact Statement":       _gen_impact,
    "Problem Statement":      _gen_problem_statement,
    "Community Need Statement": _gen_problem_statement,
    "Specific Aims":          _gen_objectives,
    "Objectives":             _gen_objectives,
    "Methodology":            _gen_methodology,
    "Technical Approach":     _gen_methodology,
    "Research Strategy":      _gen_methodology,
    "Approach":               _gen_methodology,
    "Team Qualifications":    _gen_team,
    "Team Biography":         _gen_team,
    "Expected Impact":        _gen_impact,
    "Broader Impacts":        _gen_impact,
    "Budget Justification":   _gen_budget_narrative,
    "Budget Narrative":       _gen_budget_narrative,
    "Budget":                 _gen_budget_narrative,
    "Data Management Plan":   _gen_data_management,
}

# Sections always appended at the end for completeness
FALLBACK_SECTION = lambda title, data, agency: (
    f"[This section covers: {title}]\n\n"
    f"This section will be elaborated in accordance with {agency['name']} guidelines "
    f"and the specific requirements of the funding opportunity announcement."
)


def generate_proposal(form_data: Dict) -> Dict:
    agency_id = form_data.get("agency_id", "nsf")
    agency = AGENCIES.get(agency_id)
    if not agency:
        raise ValueError(f"Unknown agency: {agency_id}")

    sections_required = agency.get("sections_required", [
        "Executive Summary", "Problem Statement", "Objectives",
        "Methodology", "Expected Impact", "Budget"
    ])

    if "Data Management Plan" not in sections_required:
        sections_required = sections_required + ["Data Management Plan"]

    generated_sections = []
    for section_title in sections_required:
        gen_fn = SECTION_GENERATORS.get(section_title)
        if gen_fn:
            body = gen_fn(form_data, agency)
        else:
            body = FALLBACK_SECTION(section_title, form_data, agency)

        generated_sections.append({
            "title": section_title,
            "body": body,
        })

    full_text = " ".join([
        str(form_data.get("project_description", "")),
        str(form_data.get("problem_statement", "")),
        str(form_data.get("expected_impact", "")),
        str(form_data.get("objectives", "")),
    ])
    alignment_score = _score_alignment(full_text, agency["keywords"])
    matched_keywords = _highlight_alignment(full_text, agency["keywords"])

    alignment_tips = []
    missing_kws = [kw for kw in agency["keywords"] if kw not in matched_keywords]
    if missing_kws:
        alignment_tips.append(
            f"Consider incorporating these agency priority keywords: {', '.join(missing_kws[:4])}"
        )
    if alignment_score < 30:
        alignment_tips.append(
            f"Low alignment detected. Review {agency['name']}'s priorities and revise your project description."
        )
    elif alignment_score < 60:
        alignment_tips.append(
            "Moderate alignment. Strengthening the connection to agency priorities will improve your chances."
        )
    else:
        alignment_tips.append(
            "Strong alignment with agency priorities. Your proposal is well-positioned."
        )

    return {
        "title": form_data.get("project_title", "Untitled Proposal"),
        "agency": {
            "id": agency["id"],
            "name": agency["name"],
            "logo": agency["logo"],
            "color": agency["color"],
        },
        "pi_name": form_data.get("pi_name", ""),
        "organization": form_data.get("organization", ""),
        "sections": generated_sections,
        "alignment_score": alignment_score,
        "matched_keywords": matched_keywords,
        "alignment_tips": alignment_tips,
        "generated_at": datetime.now().isoformat(),
        "max_pages": agency.get("max_pages", 15),
    }


def get_all_agencies() -> List[Dict]:
    """Return a list of all agencies with their basic info."""
    return [
        {
            "id": a["id"],
            "name": a["name"],
            "logo": a["logo"],
            "description": a["description"],
            "budget": a["budget"],
            "focus_areas": a["focus_areas"],
            "priorities": a["priorities"],
            "color": a["color"],
        }
        for a in _AGENCY_DATA
    ]
