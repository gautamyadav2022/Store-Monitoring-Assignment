import uvicorn
from app import app

if __name__=="__main__":
    import os
    os.makedirs("reports", exist_ok=True)
    uvicorn.run(app, host="0.0.0.0", port=8000)
