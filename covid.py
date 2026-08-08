import streamlit as st
import requests
import pandas as pd
import datetime
import pydeck as pdk
import matplotlib.pyplot as plt

country = "USA"
MAX_RANGE_DAYS = 10

#App functionality
def clamp_range(date_range, max_days=MAX_RANGE_DAYS):
    start, end = date_range
    if (end - start).days > max_days: end = start + datetime.timedelta(days=max_days); st.warning(f"Range limited to {max_days} days to avoid excessive API calls.")
    return start, end

def pick_date_range(label, key):
    picked = st.date_input(label, value=(datetime.date(2023, 1, 1), datetime.date(2023, 3, 9)), min_value=datetime.date(2020, 1, 30), max_value=datetime.date(2023, 3, 9), key=key)
    if len(picked) == 2: return clamp_range(picked)
    st.caption("Pick an end date to complete the range.")
    return picked[0], picked[0]

def make_autopct(values):
    total = sum(values)
    return lambda pct: f"{int(round(pct * total / 100.0)):,}\n({pct:.1f}%)"

@st.cache_data
def loading_and_processing_data():
    url = "https://covid-api.com/api/reports?iso=USA"
    request = requests.get(url)
    return request.json()["data"]

@st.cache_data
def filtered_data(isos,date):
    data=[]
    for iso in isos:
        url = f"https://covid-api.com/api/reports?iso={iso}&date={date}"
        request = requests.get(url)
        d =request.json()["data"]
        data.extend(d)
    return data

@st.cache_data
def filtered_data_range(isos, start_date, end_date):
    data = []
    dates = pd.date_range(start_date, end_date).strftime("%Y-%m-%d")
    for date in dates:
        for iso in isos:
            url = f"https://covid-api.com/api/reports?iso={iso}&date={date}"
            request = requests.get(url)
            d = request.json()["data"]
            data.extend(d)
    return data

def build_df(data):
    rows = []
    for region in data:
        date = region["date"]
        country= region["region"]["name"]
        province = region["region"]["province"]
        cities = region["region"]["cities"]
        if cities:
            for city in cities:
                rows.append({
                    "date": date,
                    "province": province,
                    "country":country,
                    "city": city["name"],
                    "confirmed": city["confirmed"],
                    "deaths": city["deaths"],
                    "confirmed_diff": city["confirmed_diff"],
                    "deaths_diff": city["deaths_diff"],
                    "lat": float(city["lat"]) if city["lat"] else None,
                    "long": float(city["long"]) if city["long"] else None,
                })
        else:
            rows.append({
                "date": date,
                "country": country,
                "province": province,
                "city": None,
                "confirmed": region["confirmed"],
                "deaths": region["deaths"],
                "confirmed_diff": region["confirmed_diff"],
                "deaths_diff": region["deaths_diff"],
                "lat": float(region["region"]["lat"]) if region["region"]["lat"] else None,
                "long": float(region["region"]["long"]) if region["region"]["long"] else None,
            })
    return pd.DataFrame(rows)

@st.cache_data
def extract_country():
    url = "https://covid-api.com/api/reports"
    r = requests.get(url)
    data = r.json()["data"]
    country_to_iso = {}
    for key in data:
        name = key["region"]["name"]
        iso=key["region"]["iso"]
        country_to_iso[name] = iso
    
    return country_to_iso

@st.cache_data
def extract_province(isos):
    data =[]
    for iso in isos:
        url = f"https://covid-api.com/api/reports?iso={iso}"
        r = requests.get(url)
        data.extend(r.json()["data"])
    names = []
    for key in data:
        province = key["region"]["province"]
        names.append(province)
    names = set(names)
    return sorted(names)

@st.cache_data
def extract_city(isos, provinces):
    data = []
    for iso in isos:
        url = f"https://covid-api.com/api/reports?iso={iso}"
        r = requests.get(url)
        data.extend(r.json()["data"])

    names = []
    for entry in data:
        province = entry["region"]["province"]
        if provinces and province not in provinces:
            continue

        for city in entry["region"]["cities"]:
            names.append(city["name"])

    return sorted(set(names))


#app init
st.set_page_config(page_title="Covid-19 stats",
page_icon="https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRUEkjhIEhCnMVEUa_qKRd2VIyWLxosAODnhjDiQek1fg&s=10"
,layout="wide")
title = st.empty()
title.title("Covid-19 data")

#Sidebar and filters
with st.sidebar:
    st.title("Data Filters")

    section = st.radio("Page", ["Overall", "Charts", "Map", "Info"])

    country = extract_country()
    selected_countries = st.multiselect(label="Choose a country to display",options=sorted(country.keys()),default=["US"])
    selected_isos = [country[name] for name in selected_countries]
    province_options = extract_province(tuple(selected_isos))
    if not province_options:
        st.caption("No cities available for this selection.")
    province = st.multiselect(label="chose a province to display",options=province_options)
    
    city_options = extract_city(tuple(selected_isos), tuple(province))
    if not city_options:
        st.caption("No cities available for this selection.")
    city = st.multiselect(label="Choose a city to display", options=city_options, disabled=(len(city_options) == 0))

    st.divider()

    if section == "Overall":
        date = st.date_input("data to the date:",datetime.date(2023, 3, 9),min_value=datetime.date(2020, 1, 30),max_value=datetime.date(2023, 3, 9))
    elif section == "Charts":
        date_range = pick_date_range("Date range:", "charts_range")
    elif section == "Map":
        map_mode = st.radio("Map date mode", ["Static date", "Date range"])
        if map_mode == "Static date":
            date = st.date_input("Date to see:",datetime.date(2023, 3, 9),min_value=datetime.date(2020, 1, 30),max_value=datetime.date(2023, 3, 9))
        else:
            date_range = pick_date_range("Date range:", "map_range")

st.caption(f"Countries shown: {', '.join(selected_countries) if selected_countries else 'None selected'}")

#pages
if section == "Overall":
    sub_df = build_df(filtered_data(selected_isos,date))

    if not sub_df.empty:
        sub_df["date"] = pd.to_datetime(sub_df["date"],format="%Y-%m-%d")
        sub_df = sub_df.dropna(subset=["confirmed", "deaths"])
        if province:
            sub_df = sub_df[sub_df["province"].isin(province)]
        if city:
            sub_df = sub_df[sub_df["city"].isin(city)]

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Confirmed", int(sub_df["confirmed"].sum()))
        col2.metric("Total Deaths", int(sub_df["deaths"].sum()))
        rate = sub_df["deaths"].sum() / sub_df["confirmed"].sum() if sub_df["confirmed"].sum() > 0 else 0
        col3.metric("Fatality Rate", f"{rate:.2%}")

        if len(selected_countries) > 1:
            st.subheader("Totals by country")
            country_totals = sub_df.groupby("country")[["confirmed", "deaths"]].sum()
            country_totals["fatality_rate"] = (country_totals["deaths"] / country_totals["confirmed"]).fillna(0)
            st.dataframe(country_totals)

        page_size = 30
        display_df = sub_df[["date", "country", "province", "city", "confirmed", "deaths", "confirmed_diff", "deaths_diff"]]
        total_rows = len(display_df)
        total_pages = max(1, -(-total_rows // page_size))

        table_slot = st.empty()

        col_a, col_b = st.columns([1, 5])
        with col_a:
            page = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)

        start = (page - 1) * page_size
        end = start + page_size

        table_slot.table(display_df.iloc[start:end])
        st.caption(f"Showing rows {start + 1}-{min(end, total_rows)} of {total_rows}")
    else:
        st.warning("No data returned for this date or location.")

elif section == "Charts":
    st.subheader(f"Showing data from {date_range[0]} to {date_range[1]}")

    chart_type = st.selectbox("Chart type", ["Bar", "Line", "Circle"])

    range_data = filtered_data_range(selected_isos, date_range[0], date_range[1])
    chart_df = build_df(range_data)

    if not chart_df.empty:
        chart_df["date"] = pd.to_datetime(chart_df["date"],format="%Y-%m-%d")
        chart_df = chart_df.dropna(subset=["confirmed", "deaths"])
        if province:
            chart_df = chart_df[chart_df["province"].isin(province)]
        if city:
            chart_df = chart_df[chart_df["city"].isin(city)]

        multi_country = len(selected_countries) > 1

        if chart_type in ("Bar", "Line"):
            if multi_country:
                confirmed_by_country = chart_df.pivot_table(index="date", columns="country", values="confirmed_diff", aggfunc="sum")
                deaths_by_country = chart_df.pivot_table(index="date", columns="country", values="deaths_diff", aggfunc="sum")

                st.write("Confirmed cases by country")
                if chart_type == "Bar":
                    st.bar_chart(confirmed_by_country)
                else:
                    st.line_chart(confirmed_by_country)

                st.write("Deaths by country")
                if chart_type == "Bar":
                    st.bar_chart(deaths_by_country)
                else:
                    st.line_chart(deaths_by_country)
            else:
                daily = chart_df.groupby("date")[["confirmed_diff", "deaths_diff"]].sum()
                if chart_type == "Bar":
                    st.bar_chart(daily)
                else:
                    st.line_chart(daily)

        else:
            fig, ax = plt.subplots(figsize=(4, 4))
            if multi_country:
                totals = chart_df.groupby("country")["confirmed_diff"].sum()
                ax.pie(totals, labels=totals.index, autopct=make_autopct(totals))
                ax.set_title("Total confirmed cases by country")
            else:
                totals = chart_df[["confirmed_diff", "deaths_diff"]].sum()
                totals.index = ["Confirmed", "Deaths"]
                ax.pie(totals, labels=totals.index, autopct=make_autopct(totals))
                ax.set_title("Confirmed vs deaths")

            pie_col, _ = st.columns([1, 2])
            with pie_col:
                st.pyplot(fig)
    else:
        st.warning("No data returned for this range or location.")

elif section == "Map":
    if map_mode == "Static date":
        sub_df = build_df(filtered_data(selected_isos,date))

        if not sub_df.empty:
            sub_df["date"] = pd.to_datetime(sub_df["date"],format="%Y-%m-%d")
            sub_df = sub_df.dropna(subset=["confirmed", "deaths"])
            if province:
                sub_df = sub_df[sub_df["province"].isin(province)]
            if city:
                sub_df = sub_df[sub_df["city"].isin(city)]

            map_df = sub_df.dropna(subset=["lat", "long"])

            if not map_df.empty:
                layer = pdk.Layer("ScatterplotLayer",data=map_df,get_position="[long, lat]",get_radius="confirmed / 10",
                get_fill_color="[255, 80, 80, 140]",pickable=True,)

                view_state = pdk.ViewState(latitude=39.8283,longitude=-98.5795,zoom=3,)

                st.pydeck_chart(pdk.Deck(layers=[layer],initial_view_state=view_state,
                    tooltip={"text": "{city}, {province}\nConfirmed: {confirmed}"}))
            else:
                st.info("No location data available to plot for this selection.")
        else:
            st.warning("No data returned for this date or location.")

    else:
        range_data = filtered_data_range(selected_isos, date_range[0], date_range[1])
        sub_df = build_df(range_data)

        if not sub_df.empty:
            sub_df["date"] = pd.to_datetime(sub_df["date"],format="%Y-%m-%d")
            sub_df = sub_df.dropna(subset=["confirmed", "deaths"])
            if province:
                sub_df = sub_df[sub_df["province"].isin(province)]
            if city:
                sub_df = sub_df[sub_df["city"].isin(city)]

            map_df = sub_df.dropna(subset=["lat", "long"])

            if not map_df.empty:
                grouped = map_df.groupby(["province", "city", "lat", "long"], dropna=False)[["confirmed_diff", "deaths_diff"]].sum().reset_index()
                grouped["confirmed_diff"] = grouped["confirmed_diff"].clip(lower=0)

                layer = pdk.Layer("ScatterplotLayer",data=grouped,get_position="[long, lat]",get_radius="confirmed_diff / 2",
                 get_fill_color="[255, 80, 80, 140]",pickable=True,)

                view_state = pdk.ViewState(
                    latitude=39.8283,
                    longitude=-98.5795,
                    zoom=3,
                )

                st.pydeck_chart(pdk.Deck(
                    layers=[layer],
                    initial_view_state=view_state,
                    tooltip={"text": "{city}, {province}\nNew confirmed in range: {confirmed_diff}"}
                ))
            else:
                st.info("No location data available to plot for this selection.")
        else:
            st.warning("No data returned for this range or location.")

elif section == "Info":
    st.write("This app lets you explore US COVID-19 case data by date, province, and city, "
             "with a table view, trend charts, and a map, using data from covid-api.com.")

st.divider()

df = pd.DataFrame(loading_and_processing_data())
st.text(f"Original df has {df.shape[0]} rows and {df.shape[1]} columns")