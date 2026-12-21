import streamlit as st
import folium
from streamlit_folium import st_folium
import plotly.express as px
import config
import collector
import processor

st.set_page_config(page_title="Gas Station Finder", page_icon="⛽", layout="wide")
processor.init_db()

st.title("⛽ Gas Station Finder & Analytics")
st.caption("Powered by Korea National Oil Corporation (Opinet) API • Persisted with SQLite")

# --- SIDEBAR ---
st.sidebar.header("1. Region & Fuel")
region_name = st.sidebar.selectbox("Region", list(config.REGION_CODES.keys()), index=1)
fuel_name = st.sidebar.selectbox("Fuel Type", list(config.FUEL_TYPES.keys()))

area_code = config.REGION_CODES[region_name]
fuel_code = config.FUEL_TYPES[fuel_name]

if st.sidebar.button("🔄 Sync Latest Prices", use_container_width=True):
    with st.spinner("Fetching stations & amenities in parallel..."):
        stations, source = collector.fetch_cheapest_stations(area_code, fuel_code)
        processor.save_stations(stations)
        if source == "API":
            st.sidebar.success(f"Synced {len(stations)} stations from Opinet API!")
        else:
            st.sidebar.warning("API unavailable/limit reached. Loaded demo data.")

st.sidebar.divider()
st.sidebar.header("2. Filters & Sorting")
search_text = st.sidebar.text_input("Search Name or Address", placeholder="e.g., Gonjiam")
only_car_wash = st.sidebar.checkbox("Has Car Wash (세차장)")
only_cvs = st.sidebar.checkbox("Has Convenience Store (편의점)")
sort_choice = st.sidebar.selectbox(
    "Sort By",
    ["Price (Lowest First)", "Price (Highest First)", "Brand (A-Z)", "Name (A-Z)"]
)

sort_map = {
    "Price (Lowest First)": ("price", True),
    "Price (Highest First)": ("price", False),
    "Brand (A-Z)": ("brand", True),
    "Name (A-Z)": ("name", True),
}
sort_col, sort_asc = sort_map[sort_choice]

# --- LOAD DATA ---
df = processor.load_stations(
    area_code=area_code,
    fuel_type=fuel_code,
    search_query=search_text,
    only_car_wash=only_car_wash,
    only_cvs=only_cvs,
    sort_by=sort_col,
    ascending=sort_asc
)

if df.empty:
    st.info("No matching stations in local database. Click **'Sync Latest Prices'** in the sidebar.")
    st.stop()

# --- KPI METRICS ---
stats = processor.get_summary_stats(df)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Lowest Price", f"{stats['min']:,} KRW/L", stats["cheapest_name"])
m2.metric("Average Price", f"{stats['avg']:,.1f} KRW/L")
m3.metric("Price Spread", f"{stats['spread']:,} KRW/L", help="Difference between highest and lowest")
m4.metric("Stations Shown", len(df))

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["🗺️ Map & List", "📊 Analytics", "🔍 Station Details & History"])

with tab1:
    col_list, col_map = st.columns([1.2, 1])
    with col_list:
        display_df = df[["brand", "name", "price", "address", "car_wash", "cvs"]].copy()
        display_df["car_wash"] = display_df["car_wash"].apply(lambda x: "✅" if x else "❌")
        display_df["cvs"] = display_df["cvs"].apply(lambda x: "✅" if x else "❌")
        display_df.columns = ["Brand", "Station Name", "Price (KRW)", "Address", "Wash", "CVS"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("📥 Download CSV Report", csv, f"gas_stations_{area_code}.csv", "text/csv")

    with col_map:
        map_df = df.dropna(subset=["lat", "lon"]).copy()
        if map_df.empty:
            st.warning("No valid map coordinates available for these stations.")
        else:
            center_lat = map_df["lat"].mean()
            center_lon = map_df["lon"].mean()
            m = folium.Map(location=[center_lat, center_lon], zoom_start=11)
            min_price = map_df["price"].min()
            for _, row in map_df.iterrows():
                color = "green" if row["price"] == min_price else "blue"
                popup = f"""
                <b>{row['name']}</b><br>
                Brand: {row['brand']}<br>
                Price: <b>{row['price']:,} KRW/L</b><br>
                Tel: {row['tel']}
                """
                folium.Marker(
                    [row["lat"], row["lon"]],
                    popup=popup,
                    tooltip=f"{row['name']} ({row['price']:,} KRW)",
                    icon=folium.Icon(color=color, icon="tint")
                ).add_to(m)
            st_folium(m, width=520, height=420)

with tab2:
    c1, c2 = st.columns(2)
    with c1:
        brand_avg = df.groupby("brand", as_index=False)["price"].mean().sort_values("price")
        fig_bar = px.bar(
            brand_avg,
            x="brand",
            y="price",
            color="price",
            title="Average Price by Brand",
            color_continuous_scale="Teal"
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    with c2:
        fig_hist = px.histogram(
            df,
            x="price",
            nbins=10,
            title="Price Distribution (KRW/L)",
            color_discrete_sequence=["#2E86AB"]
        )
        st.plotly_chart(fig_hist, use_container_width=True)

with tab3:
    selected_name = st.selectbox("Select Station", df["name"].tolist())
    detail_df = df[df["name"] == selected_name]

    if detail_df.empty:
        st.warning("Station details not found. Please select another station.")
    else:
        detail = detail_df.iloc[0]
        d1, d2 = st.columns(2)
        with d1:
            st.subheader(detail["name"])
            st.write(f"**Brand:** {detail['brand']}")
            st.write(f"**Current Price:** {detail['price']:,} KRW/L")
            st.write(f"**Address:** {detail['address']}")
            st.write(f"**Phone:** {detail['tel']}")
            st.write(
                f"**Amenities:** "
                f"{'🚗 Car Wash ' if detail['car_wash'] else ''}"
                f"{'🏪 24h CVS ' if detail['cvs'] else ''}"
                f"{'🔧 Maintenance' if detail['maint'] else ''}"
            )
            st.caption(f"Last updated in SQLite: {detail['updated_at']}")

        with d2:
            hist_df = processor.load_price_history(detail["uni_id"], fuel_code)
            if len(hist_df) > 1:
                fig_line = px.line(
                    hist_df,
                    x="recorded_at",
                    y="price",
                    markers=True,
                    title="Recorded Price Trend"
                )
                st.plotly_chart(fig_line, use_container_width=True)
            else:
                st.info("Sync prices multiple times to see historical price trends for this station.")