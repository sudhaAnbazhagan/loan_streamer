from fastapi import FastAPI
import uvicorn
import asyncio
from controller.poll_controller import router, storage
from logics.worker import start_worker_pool

# Create FastAPI app
app = FastAPI(title="Loan Poll System API")

# Register API routes
app.include_router(router, prefix="/applications", tags=["Loan Polling"])

# Background worker state
_worker_shutdown_event = None
_worker_tasks = []
_cleanup_task = None


@app.on_event("startup")
async def on_startup():
    global _worker_shutdown_event, _worker_tasks, _cleanup_task
    print("Starting background workers...")
    _worker_shutdown_event, _worker_tasks = await start_worker_pool(storage, concurrency=5)
    _cleanup_task = asyncio.create_task(storage.cleanup_loop())

@app.on_event("shutdown")
async def on_shutdown():
    global _worker_shutdown_event, _worker_tasks, _cleanup_task
    print("Shutting down workers...")
    if _worker_shutdown_event:
        _worker_shutdown_event.set()
    if _worker_tasks:
        for t in _worker_tasks:
            t.cancel()
        await asyncio.gather(*_worker_tasks, return_exceptions=True)
    if _cleanup_task:
        _cleanup_task.cancel()
        await asyncio.gather(_cleanup_task, return_exceptions=True)
    print("After shutting down all tasks %s",_worker_tasks)

@router.get("/")
async def root():
    return {"message": "API is running"}

if __name__ == "__main__":
    uvicorn.run("routes:app", host="127.0.0.1", port=8000, reload=True,log_level="debug",workers=1)