from fastapi import FastAPI
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from services.daily_funcion import daily_function

scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Add the daily job (runs at 5:01 every day)
    scheduler.add_job(daily_function, CronTrigger(hour=1, minute=24, timezone="Asia/Kathmandu"))
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

@app.get("/run-daily")
async def run_daily():
    print("Manually triggering daily function...")
    await daily_function()
    
    return {"message": "Daily function executed"}

# Your other endpoints here...

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)