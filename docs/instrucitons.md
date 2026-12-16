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

https://app.pinecone.io/ > get api key \n
Use it in .env \n
run python scripts\ingest_sop_pinecone.py

## Data Security
Click on file : scripts\setup_security_and_view.sql
VS-code will show you Start button directly on top else run like we were running the commands previously.
Once done, create a new connection now with Agent-Profile
* Profile Name: agent-fde-ro
* Connection Group: Leave it on <Default>
* Input type: Select Parameters (Do not click "Load from Connection String", "Browse Azure", or "Browse Fabric")
* Server name*: localhost
* Port: 1433
* Trust server certificate: 🟩 Check this box / Turn it ON
* Authentication type*: SQL Login
* User name*: USR_FDE_RO
* Password*: AgentPassword2026!
* Save Password: 🟩 Check this box / Turn it ON
* Database name: Type master (or click "Select a database" and select master)
* Encrypt: Change this from Mandatory to Optional (or False)
Connect and test below commands :

-- TEST 1: This SHOULD work perfectly (Access to clean view)
SELECT TOP 5 * FROM FDE_VIEWS.VW_ACTIVE_FLEET;

-- TEST 2: This SHOULD fail instantly (Access to raw legacy table is DENIED)
SELECT TOP 5 * FROM dbo.TBL_SC_FLEET_HIST_RAW;