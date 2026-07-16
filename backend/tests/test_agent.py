import os
import sys
import json
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add app directory to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from app.database import Base, Interaction
from app.agent import execute_agent_workflow, BASE_DATE

# Setup in-memory test database
DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def run_tests():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    print("--- STARTING UPDATED AGENT TESTS ---")
    
    # Base state matching the new form schema
    initial_form = {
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

    # 1. Test log_interaction tool
    print("\n1. Testing 'log_interaction'...")
    msg = "Today I met with Dr. Smith and discussed Product X efficiency. The sentiment was positive, and I shared the brochures."
    result = execute_agent_workflow(msg, initial_form, db)
    
    assert result["tool_name"] == "log_interaction", f"Expected log_interaction, got {result['tool_name']}"
    form = result["updated_form"]
    assert form["hcp_name"] == "Dr. Smith", f"Expected Dr. Smith, got {form['hcp_name']}"
    assert form["interaction_date"] == "2026-07-16", f"Expected 2026-07-16, got {form['interaction_date']}"
    assert form["sentiment"] == "Positive", f"Expected Positive, got {form['sentiment']}"
    assert "Product X Brochure" in form["materials_shared"], f"Expected Product X Brochure in materials_shared"
    print("[OK] log_interaction tests passed.")

    # 2. Test edit_interaction tool
    print("\n2. Testing 'edit_interaction'...")
    msg2 = "Actually, the name was Dr. John, and the sentiment was negative."
    result2 = execute_agent_workflow(msg2, form, db)
    
    assert result2["tool_name"] == "edit_interaction", f"Expected edit_interaction, got {result2['tool_name']}"
    form2 = result2["updated_form"]
    assert form2["hcp_name"] == "Dr. John", f"Expected Dr. John, got {form2['hcp_name']}"
    assert form2["sentiment"] == "Negative", f"Expected Negative, got {form2['sentiment']}"
    # Keep others same
    assert form2["interaction_date"] == "2026-07-16", f"Expected date to persist, got {form2['interaction_date']}"
    assert "Product X Brochure" in form2["materials_shared"], f"Expected materials to persist"
    print("[OK] edit_interaction tests passed.")

    # 3. Test schedule_follow_up tool
    print("\n3. Testing 'schedule_follow_up'...")
    msg3 = "Schedule follow up for next Friday."
    result3 = execute_agent_workflow(msg3, form2, db)
    
    assert result3["tool_name"] == "schedule_follow_up", f"Expected schedule_follow_up, got {result3['tool_name']}"
    form3 = result3["updated_form"]
    # 2026-07-16 is Thursday, next Friday is +8 days -> 2026-07-24
    assert form3["follow_up_date"] == "2026-07-24", f"Expected 2026-07-24, got {form3['follow_up_date']}"
    print("[OK] schedule_follow_up tests passed.")

    # 4. Test generate_summary tool
    print("\n4. Testing 'generate_summary'...")
    msg4 = "Summarize this interaction."
    result4 = execute_agent_workflow(msg4, form3, db)
    assert result4["tool_name"] == "generate_summary"
    assert len(result4["updated_form"]["summary"]) > 0, "Expected a summary to be generated"
    form4 = result4["updated_form"]
    print("[OK] generate_summary tests passed.")

    # 5. Test submit_form tool
    print("\n5. Testing 'submit_form'...")
    msg5 = "Save the interaction."
    result5 = execute_agent_workflow(msg5, form4, db)
    
    assert result5["tool_name"] == "submit_form"
    # Form should be cleared after successful submit
    form5 = result5["updated_form"]
    assert form5["hcp_name"] == ""
    assert form5["interaction_date"] == ""
    assert form5["sentiment"] == "Neutral"
    assert len(form5["materials_shared"]) == 0
    
    # Check that it exists in the test DB
    saved = db.query(Interaction).first()
    assert saved is not None, "Expected interaction to be saved to DB"
    assert saved.hcp_name == "Dr. John", f"Expected saved name to be Dr. John, got {saved.hcp_name}"
    assert saved.sentiment == "Negative"
    
    # Verify JSON deserialization of materials
    db_materials = json.loads(saved.materials_shared)
    assert "Product X Brochure" in db_materials, f"Expected Product X Brochure in saved materials, got {db_materials}"
    print("[OK] submit_form tests passed.")

    # 6. Test clear_form tool
    print("\n6. Testing 'clear_form'...")
    form_temp = form4.copy()
    msg6 = "Clear form fields."
    result6 = execute_agent_workflow(msg6, form_temp, db)
    assert result6["tool_name"] == "clear_form"
    assert result6["updated_form"]["hcp_name"] == ""
    assert result6["updated_form"]["sentiment"] == "Neutral"
    print("[OK] clear_form tests passed.")

    print("\n--- ALL AGENT TESTS COMPLETED SUCCESSFULLY ---")
    db.close()


if __name__ == "__main__":
    run_tests()
