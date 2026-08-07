import streamlit as st
import requests
import pandas as pd
import datetime

country = 'USA'
#page init
st.set_page_config(page_title='Covid-19 stats',
page_icon='https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRUEkjhIEhCnMVEUa_qKRd2VIyWLxosAODnhjDiQek1fg&s=10'
,layout='wide')
title = st.empty()
title.title('Covid-19 data')

#extraction of data and creation of df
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

@st.cache_data
def extract_country(): #dict
    url = 'https://covid-api.com/api/reports'
    r = requests.get(url)
    data = r.json()['data']
    country_to_iso = {}
    for key in data:
        name = key['region']['name']
        iso=key['region']['iso']
        country_to_iso[name] = iso
    
    return country_to_iso

@st.cache_data
def extract_province(isos):#set
    data =[]
    for iso in isos:
        url = f'https://covid-api.com/api/reports?iso={iso}'
        r = requests.get(url)
        data.extend(r.json()['data'])
    names = []
    for key in data:
        province = key['region']['province']
        names.append(province)
    names = set(names)
    return sorted(names)

@st.cache_data
def extract_city(isos, provinces):#set
    data = []
    for iso in isos:
        url = f'https://covid-api.com/api/reports?iso={iso}'
        r = requests.get(url)
        data.extend(r.json()['data'])

    names = []
    for entry in data:
        province = entry['region']['province']
        if provinces and province not in provinces:
            continue  # skip provinces the user didn't select

        for city in entry['region']['cities']:
            names.append(city['name'])

    return sorted(set(names))

#filters
with st.sidebar:
    st.title('Data Filters')
    d = st.date_input("Date to see:",datetime.date(2023, 3, 9),min_value=datetime.date(2020, 1, 30),max_value=datetime.date(2023, 3, 9))
    
    #country selector
    country = extract_country()
    selected_countries = st.multiselect(label='Choose a country to display',options=sorted(country.keys()))
    selected_isos = [country[name] for name in selected_countries]
    #province selector
    province_options = extract_province(tuple(selected_isos))
    if not province_options:
        st.caption("No cities available for this selection.")
    province = st.multiselect(label='chose a province to display',options=province_options) #tuple are the args that can be cached
    
    city_options = extract_city(tuple(selected_isos), tuple(province))
    if not city_options:
        st.caption("No cities available for this selection.")
    city = st.multiselect(label='Choose a city to display', options=city_options, disabled=(len(city_options) == 0))



#main
data = loading_after_date(d)
sub_df = build_df(data)

if not sub_df.empty:
    sub_df['date'] = pd.to_datetime(sub_df['date'],format='%Y-%m-%d')
    sub_df = sub_df.dropna(subset=['confirmed', 'deaths'])
    st.table(sub_df)
else:
    st.warning("No data returned for this date.")


#basic answers for 1 question
df = pd.DataFrame(loading_and_processing_data())
st.text(f'Original df has {df.shape[0]} rows and {df.shape[1]} columns')