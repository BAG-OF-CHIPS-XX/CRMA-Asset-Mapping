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




def get_ids(asset_type,headers,instance_url):
    api_url = f'/services/data/v56.0/wave/{asset_type}'
    query_url = instance_url + api_url
    response = requests.get(query_url, headers=headers).json()
    # Extract
    total_response_size = response['totalSize']
    print (f'Total {asset_type}: {str(total_response_size)}')
    print (f'Extracting {asset_type} IDs..')
    dashboards_processed = 0
    dashboard_ids = []
    while dashboards_processed < total_response_size: # uncomment the loop and move below code over after testing 
    # print (json.dumps(response.json(), indent=2))
        dashboards_processed = dashboards_processed + len(response[asset_type])
        for dashboard in response[asset_type]:
            try:
                id = dashboard['id']
            except:
                print (f'no {asset_type} id')
            dashboard_ids.append(id)
        if response['nextPageUrl'] != None:
            response = requests.get(instance_url + response['nextPageUrl'], headers=headers).json()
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


def aggregateflex_query_parser(query_json):
    try:
        for measures in query_json['measures']: # measures is a list of lists, only need second value in eachlist
            # print (query_json['measures'])
            if not (isinstance(query_json['measures'], str) or str(measures[1]).startswith('{{') or str(measures[1]).startswith('[{{') or str(measures[1])=='-1'):
                fields.append(measures[1])
    except KeyError:
        pass
    try:
        # print (query_json['filters'])
        for filters in query_json['filters']: # filters is a list of lists, only need first value in eachlist
            if not (isinstance(query_json['filters'], str) or str(filters).startswith('{{') or str(filters).startswith('[{{') or str(filters)=='-1') and filters:
                fields.append(filters[0])
    except KeyError as e:
        pass
    try: # group does not always exist in the object
        for orders in query_json['order']:
            if orders: # check if list is empty
                if not (str(orders[0]).startswith('{{') or str(orders[0])=='-1'):
                    fields.append(orders[0])
    except KeyError as e:
        pass
    try: # group does not always exist in the object
        for group in query_json['groups']: # groups might be refrencing a dashboard object and not be in list format at all  #"groups":"{{cell(product_mix_dimension.selection, 0 , \"value\").asObject()}}"
            if not (str(group).startswith('{{') or str(group).startswith('[{{') or str(group)=='-1'):
                fields.append(group)
    except KeyError as e:
        pass
    try:
        for value in query_json['values']:
            if not (str(value).startswith('{{') or str(value).startswith('[{{') or str(value)=='-1'):
                fields.append(value)
    except KeyError as e:
        pass
    # this might create a recursion error if not called properly
    try:
        for column in query_json['columns']:
            aggregateflex_query_parser(column['query'])
    except KeyError as e:
        pass




def aggregateflex_query_parser_type2(query_json):
    try:
        for value in query_json['columnGroups']:
            if not (str(value).startswith('{{') or str(value).startswith('[{{') or str(value)=='-1'):
                fields.append(value)
    except KeyError as e:
        pass
    try:
        for value in query_json['columnTotals']:
            if not (str(value).startswith('{{') or str(value).startswith('[{{') or str(value)=='-1'):
                fields.append(value)
    except KeyError as e:
        pass
    try:
        for value in query_json['rowTotals']:
            if not (str(value).startswith('{{') or str(value).startswith('[{{') or str(value)=='-1'):
                fields.append(value)
    except KeyError as e:
        pass
    try:
        for value in query_json['orders']:
            fields.append(value['name'])
    except KeyError as e:
        pass
    
    ### Source Logic ###
    try:
        for source in query_json['sources']:
            for column in source['columns']:
                fields.append(column['field'][1])
    except KeyError as e:
        pass
    try:
        for source in query_json['sources']:
            for filter in source['filters']:
                fields.append(filter[0])
    except KeyError as e:
        pass
    try:
        for source in query_json['sources']:
            for group in source['groups']:
                fields.append(group)
    except KeyError as e:
        pass
    ### source filters ###
    try:
        for sourcefilter in query_json['sourceFilters'].keys():
            for filter in query_json['sourceFilters'][sourcefilter]['filters']:
                    fields.append(filter[0])
    except KeyError as e:
        pass




def extract(asset_type):
    # format and save
    headers,instance_url = authenticate_with_sf()
    dashboard_ids = get_ids(asset_type,headers,instance_url)
    dashboard_fields = []
    # dashboard_ids = ['0FK13000000GmxNGAS'] # use for testing 
    for id in tqdm(dashboard_ids, desc=f"Processing {asset_type} Fields", unit="id"):
        # print (id)
        query_url = instance_url+f'/services/data/v58.0/wave/{asset_type}/{id}'
        response = requests.get(query_url, headers=headers).json()
        try:
            x = response[0]['errorCode'] # check for error message in response
            print (f'BAD API RESPONSE {id}, {response}')
            continue # skip the loop if bad response
        except (KeyError):
            pass # continue with loop if response is good

        # print (response)
        ### INITIAL FIELDS EXTRACT ###
        global fields
        fields = []
        try:
            for link in response['state']['dataSourceLinksInfo']['links']:
                for field in link['fields']:
                    fields.append(field['fieldName'])
        except KeyError:
            pass

        for step in response['state']['steps']: # most fields are not contained in the fields section so we have to pull form the steps
            ### AGGFLEX EXTRACT ###
            if response['state']['steps'][step]['type']=='aggregateflex': # step types: ['grain', 'saql', 'aggregate', 'input', 'aggregateflex', 'staticflex']-staticflex, input not needed
                # you can clean this up to be an if statement rather than try/except if type is str then type1 elif type dict then type2 , also can group grain and aggrigate in here
                try:
                    query_json = json.loads(html.unescape(response['state']['steps'][step]['query']['query'])) # query is html encoded, we are decoding here and then we are converting the text to json
                    aggflex_type = 1
                except KeyError: # this is a weird one, there are ttwo types of responses for aggregateflex, need different parsing logic
                    query_json = html.unescape(response['state']['steps'][step]['query'])
                    aggflex_type = 2

                if aggflex_type==1:
                    aggregateflex_query_parser(query_json)
                else:
                    aggregateflex_query_parser_type2(query_json)
            
            ### SAQL EXTRACT ###
            elif response['state']['steps'][step]['type'] == 'saql':
                query_json = html.unescape(response['state']['steps'][step]['query']) # this is not a josn object, it is text containing the saql query
                values = re.findall(r"'(.*?)'", query_json) # regex pattern that matches text between " ' " characters
                for value in values:
                    fields.append(value)
            ### GRAIN EXTRACT ###
            elif response['state']['steps'][step]['type'] in ('grain','aggregate'): # this is the same logic as aggrigate flex, should probaly refactor to shorten the code. it is fine for now as I am moving fast.
                query_json = json.loads(html.unescape(response['state']['steps'][step]['query']['query']))
                aggregateflex_query_parser(query_json) # the json object seems to be in the same format as aggflex type1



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
    # df.to_csv(f'{asset_type}_fields.csv', index=False)
    return df




if __name__ == "__main__":
    extract(asset_type='lenses') # asset_type = 'lenses' # must be 'lenses' or 'dashboards'