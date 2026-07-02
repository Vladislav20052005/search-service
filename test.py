import requests
import ast

def search():
    return ast.literal_eval(requests.get(
        'http://localhost:8000/search', 
        params={'text': 'а'}
    ).text)

response = search()

ids = set()
for field in response['fields']:
    id = field['id']
    print(id, field['created_date'])
    requests.delete(
        'http://localhost:8000/search', 
        params={'id': id}
    )
    ids.add(id)


response = search()

for field in response['fields']:
    id = field['id']
    if id in ids:
        print(f'failed, not deleted {id}')
        break

