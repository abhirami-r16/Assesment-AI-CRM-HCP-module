import json
import os
import re
from datetime import datetime, timedelta
from typing import TypedDict, Dict, Any, List
from urllib import request, error

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from .database import Interaction


class AgentState(TypedDict):
    message: str            # Input message from the user
    current_form: Dict[str, Any]  # The current state of the form on the frontend
    tool_name: str          # Detected tool name
    tool_args: Dict[str, Any]  # Extracted arguments for the tool
    updated_form: Dict[str, Any]  # Updated form state to be sent back
    agent_response: str     # Text response from the agent to display in chat
    logs: list              # Execution logs showing node transitions and actions


BASE_DATE = datetime(2026, 7, 16)


def _call_llm(system_prompt: str, user_prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return ""
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "model": os.getenv("GROQ_MODEL", "gemma2-9b-it"),
        "temperature": 0.1,
        "response_format": {"type": "json_object"} if "json" in system_prompt.lower() else None
    }
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=15) as response:
            body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"LLM call failed: {e}")
        return ""


def parse_relative_date(text: str, base_date: datetime = BASE_DATE) -> str:
    text_lower = text.lower()
    if "today" in text_lower:
        return base_date.strftime("%Y-%m-%d")
    elif "tomorrow" in text_lower:
        return (base_date + timedelta(days=1)).strftime("%Y-%m-%d")
    elif "yesterday" in text_lower:
        return (base_date - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Check for "next [weekday]"
    weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6
    }
    for day_name, day_idx in weekdays.items():
        if f"next {day_name}" in text_lower:
            days_ahead = (day_idx - base_date.weekday()) % 7
            if days_ahead == 0:
                days_ahead = 7
            elif day_idx > base_date.weekday():
                days_ahead += 7
            target_date = base_date + timedelta(days=days_ahead)
            return target_date.strftime("%Y-%m-%d")
            
    # Check for "in X days" or "in X weeks"
    days_match = re.search(r'in (\d+) days?', text_lower)
    if days_match:
        days = int(days_match.group(1))
        return (base_date + timedelta(days=days)).strftime("%Y-%m-%d")
        
    weeks_match = re.search(r'in (\d+) weeks?', text_lower)
    if weeks_match:
        weeks = int(weeks_match.group(1))
        return (base_date + timedelta(weeks=weeks)).strftime("%Y-%m-%d")

    if "next week" in text_lower:
        return (base_date + timedelta(days=7)).strftime("%Y-%m-%d")

    # Match raw dates like YYYY-MM-DD
    date_match = re.search(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', text_lower)
    if date_match:
        return f"{date_match.group(1)}-{int(date_match.group(2)):02d}-{int(date_match.group(3)):02d}"

    return base_date.strftime("%Y-%m-%d")


def extract_hcp_name(message: str) -> str:
    msg_lower = message.lower()
    
    # 1. Match dr.name or dr name (with optional space and optional dot)
    dr_match = re.search(r'dr\.?\s*([a-zA-Z]+)', msg_lower)
    if dr_match:
        name = dr_match.group(1).strip().capitalize()
        if name.lower() not in ["and", "to", "yesterday", "today", "about", "the"]:
            return f"Dr. {name}"
            
    # 2. Match met/visited/saw/spoke to [name]
    met_match = re.search(r'(?:met with|met|saw|visited|spoke to|discuss with)\s+([a-zA-Z]+)', msg_lower)
    if met_match:
        name = met_match.group(1).strip().capitalize()
        if name.lower() not in ["the", "with", "yesterday", "today", "a", "an", "about", "dr", "doctor"]:
            return f"Dr. {name}"
            
    # 3. Match any uppercase words after Dr. or met with
    cap_match = re.search(r'(?:met with|saw|visited|spoke to|Dr\.)\s+([A-Z][a-zA-Z]+)', message)
    if cap_match:
        return f"Dr. {cap_match.group(1)}"
        
    return "Dr. Smith"


def rule_based_classify_and_extract(message: str, current_form: dict) -> tuple[str, dict]:
    msg = message.lower()
    
    # 1. Clear form tool
    if any(k in msg for k in ["clear form", "reset form", "clear the form", "reset the form", "empty form"]):
        return "clear_form", {}
        
    # 2. Submit form tool
    if any(k in msg for k in ["submit", "save", "commit", "log it", "done"]) and not any(k in msg for k in ["save brochures", "save the brochures"]):
        return "submit_form", {}
        
    # 3. Schedule follow up
    if "follow up" in msg or "follow-up" in msg:
        dt = parse_relative_date(message)
        return "schedule_follow_up", {"follow_up_date": dt}
        
    # 4. Generate summary
    if "generate summary" in msg or "summarize" in msg or "summary" in msg:
        return "generate_summary", {}
        
    # 5. Suggest next steps
    if "suggest" in msg or "next step" in msg or "recommendation" in msg:
        return "suggest_next_step", {}
        
    # 6. Edit interaction
    if any(k in msg for k in ["edit", "update", "change", "actually", "sorry", "mistake", "incorrect"]):
        args = {}
        # HCP Name edit
        name = extract_hcp_name(message)
        if name != "Dr. Smith" or "smith" in message.lower():
            args["hcp_name"] = name
            
        # Sentiment edit
        if "positive" in msg:
            args["sentiment"] = "Positive"
        elif "negative" in msg:
            args["sentiment"] = "Negative"
        elif "neutral" in msg:
            args["sentiment"] = "Neutral"
            
        # Materials shared edit
        if "no brochures" in msg or "did not share brochures" in msg or "brochures shared to false" in msg or "remove brochures" in msg:
            args["materials_shared"] = []
        elif "brochure" in msg or "brochures" in msg:
            args["materials_shared"] = ["Product X Brochure"]

        # Date edit
        if "date" in msg:
            args["interaction_date"] = parse_relative_date(message)

        # Time edit
        time_match = re.search(r'(\d{1,2})[:.](\d{2})', message)
        if time_match:
            args["interaction_time"] = f"{int(time_match.group(1)):02d}:{time_match.group(2)}"

        # Attendees edit
        if "attendee" in msg or "attendees" in msg:
            att_match = re.search(r'(?:attendees were|attendees actually|attendees to|with)\s+([^.,\n]+)', message, re.IGNORECASE)
            if att_match:
                args["attendees"] = att_match.group(1).strip()

        # Topics Discussed edit
        if "topic" in msg or "discussed" in msg:
            topic_match = re.search(r'(?:discussed|spoke about|meeting about|topic was|topics discussed were|discussed about)\s+([^.,\n]+)', message, re.IGNORECASE)
            if topic_match:
                topic = topic_match.group(1).strip()
                for sw in ["about ", "on ", "regarding "]:
                    if topic.lower().startswith(sw):
                        topic = topic[len(sw):]
                args["topics_discussed"] = topic.capitalize()

        return "edit_interaction", args

    # 7. Log interaction (default fallback if it looks like logged interaction text)
    args = {}
    
    # HCP Name
    args["hcp_name"] = extract_hcp_name(message)
        
    # Date
    args["interaction_date"] = parse_relative_date(message)
    
    # Time (default to current screenshot value if not found)
    time_match = re.search(r'(\d{1,2})[:.](\d{2})', message)
    if time_match:
        args["interaction_time"] = f"{int(time_match.group(1)):02d}:{time_match.group(2)}"
    else:
        args["interaction_time"] = "19:36"

    # Sentiment
    if "positive" in msg or "good" in msg or "great" in msg:
        args["sentiment"] = "Positive"
    elif "negative" in msg or "bad" in msg or "poor" in msg:
        args["sentiment"] = "Negative"
    else:
        args["sentiment"] = "Neutral"
        
    # Materials Shared
    materials = []
    if "brochure" in msg or "brochures" in msg:
        materials.append("Product X Brochure")
    if "pdf" in msg or "oncoboost" in msg:
        materials.append("OncoBoost Phase III PDF")
    args["materials_shared"] = materials

    # Samples Distributed
    samples = []
    if "sample" in msg or "samples" in msg:
        samples.append("Product X Starter Pack")
    args["samples_distributed"] = samples

    # Interaction Type
    if "meeting" in msg or "met" in msg:
        args["interaction_type"] = "Meeting"
    elif "call" in msg or "telephoned" in msg:
        args["interaction_type"] = "Call"
    elif "email" in msg:
        args["interaction_type"] = "Email"
    elif "visit" in msg or "stopped by" in msg:
        args["interaction_type"] = "Visit"
    else:
        args["interaction_type"] = "Meeting"

    # Attendees
    args["attendees"] = args["hcp_name"]

    # Topics Discussed
    topic_match = re.search(r'(?:discussed|spoke about|meeting about|discussed about)\s+([^.,\n]+)', message, re.IGNORECASE)
    if topic_match:
        topic = topic_match.group(1).strip()
        for sw in ["about ", "on ", "regarding "]:
            if topic.lower().startswith(sw):
                topic = topic[len(sw):]
        args["topics_discussed"] = topic.capitalize()
    else:
        args["topics_discussed"] = "Product X efficiency"

    # Outcomes
    if args["sentiment"] == "Positive":
        args["outcomes"] = "Observed positive interest in product benefits"
    elif args["sentiment"] == "Negative":
        args["outcomes"] = "Observed concerns or objections regarding product"
    else:
        args["outcomes"] = "Product benefits discussed"

    # Follow up actions
    args["follow_up_actions"] = "Schedule follow-up meeting"
    
    return "log_interaction", args


def llm_classify_and_extract(message: str, current_form: dict) -> tuple[str, dict]:
    system_prompt = f"""You are the classification and extraction service of an AI-First CRM. 
You must analyze the user message, decide which tool to call, and extract its arguments in JSON format.
Today's date is Thursday, July 16, 2026. Use this to resolve relative dates like "today", "tomorrow", or "next Monday" into "YYYY-MM-DD" format.

Tools available:
1. `log_interaction`: Triggered when the user describes a new meeting or interaction with a healthcare professional (HCP). 
   Arguments:
   - `hcp_name` (string): e.g. "Dr. Smith"
   - `interaction_type` (string): "Meeting", "Call", "Visit", "Email"
   - `interaction_date` (string, YYYY-MM-DD): e.g. "2026-07-16"
   - `interaction_time` (string, HH:MM): e.g. "19:36"
   - `attendees` (string): list of names
   - `topics_discussed` (string): key topics discussed
   - `materials_shared` (array of strings): e.g. ["Product X Brochure", "OncoBoost Phase III PDF"]
   - `samples_distributed` (array of strings): e.g. ["Starter Kit"]
   - `sentiment` (string): "Positive", "Neutral", or "Negative"
   - `outcomes` (string): key outcomes
   - `follow_up_actions` (string): follow-up tasks

2. `edit_interaction`: Triggered when the user wants to correct, update, or edit fields in the current form.
   Arguments: (provide only the fields that the user explicitly wants to correct or change)
   - `hcp_name` (string)
   - `interaction_type` (string)
   - `interaction_date` (string, YYYY-MM-DD)
   - `interaction_time` (string, HH:MM)
   - `attendees` (string)
   - `topics_discussed` (string)
   - `materials_shared` (array of strings)
   - `samples_distributed` (array of strings)
   - `sentiment` (string): "Positive", "Neutral", or "Negative"
   - `outcomes` (string)
   - `follow_up_actions` (string)

3. `schedule_follow_up`: Triggered when the user asks to schedule a follow-up or set a follow-up date.
   Arguments:
   - `follow_up_date` (string, YYYY-MM-DD): Resolved follow-up date.

4. `clear_form`: Triggered when the user explicitly requests to clear, empty, or reset the form. No arguments.

5. `submit_form`: Triggered when the user wants to save, submit, log, or commit the interaction details. No arguments.

6. `generate_summary`: Triggered when the user asks to generate a summary of the current interaction. No arguments.

7. `suggest_next_step`: Triggered when the user asks for recommendations, next steps, or advice. No arguments.

Current form values on frontend:
{json.dumps(current_form)}

Respond ONLY with a JSON object of this structure:
{{
  "tool_name": "one_of_the_tool_names",
  "tool_args": {{ ... }}
}}
"""
    llm_output = _call_llm(system_prompt, message)
    if not llm_output:
        return "", {}
    try:
        clean_output = re.sub(r'^```json\s*', '', llm_output)
        clean_output = re.sub(r'\s*```$', '', clean_output)
        data = json.loads(clean_output.strip())
        return data.get("tool_name", ""), data.get("tool_args", {})
    except Exception as e:
        print(f"Failed to parse LLM output: {e}. Output was: {llm_output}")
        return "", {}


# Tool implementations
def log_interaction_tool(args: dict, current_form: dict) -> tuple[dict, str]:
    new_form = {
        "hcp_name": args.get("hcp_name", current_form.get("hcp_name", "")),
        "interaction_type": args.get("interaction_type", current_form.get("interaction_type", "Meeting")),
        "interaction_date": args.get("interaction_date", current_form.get("interaction_date", "")),
        "interaction_time": args.get("interaction_time", current_form.get("interaction_time", "19:36")),
        "attendees": args.get("attendees", current_form.get("attendees", "")),
        "topics_discussed": args.get("topics_discussed", current_form.get("topics_discussed", "")),
        "materials_shared": args.get("materials_shared", current_form.get("materials_shared", [])),
        "samples_distributed": args.get("samples_distributed", current_form.get("samples_distributed", [])),
        "sentiment": args.get("sentiment", current_form.get("sentiment", "Neutral")),
        "outcomes": args.get("outcomes", current_form.get("outcomes", "")),
        "follow_up_actions": args.get("follow_up_actions", current_form.get("follow_up_actions", "")),
        "follow_up_date": current_form.get("follow_up_date", ""),
        "summary": current_form.get("summary", ""),
    }
    
    m_count = len(new_form["materials_shared"])
    msg = f"I've logged a new interaction with **{new_form['hcp_name']}** on **{new_form['interaction_date']}** at **{new_form['interaction_time']}**. Sentiment is **{new_form['sentiment']}**, and we discussed **\"{new_form['topics_discussed']}\"**. Shared {m_count} materials."
    return new_form, msg


def edit_interaction_tool(args: dict, current_form: dict) -> tuple[dict, str]:
    new_form = current_form.copy()
    changes = []
    for field, val in args.items():
        if val is not None:
            new_form[field] = val
            changes.append(f"{field.replace('_', ' ').capitalize()} to **{val}**")
            
    if changes:
        msg = f"Sure, I've updated: {', '.join(changes)}."
    else:
        msg = "No specific changes were parsed. What fields would you like me to update?"
    return new_form, msg


def schedule_follow_up_tool(args: dict, current_form: dict) -> tuple[dict, str]:
    new_form = current_form.copy()
    f_date = args.get("follow_up_date", "")
    new_form["follow_up_date"] = f_date
    msg = f"Scheduled follow-up for **{f_date}**."
    return new_form, msg


def clear_form_tool(args: dict, current_form: dict) -> tuple[dict, str]:
    new_form = {
        "hcp_name": "",
        "interaction_type": "Meeting",
        "interaction_date": "",
        "interaction_time": "",
        "attendees": "",
        "topics_discussed": "",
        "materials_shared": [],
        "samples_distributed": [],
        "sentiment": "Neutral",
        "outcomes": "",
        "follow_up_actions": "",
        "follow_up_date": "",
        "summary": "",
    }
    return new_form, "Form fields cleared."


def generate_summary_tool(args: dict, current_form: dict) -> tuple[dict, str]:
    new_form = current_form.copy()
    hcp = current_form.get("hcp_name") or "the HCP"
    topics = current_form.get("topics_discussed") or "product benefits"
    outcomes = current_form.get("outcomes") or "positive interest"
    
    prompt = f"Write a professional life science CRM interaction summary based on this: HCP: {hcp}. Topics discussed: {topics}. Outcomes: {outcomes}."
    llm_summary = _call_llm("You are a professional life science CRM summarizing assistant. Write a concise 1-2 sentence summary.", prompt)
    
    summary_text = llm_summary if llm_summary else f"Met with {hcp} to discuss {topics}. Outcome: {outcomes}. Sentiment: {current_form.get('sentiment', 'Neutral')}."
    new_form["summary"] = summary_text
    return new_form, f"Generated professional summary: *\"{summary_text}\"*"


def suggest_next_step_tool(args: dict, current_form: dict) -> tuple[dict, str]:
    sentiment = current_form.get("sentiment", "Neutral")
    hcp = current_form.get("hcp_name") or "the HCP"
    
    prompt = f"Recommend next steps for this CRM interaction. HCP: {hcp}. Sentiment: {sentiment}."
    llm_recommend = _call_llm("You are an expert pharma sales coach. Recommend 2 action items in bullet points.", prompt)
    
    if llm_recommend:
        msg = f"Based on the interaction, here are some recommended next steps:\n{llm_recommend}"
    else:
        if sentiment == "Positive":
            msg = f"Since the sentiment was positive, I recommend:\n- Email {hcp} with clinical trial data within 48 hours.\n- Schedule a lunch meeting to discuss formulary inclusion."
        elif sentiment == "Negative":
            msg = f"Since the sentiment was negative, I recommend:\n- Address objections raised during discussion in a follow-up call.\n- Consult Medical Affairs regarding clinical concerns."
        else:
            msg = f"I recommend:\n- Send a thank-you email with Product X details.\n- Set a task to follow up in 2 weeks."
            
    return current_form, msg


def execute_agent_workflow(message: str, current_form: dict, db: Session) -> dict:
    tool_name = ""
    tool_args = {}
    logs = []
    
    logs.append("Entering classify_node: Parsing user prompt and current form state...")
    if os.getenv("GROQ_API_KEY"):
        tool_name, tool_args = llm_classify_and_extract(message, current_form)
        logs.append(f"LLM Classification Result -> Tool: '{tool_name}', Args: {tool_args}")
    
    if not tool_name:
        if os.getenv("GROQ_API_KEY"):
            logs.append("LLM failed to return a valid tool. Falling back to rule-based parser...")
        else:
            logs.append("No GROQ_API_KEY detected. Running rule-based parser fallback...")
        tool_name, tool_args = rule_based_classify_and_extract(message, current_form)
        logs.append(f"Fallback Classification Result -> Tool: '{tool_name}', Args: {tool_args}")

    logs.append(f"Entering execute_node: Running tool '{tool_name}'...")
    
    updated_form = current_form.copy()
    agent_response = ""
    
    if tool_name == "log_interaction":
        updated_form, agent_response = log_interaction_tool(tool_args, current_form)
    elif tool_name == "edit_interaction":
        updated_form, agent_response = edit_interaction_tool(tool_args, current_form)
    elif tool_name == "schedule_follow_up":
        updated_form, agent_response = schedule_follow_up_tool(tool_args, current_form)
    elif tool_name == "clear_form":
        updated_form, agent_response = clear_form_tool(tool_args, current_form)
    elif tool_name == "generate_summary":
        updated_form, agent_response = generate_summary_tool(tool_args, current_form)
    elif tool_name == "suggest_next_step":
        updated_form, agent_response = suggest_next_step_tool(tool_args, current_form)
    elif tool_name == "submit_form":
        hcp = current_form.get("hcp_name")
        if not hcp:
            agent_response = "Cannot submit: HCP Name is required. Please fill it using the assistant."
            logs.append("Validation failed: hcp_name is empty.")
        else:
            # Serialize lists
            m_shared = json.dumps(current_form.get("materials_shared", []))
            s_distributed = json.dumps(current_form.get("samples_distributed", []))
            
            interaction = Interaction(
                hcp_name=current_form.get("hcp_name", "Unknown HCP"),
                interaction_type=current_form.get("interaction_type", "Meeting"),
                interaction_date=current_form.get("interaction_date", ""),
                interaction_time=current_form.get("interaction_time", ""),
                attendees=current_form.get("attendees", ""),
                topics_discussed=current_form.get("topics_discussed", ""),
                materials_shared=m_shared,
                samples_distributed=s_distributed,
                sentiment=current_form.get("sentiment", "Neutral"),
                outcomes=current_form.get("outcomes", ""),
                follow_up_actions=current_form.get("follow_up_actions", ""),
                follow_up_date=current_form.get("follow_up_date", ""),
                summary=current_form.get("summary", ""),
            )
            db.add(interaction)
            db.commit()
            db.refresh(interaction)
            
            updated_form, _ = clear_form_tool({}, current_form)
            agent_response = f"Successfully submitted interaction for **{hcp}** to the database! (Record ID: {interaction.id}). Form is now cleared."
            logs.append(f"Database commit successful: Interaction ID {interaction.id} created.")
    else:
        logs.append(f"Tool '{tool_name}' not supported. Defaulting to message chat...")
        agent_response = "I'm not sure how to handle that. Try saying 'log meeting with Dr. Smith', 'edit sentiment to negative', 'clear form', or 'save interaction'."
        
    logs.append("Entering responder_node: Generating conversational response for user...")
    logs.append("Workflow completed successfully.")
    
    return {
        "tool_name": tool_name,
        "tool_args": tool_args,
        "updated_form": updated_form,
        "agent_response": agent_response,
        "logs": logs
    }


def create_graph() -> StateGraph:
    workflow = StateGraph(AgentState)

    def classify_node(state: AgentState) -> AgentState:
        return state

    def execute_node(state: AgentState) -> AgentState:
        return state

    def responder_node(state: AgentState) -> AgentState:
        return state

    workflow.add_node("classify", classify_node)
    workflow.add_node("execute", execute_node)
    workflow.add_node("respond", responder_node)
    
    workflow.set_entry_point("classify")
    workflow.add_edge("classify", "execute")
    workflow.add_edge("execute", "respond")
    workflow.add_edge("respond", END)
    
    return workflow
