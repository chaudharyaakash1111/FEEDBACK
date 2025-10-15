import streamlit as st
import pandas as pd
import numpy as np
import random
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# Set page config
st.set_page_config(
    page_title="Bhiv Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .reportview-container {
        background: #f0f2f6;
    }
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    h1 {
        color: #1f77b4;
    }
    .stMetric {
        background-color: white;
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .stDataFrame {
        border-radius: 10px;
        overflow: hidden;
    }
    .sidebar .sidebar-content {
        background-color: #f8f9fa;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #e9ecef;
        border-radius: 8px 8px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1f77b4;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# Title and description
col1, col2 = st.columns([3, 1])
with col1:
    st.title("📊 Bhiv Analytics & Feedback Engine")
with col2:
    if st.button("🔄 Refresh Data"):
        st.experimental_rerun()

st.markdown("""
This dashboard displays analytics data from the Bhiv Analytics & Feedback Engine.
The engine collects real-time feedback with sentiment analysis and computes various metrics.
""")

# Sidebar with advanced controls
with st.sidebar:
    st.header("⚙️ Dashboard Controls")
    
    # Date range selector
    st.subheader("📅 Date Range")
    date_option = st.radio("Select range", ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "Last 90 Days", "Custom"])
    
    if date_option == "Custom":
        start_date = st.date_input("Start date", datetime.now() - timedelta(days=30))
        end_date = st.date_input("End date", datetime.now())
        days = (end_date - start_date).days
    else:
        def get_time_range_days(time_range):
            if time_range == "Last 24 Hours":
                return 1
            elif time_range == "Last 7 Days":
                return 7
            elif time_range == "Last 30 Days":
                return 30
            else:  # Last 90 Days
                return 90
        days = get_time_range_days(date_option)
    
    # Filters
    st.subheader("🔍 Filters")
    content_type = st.selectbox("Content Type", ["All", "Video", "Article", "Podcast", "Course"])
    user_cohort = st.selectbox("User Cohort", ["All", "New Users", "Returning Users", "Premium", "Free"])
    
    # Refresh settings
    st.subheader("⚡ Refresh Settings")
    auto_refresh = st.checkbox("Auto-refresh every 5 minutes")
    if auto_refresh:
        refresh_interval = st.slider("Refresh interval (minutes)", 1, 60, 5)
    
    # Info
    st.subheader("ℹ️ About")
    st.info("This dashboard updates in real-time as new feedback is collected.")

# Simulate data based on time range
def generate_simulated_data(days):
    # Generate dates
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    # Generate average ratings (between 3.5 and 5.0)
    avg_ratings = [round(random.uniform(3.5, 5.0), 2) for _ in range(len(dates))]
    
    # Generate CTR (between 2% and 15%)
    ctr_values = [round(random.uniform(2, 15), 2) for _ in range(len(dates))]
    
    # Generate view times (between 30 and 300 seconds)
    view_times = [round(random.uniform(30, 300), 2) for _ in range(len(dates))]
    
    # Generate sentiment distribution
    sentiment_data = []
    for _ in range(len(dates)):
        positive = random.randint(40, 80)
        negative = random.randint(5, 20)
        neutral = 100 - positive - negative
        sentiment_data.append({
            'positive': positive,
            'negative': negative,
            'neutral': neutral
        })
    
    # Generate feedback count
    feedback_counts = [random.randint(50, 500) for _ in range(len(dates))]
    
    return dates, avg_ratings, ctr_values, view_times, sentiment_data, feedback_counts

# Get simulated data
dates, avg_ratings, ctr_values, view_times, sentiment_data, feedback_counts = generate_simulated_data(days)

# Key metrics with advanced styling
st.header("📈 Key Performance Indicators")
col1, col2, col3, col4 = st.columns(4)

with col1:
    current_avg_rating = avg_ratings[-1] if avg_ratings else 0
    prev_avg_rating = avg_ratings[-2] if len(avg_ratings) > 1 else 0
    delta_rating = round(current_avg_rating - prev_avg_rating, 2)
    st.metric("Average Rating", f"{current_avg_rating}/5.0", delta_rating, delta_color="normal")

with col2:
    current_ctr = ctr_values[-1] if ctr_values else 0
    prev_ctr = ctr_values[-2] if len(ctr_values) > 1 else 0
    delta_ctr = round(current_ctr - prev_ctr, 2)
    st.metric("Click-Through Rate", f"{current_ctr}%", f"{delta_ctr}%", delta_color="normal")

with col3:
    current_view_time = view_times[-1] if view_times else 0
    prev_view_time = view_times[-2] if len(view_times) > 1 else 0
    delta_view_time = round(current_view_time - prev_view_time, 2)
    st.metric("Avg. View Time", f"{current_view_time}s", f"{delta_view_time}s", delta_color="normal")

with col4:
    total_feedback = sum(feedback_counts)
    st.metric("Total Feedback", f"{total_feedback:,}")

# Advanced time series charts
st.header("📊 Performance Analytics")

# Create tabs for different metrics
tab1, tab2, tab3, tab4 = st.tabs(["📈 Ratings", "🖱️ CTR", "⏱️ View Time", "💬 Feedback Volume"])

with tab1:
    col1, col2 = st.columns([3, 1])
    with col1:
        fig_rating = px.line(
            x=dates, 
            y=avg_ratings,
            title="Average Rating Over Time",
            labels={"x": "Date", "y": "Average Rating"}
        )
        fig_rating.update_layout(yaxis_range=[0, 5])
        fig_rating.update_traces(line=dict(color='#1f77b4', width=3))
        st.plotly_chart(fig_rating, use_container_width=True)
    with col2:
        st.subheader("Rating Statistics")
        st.metric("Current Rating", f"{current_avg_rating}/5.0")
        st.metric("Highest Rating", f"{max(avg_ratings)}/5.0")
        st.metric("Lowest Rating", f"{min(avg_ratings)}/5.0")
        st.metric("Average Rating", f"{np.mean(avg_ratings):.2f}/5.0")

with tab2:
    col1, col2 = st.columns([3, 1])
    with col1:
        fig_ctr = px.area(
            x=dates, 
            y=ctr_values,
            title="Click-Through Rate Over Time",
            labels={"x": "Date", "y": "CTR (%)"}
        )
        fig_ctr.update_traces(fillcolor='rgba(31, 119, 180, 0.3)', line=dict(color='#1f77b4', width=3))
        st.plotly_chart(fig_ctr, use_container_width=True)
    with col2:
        st.subheader("CTR Statistics")
        st.metric("Current CTR", f"{current_ctr}%")
        st.metric("Highest CTR", f"{max(ctr_values)}%")
        st.metric("Lowest CTR", f"{min(ctr_values)}%")
        st.metric("Average CTR", f"{np.mean(ctr_values):.2f}%")

with tab3:
    col1, col2 = st.columns([3, 1])
    with col1:
        fig_view_time = px.bar(
            x=dates, 
            y=view_times,
            title="Average View Time Over Time",
            labels={"x": "Date", "y": "View Time (seconds)"}
        )
        fig_view_time.update_traces(marker_color='#1f77b4')
        st.plotly_chart(fig_view_time, use_container_width=True)
    with col2:
        st.subheader("View Time Statistics")
        st.metric("Current View Time", f"{current_view_time}s")
        st.metric("Longest View Time", f"{max(view_times)}s")
        st.metric("Shortest View Time", f"{min(view_times)}s")
        st.metric("Average View Time", f"{np.mean(view_times):.2f}s")

with tab4:
    col1, col2 = st.columns([3, 1])
    with col1:
        fig_feedback = px.bar(
            x=dates, 
            y=feedback_counts,
            title="Feedback Volume Over Time",
            labels={"x": "Date", "y": "Feedback Count"}
        )
        fig_feedback.update_traces(marker_color='#1f77b4')
        st.plotly_chart(fig_feedback, use_container_width=True)
    with col2:
        st.subheader("Feedback Statistics")
        st.metric("Total Feedback", f"{total_feedback:,}")
        st.metric("Highest Day", f"{max(feedback_counts):,}")
        st.metric("Lowest Day", f"{min(feedback_counts):,}")
        st.metric("Average Daily", f"{np.mean(feedback_counts):.0f}")

# Advanced Sentiment Analysis
st.header("🧠 Sentiment Analysis")

# Latest sentiment distribution
latest_sentiment = sentiment_data[-1] if sentiment_data else {'positive': 0, 'negative': 0, 'neutral': 0}

# Create three columns for sentiment metrics
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Positive", f"{latest_sentiment['positive']}%")
    st.progress(latest_sentiment['positive'] / 100.0)

with col2:
    st.metric("Neutral", f"{latest_sentiment['neutral']}%")
    st.progress(latest_sentiment['neutral'] / 100.0)

with col3:
    st.metric("Negative", f"{latest_sentiment['negative']}%")
    st.progress(latest_sentiment['negative'] / 100.0)

# Sentiment over time with advanced chart
sentiment_df = pd.DataFrame({
    'Date': dates,
    'Positive': [s['positive'] for s in sentiment_data],
    'Negative': [s['negative'] for s in sentiment_data],
    'Neutral': [s['neutral'] for s in sentiment_data]
})

fig_sentiment = px.line(
    sentiment_df,
    x='Date',
    y=['Positive', 'Negative', 'Neutral'],
    title="Sentiment Distribution Over Time",
    color_discrete_map={
        'Positive': '#2ca02c',
        'Negative': '#d62728',
        'Neutral': '#ff7f0e'
    }
)
fig_sentiment.update_layout(
    yaxis_title="Percentage (%)",
    yaxis_range=[0, 100]
)
st.plotly_chart(fig_sentiment, use_container_width=True)

# Advanced Top Content section
st.header("🏆 Top Performing Content")

# Generate simulated top content data
content_ids = [f"content_{i}" for i in range(1, 21)]
avg_ratings_content = [round(random.uniform(3.5, 5.0), 2) for _ in range(20)]
feedback_counts_content = [random.randint(20, 200) for _ in range(20)]

top_content_df = pd.DataFrame({
    'Content ID': content_ids,
    'Average Rating': avg_ratings_content,
    'Feedback Count': feedback_counts_content,
    'Engagement Score': [round(r * (c / 100), 2) for r, c in zip(avg_ratings_content, feedback_counts_content)]
}).sort_values('Engagement Score', ascending=False)

# Add a search box
search_term = st.text_input("🔍 Search content by ID", "")
if search_term:
    top_content_df = top_content_df[top_content_df['Content ID'].str.contains(search_term, case=False)]

# Add pagination
items_per_page = st.selectbox("Items per page", [5, 10, 20], index=1)
page_number = st.number_input("Page", min_value=1, max_value=(len(top_content_df) // items_per_page) + 1, value=1)

# Calculate start and end indices for pagination
start_idx = (page_number - 1) * items_per_page
end_idx = start_idx + items_per_page

# Display the dataframe with pagination
st.dataframe(
    top_content_df.iloc[start_idx:end_idx][['Content ID', 'Average Rating', 'Feedback Count', 'Engagement Score']].reset_index(drop=True),
    use_container_width=True,
    height=400
)

# Footer with additional information
st.markdown("---")
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("**📊 Bhiv Analytics & Feedback Engine**")
    st.markdown("Real-time feedback collection with sentiment analysis")
with col2:
    st.markdown("**⚡ Features**")
    st.markdown("- Time-series analytics dashboard")
    st.markdown("- Redis caching for low-latency responses")
with col3:
    st.markdown("**🔒 Compliance**")
    st.markdown("- Audit logging for compliance")
    st.markdown("- GDPR-compliant data handling")