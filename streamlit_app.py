"""
Utah Snowfall Tracker - Interactive Dashboard
50 Years of Historical Snowfall Analysis
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from datetime import datetime
import os

# Page config
st.set_page_config(
    page_title="Utah Snowfall Tracker",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark theme styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: 700;
        color: #00ff88;
        text-align: center;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #8b949e;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
    }
    .stMetric {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Constants
UTAH_STATIONS = {
    'GHCND:USC00427598': 'Salt Lake City',
    'GHCND:USC00426357': 'Park City',
    'GHCND:USC00420072': 'Alta',
    'GHCND:USC00421446': 'Brighton',
    'GHCND:USC00424856': 'Logan',
    'GHCND:USC00429133': 'Snowbird',
}

DATA_CACHE_PATH = 'data/utah_snowfall.csv'


@st.cache_data(ttl=86400)  # Cache for 24 hours
def fetch_noaa_data(station_id, start_date, end_date, token):
    """Fetch snowfall data from NOAA API."""
    base_url = "https://www.ncei.noaa.gov/cdo-web/api/v2/data"
    headers = {"token": token}
    all_data = []
    offset = 1
    limit = 1000

    while True:
        params = {
            "datasetid": "GHCND",
            "stationid": station_id,
            "datatypeid": "SNOW",
            "startdate": start_date,
            "enddate": end_date,
            "units": "metric",
            "limit": limit,
            "offset": offset
        }

        response = requests.get(base_url, headers=headers, params=params)
        if response.status_code != 200:
            break
        data = response.json()
        if 'results' not in data:
            break
        all_data.extend(data['results'])
        if len(data['results']) < limit:
            break
        offset += limit

    return pd.DataFrame(all_data)


@st.cache_data
def load_cached_data():
    """Load data from cache if available."""
    if os.path.exists(DATA_CACHE_PATH):
        return pd.read_csv(DATA_CACHE_PATH)
    return None


def clean_data(df):
    """Clean and prepare snowfall data."""
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month
    df['month_name'] = df['date'].dt.month_name()
    df['snowfall_cm'] = df['value'] / 10
    df['snowfall_inches'] = df['snowfall_cm'] / 2.54
    df = df[df['snowfall_cm'] >= 0]
    df = df.sort_values('date').reset_index(drop=True)

    return df


def generate_sample_data():
    """Generate realistic sample data for demonstration."""
    np.random.seed(42)

    years = range(1975, 2025)
    stations = list(UTAH_STATIONS.values())

    data = []
    for year in years:
        for month in range(1, 13):
            # Snow season: Oct-May has snow, summer months minimal
            if month in [10, 11, 12, 1, 2, 3, 4, 5]:
                base_snow = {
                    10: 8, 11: 25, 12: 45, 1: 50, 2: 40, 3: 35, 4: 15, 5: 3
                }[month]
            else:
                base_snow = 0.1

            for station in stations:
                # Station elevation factor
                elevation_factor = {
                    'Alta': 1.8, 'Snowbird': 1.7, 'Brighton': 1.6,
                    'Park City': 1.3, 'Logan': 1.0, 'Salt Lake City': 0.7
                }[station]

                # Add some year-to-year variation and randomness
                year_factor = 1 + 0.3 * np.sin(year / 5) + np.random.normal(0, 0.2)

                snowfall = max(0, base_snow * elevation_factor * year_factor + np.random.normal(0, 5))

                # Create multiple daily readings per month
                for day in [5, 15, 25]:
                    if snowfall > 0:
                        daily_snow = snowfall / 3 + np.random.normal(0, 2)
                        if daily_snow > 0:
                            data.append({
                                'date': f"{year}-{month:02d}-{day:02d}",
                                'station_name': station,
                                'value': daily_snow * 10 * 2.54,  # Convert to mm (NOAA format)
                            })

    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    return df


# Main app
def main():
    # Header
    st.markdown('<h1 class="main-header">🏔️ Utah Snowfall Tracker</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">50 Years of Historical Snowfall Analysis</p>', unsafe_allow_html=True)

    # Sidebar
    st.sidebar.title("⚙️ Settings")

    # Data source selection
    data_source = st.sidebar.radio(
        "Data Source",
        ["Sample Data (Demo)", "NOAA API (Requires Token)"],
        index=0
    )

    # Load data
    if data_source == "Sample Data (Demo)":
        with st.spinner("Loading sample data..."):
            df_raw = generate_sample_data()
            df = clean_data(df_raw)
        st.sidebar.success("✓ Sample data loaded")
    else:
        api_token = st.sidebar.text_input("NOAA API Token", type="password")
        if st.sidebar.button("Fetch Data") and api_token:
            with st.spinner("Fetching from NOAA API..."):
                # Implementation for real API calls
                st.sidebar.info("Fetching data...")
                df = pd.DataFrame()
        else:
            cached = load_cached_data()
            if cached is not None:
                df = clean_data(cached)
                st.sidebar.success("✓ Loaded cached data")
            else:
                st.sidebar.warning("Enter API token to fetch data")
                df = pd.DataFrame()

    if df.empty:
        st.warning("No data available. Using sample data for demonstration.")
        df_raw = generate_sample_data()
        df = clean_data(df_raw)

    # Filters
    st.sidebar.markdown("---")
    st.sidebar.subheader("📊 Filters")

    year_range = st.sidebar.slider(
        "Year Range",
        int(df['year'].min()),
        int(df['year'].max()),
        (int(df['year'].min()), int(df['year'].max()))
    )

    stations = st.sidebar.multiselect(
        "Stations",
        options=df['station_name'].unique(),
        default=df['station_name'].unique()
    )

    # Filter data
    df_filtered = df[
        (df['year'] >= year_range[0]) &
        (df['year'] <= year_range[1]) &
        (df['station_name'].isin(stations))
    ]

    # Key metrics
    st.markdown("---")
    annual_snow = df_filtered.groupby('year')['snowfall_inches'].sum().reset_index()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📅 Years Analyzed", f"{year_range[1] - year_range[0] + 1}")
    with col2:
        st.metric("📍 Stations", f"{len(stations)}")
    with col3:
        avg_snow = annual_snow['snowfall_inches'].mean()
        st.metric("❄️ Avg Annual Snow", f"{avg_snow:.0f} in")
    with col4:
        max_snow = annual_snow['snowfall_inches'].max()
        max_year = annual_snow.loc[annual_snow['snowfall_inches'].idxmax(), 'year']
        st.metric("🏆 Record Year", f"{int(max_year)}", f"{max_snow:.0f} in")

    # Tabs for different visualizations
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Annual Trends",
        "🗓️ Seasonal Heatmap",
        "🏆 Top Years",
        "📊 Monthly Distribution",
        "📍 Regional Comparison"
    ])

    with tab1:
        st.subheader("Annual Snowfall Trends")

        # Calculate moving averages
        annual_snow['5-Year Avg'] = annual_snow['snowfall_inches'].rolling(window=5, center=True).mean()
        annual_snow['10-Year Avg'] = annual_snow['snowfall_inches'].rolling(window=10, center=True).mean()

        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=annual_snow['year'],
            y=annual_snow['snowfall_inches'],
            name='Annual Snowfall',
            marker_color='#00ff88',
            opacity=0.7
        ))

        fig.add_trace(go.Scatter(
            x=annual_snow['year'],
            y=annual_snow['5-Year Avg'],
            name='5-Year Moving Avg',
            line=dict(color='#ff6b6b', width=3)
        ))

        fig.add_trace(go.Scatter(
            x=annual_snow['year'],
            y=annual_snow['10-Year Avg'],
            name='10-Year Moving Avg',
            line=dict(color='#ffd93d', width=3)
        ))

        fig.update_layout(
            xaxis_title='Year',
            yaxis_title='Total Snowfall (inches)',
            template='plotly_dark',
            hovermode='x unified',
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("Monthly Snowfall Heatmap")

        monthly_snow = df_filtered.groupby(['year', 'month'])['snowfall_inches'].sum().reset_index()
        monthly_pivot = monthly_snow.pivot(index='year', columns='month', values='snowfall_inches').fillna(0)

        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                       'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        monthly_pivot.columns = [month_names[i-1] for i in monthly_pivot.columns]

        snow_months = ['Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May']
        available_months = [m for m in snow_months if m in monthly_pivot.columns]
        monthly_pivot_snow = monthly_pivot[available_months]

        fig = px.imshow(
            monthly_pivot_snow,
            labels=dict(x="Month", y="Year", color="Snowfall (in)"),
            color_continuous_scale="Blues",
            aspect="auto"
        )

        fig.update_layout(template='plotly_dark', height=600)
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.subheader("Top 10 Snowiest Years")

        top_years = annual_snow.nlargest(10, 'snowfall_inches').sort_values('snowfall_inches')

        fig = go.Figure(go.Bar(
            x=top_years['snowfall_inches'],
            y=top_years['year'].astype(str),
            orientation='h',
            marker=dict(
                color=top_years['snowfall_inches'],
                colorscale='Viridis',
            ),
            text=top_years['snowfall_inches'].round(0),
            textposition='outside'
        ))

        fig.update_layout(
            xaxis_title='Total Snowfall (inches)',
            yaxis_title='Year',
            template='plotly_dark',
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

    with tab4:
        st.subheader("Monthly Snowfall Distribution")

        snow_months_num = [10, 11, 12, 1, 2, 3, 4, 5]
        df_snow_months = df_filtered[df_filtered['month'].isin(snow_months_num)].copy()

        month_order = ['Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May']
        df_snow_months['month_abbr'] = df_snow_months['date'].dt.strftime('%b')

        monthly_totals = df_snow_months.groupby(['year', 'month_abbr'])['snowfall_inches'].sum().reset_index()

        fig = px.box(
            monthly_totals,
            x='month_abbr',
            y='snowfall_inches',
            color='month_abbr',
            color_discrete_sequence=px.colors.sequential.ice,
            category_orders={'month_abbr': month_order}
        )

        fig.update_layout(
            xaxis_title='Month',
            yaxis_title='Snowfall (inches)',
            template='plotly_dark',
            showlegend=False,
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

    with tab5:
        st.subheader("Regional Comparison by Station")

        station_annual = df_filtered.groupby(['year', 'station_name'])['snowfall_inches'].sum().reset_index()

        fig = px.line(
            station_annual,
            x='year',
            y='snowfall_inches',
            color='station_name',
            markers=True
        )

        fig.update_layout(
            xaxis_title='Year',
            yaxis_title='Snowfall (inches)',
            template='plotly_dark',
            hovermode='x unified',
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

        # Station summary table
        st.markdown("#### Average Annual Snowfall by Station")
        station_summary = station_annual.groupby('station_name')['snowfall_inches'].agg(['mean', 'max', 'min']).round(1)
        station_summary.columns = ['Average (in)', 'Max (in)', 'Min (in)']
        station_summary = station_summary.sort_values('Average (in)', ascending=False)
        st.dataframe(station_summary, use_container_width=True)

    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align: center; color: #8b949e;'>"
        "Built with Streamlit & Plotly | Data from NOAA Climate Data Online"
        "</p>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
