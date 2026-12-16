# Ingestion 

- download dataset from 'https://www.kaggle.com/datasets/datasetengineer/logistics-and-supply-chain-dataset'

- run the legacy data server-locally
```
Mac\Linux :
docker run \
  -v mssql_data:/var/opt/mssql \
  -e 'ACCEPT_EULA=Y' \
  -e 'MSSQL_SA_PASSWORD=FdeEnterprisePass123!' \
  -p 127.0.0.1:1433:1433 \
  --name legacy-mssql \
  -d mcr.microsoft.com/mssql/server:2022-latest

Windows :
  docker run ^
  -v mssql_data:/var/opt/mssql ^
  -e "ACCEPT_EULA=Y" ^
  -e "MSSQL_SA_PASSWORD=FdeEnterprisePass123!" ^
  -p 127.0.0.1:1433:1433 ^
  --name legacy-mssql ^
  -d mcr.microsoft.com/mssql/server:2022-latest
```

- install requirements.txt using 
```pip install -r requirements.txt```

```
On Windows, run in PowerShell with WinGet installed:
winget install --id Microsoft.msodbcsql.18 --exact --source winget --accept-package-agreements --accept-source-agreements

On macOS, run in Terminal with Homebrew installed:
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
brew trust --formula microsoft/mssql-release/msodbcsql18
HOMEBREW_ACCEPT_EULA=Y brew install msodbcsql18
This also installs the required unixODBC dependency. Microsoft’s macOS instructions
```

- run the python script/ingest_legacy_data.py

# Connecting to the database

- use VS code extension : "SQL Server (mssql)" by microsoft

# Pinecone connection

https://app.pinecone.io/ > get api key
Use it in .env
run python scripts\ingest_sop_pinecone.py