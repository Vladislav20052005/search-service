import os
from fastapi import FastAPI, HTTPException, status
import psycopg2
from elasticsearch import Elasticsearch, NotFoundError

def new_connection():
    return psycopg2.connect(
        host="postgres",
        database=os.getenv('POSTGRES_DB'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD'),
        port="5432"
    )

def to_json(e):
    field = {
        'id': str(e[0]),
        'text': e[1],
        'created_date': e[2].isoformat() if e[2] and len(e) > 2 else None,
        'rubrics': e[3] if len(e) > 3 else None
    }
    if len(e) > 4:
        field['rest'] = e[4:]
    return field

es = Elasticsearch("http://elasticsearch:9200")

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Welcome to the Searching service!"}

@app.get("/search/")
def search(text: str | None = None):
    if not text:
        raise HTTPException(
            status_code=404,
            detail="No input parameter 'text'"
        )
    query = {
        "size": 20,
        "_source": ["id"],
        "query": {
            "match": {
                "text": text
            }
        }
    }
    try:
        response = es.search(index="docs", body=query)
    except NotFoundError:
        raise HTTPException(
            status_code=500,
            detail="Searching error"
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Internal interconnection error"
        )
    ids = [e['_id'] for e in response['hits']['hits']]
    if not ids:
        return {"fields": []}

    try:
        with new_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM docs WHERE id = ANY(%s::uuid[]) ORDER BY created_date;",
                    (ids,)
                )
                fields = [to_json(e) for e in cursor.fetchall()]
                return {"fields": fields}
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Internal interconnection error"
        )
    


@app.delete("/search/")
def remove(id: str | None = None):
    if not id:
        raise HTTPException(
            status_code=404,
            detail="No input parameter 'id'"
        )

    try:
        response = es.get(index='docs', id=id)
        document = {
            "id": id,
            "text": response['_source']['text']
        }
        
    except NotFoundError:
        raise HTTPException(
            status_code=404,
            detail="ID not found"
        )
    
    try:
        es.delete(index='docs', id=id)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Can not delete"
        )
    
    try:
        with new_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM docs WHERE id = %s RETURNING *;", (id,))
                field = cursor.fetchone()
                if not field:
                    raise Exception('Cannot delete from db')
                return {"removed": to_json(field)}
    except Exception:
        es.index(index="docs", id=id, document=document)
        raise HTTPException(
            status_code=500,
            detail="Can not delete"
        )

