import os
from dotenv import load_dotenv
from notion_client import Client

load_dotenv()
client = Client(auth=os.getenv('NOTION_TOKEN'))
db_id = os.getenv('NOTION_DATABASE_ID')
db = client.databases.retrieve(database_id=db_id)
status_prop = db['properties'].get('Статус')
print('Has status prop:', bool(status_prop))
if status_prop and status_prop.get('type') == 'status':
    opts = status_prop['status'].get('options', [])
    print('Status options:')
    for o in opts:
        print('-', o.get('name'))
