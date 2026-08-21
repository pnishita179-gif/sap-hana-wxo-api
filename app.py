import os
from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from dotenv import load_dotenv
from hdbcli import dbapi

load_dotenv()

app = FastAPI(
    title="SAP HANA WXO API",
    version="0.1.0",
    servers=[
        {"url": "https://sap-hana-wxo-api.onrender.com"}
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

HANA_HOST = os.getenv("HANA_HOST")
HANA_PORT = int(os.getenv("HANA_PORT", "443"))
HANA_USER = os.getenv("HANA_USER")
HANA_PASSWORD = os.getenv("HANA_PASSWORD")

API_KEY = os.getenv("API_KEY")

# This makes FastAPI emit a proper OpenAPI "securitySchemes" block,
# which watsonx Orchestrate needs in order to detect the tool as
# "API Key" auth (instead of "No Auth") and let you attach a connection.
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def check_api_key(x_api_key: str = Security(api_key_header)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key


def get_connection():
    return dbapi.connect(
        address=HANA_HOST,
        port=HANA_PORT,
        user=HANA_USER,
        password=HANA_PASSWORD,
        encrypt=True,
        sslValidateCertificate=True,
        connectTimeout=30000,
    )


@app.get("/health")
def health(_: str = Depends(check_api_key)):
    return {"status": "API is running"}


@app.get("/customers")
def get_customers(_: str = Depends(check_api_key)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT CUSTOMER_ID, CUSTOMER_NAME, CITY, INDUSTRY
        FROM WXO_DEMO.CUSTOMERS
    """)

    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    customers = []
    for row in rows:
        customers.append({
            "customer_id": row[0],
            "customer_name": row[1],
            "city": row[2],
            "industry": row[3]
        })

    return {"customers": customers}


@app.get("/orders")
def get_orders(_: str = Depends(check_api_key)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT ORDER_ID, CUSTOMER_ID, ORDER_DATE, AMOUNT, STATUS, DESCRIPTION
        FROM WXO_DEMO.ORDERS
    """)

    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    orders = []
    for row in rows:
        orders.append({
            "order_id": row[0],
            "customer_id": row[1],
            "order_date": str(row[2]),
            "amount": float(row[3]),
            "status": row[4],
            "description": row[5]
        })

    return {"orders": orders}
