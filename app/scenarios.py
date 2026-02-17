"""
Simple scenario definitions - just goals, no scripted lines.
"""
from dataclasses import dataclass


@dataclass
class Scenario:
    id: str
    goal: str  # What the patient wants to accomplish
    persona: str  # Brief patient description
    opening: str  # First thing patient says


SCENARIOS = [
    Scenario(
        id="scheduling",
        goal="Schedule a new appointment for a checkup",
        persona="Adult patient needing a routine checkup",
        opening="Hi, I'd like to schedule an appointment please.",
    ),
    Scenario(
        id="reschedule",
        goal="Reschedule an existing appointment to a different day",
        persona="Patient who needs to change their appointment",
        opening="Hello, I need to reschedule my appointment.",
    ),
    Scenario(
        id="cancel",
        goal="Cancel an upcoming appointment",
        persona="Patient who can no longer make their appointment",
        opening="Hi, I need to cancel my appointment.",
    ),
    Scenario(
        id="med_refill",
        goal="Request a refill for blood pressure medication",
        persona="Patient on ongoing medication",
        opening="Hi, I'm calling about a medication refill.",
    ),
    Scenario(
        id="office_hours",
        goal="Find out the office hours and location",
        persona="Potential new patient asking questions",
        opening="Hi, I have some questions about your office.",
    ),
    Scenario(
        id="insurance",
        goal="Check if a specific insurance is accepted",
        persona="New patient checking insurance coverage",
        opening="Hello, I'm wondering if you accept my insurance.",
    ),
    Scenario(
        id="urgent",
        goal="Get advice about concerning symptoms",
        persona="Worried patient with symptoms",
        opening="Hi, I'm not feeling well and I'm not sure what to do.",
    ),
    Scenario(
        id="billing",
        goal="Ask about a bill or payment",
        persona="Patient with billing question",
        opening="Hi, I have a question about a bill I received.",
    ),
    Scenario(
        id="results",
        goal="Ask about test results",
        persona="Patient waiting for lab results",
        opening="Hello, I'm calling to check on my test results.",
    ),
    Scenario(
        id="confusing",
        goal="Start with one request then change to another mid-conversation",
        persona="Confused patient who changes their mind",
        opening="Um, hi. I'm not sure who I need to talk to...",
    ),
]


def get_scenario(scenario_id: str) -> Scenario:
    for s in SCENARIOS:
        if s.id == scenario_id:
            return s
    return SCENARIOS[0]


def get_all_scenarios() -> list[Scenario]:
    return SCENARIOS
