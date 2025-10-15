# Bhiv Analytics Dashboard - Advanced Streamlit Application

This is an advanced Streamlit dashboard for the Bhiv Analytics & Feedback Engine. It provides a professional, interactive interface to visualize analytics data with enhanced features and styling.

## Features

- Real-time feedback analytics dashboard with professional styling
- Advanced time-series visualizations for key metrics
- Interactive sentiment analysis with detailed statistics
- Top performing content insights with search and pagination
- Responsive design for different screen sizes
- Custom styling and theming
- Auto-refresh capabilities

## Prerequisites

Make sure you have Python 3.7+ installed on your system.

## Installation

1. Navigate to the project directory:
   ```
   cd "c:\Users\Microsoft\Desktop\FEEDBACK ASMIT AKASH"
   ```

2. Activate the virtual environment:
   ```
   venv\Scripts\activate
   ```

3. Install required packages:
   ```
   pip install -r streamlit_requirements.txt
   ```

   Or install packages manually:
   ```
   pip install streamlit pandas numpy plotly
   ```

## Running the Application

To run the Streamlit dashboard, execute:
```
streamlit run streamlit_app.py
```

The application will start and open in your default web browser. If it doesn't open automatically, you can access it at:
```
http://localhost:8501
```

## Advanced Dashboard Features

The advanced dashboard includes the following enhanced sections:

1. **Key Performance Indicators**: Displays current average rating, click-through rate, average view time, and total feedback count with improved styling.

2. **Performance Analytics**: Interactive charts showing how metrics change over time with tabs for:
   - Ratings (line chart with statistics)
   - Click-Through Rate (area chart with statistics)
   - View Time (bar chart with statistics)
   - Feedback Volume (bar chart with statistics)

3. **Sentiment Analysis**: Shows the distribution of positive, neutral, and negative sentiment in feedback, with both current values and historical trends using color-coded charts.

4. **Top Performing Content**: Enhanced table displaying content items ranked by engagement score with:
   - Search functionality
   - Pagination controls
   - Items per page selection
   - Engagement scoring algorithm

5. **Advanced Controls**: Sidebar with:
   - Date range selection (including custom ranges)
   - Content type and user cohort filters
   - Auto-refresh settings
   - Manual refresh button

## Customization

You can customize the dashboard by modifying `streamlit_app.py`:
- Change color schemes in the CSS section
- Modify the metrics displayed
- Add new visualizations
- Adjust the styling and layout
- Enhance the data simulation logic

## How It Works

The Streamlit application simulates data from the Bhiv Analytics Engine. In a production environment, it would connect to the actual PostgreSQL database and Redis cache to display real analytics data.

The application uses:
- Streamlit for the web interface with custom CSS styling
- Plotly for interactive charts with advanced visualizations
- Pandas for data manipulation and presentation
- NumPy for numerical computations

## Dashboard Sections Explained

### Header Section
- Main title with emoji icon
- Refresh button for manual data updates
- Description of the dashboard purpose

### Sidebar Controls
- Date range selection with multiple presets and custom option
- Content and user filters
- Auto-refresh configuration
- Information panel

### Key Performance Indicators
- Four main metrics in card format with trend indicators
- Improved visual styling with shadows and rounded corners

### Performance Analytics Tabs
Each tab contains:
- Main visualization chart
- Statistics panel with additional metrics
- Color-coded data series for better readability

### Sentiment Analysis
- Progress bars for current sentiment distribution
- Time-series line chart with color coding
- Y-axis fixed at 0-100% for consistent comparison

### Top Performing Content
- Searchable data table
- Pagination controls
- Configurable items per page
- Engagement score calculation

### Footer
- Additional information panels
- Feature highlights
- Compliance information