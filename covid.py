import streamlit as st
import requests
import pandas as pd
import datetime

@st.cache_data
def loading_and_processing_data():
    url = 'https://covid-api.com/api/reports?iso=USA'
    request = requests.get(url)
    return request.json()['data']

@st.cache_data
def loading_after_date(date):
    url = f'https://covid-api.com/api/reports?iso=USA&date={date}'
    request = requests.get(url)
    return request.json()['data']

def build_df(data):
    rows = []
    for region in data:
        date = region['date']
        province = region['region']['province']
        cities = region['region']['cities']

        if cities:
            for city in cities:
                rows.append({
                    'date': date,
                    'province': province,
                    'city': city['name'],
                    'confirmed': city['confirmed'],
                    'deaths': city['deaths'],
                    'confirmed_diff': city['confirmed_diff'],
                    'deaths_diff': city['deaths_diff'],
                })
        else:
            rows.append({
                'date': date,
                'province': province,
                'city': None,  # or 'N/A', your call
                'confirmed': region['confirmed'],
                'deaths': region['deaths'],
                'confirmed_diff': region['confirmed_diff'],
                'deaths_diff': region['deaths_diff'],
            })
    return pd.DataFrame(rows)

d = st.date_input("Date to see:",datetime.date(2023, 3, 9),min_value=datetime.date(2020, 1, 30),max_value=datetime.date(2023, 3, 9))
st.write("Covid statistics for:", d)

data = loading_after_date(d)
sub_df = build_df(data)

if not sub_df.empty:
    sub_df['date'] = pd.to_datetime(sub_df['date'],format='%Y-%m-%d')
    sub_df = sub_df.dropna(subset=['confirmed', 'deaths'])
    st.table(sub_df)
else:
    st.warning("No data returned for this date.")

df = pd.DataFrame(loading_and_processing_data())
st.text(f'Original df has {df.shape[0]} rows and {df.shape[1]} columns')