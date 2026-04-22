import pandas as pd
import numpy as np
import os
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

# --- CONFIGURATION ---
INPUT_FILE = r"D:\Projects\Luxury_Housing_Blr\Luxury_Housing_Bangalore.csv"
OUTPUT_FILE = r"D:\Projects\Luxury_Housing_Blr\Final_Cleaned_Housing_Data.csv"

# 1. Load the file
if not os.path.exists(INPUT_FILE):
    raise FileNotFoundError(f"Could not find {INPUT_FILE}")

print(f"Loading {INPUT_FILE}...")
housing_df = pd.read_csv(INPUT_FILE)

# 2. Data Cleaning
# Clean Ticket Price
housing_df["Ticket_Price_Cr"] = housing_df["Ticket_Price_Cr"].astype(str).str.extract(r'(\d+\.\d+)').astype(float)
housing_df["Ticket_Price_Cr"] = pd.to_numeric(housing_df["Ticket_Price_Cr"], errors='coerce')

# Clean Date and Split into Day, Month, Year
# CRITICAL: Added dayfirst=True to handle 31-03-2025 correctly
housing_df['Purchase_Quarter'] = housing_df['Purchase_Quarter'].astype(str).str.strip()
housing_df['Purchase_Date_Obj'] = pd.to_datetime(housing_df['Purchase_Quarter'], dayfirst=True, errors='coerce')

# Report parsing results
failed_dates = housing_df['Purchase_Date_Obj'].isna().sum()
print(f"Dates successfully parsed: {len(housing_df) - failed_dates}")
print(f"Dates failed to parse: {failed_dates}")

# Extract components (Only if they parsed correctly)
housing_df['Day'] = housing_df['Purchase_Date_Obj'].dt.day.fillna(0).astype(int)
housing_df['Month'] = housing_df['Purchase_Date_Obj'].dt.month.fillna(0).astype(int)
housing_df['Year'] = housing_df['Purchase_Date_Obj'].dt.year.fillna(0).astype(int)

# Convert categorical columns
cat_cols = ['Micro_Market', 'Project_Name', 'Developer_Name', 'Configuration', 
            'Transaction_Type', 'Buyer_Type', 'Possession_Status', 
            'Sales_Channel', 'NRI_Buyer']
for col in cat_cols:
    if col in housing_df.columns:
        housing_df[col] = housing_df[col].astype('category')

# Fill missing values
housing_df['Ticket_Price_Cr'] = housing_df['Ticket_Price_Cr'].fillna(housing_df['Ticket_Price_Cr'].median())
housing_df['Unit_Size_Sqft'] = housing_df['Unit_Size_Sqft'].fillna(housing_df['Unit_Size_Sqft'].median())
housing_df['Amenity_Score'] = housing_df['Amenity_Score'].fillna(housing_df['Amenity_Score'].median())
housing_df['Buyer_Comments'] = housing_df['Buyer_Comments'].fillna("None")

# Drop the helper object column before saving
housing_df.drop(columns=['Purchase_Date_Obj'], inplace=True)

# 3. Save locally
housing_df.to_csv(OUTPUT_FILE, index=False)
print(f"File exported successfully to {OUTPUT_FILE}!")

# 4. Database Push
username = "YOUR_USERNAME"
password = quote_plus("YOUR_PASSWORD") 
host = "localhost" 
db_name = f"housing_data_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}"

engine = create_engine(f"mysql+mysqlconnector://{username}:{password}@{host}/")

with engine.connect() as conn:
    conn.execute(text(f"CREATE DATABASE {db_name}"))
    print(f"Database {db_name} created!")

db_engine = create_engine(f"mysql+mysqlconnector://{username}:{password}@{host}/{db_name}")
housing_df.to_sql('luxury_housing', con=db_engine, if_exists='replace', index=False)

print(f"Table 'luxury_housing' inserted into {db_name} successfully.")
