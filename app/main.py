
import sys
from pathlib import Path
import time





def generate_with_retry(client, prompt):

    models = [
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite"
    ]

    for model in models:

        for attempt in range(2):

            try:
                print(f"Trying model: {model}")

                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )

                return response

            except Exception as error:

                status_code = getattr(error, "status_code", None)

                if status_code is None:
                    status_code = getattr(error, "code", None)

                if status_code not in (408, 429, 500, 502, 503, 504):
                    raise

                if attempt == 0:
                    time.sleep(3)

                else:
                    print(f"{model} unavailable. Trying next model.")

    raise Exception(
        "Both Gemini models are currently unavailable. Please try again later."
    )




# Locate the main MeetingMemoryAI folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Add project folder to Python's search path
sys.path.insert(0, str(PROJECT_ROOT))

import json
import streamlit as st
from google import genai

from modules.meeting_search import search_meetings
from modules.audio_transcriber import transcribe_audio

from database.db import (
    initialize_database,
    save_meeting,
    get_all_meetings,
    get_meeting,
    save_action_item,
    get_all_action_items,
    update_action_status,
    get_searchable_meetings
)


st.set_page_config(
    page_title="Meeting Memory AI",
    page_icon="🧠",
    layout="wide"
)

initialize_database()


st.markdown(
    """
    <div style="
        padding: 28px 30px;
        border-radius: 18px;
        background: linear-gradient(120deg, #4338CA, #7C3AED);
        color: white;
        margin-bottom: 25px;
    ">
        <div style="
            font-size: 12px;
            letter-spacing: 2px;
            font-weight: 700;
            opacity: 0.85;
        ">
            AI-POWERED WORKSPACE
        </div>
        <h1 style="color: white; margin: 10px 0;">
            🧠 Meeting Memory AI
        </h1>
        <p style="color: white; margin: 0; opacity: 0.9;">
            Turn conversations into searchable knowledge and actionable tasks.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)



# Theme switch
dark_mode = st.sidebar.toggle(
    "🌙 Dark Mode",
    value=False
)

if dark_mode:
    bg_color = "#101827"
    text_color = "#F1F5F9"
    card_color = "#1E293B"
    sidebar_color = "#172033"
else:
    bg_color = "#F5F7FC"
    text_color = "#172033"
    card_color = "#FFFFFF"
    sidebar_color = "#FFFFFF"

# Apply professional theme
st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {bg_color};
        color: {text_color};
    }}

    [data-testid="stSidebar"] {{
        background-color: {sidebar_color};
    }}

    [data-testid="stMetric"] {{
        background-color: {card_color};
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #64748b33;
    }}

    .stButton > button {{
        border-radius: 10px;
        font-weight: 600;
        min-height: 42px;
    }}

    h1, h2, h3 {{
        color: {text_color};
    }}
    </style>
    """,
    unsafe_allow_html=True
)



# Sidebar: Meeting history
st.sidebar.title("Meeting History")

history = get_all_meetings()

if history:
    meeting_options = {
        f"{m[1]} | {m[2]} | ID: {m[0]}": m[0]
        for m in history
    }

    selected = st.sidebar.selectbox(
        "Open Previous Meeting",
        options=list(meeting_options.keys())
    )

    if st.sidebar.button("View Meeting"):
        selected_meeting_id = meeting_options[selected]
        old = get_meeting(selected_meeting_id)

        if old:
            st.subheader("Previous Meeting")
            st.write("**Title:**", old[0])
            st.write("**Date:**", old[1])

            with st.expander("Original Transcript"):
                st.write(old[2])

            st.subheader("Saved AI Analysis")
            st.markdown(old[3])

            report_lines = [
                "MEETING MEMORY AI - MEETING REPORT",
                "=" * 40,
                f"Meeting Title: {old[0]}",
                f"Meeting Date: {old[1]}",
                "",
                "MEETING ANALYSIS",
                "=" * 40,
                old[3],
                "",
                "ACTION ITEMS",
                "=" * 40
            ]

            for item in get_all_action_items():
                if item[1] == selected_meeting_id:
                    report_lines.extend([
                        f"Task: {item[2]}",
                        f"Assigned To: {item[3]}",
                        f"Deadline: {item[4]}",
                        f"Status: {item[5]}",
                        ""
                    ])

            st.download_button(
                label="📥 Download Meeting Report",
                data="\n".join(report_lines),
                file_name=f"{old[0].replace(' ', '_')}_report.txt",
                mime="text/plain",
                key=f"download_meeting_{selected_meeting_id}"
            )

else:
    st.sidebar.info("No previous meetings saved.")


st.divider()

tab_dashboard, tab_meeting, tab_tasks, tab_search = st.tabs([
    "📊 Dashboard",
    "🎙️ New Meeting",
    "✅ Action Items",
    "🔍 Search Memory"
])

with tab_meeting:
    # New meeting
    st.subheader("Create a New Meeting")

    meeting_title = st.text_input("Meeting Title")
    meeting_date = st.date_input("Meeting Date")

    st.subheader("🎙️ Audio Transcription")

    audio_file = st.file_uploader(
        "Upload Meeting Audio",
        type=["mp3", "wav", "m4a", "aac", "ogg", "flac"]
    )

    if audio_file:
        st.audio(audio_file)

    if st.button("Transcribe Audio", type="secondary"):

        if audio_file is None:
            st.warning("Please upload an audio file first.")

        else:
            try:
                with st.spinner("Local Whisper is transcribing your meeting..."):

                    transcript = transcribe_audio(audio_file)

                st.session_state["meeting_transcript"] = transcript

                st.success("Audio transcription completed!")

            except Exception as error:
                st.error(f"Transcription failed: {error}")


    st.subheader("📝 Meeting Transcript")

    if "meeting_transcript" not in st.session_state:
        st.session_state["meeting_transcript"] = ""

    meeting_transcript = st.text_area(
        "Review or edit your transcript",
        height=250,
        key="meeting_transcript"
    )


    if st.button("Generate Meeting Intelligence", type="primary"):

        if not meeting_title.strip() or not meeting_transcript.strip():
            st.warning("Please enter the meeting title and transcript.")

        else:
            prompt = f"""
            Analyze this meeting transcript.

            Title: {meeting_title}
            Date: {meeting_date}

            Transcript:
            {meeting_transcript}

            Return ONLY valid JSON in this structure:
            {{
            "summary": "Short meeting summary",
            "key_points": ["Point 1", "Point 2"],
            "decisions": ["Decision 1"],
            "action_items": [
                {{
                "task": "Task description",
                "assigned_to": "Person name or Not specified",
                "deadline": "Date or Not specified"
                }}
            ]
            }}

            Do not invent facts. If no action items exist,
            return an empty action_items list.
            """

            try:
                with st.spinner("AI is analyzing your meeting..."):

                    client = genai.Client(
                        api_key=st.secrets["GEMINI_API_KEY"]
                    )

                    response = generate_with_retry(client, prompt)

                    raw_response = response.text.strip()

                    if raw_response.startswith("```"):
                        raw_response = raw_response.split("\n", 1)[1]
                        raw_response = raw_response.rsplit("```", 1)[0].strip()

                    result = json.loads(raw_response)

                    analysis = f"""
    ### Meeting Summary
    {result.get("summary", "Not available")}

    ### Key Discussion Points
    {chr(10).join("- " + str(p) for p in result.get("key_points", []))}

    ### Decisions
    {chr(10).join("- " + str(d) for d in result.get("decisions", []))}
    """

                    meeting_id = save_meeting(
                        meeting_title,
                        str(meeting_date),
                        meeting_transcript,
                        analysis
                    )

                    for item in result.get("action_items", []):
                        if not isinstance(item, dict) or not item.get("task"):
                            continue

                        save_action_item(
                            meeting_id,
                            str(item["task"]),
                            str(item.get("assigned_to", "Not specified")),
                            str(item.get("deadline", "Not specified"))
                        )

                # Save report in session state
                report_lines = [
                    "MEETING MEMORY AI - MEETING REPORT",
                    "=" * 40,
                    f"Meeting Title: {meeting_title}",
                    f"Meeting Date: {meeting_date}",
                    "",
                    "MEETING SUMMARY",
                    "-" * 40,
                    result.get("summary", "Not available"),
                    "",
                    "KEY DISCUSSION POINTS",
                    "-" * 40
                ]

                for point in result.get("key_points", []):
                    report_lines.append(f"- {point}")

                report_lines.extend([
                    "",
                    "DECISIONS",
                    "-" * 40
                ])

                for decision in result.get("decisions", []):
                    report_lines.append(f"- {decision}")

                report_lines.extend([
                    "",
                    "ACTION ITEMS",
                    "-" * 40
                ])

                for item in result.get("action_items", []):
                    if isinstance(item, dict):
                        report_lines.append(
                            f"Task: {item.get('task', 'Not specified')}"
                        )
                        report_lines.append(
                            f"Assigned To: {item.get('assigned_to', 'Not specified')}"
                        )
                        report_lines.append(
                            f"Deadline: {item.get('deadline', 'Not specified')}"
                        )
                        report_lines.append("")

                st.session_state["latest_report"] = "\n".join(report_lines)

                st.session_state["latest_report_filename"] = (
                    f"{meeting_title.replace(' ', '_')}_report.txt"
                )

                st.success("Meeting analyzed and saved successfully!")

                st.subheader("Meeting Summary")
                st.markdown(analysis)

                st.subheader("Extracted Action Items")
                st.json(result.get("action_items", []))

            except Exception as error:
                st.error("Unable to process meeting.")
                st.write(str(error))



# Download report section
if st.session_state.get("latest_report"):

    st.divider()
    st.subheader("📄 Meeting Report")

    st.download_button(
        label="📥 Download Meeting Report",
        data=st.session_state["latest_report"],
        file_name=st.session_state["latest_report_filename"],
        mime="text/plain"
    )

with tab_tasks:
    # Action item dashboard
    st.divider()
    st.header("📌 Action Item Management")

    action_items = get_all_action_items()

    if action_items:

        for item in action_items:

            item_id, meeting_id, task, assigned_to, deadline, status = item

            with st.container(border=True):
                st.write("**Task:**", task)
                st.write("**Assigned to:**", assigned_to)
                st.write("**Deadline:**", deadline)
                st.write("**Current status:**", status)

                new_status = st.selectbox(
                    "Update status",
                    ["Pending", "In Progress", "Completed"],
                    index=["Pending", "In Progress", "Completed"].index(status),
                    key=f"status_{item_id}"
                )

                if new_status != status:
                    update_action_status(item_id, new_status)
                    st.rerun()

    else:
        st.info("No action items available yet.")


with tab_dashboard:
    # Professional Dashboard
    all_meetings = get_all_meetings()
    action_items = get_all_action_items()

    completed_tasks = sum(
        1 for item in action_items if item[5] == "Completed"
    )

    st.divider()
    st.subheader("Welcome to Your Meeting Workspace 👋")
    st.caption("Manage meetings, track decisions, and find important information using AI.")

    st.subheader("📊 Workspace Overview")
    st.caption("A quick overview of your meeting activity.")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="📅 Total Meetings",
            value=len(all_meetings)
        )

    with col2:
        st.metric(
            label="✅ Total Tasks",
            value=len(action_items)
        )

    with col3:
        st.metric(
            label="🎯 Completed Tasks",
            value=completed_tasks
        )



st.divider()


with tab_search:
    st.header("🔍 Smart Meeting Search")

    search_query = st.text_input(
        "Search your meeting memory",
        placeholder="Example: Why was the project delayed?"
    )

    if st.button("Search Meetings"):
        if not search_query.strip():
            st.warning("Please enter a search query.")

        else:
            meetings = get_searchable_meetings()

            with st.spinner("Searching meeting memory..."):
                results = search_meetings(
                    search_query,
                    meetings
                )

            if results:
                st.subheader("Search Results")

                for result in results[:5]:
                    meeting = result["meeting"]
                    score = result["score"]

                    meeting_id, title, meeting_date, transcript, analysis = meeting

                    with st.expander(
                        f"{title} | {meeting_date}"
                    ):
                        st.write("**Relevance Score:**", round(score, 3))
                        st.write("**AI Analysis:**")
                        st.write(analysis)
                        st.write("**Transcript:**")
                        st.write(transcript)

            else:
                st.info("No saved meetings found.") 
                
                
                
                