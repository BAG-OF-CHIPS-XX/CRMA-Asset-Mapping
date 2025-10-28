import requests
import json
import pandas as pd
import os


def authenticate_with_sf():
    # Authenticate with Salesforce
    data = {
        'grant_type': 'password',
        'client_id': os.environ.get('sfdc_client_id'),
        'client_secret': os.environ.get('sfdc_client_secret'),
        'username': os.environ.get('sfdc_username'),
        'password': os.environ.get('sfdc_password') + os.environ.get('sfdc_token')
    }
    response = requests.post('https://login.salesforce.com/services/oauth2/token',
                            data=data,
                            headers={'Content-Type': 'application/x-www-form-urlencoded'})
    response_data = response.json()
    # print (response_data)
    # Get access token from the response
    access_token = response_data['access_token']
    instance_url = response_data['instance_url']
    # Execute SAQL query

    headers = {
        'Authorization': 'Bearer ' + access_token,
        'Content-Type': 'application/json'
    }
    return headers,instance_url



def extract():
    headers,instance_url = authenticate_with_sf()
    api_url = '/services/data/v56.0/wave/datasets'
    query_url = instance_url + api_url
    response = requests.get(query_url, headers=headers).json()

    # Extract
    total_response_size = response['totalSize']
    print ('Total Datasets: '+str(total_response_size))
    datasets_processed = 0
    list_of_dicts = []
    while datasets_processed < total_response_size:
        # print (json.dumps(response.json(), indent=2))
        datasets_processed = datasets_processed + len(response['datasets'])
        print ('Datasets Processed: '+str(datasets_processed))
        for dataset in response['datasets']:
            # print (dataset)
            try:
                createdBy = dataset['createdBy']['name']
            except:
                createdBy = None
            try:
                createdDate = dataset['createdDate']
            except:
                createdDate = None
            try:
                currentVersionUrl = dataset['currentVersionUrl']
            except:
                currentVersionUrl = None
            try:
                dataRefreshDate = dataset['dataRefreshDate']
            except:
                dataRefreshDate = None
            try:
                label = dataset['label']
            except:
                label = None
            try:
                lastAccessedDate = dataset['lastAccessedDate']
            except:
                lastAccessedDate = None
            try:
                lastModifiedBy = dataset['lastModifiedBy']['name']
            except:
                lastModifiedBy = None
            try:
                lastModifiedDate = dataset['lastModifiedDate']
            except:
                lastModifiedDate = None
            try:
                lastQueriedDate = dataset['lastQueriedDate']
            except:
                lastQueriedDate = None
            try:
                name = dataset['name']
            except:
                name = None
            try:
                id = dataset['id']
            except:
                id = None
            try:
                resp2 = requests.get(instance_url+f'/services/data/v56.0/wave/datasets/{id}', headers=headers).json()
                currentVersionTotalRowCount = resp2['currentVersionTotalRowCount']
            except:
                currentVersionTotalRowCount = None

            list_of_dicts.append({
                'id':id,
                'name':name,
                'label':label, # original dataset name?
                'createdDate':createdDate,
                'lastModifiedDate':lastModifiedDate,
                'lastQueriedDate':lastQueriedDate,
                'dataRefreshDate':dataRefreshDate,
                'lastAccessedDate':lastAccessedDate,
                'createdBy':createdBy,
                'lastModifiedBy':lastModifiedBy,
                'currentVersionUrl':currentVersionUrl,    
                'currentVersionTotalRowCount':currentVersionTotalRowCount,        
                })
        if response['nextPageUrl'] != None:
            response = requests.get(instance_url + response['nextPageUrl'], headers=headers).json()

    # format and save
    df = pd.DataFrame(list_of_dicts)
    df['createdDate'] = pd.to_datetime(df['createdDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['dataRefreshDate'] = pd.to_datetime(df['dataRefreshDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastAccessedDate'] = pd.to_datetime(df['lastAccessedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastModifiedDate'] = pd.to_datetime(df['lastModifiedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastQueriedDate'] = pd.to_datetime(df['lastQueriedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    # df.to_csv('Datasets.csv',index=False)
    return df


if __name__ == "__main__":
    extract()
