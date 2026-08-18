import os
from typing import Any

from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.security import APIKeyHeader
from fastapi.responses import JSONResponse
from hdbcli import dbapi


# ============================================================
# Configuration
# ============================================================

HANA_HOST = os.getenv("HANA_HOST")
HANA_PORT = int(os.getenv("HANA_PORT", "443"))
HANA_USER = os.getenv("HANA_USER")
HANA_PASSWORD = os.getenv("HANA_PASSWORD")
HANA_SCHEMA = os.getenv("HANA_SCHEMA", "WXXO_DEMO")

# Optional table names
CUSTOMERS_TABLE = os.getenv("CUSTOMERS_TABLE", "CUSTOMERS")
ORDERS_TABLE = os.getenv("ORDERS_TABLE", "ORDERS")

API_KEY = os.getenv("API_KEY")


# ============================================================
# FastAPI Application
# ============================================================

app = FastAPI(
    title="SAP HANA WXO API",
    version="1.0.0",
    description="API for integrating SAP HANA Cloud with IBM watsonx Orchestrate.",
    servers=[
        {
            "url": "https://sap-hana-wxo-api.onrender.com"
        }
    ],
)


# ============================================================
# API Key Authentication
# ============================================================

# IMPORTANT:
# This creates an OpenAPI security scheme.
# Watsonx Orchestrate will recognize this as API Key authentication.
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=True,
)


def verify_api_key(
    api_key: str = Security(api_key_header),
):
    """
    Validate X-API-Key header.
    """

    if not API_KEY:
        raise HTTPException(
            status_code=500,
            detail="API_KEY environment variable is not configured.",
        )

    if api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key.",
        )

    return api_key


# ============================================================
# SAP HANA Connection
# ============================================================

def get_hana_connection():
    """
    Create a connection to SAP HANA Cloud.
    """

    if not HANA_HOST:
        raise Exception("HANA_HOST is not configured.")

    if not HANA_USER:
        raise Exception("HANA_USER is not configured.")

    if not HANA_PASSWORD:
        raise Exception("HANA_PASSWORD is not configured.")

    connection = dbapi.connect(
        address=HANA_HOST,
        port=HANA_PORT,
        user=HANA_USER,
        password=HANA_PASSWORD,
        encrypt=True,
        sslValidateCertificate=False,
    )

    return connection


# ============================================================
# Helper: Execute Query
# ============================================================

def execute_query(query: str):
    """
    Execute SQL query and return rows as dictionaries.
    """

    connection = None
    cursor = None

    try:
        connection = get_hana_connection()
        cursor = connection.cursor()

        cursor.execute(query)

        rows = cursor.fetchall()

        columns = [
            description[0]
            for description in cursor.description
        ]

        result = []

        for row in rows:
            result.append(
                dict(zip(columns, row))
            )

        return result

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ============================================================
# Health Check
# ============================================================

@app.get(
    "/health",
    tags=["System"],
)
def health():

    return {
        "status": "ok",
        "service": "SAP HANA WXO API",
    }


# ============================================================
# Test HANA Connection
# ============================================================

@app.get(
    "/hana-test",
    tags=["System"],
    dependencies=[Depends(verify_api_key)],
)
def hana_test():

    connection = None

    try:

        connection = get_hana_connection()

        return {
            "status": "success",
            "message": "Successfully connected to SAP HANA Cloud.",
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"SAP HANA connection failed: {str(e)}",
        )

    finally:

        if connection:
            connection.close()


# ============================================================
# Get Customers
# ============================================================

@app.get(
    "/customers",
    tags=["SAP HANA"],
    dependencies=[Depends(verify_api_key)],
)
def get_customers():

    try:

        query = f"""
            SELECT *
            FROM "{HANA_SCHEMA}"."{CUSTOMERS_TABLE}"
        """

        customers = execute_query(query)

        return {
            "status": "success",
            "count": len(customers),
            "customers": customers,
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve customers: {str(e)}",
        )


# ============================================================
# Get Orders
# ============================================================

@app.get(
    "/orders",
    tags=["SAP HANA"],
    dependencies=[Depends(verify_api_key)],
)
def get_orders():

    try:

        query = f"""
            SELECT *
            FROM "{HANA_SCHEMA}"."{ORDERS_TABLE}"
        """

        orders = execute_query(query)

        return {
            "status": "success",
            "count": len(orders),
            "orders": orders,
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve orders: {str(e)}",
        )


# ============================================================
# Get Customer by ID
# ============================================================

@app.get(
    "/customers/{customer_id}",
    tags=["SAP HANA"],
    dependencies=[Depends(verify_api_key)],
)
def get_customer(customer_id: str):

    connection = None
    cursor = None

    try:

        connection = get_hana_connection()
        cursor = connection.cursor()

        query = f"""
            SELECT *
            FROM "{HANA_SCHEMA}"."{CUSTOMERS_TABLE}"
            WHERE "CUSTOMER_ID" = ?
        """

        cursor.execute(
            query,
            (customer_id,),
        )

        row = cursor.fetchone()

        if not row:

            raise HTTPException(
                status_code=404,
                detail="Customer not found.",
            )

        columns = [
            description[0]
            for description in cursor.description
        ]

        customer = dict(
            zip(columns, row)
        )

        return {
            "status": "success",
            "customer": customer,
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve customer: {str(e)}",
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ============================================================
# OpenAPI JSON
# ============================================================

@app.get(
    "/api-info",
    tags=["System"],
)
def api_info():

    return {
        "service": "SAP HANA WXO API",
        "version": "1.0.0",
        "authentication": "API Key",
        "header": "X-API-Key",
        "endpoints": [
            "/health",
            "/hana-test",
            "/customers",
            "/customers/{customer_id}",
            "/orders",
        ],
    }
