import requests
import json
import pandas as pd
import os


def extract():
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
    print (response_data)
    # Get access token from the response
    access_token = response_data['access_token']
    instance_url = response_data['instance_url']
    # Execute SAQL query
    api_url = '/services/data/v56.0/wave/lenses'
    query_url = instance_url + api_url
    headers = {
        'Authorization': 'Bearer ' + access_token,
        'Content-Type': 'application/json'
    }
    response = requests.get(query_url, headers=headers).json()

    # Extract
    total_response_size = response['totalSize']
    print ('Total Lenses: '+str(total_response_size))
    lenses_processed = 0
    list_of_dicts = []
    while lenses_processed < total_response_size:
        # print (json.dumps(response.json(), indent=2))
        lenses_processed = lenses_processed + len(response['lenses'])
        print ('lenses: '+str(lenses_processed))
        for lens in response['lenses']:
            # print (lens)
            try:
                createdBy = lens['createdBy']['name']
            except:
                createdBy = None
            try:
                createdDate = lens['createdDate']
            except:
                createdDate = None
            try:
                url = lens['url']
            except:
                url = None
            try:
                refreshDate = lens['refreshDate']
            except:
                refreshDate = None
            try:
                label = lens['label']
            except:
                label = None
            try:
                lastAccessedDate = lens['lastAccessedDate']
            except:
                lastAccessedDate = None
            try:
                lastModifiedBy = lens['lastModifiedBy']['name']
            except:
                lastModifiedBy = None
            try:
                lastModifiedDate = lens['lastModifiedDate']
            except:
                lastModifiedDate = None    
            try:
                name = lens['name']
            except:
                name = None
            try:
                id = lens['id']
            except:
                id = None
            try:
                type_ = lens['type']
            except:
                type_ = None
            try:
                visualizationType = lens['visualizationType']
            except:
                visualizationType = None
            dataset_names = []
            dataset_labels = []
            dataset_ids = []
            for dataset in lens['datasets']:
                # print (dataset)
                try:
                    dataset_names.append(dataset['name'])
                except KeyError:
                    dataset_names.append('NO DATASET NAME')
                dataset_ids.append(dataset['id'])

            
            list_of_dicts.append({
                'id':id,
                'name':name,
                'label':label, # original dataset name?
                'createdDate':createdDate,
                'lastModifiedDate':lastModifiedDate,
                'type':type_,
                'refreshDate':refreshDate,
                'lastAccessedDate':lastAccessedDate,
                'createdBy':createdBy,
                'lastModifiedBy':lastModifiedBy,
                'url':url,   
                'visualizationType':visualizationType,      
                'dataset_names':dataset_names,       
                'dataset_ids':dataset_ids,  
                
                })
        if response['nextPageUrl'] != None:
            response = requests.get(instance_url + response['nextPageUrl'], headers=headers).json()

    # format and save
    df = pd.DataFrame(list_of_dicts)
    df['createdDate'] = pd.to_datetime(df['createdDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['refreshDate'] = pd.to_datetime(df['refreshDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastAccessedDate'] = pd.to_datetime(df['lastAccessedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastModifiedDate'] = pd.to_datetime(df['lastModifiedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    # df['lastQueriedDate'] = pd.to_datetime(df['lastQueriedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    # df.to_csv('Lenses.csv',index=False)
    return df


if __name__ == "__main__":
    extract()
