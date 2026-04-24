from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .models import ConversionJobStatus, ConversionRequest, UpdateStatusResponse
from .service import ConversionService


service = ConversionService()

app = FastAPI(title="XL Converter Backend", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/jobs", response_model=list[ConversionJobStatus])
def list_jobs() -> list[ConversionJobStatus]:
    return service.list_jobs()


@app.get("/api/jobs/{job_id}", response_model=ConversionJobStatus)
def get_job(job_id: str) -> ConversionJobStatus:
    job = service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.get("/api/jobs/{job_id}/stream")
def stream_job(job_id: str) -> StreamingResponse:
    try:
        stream = service.stream_job(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Job not found.")
    return StreamingResponse(stream, media_type="text/event-stream")


@app.post("/api/jobs", response_model=ConversionJobStatus, status_code=201)
def create_job(request: ConversionRequest) -> ConversionJobStatus:
    job = service.create_job(request)
    if job.status == "rejected":
        raise HTTPException(status_code=409, detail=job.error or "Job was rejected.")
    return job


@app.post("/api/jobs/{job_id}/cancel", response_model=ConversionJobStatus)
def cancel_job(job_id: str) -> ConversionJobStatus:
    job = service.cancel_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.get("/api/update", response_model=UpdateStatusResponse)
def get_update_status() -> UpdateStatusResponse:
    return service.get_update_status()
