import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pathlib
import yaml
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.pipeline import run_pipeline

app = FastAPI(title="Career Copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class MatchRequest(BaseModel):
    job_description: str
    username: str


@app.post("/api/onboard")
async def onboard(
    full_name: str = Form(...),
    email: str = Form(...),
    resume: UploadFile = File(...),
    job_title: str = Form(...),
    work_auth: str = Form(...),
):
    try:
        filename = resume.filename or "resume.pdf"
        ext = pathlib.Path(filename).suffix.lower()
        if ext not in (".pdf", ".docx"):
            ext = ".pdf"

        profile_dir = os.path.join(PROJECT_ROOT, "profiles", email)
        os.makedirs(profile_dir, exist_ok=True)

        resume_path = os.path.join(profile_dir, f"resume{ext}")
        content = await resume.read()
        with open(resume_path, "wb") as f:
            f.write(content)

        profile = {
            "name": full_name,
            "email": email,
            "visa_status": work_auth,
            "preferred_roles": [job_title],
            "resume_file": f"resume{ext}",
        }
        profile_path = os.path.join(profile_dir, "profile.yaml")
        with open(profile_path, "w") as f:
            yaml.dump(profile, f, default_flow_style=False)

        return {"status": "ok", "username": email}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/match")
def match(request: MatchRequest):
    try:
        result = run_pipeline(request.job_description, request.username)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api:app", host="0.0.0.0", port=8000, reload=True)
