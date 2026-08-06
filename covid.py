import requests
import pandas as pd
import datetime
import time

url ='https://covid-api.com/api/reports?iso=USA'

@st.cache_data
def loading_and_processing_data(url):
    request = requests.get(url)
    data = request.json()
    data = data['data'][0]['region']['cities']
    return data

df = pd.DataFrame(loading_and_processing_data(url))
st.text(f'Newly created dataset has {df.shape[0]} rows and {df.shape[1]} columns')
df = df.drop(columns=['confirmed_diff','deaths_diff'])
st.table(df)


'''current = datetime.datetime.strptime("2020-01-30", "%Y-%m-%d")
end = datetime.datetime.strptime("2023-05-30", "%Y-%m-%d")'''
