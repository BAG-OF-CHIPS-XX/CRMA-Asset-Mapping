import requests
import json
import pandas as pd
import os
from tqdm import tqdm
import html
import re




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




def get_urls(asset_type,headers,instance_url):
    api_url = f'/services/data/v56.0/wave/{asset_type}'
    query_url = instance_url + api_url
    response = requests.get(query_url, headers=headers).json()
    dashboard_ids = []
    # Extract
    if asset_type == 'recipes':
        total_response_size = response['totalSize']
        print (f'Total {asset_type}: {str(total_response_size)}')
        print (f'Extracting {asset_type} URLs..')
        dashboards_processed = 0
        while dashboards_processed < total_response_size: # uncomment the loop and move below code over after testing 
        # print (json.dumps(response.json(), indent=2))
            dashboards_processed = dashboards_processed + len(response[asset_type])
            for dashboard in response[asset_type]:
                try:
                    id = dashboard['url']
                except:
                    print (f'no {asset_type} url')
                dashboard_ids.append(id)
            if response['nextPageUrl'] != None:
                response = requests.get(instance_url + response['nextPageUrl'], headers=headers).json()
    elif asset_type == 'dataflows':
        for dashboard in response[asset_type]:
            try:
                id = dashboard['url']
            except:
                print (f'no {asset_type} url')
            dashboard_ids.append(id)
    return dashboard_ids



def clean_fields(original_list):
    result_list = []
    for element in original_list:
        if element!='*'and element!='{' and element !='': #'{' is lazy coding because I dont want to debug my if not statements in aggregateflex_query_parser
            if isinstance(element, str):
                result_list.append(element)
            elif isinstance(element, list) and element:  # Check if it's a non-empty list
                for sub_element in element:
                    result_list.append(sub_element)
    return result_list




def extract(asset_type):
    # format and save
    headers,instance_url = authenticate_with_sf()
    dashboard_ids = get_urls(asset_type,headers,instance_url)
    dashboard_fields = []
    # print(dashboard_ids)
    # dashboard_ids = ['/services/data/v58.0/wave/recipes/05v1B000000KyoLQAS?format=R3'] # use for testing 
    for id in tqdm(dashboard_ids, desc=f"Processing {asset_type} Fields", unit="id"):
        print (id)
        if not '?' in id: # urls withou ? dont have node objects, so get the r3 format with nodes, I think these objects are recipies that never ran
            id = id+'?format=R3'
        query_url = instance_url+f'{id}'
        response = requests.get(query_url, headers=headers).json()
        # print (response)
        try:
            x = response[0]['errorCode'] # check for error message in response
            print (f'BAD API RESPONSE {id}, {response}')
            continue # skip the loop if bad response
        except (KeyError):
            pass # continue with loop if response is good
        # print (response)
        ### FIELDS EXTRACT ###
        global fields
        fields = []
        if asset_type == 'dataflows':
            for definition in response['definition'].keys():
                if response['definition'][definition]['action'] == 'sfdcDigest':
                    for field in response['definition'][definition]['parameters']['fields']: 
                        fields.append(field['name'])
                elif response['definition'][definition]['action'] == 'sliceDataset':
                    for field in response['definition'][definition]['parameters']['fields']: 
                        fields.append(field['name'])
                elif response['definition'][definition]['action'] == 'augment':
                    for field in response['definition'][definition]['parameters']['right_select']: 
                        fields.append(field)
                    for field in response['definition'][definition]['parameters']['right_key']: 
                        fields.append(field)
                    for field in response['definition'][definition]['parameters']['left_key']: 
                        fields.append(field)
        elif asset_type == 'recipes':
            print (response)
            for node in response['recipeDefinition']['nodes']:
                if response['recipeDefinition']['nodes'][node]['action'] == 'load':
                    for field in response['recipeDefinition']['nodes'][node]['parameters']['fields']:
                        fields.append(field)

        ### get data ready for dataframe ###
        fields = list(set(clean_fields(fields)))
        dict_2 = {
            'asset_type':asset_type,
            'id':id,
            'label':response['label'],
            'name':response['name'],
            'fields':fields
        }
        dashboard_fields.append(dict_2)

    ### save data ###
    df = pd.DataFrame(dashboard_fields)
    # df.to_csv(f'{asset_type}_fields.csv',index=False)
    return df


if __name__ == "__main__":
    asset_type = 'recipes' # must be 'dataflows' or 'recipes'
    extract(asset_type)