from pathlib import Path
import pandas as pd
import urllib
import os
from sqlalchemy import create_engine
from dotenv import load_dotenv


script_dir = Path(__file__).resolve().parent
project_root = script_dir.parents[0]

load_dotenv(project_root / '.env')
data_path = project_root / 'data' / 'raw' / 'dynamic_supply_chain_logistics_dataset.csv'

db_host = os.getenv("DB_HOST" , "localhost")
db_port = os.getenv("DB_PORT" , "1433")
db_user = os.getenv("SQL_ADMIN_USER")
db_password = os.getenv("SQL_ADMIN_PASSWORD")


#load the data 
print(f"loading the data from {data_path}")
df = pd.read_csv(data_path)

legacy_mapping = {
    'timestamp': 'TS_UTC',                         # Rename the timestamp column.
    'vehicle_gps_latitude': 'V_LAT',               # Rename vehicle latitude.
    'vehicle_gps_longitude': 'V_LON',              # Rename vehicle longitude.
    'iot_temperature': 'IOT_TEMP_VAL_C',           # Rename the temperature column.
    'cargo_condition_status': 'CGO_COND_CD',       # Rename cargo condition status.
    'risk_classification': 'RISK_CLS_TXT',          # Rename risk classification.
    'delay_probability': 'DELAY_PROB_DEC',         # Rename delay probability.
    'port_congestion_level': 'PRT_CNG_LVL',        # Rename port congestion level.
    'route_risk_level': 'RT_RSK_IDX'               # Rename route risk level.
}

df_legacy = df[list(legacy_mapping.keys())].rename(columns = legacy_mapping)

connection_string = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={db_host},{db_port};"
        f"DATABASE=master;"
        f"UID={db_user};"
        f"PWD={db_password};"
        f"Encrypt=no;"
        f"TrustServerCertificate=yes;"
    )


params = urllib.parse.quote_plus(connection_string)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

table_name = 'TBL_SC_FLEET_HIST_RAW'


print(f"Ingesting into {table_name}. This may take a minute...")


df_legacy.to_sql(
    table_name,            # Destination table name.
    engine,                # Database connection engine to use.
    if_exists='replace',   # Drops an existing table, recreates it, and inserts the rows.
    index=False,           # Excludes pandas' row index from the SQL table.
    schema='dbo'           # Places the table in the dbo namespace within the database.
)


print(f"database loading complete")