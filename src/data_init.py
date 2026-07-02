import os
import time
import ast
import pandas as pd
import psycopg2
from elasticsearch import Elasticsearch, helpers

ES_URL = "http://elasticsearch:9200"
CSV_PATH = '/app/data/posts.csv'

postgres, cursor, es = None, None, None

def establish_connections():
    global es, postgres, cursor

    print('Opening postgresql...')
    while True:
        try:
            postgres = psycopg2.connect(
                host="postgres",
                database=os.getenv('POSTGRES_DB'),
                user=os.getenv('POSTGRES_USER'),
                password=os.getenv('POSTGRES_PASSWORD'),
                port="5432"
            )
            cursor = postgres.cursor()

            print('Postgresql has been opened')
            break
        except Exception:
            time.sleep(3)
    
    print('Opening elasticsearch...')
    while True:
        es = Elasticsearch(ES_URL)
        if es.ping():
            print('Elasticsearch has been opened')
            break
        else:
            time.sleep(3)

    
        


def migrate_data():

    if not os.path.exists(CSV_PATH):
        print(f"No file {CSV_PATH}")
        return
    
    df = pd.read_csv('/app/data/posts.csv')

    uuids = []

    cursor.execute("SELECT COUNT(*) FROM docs;")
    if cursor.fetchone()[0] == 0:
        print('Creating postgresql table...')
        for _, row in df.iterrows():
            cursor.execute(
                "INSERT INTO docs (text, created_date, rubrics) VALUES (%s, %s, %s) RETURNING id;",
                (row['text'], row['created_date'], ast.literal_eval(row['rubrics']))
            )
            uuids.append(str(cursor.fetchone()[0]))
        postgres.commit()
        print('Postgresql table has been created succesfully')
    else:
        print('Postgresql table has already been created')


    index_name = "docs"

    if not es.indices.exists(index=index_name):
        print('Creating elasticsearch index...')
        es.indices.create(index=index_name)
        actions = [
            {
                "_index": index_name,
                "_id": uuids[idx],
                "_source": {
                    "id":   uuids[idx],
                    "text": row['text']
                }
            }
            for idx, row in df.iterrows()
        ]
        helpers.bulk(es, actions)
        print('Elasticsearch index has been created succesfully')
    else:
        print('Elasticsearch index has already been created')

    

def close_connections():
    print('Closing')
    if cursor:
        cursor.close()
    if postgres:
        postgres.close()


establish_connections()
migrate_data()
close_connections()