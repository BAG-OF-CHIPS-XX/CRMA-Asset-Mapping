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
    # print (response_data)
    # Get access token from the response
    access_token = response_data['access_token']
    instance_url = response_data['instance_url']
    api_url = '/services/data/v56.0/wave/recipes'
    query_url = instance_url + api_url
    headers = {
        'Authorization': 'Bearer ' + access_token,
        'Content-Type': 'application/json'
    }




    response = requests.get(query_url, headers=headers).json()
    # print (json.dumps(response, indent=4))
    # Extract
    total_response_size = response['totalSize']
    print ('Total recipes: '+str(total_response_size))
    datasets_processed = 0
    list_of_dicts = []
    while datasets_processed < total_response_size:
        datasets_processed = datasets_processed + len(response['recipes'])
        print ('Recipes Processed: '+str(datasets_processed))
        for recipe in response['recipes']:
            # print (recipe)
            try:
                createdBy = recipe['createdBy']['name']
            except:
                createdBy = None
            try:
                createdDate = recipe['createdDate']
            except:
                createdDate = None
            try:
                url = recipe['url']
            except:
                url = None
            try:
                label = recipe['label']
            except:
                label = None
            try:
                lastModifiedBy = recipe['lastModifiedBy']['name']
            except:
                lastModifiedBy = None
            try:
                lastModifiedDate = recipe['lastModifiedDate']
            except:
                lastModifiedDate = None
            try:
                nextScheduledDate = recipe['nextScheduledDate']
            except:
                nextScheduledDate = None
            try:
                name = recipe['name']
            except:
                name = None
            try:
                id = recipe['id']
            except:
                id = None
            try:
                publishingTarget = recipe['publishingTarget']
            except:
                publishingTarget = None
            try:
                schedule = recipe['schedule']
            except:
                schedule = None
            try:
                status = recipe['status']
            except:
                status = None
            try:
                targetDataflowId = recipe['targetDataflowId']
            except:
                targetDataflowId = None
            response2 = requests.get(instance_url+url, headers=headers).json()
            # print (json.dumps(response2, indent=4))
            dataset_labels = []
            dataset_names = []
            try:
                list_of_nodes = [{'id': key, **value} for key, value in response2['recipeDefinition']['nodes'].items()]
                node_error = False
            except KeyError: # there are some broken recipes that do not have recipeDefinition
                # get linked dataflow
                response3 = requests.get(instance_url+'/services/data/v56.0/wave/dataflows/'+str(targetDataflowId), headers=headers).json()
                # print (targetDataflowId)
                if not targetDataflowId in('None',None):
                    print (str(response2['label'])+' queried  as dataflow.')
                    list_of_nodes = [{'id': key, **value} for key, value in response3['definition'].items()]
                else:
                    print (str(response2['label'])+' no dataflowID')
                    list_of_nodes = []
                    dataset_names.append('!!!!!!!!!! No Nodes in recipe, and no dataflowid !!!!!!!!!!')
                    dataset_labels.append('!!!!!!!!!! No Nodes in recipe, and no dataflowid !!!!!!!!!!')

                node_error=True
            # attempt to get the dataset name from the sfdc register nodes in the dataset
            if len(list_of_nodes)>0:
                for node in list_of_nodes:
                    # print (node)
                    if node['action'] == 'save':
                        # print (node)
                        dataset_names.append(node['parameters']['dataset']['name'])
                        dataset_labels.append(node['parameters']['dataset']['label'])
                    elif node['action'] == 'sfdcRegister':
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
                'url':url,
                'publishingTarget':publishingTarget,
                'schedule':schedule,
                'status':status,
                'nodeError':node_error,
                'targetDataflowId':targetDataflowId,
                'dataset_labels':dataset_labels,
                'dataset_names':dataset_names,
                })
        if response['nextPageUrl'] != None:
            response = requests.get(instance_url + response['nextPageUrl'], headers=headers).json()


    # format and save
    df = pd.DataFrame(list_of_dicts)
    df['createdDate'] = pd.to_datetime(df['createdDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['lastModifiedDate'] = pd.to_datetime(df['lastModifiedDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    df['nextScheduledDate'] = pd.to_datetime(df['nextScheduledDate'], format='%Y-%m-%dT%H:%M:%S.%fZ')
    # df.to_csv('Recipies.csv',index=False)
    return df


if __name__ == "__main__":
    extract()



