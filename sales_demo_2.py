import os
import pandas as pd
import numpy as np
import datetime as dt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import plotly.express as px
import streamlit as st

# --- STREAMLIT UI SETUP ---
st.set_page_config(page_title="Customer Segmentation", layout="wide")
st.title("🎯 Customer Segmentation & RFM Analysis")
st.markdown("Using K-Means Clustering to identify customer purchasing behaviors.")

# --- 1. DATA LOADING ---
file_path = r"C:\Users\prasa\OneDrive\Documents\sales_data"
files_list = os.listdir(file_path)

csv_file = None
for file in files_list:
    if file.endswith('.csv'):
        csv_file = os.path.join(file_path, file)
        break

@st.cache_data
def load_csv(filepath):
    # Added error handling in case the file doesn't exist
    if filepath is None:
        return pd.DataFrame()
    
    dataframe = pd.read_csv(filepath)
    dataframe["invoice_date"] = pd.to_datetime(dataframe["invoice_date"], format='%d-%m-%Y')
    return dataframe

df = load_csv(csv_file)

if df.empty:
    st.error("No CSV found. Please check your folder path.")
    st.stop()

# --- 2. RFM CALCULATION ---
df['Total_Value'] = df['quantity'] * df['price']
snapshot_date = df['invoice_date'].max() + dt.timedelta(days=1)

rfm_df = df.groupby('customer_id').agg({
    'invoice_date': lambda x: (snapshot_date - x.max()).days,  
    'invoice_no': 'nunique',                                   
    'Total_Value': 'sum'                                       
}).reset_index()

rfm_df.rename(columns={
    'invoice_date': 'Recency',
    'invoice_no': 'Frequency',
    'Total_Value': 'Monetary'
}, inplace=True)

with st.expander("🔍 View Raw RFM Data"):
    st.dataframe(rfm_df.head(10), use_container_width=True)

# --- 3. MACHINE LEARNING: FEATURE SCALING ---
features = ['Recency', 'Frequency', 'Monetary']
X = rfm_df[features]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# --- 4. MACHINE LEARNING: ELBOW METHOD ---
inertia_values = []
k_range = range(1, 11)

for k in k_range:
    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
    kmeans.fit(X_scaled)
    inertia_values.append(kmeans.inertia_)

st.markdown("---")
col1, col2 = st.columns(2)

with col1:
    st.subheader("1. The Elbow Method")
    elbow_df = pd.DataFrame({'Clusters (k)': k_range, 'Inertia': inertia_values})
    fig_elbow = px.line(elbow_df, x='Clusters (k)', y='Inertia', markers=True)
    st.plotly_chart(fig_elbow, use_container_width=True)

# --- 5. FINAL K-MEANS MODEL ---
optimal_k = 4 # You can adjust this based on what the elbow curve shows!
final_kmeans = KMeans(n_clusters=optimal_k, random_state=42, n_init=10)
rfm_df['Cluster'] = final_kmeans.fit_predict(X_scaled)

with col2:
    st.subheader("2. Segment Profiles (Averages)")
    segment_profiles = rfm_df.groupby('Cluster')[features].mean().reset_index()
    # Format the monetary column to look like currency
    segment_profiles['Monetary'] = segment_profiles['Monetary'].apply(lambda x: f"${x:,.2f}")
    st.dataframe(segment_profiles, use_container_width=True)

# --- 6. 3D VISUALIZATION ---
st.markdown("---")
st.subheader("3. Interactive 3D Segment Map")
fig_3d = px.scatter_3d(
    rfm_df, 
    x='Recency', 
    y='Frequency', 
    z='Monetary',
    color=rfm_df['Cluster'].astype(str), # Convert to string so Plotly uses distinct colors, not a gradient
    title='Customer Segments based on RFM',
    opacity=0.8
)
st.plotly_chart(fig_3d, use_container_width=True)