import os
import json
from dotenv import load_dotenv
from notion_client import Client

load_dotenv()
client = Client(auth=os.getenv('NOTION_TOKEN'))
db_id = os.getenv('NOTION_DATABASE_ID')
db = client.databases.retrieve(database_id=db_id)
print('Database title:', ' '.join([t.get('plain_text','') for t in db.get('title',[])]))
print('Properties:')
for name, meta in db.get('properties', {}).items():
    print(f"- {name} :: type={meta.get('type')}")
