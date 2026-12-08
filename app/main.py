from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {
        "message": "Customer Management API is running!"
    }

@app.get("/customers")
def get_customers():
    return {
        "customers": ["Prinsi", "Rahul", "Amit"]
    }