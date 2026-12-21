import os
import sys

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, "gas_stations_adv.db")

# Reads from environment variable first (for Streamlit Cloud Secrets), falls back to string
OPINET_API_KEY = os.getenv("OPINET_API_KEY", "YOUR_OPINET_API_KEY")
BASE_URL = "http://www.opinet.co.kr/api"

ENDPOINTS = {
    "low_top_20": f"{BASE_URL}/lowTop10.do",
    "detail_by_id": f"{BASE_URL}/detailById.do",
}

FUEL_TYPES = {
    "Gasoline (휘발유)": "B027",
    "Diesel (경유)": "D047",
    "Premium Gasoline (고급휘발유)": "B034",
    "LPG": "K015"
}

REGION_CODES = {
    "Seoul (서울)": "01",
    "Gyeonggi (경기)": "02",
    "Incheon (인천)": "03",
    "Busan (부산)": "08",
    "Daegu (대구)": "09",
    "Gwangju (광주)": "10",
    "Daejeon (대전)": "11",
    "Ulsan (울산)": "12",
}

BRAND_NAMES = {
    "SKE": "SK Energy",
    "GSC": "GS Caltex",
    "HDO": "Hyundai Oilbank",
    "SOL": "S-Oil",
    "RTE": "Altteul (Budget)",
    "RTX": "Expressway Altteul",
    "NHO": "NH-Oil",
    "ETC": "Independent"
}