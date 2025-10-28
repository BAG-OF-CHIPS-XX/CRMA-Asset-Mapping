import requests
import json
import pandas as pd
import os
import html 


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
    # print (response_data)
    # Get access token from the response
    access_token = response_data['access_token']
    instance_url = response_data['instance_url']
    # Execute SAQL query
    api_url = '/services/data/v56.0/wave/dataflows'
    query_url = instance_url + api_url
    headers = {
        'Authorization': 'Bearer ' + access_token,
        'Content-Type': 'application/json'
    }
    response = requests.get(query_url, headers=headers).json()
    list_of_dicts = []
    for dataflow in response['dataflows']:
    #     # print (dataflow)
        try:
            createdBy = dataflow['createdBy']['name']
        except:
            createdBy = None
        try:
            createdDate = dataflow['createdDate']
        except:
            createdDate = None
        try:
            description = dataflow['description']
        except:
            description = None
        try:
            url = dataflow['url']
        except:
            url = None
        try:
            label = dataflow['label']
        except:
            label = None
        try:
            lastModifiedBy = dataflow['lastModifiedBy']['name']
        except:
            lastModifiedBy = None
        try:
            lastModifiedDate = dataflow['lastModifiedDate']
        except:
            lastModifiedDate = None
        try:
            nextScheduledDate = dataflow['nextScheduledDate']
        except:
            nextScheduledDate = None
        try:
            name = dataflow['name']
        except:
            name = None
        try:
            id = dataflow['id']
        except:
            id = None
        response2 = requests.get(instance_url+url, headers=headers).json()
        # print (json.dumps(response2, indent=4))
        # with open('test.txt','w') as f:
        #     f.write(json.dumps(response2, indent=4))
        # get schedule details
        try:
            sch_info = json.loads(html.unescape(response2['scheduleAttributes']))
        except KeyError:
            print (name+' Has No Schedule')
        try:
            scheduleType = sch_info['scheduleType']
        except:
            scheduleType = None
        try:
            timeZone = sch_info['timeZone']
        except:
            timeZone = None
        try:
            startTime = sch_info['startTime']
        except:
            startTime = None
        try:
            daysOfWeek = sch_info['daysOfWeek']
        except:
            daysOfWeek = None

        list_of_nodes = [{'id': key, **value} for key, value in response2['definition'].items()]
        dataset_labels = []
        dataset_names = []
        # get the dataset name from the sfdc register nodes in the dataset
        for node in list_of_nodes:
            # print (node)
            if node['action'] == 'sfdcRegister':
                dataset_labels.append(node['parameters']['name'])
                dataset_names.append(node['parameters']['alias'])



        list_of_dicts.append({
            'id':id,
            'name':name,
            'label':label, # original dataset name?
            'createdDate':createdDate,
            'lastModifiedDate':lastModifiedDate,
            'nextScheduledDate':nextScheduledDate,
            'createdBy':createdBy,
            'lastModifiedBy':lastModifiedBy,     
            'description':description,
            'url':url,
            'scheduleType':scheduleType,
            'timeZone':timeZone,
            'startTime':startTime,
            'daysOfWeek':daysOfWeek,
            'dataset_labels':dataset_labels,
            'dataset_names':dataset_names,
            })

    # format and save
    df = pd.DataFrame(list_of_dicts)
    df['createdDate'] = pd.to_datetime(df['createdDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastModifiedDate'] = pd.to_datetime(df['lastModifiedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['nextScheduledDate'] = pd.to_datetime(df['nextScheduledDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    # df.to_csv('Dataflows.csv',index=False)
    return df



if __name__ == "__main__":
    extract()

