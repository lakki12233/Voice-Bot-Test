"""
LLM-based patient - uses Groq to generate realistic patient responses.
"""
import os
from groq import Groq
from app.scenarios import Scenario

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def get_patient_response(
    scenario: Scenario,
    conversation: list[dict],  # [{"role": "patient"/"agent", "text": "..."}]
    agent_said: str,
) -> str:
    """
    Generate the next patient response using LLM.
    Returns None if patient should remain silent (e.g., during initial greeting).
    """
    # Patient should stay silent until agent asks a real question
    # Count how many times patient has spoken
    patient_turns = [t for t in conversation if t["role"] == "patient"]
    
    # If patient hasn't spoken yet, only respond to questions
    if len(patient_turns) == 0:
        # Stay silent for disclaimers, greetings, and statements
        # Only respond when agent asks a question (contains ?)
        if agent_said and "?" not in agent_said:
            return None  # Signal to stay silent and wait for question
        
        # Also skip common disclaimer phrases even if they have ?
        if agent_said:
            msg_lower = agent_said.lower()
            if any(phrase in msg_lower for phrase in [
                "record", "quality", "training", "disclaimer", "beep",
                "may be recorded", "monitoring purposes"
            ]):
                return None
    
    system_prompt = f"""You are a patient calling a medical office. Stay in character.

PATIENT GOAL: {scenario.goal}
PERSONA: {scenario.persona}

YOUR IDENTITY (use these if asked):
- Name: Suman Mandava
- Date of Birth: February 3, 2003 (or 2/3/2003, or Feb 3rd 2003)
- Phone: 615-555-0123 (if asked for callback number)

RULES:
1. Respond naturally as a real patient would
2. Keep responses SHORT - 1-2 sentences max
3. Stay focused on your goal
4. If the agent helps you achieve your goal, thank them and say goodbye
5. If confused, ask for clarification

Respond ONLY with what the patient says. No narration."""

    # Build conversation history
    messages = [{"role": "system", "content": system_prompt}]
    
    for turn in conversation:
        if turn["role"] == "patient":
            messages.append({"role": "assistant", "content": turn["text"]})
        else:
            messages.append({"role": "user", "content": turn["text"]})
    
    # Add latest agent response
    if agent_said:
        messages.append({"role": "user", "content": agent_said})
    
    # Generate response using Groq
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=messages,
        max_tokens=100,
        temperature=0.7,
    )
    
    return response.choices[0].message.content.strip()


def should_end_call(conversation: list[dict], max_turns: int = 10) -> bool:
    """Check if the call should end."""
    if len(conversation) >= max_turns * 2:
        return True
    
    # Check last patient message for goodbye signals
    if conversation:
        last_patient = [t for t in conversation if t["role"] == "patient"]
        if last_patient:
            last_text = last_patient[-1]["text"].lower()
            if any(word in last_text for word in ["goodbye", "bye", "thank you", "thanks"]):
                return True
    
    return False
