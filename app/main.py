from fastapi import FastAPI

from app.services.llm_service import process_message


app = FastAPI()

@app.post("/message")
async def handle_message(message: str):
    result = process_message(message)
    return {"result": result}



