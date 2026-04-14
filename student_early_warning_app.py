
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Student Early Warning Dashboard", layout="wide")

st.title("AI-Powered Student Performance Early Warning Dashboard")
st.caption("Inputs: marks, attendance, homework completion | Outputs: risk score, weak subjects, suggestions, teacher alerts")

@st.cache_data
def load_data():
    return pd.read_csv("student_dummy_data(1).csv")

df = load_data()

def weak_subjects(row):
    subjects = {
        "Physics": row["Physics_Marks"],
        "Chemistry": row["Chemistry_Marks"],
        "Math": row["Math_Marks"],
    }
    min_score = min(subjects.values())
    flagged = [name for name, score in subjects.items() if score <= 50 or score == min_score]
    return ", ".join(flagged)

def suggestion(row):
    avg_marks = (row["Physics_Marks"] + row["Chemistry_Marks"] + row["Math_Marks"]) / 3
    weak = weak_subjects(row)

    if row["Attendance_Percentage"] < 65 and row["Homework_Completion_Percentage"] < 65:
        return "Improve attendance and homework consistency; add a 20-minute supervised revision slot daily."
    if avg_marks < 50:
        return f"Focus on {weak} fundamentals, solve 10 basic problems daily, and review errors twice a week."
    return f"Give targeted support in {weak} with topic-wise practice and a weekly progress check."

def risk_score(row):
    academic_avg = (row["Physics_Marks"] + row["Chemistry_Marks"] + row["Math_Marks"]) / 3
    academic_risk = 100 - academic_avg
    attendance_risk = 100 - row["Attendance_Percentage"]
    homework_risk = 100 - row["Homework_Completion_Percentage"]
    score = 0.5 * academic_risk + 0.3 * attendance_risk + 0.2 * homework_risk
    return round(max(0, min(100, score)), 0)

def risk_band(score):
    if score >= 60:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"

df["Risk_Score"] = df.apply(risk_score, axis=1)
df["Risk_Band"] = df["Risk_Score"].apply(risk_band)
df["Weak_Subjects"] = df.apply(weak_subjects, axis=1)
df["Personalized_Suggestion"] = df.apply(suggestion, axis=1)
df["Teacher_Alert_Flag"] = (
    (df["Risk_Score"] >= 60)
    | (df["Attendance_Percentage"] < 60)
    | (df["Homework_Completion_Percentage"] < 55)
).map({True: "Yes", False: "No"})

st.sidebar.header("Filters")
risk_filter = st.sidebar.multiselect("Risk Band", options=["High", "Medium", "Low"], default=["High", "Medium", "Low"])
search = st.sidebar.text_input("Search by Student ID or Name")

filtered = df[df["Risk_Band"].isin(risk_filter)].copy()
if search:
    filtered = filtered[
        filtered["Student_ID"].astype(str).str.contains(search, case=False, na=False)
        | filtered["Student_Name"].astype(str).str.contains(search, case=False, na=False)
    ]

filtered = filtered.sort_values(by="Risk_Score", ascending=False)

total_students = len(filtered)
high_risk = (filtered["Risk_Band"] == "High").sum()
medium_risk = (filtered["Risk_Band"] == "Medium").sum()
teacher_alerts = (filtered["Teacher_Alert_Flag"] == "Yes").sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Students Tracked", total_students)
c2.metric("High Risk", int(high_risk))
c3.metric("Medium Risk", int(medium_risk))
c4.metric("Teacher Alerts", int(teacher_alerts))

st.subheader("Teacher Alert List")
alert_df = filtered[filtered["Teacher_Alert_Flag"] == "Yes"][
    ["Student_ID", "Student_Name", "Risk_Score", "Risk_Band", "Weak_Subjects", "Attendance_Percentage", "Homework_Completion_Percentage"]
]
st.dataframe(alert_df, use_container_width=True)

st.subheader("Student Performance Table")
display_cols = [
    "Student_ID", "Student_Name", "Physics_Marks", "Chemistry_Marks", "Math_Marks",
    "Attendance_Percentage", "Homework_Completion_Percentage",
    "Risk_Score", "Risk_Band", "Weak_Subjects", "Personalized_Suggestion", "Teacher_Alert_Flag"
]
st.dataframe(filtered[display_cols], use_container_width=True)

st.subheader("Automation Workflow")
st.markdown("""
1. **Ingest Data**: Upload CSV or connect Google Sheets/LMS data.  
2. **Compute Risk Score**: Run weighted scoring on marks, attendance, and homework.  
3. **Detect Weak Subjects**: Flag lowest-scoring or below-threshold subjects.  
4. **Generate Suggestions**: Create personalized intervention actions.  
5. **Trigger Alerts**: Show teacher priority list or send alerts by email/WhatsApp.  
6. **Track Outcomes**: Review score improvements weekly after interventions.  
""")

st.download_button(
    "Download Processed Output CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="student_early_warning_output.csv",
    mime="text/csv",
)
