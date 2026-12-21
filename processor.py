import sqlite3
import pandas as pd
import config

def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gas_stations (
            uni_id TEXT PRIMARY KEY,
            brand TEXT,
            name TEXT,
            price INTEGER,
            address TEXT,
            area_code TEXT,
            fuel_type TEXT,
            lat REAL,
            lon REAL,
            tel TEXT,
            car_wash INTEGER,
            cvs INTEGER,
            maint INTEGER,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uni_id TEXT,
            fuel_type TEXT,
            price INTEGER,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (uni_id) REFERENCES gas_stations(uni_id)
        )
    """)
    conn.commit()
    conn.close()

def save_stations(stations):
    if not stations:
        return
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    for s in stations:
        cursor.execute("""
            INSERT INTO gas_stations (
                uni_id, brand, name, price, address, area_code, fuel_type,
                lat, lon, tel, car_wash, cvs, maint, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(uni_id) DO UPDATE SET
                price=excluded.price,
                address=excluded.address,
                lat=excluded.lat,
                lon=excluded.lon,
                tel=excluded.tel,
                car_wash=excluded.car_wash,
                cvs=excluded.cvs,
                maint=excluded.maint,
                updated_at=CURRENT_TIMESTAMP
        """, (
            s["uni_id"], s["brand"], s["name"], s["price"], s["address"],
            s["area_code"], s["fuel_type"], s["lat"], s["lon"],
            s.get("tel", "N/A"), int(s.get("car_wash", False)),
            int(s.get("cvs", False)), int(s.get("maint", False))
        ))
        cursor.execute("""
            INSERT INTO price_history (uni_id, fuel_type, price)
            VALUES (?, ?, ?)
        """, (s["uni_id"], s["fuel_type"], s["price"]))
    conn.commit()
    conn.close()

def load_stations(area_code=None, fuel_type=None, search_query="", only_car_wash=False, only_cvs=False, sort_by="price", ascending=True):
    conn = sqlite3.connect(config.DB_PATH)
    query = "SELECT * FROM gas_stations WHERE 1=1"
    params = []

    if area_code:
        query += " AND area_code = ?"
        params.append(area_code)
    if fuel_type:
        query += " AND fuel_type = ?"
        params.append(fuel_type)
    if search_query:
        query += " AND (name LIKE ? OR address LIKE ?)"
        params.extend([f"%{search_query}%", f"%{search_query}%"])
    if only_car_wash:
        query += " AND car_wash = 1"
    if only_cvs:
        query += " AND cvs = 1"

    valid_sort = {"price": "price", "name": "name", "brand": "brand"}
    order_col = valid_sort.get(sort_by, "price")
    direction = "ASC" if ascending else "DESC"
    query += f" ORDER BY {order_col} {direction}"

    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def load_price_history(uni_id, fuel_type):
    conn = sqlite3.connect(config.DB_PATH)
    query = """
        SELECT recorded_at, price
        FROM price_history
        WHERE uni_id = ? AND fuel_type = ?
        ORDER BY recorded_at ASC
    """
    df = pd.read_sql_query(query, conn, params=[uni_id, fuel_type])
    conn.close()
    return df

def get_summary_stats(df):
    if df.empty:
        return {"min": 0, "avg": 0, "max": 0, "spread": 0, "cheapest_name": "N/A"}
    min_row = df.loc[df["price"].idxmin()]
    return {
        "min": int(df["price"].min()),
        "avg": round(float(df["price"].mean()), 1),
        "max": int(df["price"].max()),
        "spread": int(df["price"].max() - df["price"].min()),
        "cheapest_name": min_row["name"]
    }