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
