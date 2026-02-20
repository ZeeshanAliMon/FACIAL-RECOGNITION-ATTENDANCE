import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import students, attendance, sessions, cameras

app = FastAPI(
    title="Face Recognition Attendance API",
    description="API for automated classroom attendance using face recognition",
    version="1.0.0"
)

# CORS middleware (allows frontend access)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(students.router, prefix="/api/students", tags=["Students"])
app.include_router(attendance.router, prefix="/api/attendance", tags=["Attendance"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["Sessions"])
app.include_router(cameras.router, prefix="/api/cameras", tags=["Cameras"])

@app.get("/")
async def root():
    return {
        "message": "Face Recognition Attendance API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/api/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)