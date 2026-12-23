import streamlit as st
import pandas as pd
import numpy as np
import os

st.set_page_config(page_title='DISCOM Control Room & SOP Audit', layout='wide')

st.title('⚡ DISCOM Operations Control Room & SOP Auditing Dashboard')

# Load datasets
@st.cache_data
def load_data():
    complaints = pd.read_csv('Agent1_Complaints.csv')
    teams = pd.read_csv('Agent1_Teams.csv')
    complaints.columns = complaints.columns.str.strip()
    teams.columns = teams.columns.str.strip()
    return complaints, teams

try:
    complaints_df, teams_df = load_data()
except Exception as e:
    st.error(f'Error loading datasets: {e}')
    st.stop()

tab1, tab2, tab3 = st.tabs(['📋 Live Allocations', '📖 Standard Operating Procedure (SOP)', '📊 Control Room Metrics'])

with tab1:
    st.header('Prioritized Dispatch Allocations')
    
    # Recalculate
    open_complaints = complaints_df[complaints_df['Complaint_Status'].str.upper() == 'OPEN'].copy()
    severity_mapping = {'High': 3, 'Medium': 2, 'Low': 1}
    open_complaints['Severity_Score'] = open_complaints['Severity'].map(severity_mapping)
    open_complaints['Reported_Date_Time'] = pd.to_datetime(open_complaints['Reported_Date_Time'])

    prioritized_open = open_complaints.sort_values(
        by=['Severity_Score', 'Consumers_Affected', 'Reported_Date_Time'],
        ascending=[False, False, True]
    ).reset_index(drop=True)

    assigned_teams = set()
    final_allocations_list = []

    for idx, complaint in prioritized_open.iterrows():
        req_skill = complaint['Required_Skill']
        comp_loc = complaint['Complaint_Location']
        comp_id = complaint['Complaint_ID']

        eligible_teams = teams_df[
            (teams_df['Technical_Skill'].str.upper() == req_skill.upper()) &
            (teams_df['Availability'].str.upper() == 'AVAILABLE') &
            (teams_df['Authorized'].str.upper() == 'YES') &
            (~teams_df['Team_ID'].isin(assigned_teams))
        ]

        if eligible_teams.empty:
            final_allocations_list.append({
                'Complaint_ID': comp_id,
                'Required_Skill': req_skill,
                'Consumers_Affected': complaint['Consumers_Affected'],
                'Severity': complaint['Severity'],
                'Recommended_Team_ID': 'N/A',
                'Status': 'Escalation Required'
            })
        else:
            selected_team_id = eligible_teams.iloc[0]['Team_ID']
            assigned_teams.add(selected_team_id)
            final_allocations_list.append({
                'Complaint_ID': comp_id,
                'Required_Skill': req_skill,
                'Consumers_Affected': complaint['Consumers_Affected'],
                'Severity': complaint['Severity'],
                'Recommended_Team_ID': selected_team_id,
                'Status': 'Allocated'
            })
            
    st.dataframe(pd.DataFrame(final_allocations_list))

with tab2:
    st.header('SOP Protocol Quick-Reference')
    if os.path.exists('SOP_Distribution_Network_Faults.md'):
        with open('SOP_Distribution_Network_Faults.md', 'r') as f:
            st.markdown(f.read())
    else:
        st.info('SOP document file not found.')

with tab3:
    st.header('System Live Statistics')
    col1, col2, col3 = st.columns(3)
    col1.metric('Total Complaints', len(complaints_df))
    col2.metric('Open Complaints', len(open_complaints))
    col3.metric('Active Working Teams', len(teams_df))
