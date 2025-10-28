import pandas as pd
import requests
import io
import os
import Dashboards
import Lenses
import Dataflows
import Recipes
import Datasets
import ExtractFieldsDashboardsLenses
import ExtractFieldsDataflowsRecipes


"""
<h2>How to use</h2>
<p>Run ETL.py</p>
<p>open the generated Fields_lookup.xlsx file</p>
<p>Filter the “fields” column to contain only the field that you are looking to remove or edit.</p>
<p>Now you have a list of assets that you need that use that field.</p>
<p>Take the necessary action on those assets to prevent any issues that removing or editing the field may cause</p>
"""

def combine_data(dashboard,dashboard_fields,lens,lens_fields,dataflow,dataflow_fields,recipe,recipe_fields):
    # JOIN to dashboard data
    # dashboard = pd.read_csv('Dashboards.csv')
    # dashboard_fields = pd.read_csv('dashboards_fields.csv').drop(columns=['name','label'])
    dashboard_fields = dashboard_fields.drop(columns=['name','label'])
    dashboard = pd.merge(dashboard,dashboard_fields,how='left',on='id')
    # JOIN to lens data
    # lens = pd.read_csv('Lenses.csv')
    # lens_fields = pd.read_csv('lenses_fields.csv').drop(columns=['name','label'])
    lens_fields = lens_fields.drop(columns=['name','label'])
    lens = pd.merge(lens,lens_fields,how='left',on='id')
    viz_fields = pd.concat([dashboard, lens], ignore_index=True)
    viz_fields = viz_fields[['fields','asset_type','id','name','label','createdBy',
    'lastModifiedBy','url','createdDate','lastModifiedDate','dataset_names','dataset_labels']]
    # JOIN to dataflow data
    # dataflow = pd.read_csv('Dataflows.csv')
    # dataflow_fields = pd.read_csv('dataflows_fields.csv').drop(columns=['name','label'])
    dataflow_fields = dataflow_fields.drop(columns=['name','label'])
    # the id field is currently a url, you need to extract the id from it before joining
    dataflow_fields['id'] = dataflow_fields['id'].apply(lambda x: x.split('/')[-1].split('?')[0])
    dataflow = pd.merge(dataflow,dataflow_fields,how='left',on='id')
    # JOIN to recipe data
    # recipe = pd.read_csv('Recipies.csv')
    # recipe_fields = pd.read_csv('recipes_fields.csv').drop(columns=['name','label'])
    recipe_fields = recipe_fields.drop(columns=['name','label'])

    # the id field is currently a url, you need to extract the id from it before joining
    recipe_fields['id'] = recipe_fields['id'].apply(lambda x: x.split('/')[-1].split('?')[0])
    recipe = pd.merge(recipe,recipe_fields,how='left',on='id')
    # UNION etl dataframes
    etl_fields = pd.concat([dataflow, recipe], ignore_index=True) 
    etl_fields = etl_fields[['fields','asset_type','id','name','label','createdBy',
    'lastModifiedBy','url','createdDate','lastModifiedDate','dataset_names','dataset_labels']]
    fields_lookup = pd.concat([viz_fields, etl_fields], ignore_index=True) 
    return fields_lookup

def authenticate_ms():
    # Your Azure AD app details
    client_id = os.environ.get('sbi_sharepoint_id')
    client_secret = os.environ.get('sbi_sharepoint_secret')
    # sharepoint_url = 'https://honeywellprod.sharepoint.com/teams/AEROCommercialExcellenceSales'
    # Microsoft Graph API endpoint for token issuance
    tenant_id = '96ece526-9c7d-48b0-8daf-8b93c90a5d18'
    token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    # Parameters for token request
    payload = {
        'grant_type': 'client_credentials',
        'client_id': client_id,
        'client_secret': client_secret,
        'scope': 'https://graph.microsoft.com/.default'
    }
    # Requesting access token
    response = requests.post(token_url, data=payload)
    access_token = response.json()['access_token']
    headers={"Authorization": "Bearer " + access_token,
             'Content-type': 'application/json'
             }
    return headers

def upload_file(file_path,df):
    file_url = f"https://graph.microsoft.com/v1.0/sites/fbbfe8a6-e0d3-426d-90ef-5c5e413ffa17,01caed1f-6c8c-4761-a4c0-372a0f2c0d2b/drive/root:{file_path}:/content"
    content = df.to_records(index=False).tostring()
    excel_bytes = io.BytesIO()
    df.to_excel(excel_bytes, index=False)
    content = excel_bytes.getvalue()
    excel_bytes.close()
    response = requests.put(file_url,headers=headers,data=content)
    return None


if __name__ == "__main__":
    # datasets = Datasets.extract().to_excel('Datasets.xlsx',index=False)
    dashboard = Dashboards.extract()
    lens = Lenses.extract()
    dataflow = Dataflows.extract()
    recipe = Recipes.extract()
    lens_fields = ExtractFieldsDashboardsLenses.extract('lenses')
    dashboard_fields = ExtractFieldsDashboardsLenses.extract('dashboards')
    recipe_fields = ExtractFieldsDataflowsRecipes.extract('recipes')
    dataflow_fields = ExtractFieldsDataflowsRecipes.extract('dataflows')
    fields_lookup = combine_data(dashboard,dashboard_fields,lens,lens_fields,dataflow,dataflow_fields,recipe,recipe_fields)
    fields_lookup.to_excel('Fields_lookup.xlsx',index=False)
    headers = authenticate_ms()
    upload_file("/teams/AEROCommercialExcellenceSales/Shared%20Documents/General/Data,%20Tools%20and%20Analytics/Analytics%20Operations/sfdc_fields_lookup.xlsx",fields_lookup)