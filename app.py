import os
# NUKE THE SEGFAULT: Forces Streamlit to bypass the unstable PyArrow engine entirely
os.environ["STREAMLIT_DATA_FRAME_SERIALIZATION"] = "legacy"

import json
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import altair as alt
import requests
import time
from datetime import datetime, timedelta

# --- Page Config ---
st.set_page_config(page_title="Neat London Showroom", layout="wide", page_icon="🏢")

# --- Initialize Kiosk State ---
if 'kiosk_idx' not in st.session_state:
    st.session_state.kiosk_idx = 0

# ==========================================
# 1. FORCED DARK MODE, PREMIUM STYLING & GLASSMORPHISM
# ==========================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;500;700;900&display=swap');
    
    html, body, [class*="ViewContainer"], h1, h2, h3, h4, h5, h6, p, label, .stMarkdown {
        font-family: 'Outfit', sans-serif !important;
        color: #f0f2f6;
    }
    
    .material-symbols-rounded, .material-icons {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    }
    
    .stApp {
        background: linear-gradient(-45deg, #0e1117, #1a1025, #0f172a, #0e1117);
        background-size: 400% 400%;
        animation: gradientBG 20s ease infinite;
    }
    @keyframes gradientBG {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    h1, h2, h3, h4, h5, h6 {
        font-weight: 900 !important;
        color: #ffffff !important;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    [data-testid="stStatusWidget"] { visibility: hidden !important; }
    
    @keyframes fadeSlideUp {
        0% { opacity: 0; transform: translateY(40px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    div[role="tabpanel"] {
        animation: fadeSlideUp 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) forwards;
    }
    
    div[data-testid="stMarkdownContainer"] div[style*="border-radius: 15px"] {
        transition: transform 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.4s ease !important;
    }
    div[data-testid="stMarkdownContainer"] div[style*="border-radius: 15px"]:hover {
        transform: translateY(-8px) scale(1.02) !important;
        box-shadow: 0 20px 40px rgba(156, 39, 176, 0.3) !important;
    }
    
    div[data-baseweb="tab-list"] { gap: 12px; padding-top: 20px !important; padding-bottom: 25px !important; flex-wrap: wrap; }
    button[data-baseweb="tab"] {
        background: rgba(45, 48, 58, 0.4) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 15px !important;
        padding: 12px 22px !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        font-size: 1.05rem !important;
        color: #a0a5b5 !important;
        transition: all 0.3s ease !important;
    }
    button[data-baseweb="tab"]:hover {
        transform: translateY(-5px) !important;
        border-color: rgba(156, 39, 176, 0.5) !important;
        box-shadow: 0 10px 20px rgba(156, 39, 176, 0.2) !important;
        color: #ffffff !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        background: rgba(156, 39, 176, 0.8) !important;
        border-color: #e040fb !important;
        color: #ffffff !important;
        box-shadow: 0 10px 25px rgba(156, 39, 176, 0.4) !important;
    }
    div[data-baseweb="tab-highlight"] { display: none !important; }
    
    button[kind="primary"] {
        background: rgba(255, 75, 75, 0.8) !important;
        backdrop-filter: blur(5px) !important;
        color: white !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 900 !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        border-radius: 10px !important;
        transition: all 0.3s ease !important;
    }
    button[kind="primary"]:hover { background: rgba(255, 42, 42, 1) !important; box-shadow: 0 0 20px rgba(255, 75, 75, 0.6) !important; transform: scale(1.02); }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. NEAT PULSE API LOGIC (LIVE MODE)
# ==========================================
PULSE_ORG_ID = "YOUR_ORGANIZATION_ID"
PULSE_API_KEY = "YOUR_API_KEY"

ENDPOINT_MAP = {
    "Boardroom": "paste-endpoint-id-here",
    "Front Booth": "paste-endpoint-id-here",
    "Huddle Space": "paste-endpoint-id-here",
    "Harris": "6e0f6d6b-97a5-4c2d-8c8d-286e71ea02cc"
}

def send_pulse_reboot(room_name):
    endpoint_id = ENDPOINT_MAP.get(room_name)
    if not endpoint_id: return False, f"Setup Error: No Endpoint ID mapped for '{room_name}'."
    api_url = f"https://api.pulse.neat.no/v1/orgs/{PULSE_ORG_ID}/endpoints/{endpoint_id}/reboot"
    headers = {"Authorization": f"Bearer {PULSE_API_KEY}", "Content-Type": "application/json"}
    try:
        response = requests.post(api_url, headers=headers)
        response.raise_for_status() 
        return True, f"Success: Reboot command dispatched to {room_name}."
    except requests.exceptions.HTTPError as http_err: return False, f"API Error ({response.status_code}): {response.text}"
    except Exception as e: return False, f"Connection Error: {str(e)}"

def apply_neat_config(room_name, config_payload):
    endpoint_id = ENDPOINT_MAP.get(room_name)
    if not endpoint_id: return False, f"Setup Error: No Endpoint ID mapped for '{room_name}'."
    api_url = f"https://api.pulse.neat.no/v1/orgs/{PULSE_ORG_ID}/endpoints/{endpoint_id}/config"
    headers = {"Authorization": f"Bearer {PULSE_API_KEY}", "Accept": "application/json", "Content-Type": "application/json"}
    try:
        response = requests.post(api_url, headers=headers, json={"deviceConfig": config_payload})
        response.raise_for_status() 
        return True, f"Success: Config applied to {room_name}."
    except requests.exceptions.HTTPError as http_err: return False, f"API Error ({response.status_code}): {response.text}"
    except Exception as e: return False, f"Connection Error: {str(e)}"

# ==========================================
# 3. DATA LOADING & HELPERS
# ==========================================
SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vStJLmBoSixXlVRZCSExoE_gW3ntLFo8wa9Ip7dm4z8Yt6iRMTsRYG2mohx_3kFTeMAPxoHiczrx9Ly/pub?gid=0&single=true&output=csv"

@st.cache_data(ttl=60)
def load_data(url):
    df = pd.read_csv(url, skipinitialspace=True)
    if len(df.columns) >= 8: df.columns = ["Timestamp", "Room", "Temperature", "Humidity", "People", "VOC Index", "Light", "Status"]
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    for col in ["Temperature", "Humidity", "People", "VOC Index", "Light"]: df[col] = pd.to_numeric(df[col], errors='coerce')
    df['Status'] = df['Status'].fillna('available').astype(str).str.strip().str.lower()
    return df.dropna(subset=['Timestamp']).sort_values('Timestamp')

@st.cache_data(ttl=300)
def prepare_analytics_df(raw_df):
    """Enriches historical data with safe sampling intervals, core-hour flags, and session IDs."""
    t_df = raw_df.sort_values(['Room', 'Timestamp']).copy()
    dt = t_df.groupby('Room')['Timestamp'].diff().dt.total_seconds() / 3600.0
    pos_dt = dt[dt > 0]
    median_dt = float(pos_dt.median()) if not pos_dt.empty else 0.25
    max_gap = min(1.0, max(0.5, median_dt * 3))
    t_df['dt_hours'] = dt.where((dt > 0) & (dt <= max_gap), median_dt).fillna(median_dt)

    t_df['IsOccupied'] = (t_df['People'].fillna(0) > 0) | (t_df['Status'] == 'in use')
    t_df['DayOfWeek'] = t_df['Timestamp'].dt.dayofweek
    t_df['DayName'] = t_df['Timestamp'].dt.day_name()
    t_df['Hour'] = t_df['Timestamp'].dt.hour
    t_df['Month'] = t_df['Timestamp'].dt.to_period('M').astype(str)
    t_df['IsCoreHours'] = (t_df['DayOfWeek'] < 5) & (t_df['Hour'] >= 8) & (t_df['Hour'] < 18)
    t_df['IsAfterHours'] = (t_df['DayOfWeek'] >= 5) | (t_df['Hour'] < 7) | (t_df['Hour'] >= 18)

    new_session = (
        (t_df['Room'] != t_df['Room'].shift()) |
        (t_df['IsOccupied'] != t_df['IsOccupied'].shift()) |
        (dt.isna()) |
        (dt > max_gap)
    )
    t_df['SessionID'] = new_session.cumsum()
    return t_df

@st.cache_data(ttl=900) 
def get_live_weather():
    try:
        url = "https://api.open-meteo.com/v1/forecast?latitude=51.5074&longitude=-0.1278&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min&timezone=Europe%2FLondon"
        res = requests.get(url, timeout=5)
        res.raise_for_status()
        data = res.json()
        curr_temp = round(data['current']['temperature_2m'])
        w_code = data['current']['weather_code']
        max_temp = round(data['daily']['temperature_2m_max'][0])
        min_temp = round(data['daily']['temperature_2m_min'][0])
        w_map = {0: "Clear Sky ☀️", 1: "Mainly Clear 🌤️", 2: "Partly Cloudy ⛅", 3: "Overcast ☁️", 45: "Foggy 🌫️", 48: "Foggy 🌫️", 51: "Light Drizzle 🌧️", 53: "Drizzle 🌧️", 55: "Heavy Drizzle 🌧️", 61: "Light Rain ☔", 63: "Rain ☔", 65: "Heavy Rain ☔", 71: "Light Snow 🌨️", 73: "Snow 🌨️", 75: "Heavy Snow 🌨️", 95: "Thunderstorm ⛈️", 96: "Thunderstorm ⛈️", 99: "Thunderstorm ⛈️"}
        return curr_temp, w_map.get(w_code, "Cloudy ☁️"), max_temp, min_temp
    except Exception:
        return 18, "Cloudy ☁️", 20, 5

def get_smart_status(row):
    if str(row['Status']) == "in use": return "🔴 IN USE"
    people = row['People'] if pd.notna(row['People']) else 0
    if people > 0: return f"🟡 OCCUPIED ({int(people)})"
    return "🟢 AVAILABLE"

def render_smart_card(label, value, color="#9c27b0"):
    return f"""
    <div style="background: rgba(45, 48, 58, 0.4); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,0.1); border-left: 4px solid {color}; border-radius: 15px; padding: 20px; margin-bottom: 15px; box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);">
        <p style="margin:0; font-size: 0.85rem; font-weight: 700; color: #a0a5b5; text-transform: uppercase; letter-spacing: 1.5px;">{label}</p>
        <h2 style="margin:5px 0 0 0; font-size: 2.5rem; font-weight: 900; color: {color}; text-shadow: 0 0 20px {color}40;">{value}</h2>
    </div>
    """

def render_animated_donut(title, labels, values, colors, center_value, center_label, chart_id, height=330):
    """Renders an animated glassmorphism Chart.js 4.6.3 donut chart with zero extra Python dependencies."""
    if sum(values) == 0:
        labels, values, colors = ["No Data"], [1], ["rgba(255,255,255,0.12)"]

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;700;900&display=swap" rel="stylesheet">
        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.6.3/dist/chart.umd.min.js"></script>
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Outfit', sans-serif; }}
            body {{ background: transparent; overflow: hidden; }}
            .card {{
                background: rgba(45, 48, 58, 0.42);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 18px;
                padding: 18px 20px 14px 20px;
                height: {height - 8}px;
                display: flex;
                flex-direction: column;
                align-items: center;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25);
            }}
            .title {{
                width: 100%;
                font-size: 0.9rem;
                font-weight: 900;
                color: #ffffff;
                letter-spacing: 1.5px;
                text-transform: uppercase;
                margin-bottom: 8px;
                text-align: left;
            }}
            .chart-wrap {{
                position: relative;
                width: 100%;
                flex: 1;
                min-height: 0;
                display: flex;
                justify-content: center;
                align-items: center;
            }}
            .center-text {{
                position: absolute;
                top: 44%;
                left: 50%;
                transform: translate(-50%, -50%);
                text-align: center;
                pointer-events: none;
            }}
            .center-val {{
                font-size: 2rem;
                font-weight: 900;
                color: #ffffff;
                line-height: 1;
                text-shadow: 0 0 18px rgba(156, 39, 176, 0.55);
            }}
            .center-lbl {{
                font-size: 0.7rem;
                font-weight: 700;
                color: #a0a5b5;
                text-transform: uppercase;
                letter-spacing: 1.2px;
                margin-top: 4px;
            }}
        </style>
    </head>
    <body>
        <div class="card">
            <div class="title">{title}</div>
            <div class="chart-wrap">
                <canvas id="{chart_id}"></canvas>
                <div class="center-text">
                    <div class="center-val">{center_value}</div>
                    <div class="center-lbl">{center_label}</div>
                </div>
            </div>
        </div>
        <script>
            const ctx = document.getElementById('{chart_id}').getContext('2d');
            new Chart(ctx, {{
                type: 'doughnut',
                data: {{
                    labels: {json.dumps(labels)},
                    datasets: [{{
                        data: {json.dumps(values)},
                        backgroundColor: {json.dumps(colors)},
                        borderColor: '#131622',
                        borderWidth: 3,
                        hoverOffset: 14,
                        borderRadius: 6
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '68%',
                    animation: {{
                        animateRotate: true,
                        animateScale: true,
                        duration: 1400,
                        easing: 'easeOutQuart'
                    }},
                    plugins: {{
                        legend: {{
                            position: 'bottom',
                            labels: {{
                                color: '#f0f2f6',
                                padding: 14,
                                usePointStyle: true,
                                pointStyle: 'circle',
                                font: {{ family: 'Outfit', size: 12, weight: '700' }}
                            }}
                        }},
                        tooltip: {{
                            backgroundColor: 'rgba(14, 17, 23, 0.92)',
                            titleColor: '#ffffff',
                            bodyColor: '#e0e0e0',
                            borderColor: 'rgba(156, 39, 176, 0.6)',
                            borderWidth: 1,
                            padding: 10,
                            cornerRadius: 10
                        }}
                    }}
                }}
            }});
        </script>
    </body>
    </html>
    """
    components.html(html, height=height)

def render_fleet_table(df):
    html = "<style>"
    html += ".fleet-table { width: 100%; border-collapse: separate; border-spacing: 0 12px; margin-top: 10px; }"
    html += ".fleet-th { color: #a0a5b5; font-size: 0.9rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; padding: 0 20px 10px 20px; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.1); }"
    html += ".fleet-tr { background: rgba(45, 48, 58, 0.4); transition: all 0.3s ease; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }"
    html += ".fleet-tr:hover { background: rgba(156, 39, 176, 0.2); box-shadow: 0 8px 25px rgba(156, 39, 176, 0.3); transform: scale(1.01); }"
    html += ".fleet-td { padding: 20px; font-size: 1.2rem; font-weight: 500; color: #f0f2f6; border-top: 1px solid rgba(255,255,255,0.05); border-bottom: 1px solid rgba(255,255,255,0.05); vertical-align: middle; }"
    html += ".fleet-td:first-child { border-left: 4px solid #9c27b0; border-top-left-radius: 12px; border-bottom-left-radius: 12px; font-weight: 900; font-size: 1.3rem; letter-spacing: 0.5px; }"
    html += ".fleet-td:last-child { border-right: 1px solid rgba(255,255,255,0.05); border-top-right-radius: 12px; border-bottom-right-radius: 12px; }"
    html += ".badge { padding: 6px 14px; border-radius: 8px; font-size: 0.85rem; font-weight: 900; letter-spacing: 1px; display: inline-block; box-shadow: 0 4px 10px rgba(0,0,0,0.2); }"
    html += ".badge-avail { background: rgba(0, 230, 118, 0.2); color: #00e676; border: 1px solid rgba(0, 230, 118, 0.4); }"
    html += ".badge-occ { background: rgba(255, 179, 0, 0.2); color: #ffca28; border: 1px solid rgba(255, 179, 0, 0.4); }"
    html += ".badge-use { background: rgba(255, 75, 75, 0.2); color: #ff4b4b; border: 1px solid rgba(255, 75, 75, 0.4); }"
    html += ".metric-val { font-weight: 900; font-size: 1.4rem; }"
    html += ".metric-unit { font-size: 0.9rem; color: #a0a5b5; font-weight: 500; margin-left: 4px; }"
    html += "</style>"
    html += "<table class='fleet-table'><thead><tr>"
    html += "<th class='fleet-th'>Room</th><th class='fleet-th'>Status</th><th class='fleet-th'>Temp</th>"
    html += "<th class='fleet-th' style='width: 25%;'>Humidity</th><th class='fleet-th'>VOC</th>"
    html += "<th class='fleet-th'>Light</th><th class='fleet-th'>Occupancy</th></tr></thead><tbody>"
    
    for _, row in df.iterrows():
        room = row['Room']
        status = row['Live Status']
        if "AVAILABLE" in status: badge = f"<span class='badge badge-avail'>{status}</span>"
        elif "OCCUPIED" in status: badge = f"<span class='badge badge-occ'>{status}</span>"
        else: badge = f"<span class='badge badge-use'>{status}</span>"
            
        temp = f"<span class='metric-val'>{row['Temperature']:.1f}</span><span class='metric-unit'>°C</span>" if pd.notna(row['Temperature']) else "-"
        hum_val = int(row['Humidity']) if pd.notna(row['Humidity']) else 0
        hum_color = "#ffb300" if (hum_val < 30 or hum_val > 60) else "#7c4dff"
        hum = f"<div style='display: flex; align-items: center; gap: 15px;'><div style='flex-grow: 1; background: rgba(255,255,255,0.1); height: 10px; border-radius: 5px; overflow: hidden;'><div style='width: {hum_val}%; background: {hum_color}; height: 100%; border-radius: 5px; box-shadow: 0 0 10px {hum_color}80;'></div></div><span style='font-weight: 900; font-size: 1.2rem; width: 50px;'>{hum_val}%</span></div>"
        
        voc = f"<span class='metric-val'>{row['VOC Index']:.0f}</span><span class='metric-unit'>idx</span>" if pd.notna(row['VOC Index']) else "-"
        light = f"<span class='metric-val'>{row['Light']:.0f}</span><span class='metric-unit'>lx</span>" if pd.notna(row['Light']) else "-"
        people = f"<span class='metric-val'>{int(row['People'])}</span><span class='metric-unit'>👥</span>" if pd.notna(row['People']) else "-"
        
        html += f"<tr class='fleet-tr'><td class='fleet-td'>{room}</td><td class='fleet-td'>{badge}</td><td class='fleet-td'>{temp}</td><td class='fleet-td'>{hum}</td><td class='fleet-td'>{voc}</td><td class='fleet-td'>{light}</td><td class='fleet-td'>{people}</td></tr>"
        
    html += "</tbody></table>"
    return html

def create_interactive_chart(data, y_col, color, chart_type='line', title='', y_scale_zero=False):
    base = alt.Chart(data).encode(
        x=alt.X('Timestamp:T', title='', axis=alt.Axis(grid=False, labelColor='#a0a5b5', tickCount=5)),
        y=alt.Y(f'{y_col}:Q', title=title, scale=alt.Scale(zero=y_scale_zero), axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
        tooltip=[alt.Tooltip('Timestamp:T', format='%Y-%m-%d %H:%M', title='Time'), alt.Tooltip(f'{y_col}:Q', format='.1f', title=y_col)]
    )
    if chart_type == 'line': 
        line = base.mark_line(color=color, strokeWidth=3)
        area = base.mark_area(
            opacity=0.3,
            color=alt.Gradient(
                gradient='linear',
                stops=[alt.GradientStop(color=color, offset=0), alt.GradientStop(color='rgba(0,0,0,0)', offset=1)],
                x1=1, x2=1, y1=1, y2=0
            )
        )
        chart = (area + line).interactive()
    else: 
        chart = base.mark_area(color=color, opacity=0.8, interpolate='step-after').interactive()
        
    return chart.configure_view(strokeWidth=0).configure_axis(domain=False)

global_df = load_data(SHEET_URL)

# ==========================================
# 4. STATIC SIDEBAR (COMMAND CENTER)
# ==========================================
with st.sidebar:
    st.markdown("### ☁️ CITY OF LONDON")
    
    curr_t, w_desc, high_t, low_t = get_live_weather()
    
    st.markdown(f"""
    <div style="background: rgba(45, 48, 58, 0.4); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.1); border-radius: 15px; padding: 20px; text-align: center; margin-bottom: 20px; box-shadow: 0 8px 32px 0 rgba(0,0,0,0.2);">
        <h1 style="margin:0; font-size: 3rem; color: #ffffff;">{curr_t}°C</h1>
        <p style="margin:0; font-weight: 700; color: #9c27b0; text-transform: uppercase; letter-spacing: 2px;">{w_desc}</p>
        <hr style="border: 1px solid rgba(255,255,255,0.05); margin: 15px 0;">
        <p style="margin:0; font-size: 0.8rem; color: #a0a5b5; font-weight: 500;">H: {high_t}°C | L: {low_t}°C</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not global_df.empty:
        latest_sb = global_df.sort_values('Timestamp', ascending=False).drop_duplicates('Room')
        
        avg_t, avg_h, avg_v = latest_sb['Temperature'].mean(skipna=True), latest_sb['Humidity'].mean(skipna=True), latest_sb['VOC Index'].mean(skipna=True)
        penalty = sum([abs(avg_t - 21) * 3 if pd.notna(avg_t) else 0, abs(avg_h - 45) * 0.5 if pd.notna(avg_h) else 0, (avg_v * 0.1) if pd.notna(avg_v) else 0])
        comfort = max(0, min(100, int(100 - penalty)))
        ring_color = "#9c27b0" if comfort >= 80 else ("#ffb300" if comfort >= 60 else "#ff4b4b")
        
        st.markdown("### 🔋 BUILDING COMFORT")
        st.markdown(f"""
        <div style="display: flex; justify-content: center; align-items: center; margin-bottom: 25px;">
            <div style="width: 130px; height: 130px; border-radius: 50%; background: conic-gradient({ring_color} {comfort}%, rgba(255,255,255,0.05) 0); display: flex; justify-content: center; align-items: center; box-shadow: 0 0 20px {ring_color}30;">
                <div style="width: 100px; height: 100px; border-radius: 50%; background-color: #0e1117; display: flex; justify-content: center; align-items: center;"><h2 style="margin:0; font-size: 1.8rem; color: {ring_color};">{comfort}%</h2></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        today_df = global_df[global_df['Timestamp'] >= pd.Timestamp.now().normalize()]
        if not today_df.empty and today_df['People'].sum() > 0:
            st.markdown("### 🏆 TODAY'S MVP")
            st.markdown(f"<div style='background: rgba(45, 48, 58, 0.4); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.1); border-left: 4px solid #00e5ff; border-radius: 10px; padding: 15px; margin-bottom: 25px;'><p style='margin:0; font-size: 0.75rem; color: #a0a5b5; text-transform: uppercase; letter-spacing: 1px; font-weight: 700;'>Highest Traffic Space</p><h4 style='margin:5px 0 0 0; color: #ffffff; letter-spacing: 0.5px;'>{today_df.groupby('Room')['People'].sum().idxmax()}</h4></div>", unsafe_allow_html=True)

        st.markdown("### 🚨 SYSTEM ALERTS")
        alerts = [f"⚠️ <b>{row['Room']}:</b> High VOC" for _, row in latest_sb.iterrows() if pd.notna(row['VOC Index']) and row['VOC Index'] > 250]
        alerts += [f"🔥 <b>{row['Room']}:</b> Too Hot" for _, row in latest_sb.iterrows() if pd.notna(row['Temperature']) and row['Temperature'] > 26]
        
        if not alerts: st.markdown("<div style='background: rgba(30, 58, 47, 0.4); backdrop-filter: blur(10px); border: 1px solid rgba(0, 230, 118, 0.3); border-radius: 10px; padding: 15px; text-align: center; margin-bottom: 20px;'><p style='margin:0; color: #00e676; font-weight: 700; letter-spacing: 1px;'>🟢 ALL SYSTEMS OPTIMAL</p></div>", unsafe_allow_html=True)
        else:
            for alert in alerts: st.markdown(f"<div style='background: rgba(74, 25, 25, 0.4); backdrop-filter: blur(10px); border: 1px solid rgba(255, 75, 75, 0.3); border-left: 4px solid #ff4b4b; border-radius: 10px; padding: 12px; margin-bottom: 10px;'><p style='margin:0; color: #ffca28; font-size: 0.9rem;'>{alert}</p></div>", unsafe_allow_html=True)

    st.divider()
    st.markdown("### 🛠️ DASHBOARD CONTROL")
    st.toggle("▶️ ENABLE AUTO-PILOT (Kiosk Mode)", key="autopilot")
    if st.button("🔄 FORCE FULL REFRESH", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ==========================================
# 5. DASHBOARD ENGINE 
# ==========================================
def render_main_dashboard():
    st.title("🏢 Neat London Showroom")
    df = global_df
    
    if not df.empty:
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "🌐 FLEET OVERVIEW",
            "🔍 ROOM DEEP DIVE",
            "📈 6-MONTH TRENDS",
            "⚡ ENERGY & SAVINGS",
            "🤖 AI ASSISTANT"
        ])

        # --- TAB 1: FLEET OVERVIEW ---
        with tab1:
            latest = df.sort_values('Timestamp', ascending=False).drop_duplicates('Room').copy()
            latest['Live Status'] = latest.apply(get_smart_status, axis=1)
            
            total_people, rooms_available, avg_voc = int(latest['People'].sum(skipna=True)), int((latest['Live Status'] == "🟢 AVAILABLE").sum()), latest['VOC Index'].mean(skipna=True)
            b_voc_color = "#ff4b4b" if avg_voc > 250 else ("#ffb300" if avg_voc > 150 else "#9c27b0")
            
            h1, h2, h3 = st.columns(3)
            h1.markdown(render_smart_card("TOTAL PEOPLE IN SHOWROOM", f"{total_people} 👥"), unsafe_allow_html=True)
            h2.markdown(render_smart_card("ROOMS CURRENTLY AVAILABLE", f"{rooms_available} 🟢"), unsafe_allow_html=True)
            h3.markdown(render_smart_card("BUILDING AIR QUALITY (VOC)", f"{avg_voc:.0f} 🌬️", b_voc_color), unsafe_allow_html=True)

            # Animated Donut Showcase (Live Fleet)
            d1, d2 = st.columns(2)
            with d1:
                avail_cnt = int((latest['Live Status'] == "🟢 AVAILABLE").sum())
                occ_cnt = int(latest['Live Status'].str.contains("OCCUPIED").sum())
                use_cnt = int((latest['Live Status'] == "🔴 IN USE").sum())
                render_animated_donut(
                    title="Live Room Availability",
                    labels=["Available", "Occupied", "In Use"],
                    values=[avail_cnt, occ_cnt, use_cnt],
                    colors=["#00e676", "#ffca28", "#ff4b4b"],
                    center_value=str(len(latest)),
                    center_label="Total Rooms",
                    chart_id="fleet_status_donut"
                )
            with d2:
                voc_series = latest['VOC Index'].dropna()
                opt_cnt = int((voc_series <= 150).sum())
                fair_cnt = int(((voc_series > 150) & (voc_series <= 250)).sum())
                high_cnt = int((voc_series > 250).sum())
                render_animated_donut(
                    title="Live Air Quality Health (VOC)",
                    labels=["Optimal (≤150)", "Fair (151–250)", "High (>250)"],
                    values=[opt_cnt, fair_cnt, high_cnt],
                    colors=["#7c4dff", "#ffca28", "#ff4b4b"],
                    center_value=f"{avg_voc:.0f}" if pd.notna(avg_voc) else "-",
                    center_label="Avg VOC",
                    chart_id="fleet_voc_donut"
                )
            
            st.divider()
            st.subheader("LIVE FLEET STATUS")
            st.markdown(render_fleet_table(latest), unsafe_allow_html=True)

        # --- TAB 2: ROOM DEEP DIVE ---
        with tab2:
            all_rooms = sorted(df['Room'].unique())
            if st.session_state.kiosk_idx >= len(all_rooms): st.session_state.kiosk_idx = 0

            c_room, c_date, c_grain = st.columns([1.5, 2, 1])
            with c_room: selected_room = st.selectbox("CHOOSE A ROOM:", all_rooms, index=st.session_state.kiosk_idx if st.session_state.get('autopilot', False) else 0, disabled=st.session_state.get('autopilot', False))
            with c_date: date_range = st.date_input("SELECT DATE RANGE:", [datetime.now().date() - timedelta(days=7), datetime.now().date()])
            with c_grain: grain = st.selectbox("TIME RESOLUTION:", ["Minutes (Raw)", "Hourly Avg", "Daily Avg"])

            f_df = df[df['Room'] == selected_room].copy()
            if len(date_range) == 2:
                start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1]) + timedelta(days=1)
                f_df = f_df[(f_df['Timestamp'] >= start) & (f_df['Timestamp'] < end)]
            
            if not f_df.empty:
                f_df = f_df.set_index("Timestamp")
                rule = {"Minutes (Raw)": None, "Hourly Avg": "h", "Daily Avg": "D"}[grain]
                resampled = f_df.resample(rule).mean(numeric_only=True) if rule else f_df
                env_chart_df = resampled.reset_index()
                
                latest_val = f_df.iloc[-1]
                v_voc, v_tmp, v_hum = latest_val['VOC Index'], latest_val['Temperature'], latest_val['Humidity']
                voc_col, tmp_col, hum_col = ("#ff4b4b" if v_voc > 250 else ("#ffb300" if v_voc > 150 else "#9c27b0")), ("#ff4b4b" if v_tmp > 26 else ("#00e5ff" if v_tmp < 16 else "#9c27b0")), ("#ffb300" if (v_hum < 30 or v_hum > 60) else "#9c27b0")

                m1, m2, m3, m4 = st.columns(4)
                m1.markdown(render_smart_card("LATEST TEMP", f"{v_tmp:.1f}°C", tmp_col), unsafe_allow_html=True)
                m2.markdown(render_smart_card("LATEST HUMIDITY", f"{v_hum:.0f}%", hum_col), unsafe_allow_html=True)
                m3.markdown(render_smart_card("LATEST VOC", f"{v_voc:.0f}", voc_col), unsafe_allow_html=True)
                m4.markdown(render_smart_card("LATEST LIGHT", f"{latest_val['Light']:.0f} lx"), unsafe_allow_html=True)
                
                st.divider()
                st.markdown("#### 👥 OCCUPANCY HISTORY")
                occ_chart = create_interactive_chart((f_df["People"].resample(rule).max() if rule else f_df["People"]).reset_index(), 'People', '#aa00ff', 'bar', 'Max People', y_scale_zero=True)
                st.altair_chart(occ_chart.properties(height=180), use_container_width=True)
                
                st.divider()
                r1_1, r1_2 = st.columns(2)
                with r1_1:
                    st.markdown("#### TEMPERATURE (°C)")
                    st.altair_chart(create_interactive_chart(env_chart_df, 'Temperature', '#b388ff', 'line', '', y_scale_zero=False).properties(height=220), use_container_width=True)
                with r1_2:
                    st.markdown("#### HUMIDITY (%)")
                    st.altair_chart(create_interactive_chart(env_chart_df, 'Humidity', '#7c4dff', 'line', '', y_scale_zero=False).properties(height=220), use_container_width=True)

                r2_1, r2_2 = st.columns(2)
                with r2_1:
                    st.markdown("#### AIR QUALITY (VOC)")
                    st.altair_chart(create_interactive_chart(env_chart_df, 'VOC Index', '#651fff', 'line', '', y_scale_zero=True).properties(height=220), use_container_width=True)
                with r2_2:
                    st.markdown("#### LIGHT LEVELS (LUX)")
                    st.altair_chart(create_interactive_chart(env_chart_df, 'Light', '#e040fb', 'bar', '', y_scale_zero=True).properties(height=220), use_container_width=True)

                st.divider()
                st.markdown("#### 📅 PEAK UTILIZATION HEATMAP")
                h_data = f_df.copy().reset_index()
                h_data['Hour'], h_data['Day'] = h_data['Timestamp'].dt.hour, h_data['Timestamp'].dt.day_name()
                
                heatmap = alt.Chart(h_data).mark_rect().encode(
                    x=alt.X('Hour:O', title='Hour of Day', axis=alt.Axis(grid=False, labelColor='#a0a5b5')),
                    y=alt.Y('Day:O', title='', sort=['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'], axis=alt.Axis(grid=False, labelColor='#a0a5b5')),
                    color=alt.Color('max(People):Q', scale=alt.Scale(scheme='purples')),
                    tooltip=['Day', 'Hour', 'max(People)']
                ).properties(height=280).configure_view(strokeWidth=0)
                
                st.altair_chart(heatmap, use_container_width=True)

            else: st.warning("Select a valid date range to see room data.")

        # --- TAB 3: 6-MONTH TRENDS & WORKPLACE ANALYTICS ---
        with tab3:
            t_df = prepare_analytics_df(df)

            tf_col1, tf_col2 = st.columns([2, 1])
            with tf_col1:
                timeframe = st.selectbox(
                    "ANALYSIS WINDOW:",
                    ["All Available History", "Last 6 Months", "Last 3 Months", "Last 30 Days"],
                    index=0,
                    key="trends_timeframe"
                )
            with tf_col2:
                lux_threshold = st.slider("LIGHTS-ON THRESHOLD (LUX):", min_value=10, max_value=200, value=50, step=10)

            max_ts = t_df['Timestamp'].max()
            if timeframe == "Last 6 Months":
                t_df = t_df[t_df['Timestamp'] >= max_ts - pd.Timedelta(days=180)]
            elif timeframe == "Last 3 Months":
                t_df = t_df[t_df['Timestamp'] >= max_ts - pd.Timedelta(days=90)]
            elif timeframe == "Last 30 Days":
                t_df = t_df[t_df['Timestamp'] >= max_ts - pd.Timedelta(days=30)]

            if not t_df.empty:
                # 1. Core KPIs
                core_df = t_df[t_df['IsCoreHours']]
                core_total_hrs = core_df['dt_hours'].sum()
                core_occ_hrs = core_df.loc[core_df['IsOccupied'], 'dt_hours'].sum()
                true_util_pct = (core_occ_hrs / core_total_hrs * 100) if core_total_hrs > 0 else 0.0

                occ_df = t_df[t_df['IsOccupied']].copy()
                sessions = occ_df.groupby(['Room', 'SessionID'])['dt_hours'].sum() * 60.0
                avg_dwell_mins = float(sessions.mean()) if not sessions.empty else 0.0

                solo_hrs = occ_df.loc[occ_df['People'] == 1, 'dt_hours'].sum()
                total_occ_hrs = occ_df['dt_hours'].sum()
                solo_pct = (solo_hrs / total_occ_hrs * 100) if total_occ_hrs > 0 else 0.0

                waste_mask = (~t_df['IsOccupied']) & (t_df['Light'] >= lux_threshold) & (t_df['IsAfterHours'])
                after_hrs_waste = t_df.loc[waste_mask, 'dt_hours'].sum()

                k1, k2, k3, k4 = st.columns(4)
                k1.markdown(render_smart_card("CORE UTILIZATION (8A-6P)", f"{true_util_pct:.1f}%", "#9c27b0"), unsafe_allow_html=True)
                k2.markdown(render_smart_card("AVG SESSION LENGTH", f"{avg_dwell_mins:.0f} min", "#00e5ff"), unsafe_allow_html=True)
                k3.markdown(render_smart_card("SOLO-CALL SHARE (1 👤)", f"{solo_pct:.0f}%", "#ffca28" if solo_pct > 50 else "#b388ff"), unsafe_allow_html=True)
                k4.markdown(render_smart_card("AFTER-HRS LIGHT WASTE", f"{after_hrs_waste:.0f} hrs", "#ff4b4b" if after_hrs_waste > 50 else "#00e676"), unsafe_allow_html=True)

                # Animated Donut Showcase (Historical Trends)
                if not occ_df.empty:
                    td1, td2 = st.columns(2)
                    with td1:
                        room_share = occ_df.groupby('Room')['dt_hours'].sum().sort_values(ascending=False)
                        palette = ["#9c27b0", "#00e5ff", "#e040fb", "#7c4dff", "#ffca28", "#00e676", "#ff4b4b"]
                        render_animated_donut(
                            title="Occupied Hours Share by Room",
                            labels=room_share.index.tolist(),
                            values=[round(v, 1) for v in room_share.values.tolist()],
                            colors=[palette[i % len(palette)] for i in range(len(room_share))],
                            center_value=f"{total_occ_hrs:.0f}h",
                            center_label="Occupied Hrs",
                            chart_id="trends_room_share_donut"
                        )
                    with td2:
                        def _bucket_lbl(p):
                            if p <= 1: return "1 Person"
                            elif p == 2: return "2 People"
                            elif p <= 5: return "3–5 People"
                            else: return "6+ People"
                        occ_df['Group Size'] = occ_df['People'].apply(_bucket_lbl)
                        b_order = ["1 Person", "2 People", "3–5 People", "6+ People"]
                        b_series = occ_df.groupby('Group Size')['dt_hours'].sum().reindex(b_order, fill_value=0)
                        render_animated_donut(
                            title="Showroom Group Size Mix",
                            labels=b_order,
                            values=[round(v, 1) for v in b_series.values.tolist()],
                            colors=["#ffca28", "#b388ff", "#7c4dff", "#00e5ff"],
                            center_value=f"{solo_pct:.0f}%",
                            center_label="Solo Calls",
                            chart_id="trends_group_size_donut"
                        )

                st.divider()

                # 2. Day-of-Week Profile & Month-over-Month Trajectory
                tr1_1, tr1_2 = st.columns(2)
                with tr1_1:
                    st.markdown("#### 📅 HYBRID DAY-OF-WEEK PROFILE (MON–FRI)")
                    st.caption("Core business hours (8 AM – 6 PM) utilization % by weekday.")
                    if not core_df.empty:
                        dow_stats = core_df.groupby('DayName').apply(
                            lambda g: (g.loc[g['IsOccupied'], 'dt_hours'].sum() / g['dt_hours'].sum() * 100) if g['dt_hours'].sum() > 0 else 0.0
                        ).reset_index(name='Utilization %')
                        dow_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
                        dow_chart = alt.Chart(dow_stats).mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, color='#9c27b0').encode(
                            x=alt.X('DayName:O', sort=dow_order, title='', axis=alt.Axis(labelColor='#a0a5b5', labelAngle=0)),
                            y=alt.Y('Utilization %:Q', title='Utilization %', axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                            tooltip=['DayName', alt.Tooltip('Utilization %:Q', format='.1f')]
                        ).properties(height=260).configure_view(strokeWidth=0).configure_axis(domain=False)
                        st.altair_chart(dow_chart, use_container_width=True)
                    else:
                        st.info("No core-hours weekday data in this window.")

                with tr1_2:
                    st.markdown("#### 📈 MONTH-OVER-MONTH OCCUPIED HOURS")
                    st.caption("Total showroom occupied hours across all rooms each month.")
                    if not occ_df.empty:
                        mom_stats = occ_df.groupby('Month')['dt_hours'].sum().reset_index(name='Occupied Hours')
                        mom_base = alt.Chart(mom_stats).encode(
                            x=alt.X('Month:O', title='', axis=alt.Axis(labelColor='#a0a5b5', labelAngle=-25)),
                            y=alt.Y('Occupied Hours:Q', title='Hours', axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                            tooltip=['Month', alt.Tooltip('Occupied Hours:Q', format='.1f')]
                        )
                        mom_chart = (
                            mom_base.mark_area(
                                opacity=0.3,
                                color=alt.Gradient(
                                    gradient='linear',
                                    stops=[alt.GradientStop(color='#00e5ff', offset=0), alt.GradientStop(color='rgba(0,0,0,0)', offset=1)],
                                    x1=1, x2=1, y1=1, y2=0
                                )
                            ) + mom_base.mark_line(color='#00e5ff', strokeWidth=3, point=alt.OverlayMarkDef(color='#00e5ff', size=60))
                        ).properties(height=260).configure_view(strokeWidth=0).configure_axis(domain=False)
                        st.altair_chart(mom_chart, use_container_width=True)
                    else:
                        st.info("No occupancy recorded in this window.")

                st.divider()

                # 3. Room Right-Sizing & Average Session Length (Dwell Time)
                tr2_1, tr2_2 = st.columns(2)
                with tr2_1:
                    st.markdown("#### 🪑 ROOM RIGHT-SIZING (HEADCOUNT BUCKETS)")
                    st.caption("Share of occupied time by group size — exposes large rooms tied up by solo calls.")
                    if not occ_df.empty:
                        rs_df = occ_df.groupby(['Room', 'Group Size'])['dt_hours'].sum().reset_index()
                        room_totals = rs_df.groupby('Room')['dt_hours'].transform('sum')
                        rs_df['Share %'] = (rs_df['dt_hours'] / room_totals * 100).round(1)

                        bucket_order = ["1 Person", "2 People", "3–5 People", "6+ People"]
                        bucket_colors = ["#ffca28", "#b388ff", "#7c4dff", "#00e5ff"]

                        rs_chart = alt.Chart(rs_df).mark_bar(cornerRadius=4).encode(
                            y=alt.Y('Room:O', title='', axis=alt.Axis(labelColor='#f0f2f6')),
                            x=alt.X('Share %:Q', stack='normalize', title='Share of Occupied Time', axis=alt.Axis(format='%', gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                            color=alt.Color('Group Size:N', sort=bucket_order, scale=alt.Scale(domain=bucket_order, range=bucket_colors), legend=alt.Legend(orient='bottom', labelColor='#f0f2f6', titleColor='#a0a5b5')),
                            order=alt.Order('Group Size:N', sort='ascending'),
                            tooltip=['Room', 'Group Size', alt.Tooltip('Share %:Q', format='.1f', title='Share (%)'), alt.Tooltip('dt_hours:Q', format='.1f', title='Hours')]
                        ).properties(height=280).configure_view(strokeWidth=0).configure_axis(domain=False)
                        st.altair_chart(rs_chart, use_container_width=True)
                    else:
                        st.info("No occupancy data available for right-sizing.")

                with tr2_2:
                    st.markdown("#### ⏱️ AVERAGE SESSION LENGTH (DWELL TIME)")
                    st.caption("Average duration (minutes) of continuous occupied sessions per room.")
                    if not sessions.empty:
                        dwell_df = sessions.reset_index().groupby('Room')['dt_hours'].mean().reset_index(name='Avg Minutes')
                        dwell_chart = alt.Chart(dwell_df).mark_bar(cornerRadiusTopRight=8, cornerRadiusBottomRight=8, color='#e040fb').encode(
                            y=alt.Y('Room:O', sort='-x', title='', axis=alt.Axis(labelColor='#f0f2f6')),
                            x=alt.X('Avg Minutes:Q', title='Average Session (Minutes)', axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                            tooltip=['Room', alt.Tooltip('Avg Minutes:Q', format='.1f', title='Avg Mins')]
                        ).properties(height=280).configure_view(strokeWidth=0).configure_axis(domain=False)
                        st.altair_chart(dwell_chart, use_container_width=True)
                    else:
                        st.info("Not enough session data to calculate dwell time.")

                st.divider()

                # 4. Energy Waste Detector & Occupancy vs. VOC Impact
                tr3_1, tr3_2 = st.columns(2)
                with tr3_1:
                    st.markdown("#### 💡 ENERGY WASTE DETECTOR (EMPTY ROOMS)")
                    include_daytime = st.checkbox("Include daytime empty rooms (may include sunlight)", value=False)
                    if include_daytime:
                        ew_mask = (~t_df['IsOccupied']) & (t_df['Light'] >= lux_threshold)
                        st.caption(f"All empty-room hours where Light ≥ {lux_threshold} lux.")
                    else:
                        ew_mask = (~t_df['IsOccupied']) & (t_df['Light'] >= lux_threshold) & (t_df['IsAfterHours'])
                        st.caption(f"After-hours (6 PM–7 AM) & weekend empty-room hours where Light ≥ {lux_threshold} lux.")

                    ew_df = t_df.loc[ew_mask].groupby('Room')['dt_hours'].sum().reset_index(name='Wasted Hours')
                    if not ew_df.empty:
                        ew_chart = alt.Chart(ew_df).mark_bar(cornerRadiusTopRight=8, cornerRadiusBottomRight=8, color='#ffca28').encode(
                            y=alt.Y('Room:O', sort='-x', title='', axis=alt.Axis(labelColor='#f0f2f6')),
                            x=alt.X('Wasted Hours:Q', title='Empty-Room Hours with Lights On', axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                            tooltip=['Room', alt.Tooltip('Wasted Hours:Q', format='.1f')]
                        ).properties(height=260).configure_view(strokeWidth=0).configure_axis(domain=False)
                        st.altair_chart(ew_chart, use_container_width=True)
                    else:
                        st.success("🟢 Zero empty-room lighting waste detected under current threshold!")

                with tr3_2:
                    st.markdown("#### 🌬️ OCCUPANCY VS. AIR QUALITY (VOC)")
                    voc_room_choice = st.selectbox("FILTER VOC IMPACT BY ROOM:", ["All Rooms"] + sorted(t_df['Room'].unique().tolist()))
                    voc_src = t_df if voc_room_choice == "All Rooms" else t_df[t_df['Room'] == voc_room_choice]
                    voc_src = voc_src.dropna(subset=['People', 'VOC Index']).copy()
                    if not voc_src.empty:
                        voc_src['Headcount'] = voc_src['People'].clip(upper=6).astype(int).apply(lambda x: "6+" if x >= 6 else str(x))
                        hc_order = ["0", "1", "2", "3", "4", "5", "6+"]
                        voc_impact = voc_src.groupby('Headcount').agg(
                            Avg_VOC=('VOC Index', 'mean'),
                            Avg_Temp=('Temperature', 'mean'),
                            Samples=('VOC Index', 'count')
                        ).reset_index()

                        voc_impact['VOC_Color'] = voc_impact['Avg_VOC'].apply(
                            lambda v: '#ff4b4b' if v > 250 else ('#ffca28' if v > 150 else '#7c4dff')
                        )

                        voc_chart = alt.Chart(voc_impact).mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8).encode(
                            x=alt.X('Headcount:O', sort=hc_order, title='People in Room', axis=alt.Axis(labelColor='#a0a5b5', labelAngle=0)),
                            y=alt.Y('Avg_VOC:Q', title='Average VOC Index', axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                            color=alt.Color('VOC_Color:N', scale=None),
                            tooltip=[
                                alt.Tooltip('Headcount:O', title='People'),
                                alt.Tooltip('Avg_VOC:Q', format='.0f', title='Avg VOC'),
                                alt.Tooltip('Avg_Temp:Q', format='.1f', title='Avg Temp (°C)'),
                                alt.Tooltip('Samples:Q', title='Readings')
                            ]
                        ).properties(height=260).configure_view(strokeWidth=0).configure_axis(domain=False)
                        st.altair_chart(voc_chart, use_container_width=True)
                    else:
                        st.info("No VOC/occupancy paired data available for this selection.")
            else:
                st.warning("No data available for the selected analysis window.")

        # --- TAB 4: WHOLE SHOWROOM ENERGY & CARBON SAVINGS (8 AM - 6 PM) ---
        with tab4:
            st.markdown("### ⚡ WHOLE SHOWROOM ENERGY & COST SAVINGS (8 AM – 6 PM)")
            st.caption("Master rollup across all Neat devices in the showroom — comparing an Always-On 8 AM – 6 PM workday against Neat Auto-Standby at UK commercial electricity rates.")

            e_df = prepare_analytics_df(df)

            # Neat Device Power Profiles: (Active Watts, Standby Watts)
            DEVICE_PROFILES = {
                "Neat Board Pro / Board 65": (150, 8),
                "Neat Bar Pro + Pad + Dual 65\"": (210, 12),
                "Neat Bar Gen 2 + Pad + 65\" Display": (135, 10),
                "Neat Board 50": (100, 8),
                "Neat Frame (Booth / Focus)": (25, 8),
                "Neat Bar Gen 2 + Pad (Bar Only)": (18, 9),
            }

            ec1, ec2 = st.columns([1.5, 1.5])
            with ec1:
                energy_window = st.selectbox(
                    "ANALYSIS WINDOW:",
                    ["All Available History", "Last 6 Months", "Last 3 Months", "Last 30 Days"],
                    index=0,
                    key="energy_timeframe"
                )
            with ec2:
                uk_rate_gbp = st.slider("UK ELECTRICITY RATE (£ / kWh):", min_value=0.15, max_value=0.45, value=0.28, step=0.01, format="£%.2f")

            # Optional per-room hardware mapping (rolls up into Whole Showroom Master View)
            all_e_rooms = sorted(e_df['Room'].unique().tolist())
            room_profile_map = {}
            with st.expander("⚙️ Showroom Fleet Hardware Map (Customize Device per Room)", expanded=False):
                st.caption("Assign each showroom space its Neat device profile to fine-tune the Whole Showroom master calculation.")
                p_keys = list(DEVICE_PROFILES.keys())
                cols_hw = st.columns(3)
                for idx, rm in enumerate(all_e_rooms):
                    # Smart default based on room name
                    rm_low = rm.lower()
                    if "board" in rm_low: def_idx = 0
                    elif "booth" in rm_low or "frame" in rm_low: def_idx = 4
                    elif "huddle" in rm_low: def_idx = 3
                    else: def_idx = 2
                    with cols_hw[idx % 3]:
                        room_profile_map[rm] = st.selectbox(f"{rm}:", p_keys, index=def_idx, key=f"hw_map_{rm}")

            max_ts_e = e_df['Timestamp'].max()
            if energy_window == "Last 6 Months":
                e_df = e_df[e_df['Timestamp'] >= max_ts_e - pd.Timedelta(days=180)]
            elif energy_window == "Last 3 Months":
                e_df = e_df[e_df['Timestamp'] >= max_ts_e - pd.Timedelta(days=90)]
            elif energy_window == "Last 30 Days":
                e_df = e_df[e_df['Timestamp'] >= max_ts_e - pd.Timedelta(days=30)]

            # Filter strictly to 8 AM - 6 PM (Mon-Fri)
            workday_df = e_df[e_df['IsCoreHours']].copy()

            if not workday_df.empty:
                # Calculate per room using each room's assigned Neat hardware profile, then roll up
                room_energy = workday_df.groupby('Room').apply(
                    lambda g: pd.Series({
                        'Total_Hrs': g['dt_hours'].sum(),
                        'Active_Hrs': g.loc[g['IsOccupied'], 'dt_hours'].sum(),
                        'Standby_Hrs': g.loc[~g['IsOccupied'], 'dt_hours'].sum()
                    })
                ).reset_index()

                room_energy['Hardware'] = room_energy['Room'].map(room_profile_map)
                room_energy['Active_W'] = room_energy['Hardware'].map(lambda h: DEVICE_PROFILES[h][0])
                room_energy['Standby_W'] = room_energy['Hardware'].map(lambda h: DEVICE_PROFILES[h][1])

                room_energy['Baseline_kWh'] = (room_energy['Total_Hrs'] * room_energy['Active_W']) / 1000.0
                room_energy['Actual_kWh'] = ((room_energy['Active_Hrs'] * room_energy['Active_W']) + (room_energy['Standby_Hrs'] * room_energy['Standby_W'])) / 1000.0
                room_energy['Saved_kWh'] = (room_energy['Baseline_kWh'] - room_energy['Actual_kWh']).clip(lower=0)

                room_energy['Actual_GBP'] = room_energy['Actual_kWh'] * uk_rate_gbp
                room_energy['Saved_GBP'] = room_energy['Saved_kWh'] * uk_rate_gbp

                # WHOLE SHOWROOM MASTER TOTALS
                total_baseline_kwh = room_energy['Baseline_kWh'].sum()
                total_actual_kwh = room_energy['Actual_kWh'].sum()
                total_saved_kwh = room_energy['Saved_kWh'].sum()
                total_actual_gbp = room_energy['Actual_GBP'].sum()
                total_saved_gbp = room_energy['Saved_GBP'].sum()
                savings_pct = (total_saved_kwh / total_baseline_kwh * 100) if total_baseline_kwh > 0 else 0.0

                distinct_days = max(1, workday_df['Timestamp'].dt.date.nunique())
                annual_saved_gbp = (total_saved_gbp / distinct_days) * 260.0
                co2_saved_kg = total_saved_kwh * 0.207  # UK grid emission factor (~0.207 kg CO2e/kWh)

                # Master KPI Cards
                ek1, ek2, ek3, ek4 = st.columns(4)
                ek1.markdown(render_smart_card("MASTER SAVINGS (£)", f"£{total_saved_gbp:,.2f}", "#00e676"), unsafe_allow_html=True)
                ek2.markdown(render_smart_card("SHOWROOM kWh SAVED", f"{total_saved_kwh:,.1f} kWh", "#00e5ff"), unsafe_allow_html=True)
                ek3.markdown(render_smart_card("CO₂e AVOIDED", f"{co2_saved_kg:,.1f} kg", "#b388ff"), unsafe_allow_html=True)
                ek4.markdown(render_smart_card("ANNUALIZED SAVINGS", f"£{annual_saved_gbp:,.0f}/yr", "#ffca28"), unsafe_allow_html=True)

                st.divider()

                # FUN CARBON EQUIVALENCY SHOWCASE
                st.markdown("#### 🌍 FUN CARBON EQUIVALENCY — WHAT HAVE WE SAVED?")
                CARBON_ITEMS = {
                    "🥑 Avocados": (0.42, "avocados", "🥑", "That's a serious amount of smashed avo on toast."),
                    "☕ Oat Milk Flat Whites": (0.35, "flat whites", "☕", "Enough caffeine to power the whole London showroom."),
                    "🍺 Pints of Pub Beer": (0.50, "pints of beer", "🍺", "Cheers to Neat Auto-Standby!"),
                    "📱 Smartphone Full Charges": (0.008, "phone charges", "📱", "Keeping your team's phones at 100%."),
                    "🚗 Petrol Car Miles": (0.27, "miles driven", "🚗", "Miles kept off UK roads."),
                    "🚄 London–Paris Eurostar Trips": (4.10, "Eurostar trips", "🚄", "Cross-Channel trips saved in carbon."),
                    "🍔 Cheeseburgers": (2.50, "cheeseburgers", "🍔", "Equivalent carbon footprint saved."),
                    "🌳 Mature Tree-Days": (0.06, "tree-days", "🌳", "Days of a mature tree absorbing CO₂.")
                }

                fun_c1, fun_c2 = st.columns([1.1, 1.9])
                with fun_c1:
                    chosen_item = st.selectbox("CONVERT SAVED CO₂ INTO:", list(CARBON_ITEMS.keys()), index=0)
                    kg_per_unit, unit_lbl, emoji_icon, tagline = CARBON_ITEMS[chosen_item]
                    equiv_count = co2_saved_kg / kg_per_unit if kg_per_unit > 0 else 0.0
                with fun_c2:
                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, rgba(0, 230, 118, 0.16), rgba(156, 39, 176, 0.22)); backdrop-filter: blur(12px); border: 1px solid rgba(0, 230, 118, 0.4); border-radius: 18px; padding: 22px 28px; display: flex; align-items: center; gap: 22px; box-shadow: 0 10px 30px rgba(0, 230, 118, 0.15);">
                        <div style="font-size: 3.6rem; line-height: 1;">{emoji_icon}</div>
                        <div>
                            <p style="margin:0; font-size: 0.8rem; font-weight: 700; color: #a0a5b5; text-transform: uppercase; letter-spacing: 1.5px;">Showroom Carbon Savings Equivalent</p>
                            <h2 style="margin: 4px 0; font-size: 2.6rem; font-weight: 900; color: #00e676; text-shadow: 0 0 20px rgba(0,230,118,0.4);">{equiv_count:,.0f} {unit_lbl}</h2>
                            <p style="margin:0; font-size: 0.9rem; color: #f0f2f6;">{tagline} ({co2_saved_kg:,.1f} kg CO₂e avoided across {len(room_energy)} rooms)</p>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                st.divider()

                # Animated Donut + Room Breakdown Chart
                ed1, ed2 = st.columns([1, 1.4])
                with ed1:
                    render_animated_donut(
                        title="Whole Showroom 8A–6P Split (kWh)",
                        labels=["Saved via Auto-Standby", "Actual Energy Used"],
                        values=[round(total_saved_kwh, 1), round(total_actual_kwh, 1)],
                        colors=["#00e676", "#7c4dff"],
                        center_value=f"{savings_pct:.0f}%",
                        center_label="Energy Saved",
                        chart_id="energy_savings_donut",
                        height=340
                    )
                with ed2:
                    st.markdown("#### 💷 SHOWROOM SAVINGS VS. ACTUAL COST BY ROOM (£)")
                    st.caption(f"Based on {distinct_days} logged workdays (8 AM – 6 PM) at £{uk_rate_gbp:.2f}/kWh")
                    melt_energy = room_energy.melt(
                        id_vars=['Room'],
                        value_vars=['Actual_GBP', 'Saved_GBP'],
                        var_name='Metric',
                        value_name='GBP'
                    )
                    melt_energy['Metric'] = melt_energy['Metric'].map({
                        'Actual_GBP': 'Actual Cost (£)',
                        'Saved_GBP': 'Saved by Standby (£)'
                    })
                    e_bar = alt.Chart(melt_energy).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6).encode(
                        y=alt.Y('Room:O', sort='-x', title='', axis=alt.Axis(labelColor='#f0f2f6')),
                        x=alt.X('GBP:Q', title='Cost / Savings (£)', axis=alt.Axis(gridColor='rgba(255,255,255,0.05)', labelColor='#a0a5b5')),
                        color=alt.Color(
                            'Metric:N',
                            scale=alt.Scale(domain=['Actual Cost (£)', 'Saved by Standby (£)'], range=['#7c4dff', '#00e676']),
                            legend=alt.Legend(orient='bottom', labelColor='#f0f2f6', title='')
                        ),
                        tooltip=['Room', 'Metric', alt.Tooltip('GBP:Q', format=',.2f', title='£')]
                    ).properties(height=280).configure_view(strokeWidth=0).configure_axis(domain=False)
                    st.altair_chart(e_bar, use_container_width=True)

                st.divider()
                st.markdown("#### 📋 WHOLE SHOWROOM ENERGY LEDGER (8 AM – 6 PM)")
                display_ledger = room_energy[['Room', 'Hardware', 'Active_Hrs', 'Standby_Hrs', 'Saved_kWh', 'Actual_GBP', 'Saved_GBP']].copy()
                display_ledger.columns = ['Room', 'Device Profile', 'Active Hrs', 'Standby Hrs', 'Saved kWh', 'Actual Cost (£)', 'Saved (£)']
                for c in ['Active Hrs', 'Standby Hrs', 'Saved kWh']:
                    display_ledger[c] = display_ledger[c].round(1)
                for c in ['Actual Cost (£)', 'Saved (£)']:
                    display_ledger[c] = display_ledger[c].round(2)
                st.dataframe(display_ledger, use_container_width=True, hide_index=True)
            else:
                st.warning("No 8 AM – 6 PM weekday data found in this analysis window.")

        # --- TAB 5: AI ASSISTANT ---
        with tab5:
            st.markdown("### 💬 Chat with the Showroom")
            st.caption("Ask me about room utilization, air quality, or live availability.")
            
            if "messages" not in st.session_state:
                st.session_state.messages = [
                    {"role": "assistant", "content": "Hello! I am your Neat Showroom Assistant. Ask me things like: \n* *'Which is the most utilized room?'*\n* *'What rooms are available right now?'*\n* *'Which room has the worst air quality?'*"}
                ]

            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            if prompt := st.chat_input("Ask a question about the showroom..."):
                st.session_state.messages.append({"role": "user", "content": prompt})
                with st.chat_message("user"):
                    st.markdown(prompt)

                with st.chat_message("assistant"):
                    response = ""
                    query = prompt.lower()
                    
                    current_status_df = df.sort_values('Timestamp', ascending=False).drop_duplicates('Room')
                    current_status_df['Live Status'] = current_status_df.apply(get_smart_status, axis=1)

                    if "utiliz" in query or "busiest" in query or "popular" in query:
                        pop_room = df.groupby('Room')['People'].sum().idxmax()
                        total_visits = int(df.groupby('Room')['People'].sum().max())
                        response = f"Based on historical data, **{pop_room}** is your most utilized space, with a total detected occupancy count of {total_visits} across all logs."
                    
                    elif "available" in query or "free" in query or "empty" in query:
                        free_rooms = current_status_df[current_status_df['Live Status'] == "🟢 AVAILABLE"]['Room'].tolist()
                        if free_rooms:
                            response = f"Right now, there are {len(free_rooms)} rooms available: **{', '.join(free_rooms)}**."
                        else:
                            response = "It's a full house! All rooms are currently occupied or in use."

                    elif "air" in query or "stuffy" in query or "voc" in query:
                        worst_air = current_status_df.loc[current_status_df['VOC Index'].idxmax()]
                        if worst_air['VOC Index'] > 250:
                            response = f"The air quality in **{worst_air['Room']}** is currently dropping. The VOC index is at {worst_air['VOC Index']:.0f}. You might want to let some fresh air in!"
                        else:
                            response = f"Air quality looks great across the board. The highest VOC level right now is just {worst_air['VOC Index']:.0f} in {worst_air['Room']}."
                    
                    elif "hot" in query or "warm" in query or "temperature" in query:
                        hottest = current_status_df.loc[current_status_df['Temperature'].idxmax()]
                        response = f"The warmest room right now is **{hottest['Room']}** at {hottest['Temperature']:.1f}°C."

                    else:
                        response = "I'm still learning! Try asking me about **availability**, **utilization**, or **air quality**."

                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})

render_main_dashboard()

# ==========================================
# 6. AUTO-PILOT / KIOSK LOOP ENGINE
# ==========================================
if st.session_state.get('autopilot', False):
    time.sleep(10)
    all_rms = sorted(global_df['Room'].unique()) if not global_df.empty else []
    if all_rms: st.session_state.kiosk_idx = (st.session_state.kiosk_idx + 1) % len(all_rms)
    st.rerun()
