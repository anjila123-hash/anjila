import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from pyproj import Transformer
import config

katec_to_wgs84 = Transformer.from_crs(
    "+proj=tmerc +lat_0=38 +lon_0=128 +k=0.9999 +x_0=400000 +y_0=600000 +ellps=bessel +units=m +no_defs +towgs84=-115.80,474.99,674.11,1.16,-2.31,-1.63,6.43",
    "EPSG:4326",
    always_xy=True
)

def convert_katec_to_latlon(x, y):
    try:
        lon, lat = katec_to_wgs84.transform(float(x), float(y))
        return round(lat, 6), round(lon, 6)
    except Exception:
        return 37.365, 127.340

def fetch_station_detail(uni_id):
    """Fetches amenity details (car wash, CVS, phone) for a single station."""
    if not uni_id:
        return {}
    params = {"out": "json", "code": config.OPINET_API_KEY, "id": uni_id}
    try:
        res = requests.get(config.ENDPOINTS["detail_by_id"], params=params, timeout=4)
        res.raise_for_status()
        oil = res.json().get("RESULT", {}).get("OIL", [])
        if oil:
            d = oil[0]
            return {
                "tel": d.get("TEL", "N/A"),
                "car_wash": d.get("CAR_WASH_YN", "N") == "Y",
                "cvs": d.get("CVS_YN", "N") == "Y",
                "maint": d.get("MAINT_YN", "N") == "Y",
                "lpg": d.get("LPG_YN", "N") == "Y"
            }
    except Exception:
        pass
    return {"tel": "N/A", "car_wash": False, "cvs": False, "maint": False, "lpg": False}

def fetch_cheapest_stations(area_code="02", prod_cd="B027", cnt=20):
    params = {
        "out": "json",
        "code": config.OPINET_API_KEY,
        "prodcd": prod_cd,
        "area": area_code,
        "cnt": cnt
    }
    try:
        res = requests.get(config.ENDPOINTS["low_top_20"], params=params, timeout=5)
        res.raise_for_status()
        oil_list = res.json().get("RESULT", {}).get("OIL", [])
        if not oil_list:
            raise ValueError("Empty API response.")

        results = []
        for item in oil_list:
            lat, lon = convert_katec_to_latlon(item.get("GIS_X_COOR", 0), item.get("GIS_Y_COOR", 0))
            brand_code = item.get("POLL_DIV_CD", "ETC")
            results.append({
                "uni_id": item.get("UNI_ID"),
                "brand_code": brand_code,
                "brand": config.BRAND_NAMES.get(brand_code, brand_code),
                "name": item.get("OS_NM"),
                "price": int(item.get("PRICE", 0)),
                "address": item.get("NEW_ADR") or item.get("VAN_ADR", "N/A"),
                "area_code": area_code,
                "fuel_type": prod_cd,
                "lat": lat,
                "lon": lon,
                "tel": "N/A",
                "car_wash": False,
                "cvs": False,
                "maint": False,
            })

        # Parallel fetching of detailed amenities for speed
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_idx = {
                executor.submit(fetch_station_detail, s["uni_id"]): i
                for i, s in enumerate(results)
            }
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                details = future.result()
                results[idx].update(details)

        return results, "API"
    except Exception as e:
        print(f"API Error: {e}. Using advanced demo data.")
        return get_mock_stations(area_code, prod_cd), "DEMO"

def get_mock_stations(area_code, prod_cd):
    return [
        {"uni_id": "A001", "brand_code": "RTE", "brand": "Altteul (Budget)", "name": "Gonjiam Altteul Station", "price": 1545, "address": "Gyeongchung-daero, Gwangju-si, Gyeonggi-do", "area_code": area_code, "fuel_type": prod_cd, "lat": 37.3510, "lon": 127.3450, "tel": "031-761-0001", "car_wash": True, "cvs": True, "maint": False},
        {"uni_id": "A002", "brand_code": "SKE", "brand": "SK Energy", "name": "Dongwon SK Energy", "price": 1579, "address": "Gonjiam-eup, Gwangju-si, Gyeonggi-do", "area_code": area_code, "fuel_type": prod_cd, "lat": 37.3620, "lon": 127.3380, "tel": "031-762-0002", "car_wash": True, "cvs": False, "maint": True},
        {"uni_id": "A003", "brand_code": "SOL", "brand": "S-Oil", "name": "Happy Chowol S-Oil", "price": 1585, "address": "Chowol-eup, Gwangju-si, Gyeonggi-do", "area_code": area_code, "fuel_type": prod_cd, "lat": 37.3750, "lon": 127.3100, "tel": "031-763-0003", "car_wash": False, "cvs": True, "maint": False},
        {"uni_id": "A004", "brand_code": "GSC", "brand": "GS Caltex", "name": "Gwangju Central GS", "price": 1609, "address": "Gwangju-si, Gyeonggi-do", "area_code": area_code, "fuel_type": prod_cd, "lat": 37.3400, "lon": 127.3550, "tel": "031-764-0004", "car_wash": True, "cvs": True, "maint": True},
        {"uni_id": "A005", "brand_code": "HDO", "brand": "Hyundai Oilbank", "name": "Green Valley Oilbank", "price": 1592, "address": "Opo-eup, Gwangju-si, Gyeonggi-do", "area_code": area_code, "fuel_type": prod_cd, "lat": 37.3690, "lon": 127.2950, "tel": "031-765-0005", "car_wash": False, "cvs": False, "maint": True},
    ]