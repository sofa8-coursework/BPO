from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    auth,
    applicant,
    educational_programs,
    status,
    application,
    application_document,
    students_records,
    notification
)

app = FastAPI()

origins = [
    "http://127.0.0.1:5501",
    "http://localhost:5501",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:5174",
    "http://localhost:5174",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, tags=["auth"])
app.include_router(applicant.router, tags=["applicant"])
app.include_router(educational_programs.router, tags=["educational-programs"])
app.include_router(status.router, tags=["statuses"])
app.include_router(application.router, tags=["applications"])
app.include_router(application_document.router, tags=["application-documents"])
app.include_router(students_records.router, tags=["student-records"])
app.include_router(notification.router, tags=["notifications"])