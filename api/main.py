"""FastAPI app: run with `uvicorn api.main:app --reload`. Each feature adds its router here."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.routes import costs

app = FastAPI(title="GLP-1 Medicare Explorer")
app.include_router(costs.router)


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, exc: RequestValidationError):
    """Missing or wrongly typed parameters (e.g. year=abc) are a 400 like every other invalid input."""
    problems = "; ".join(f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors())
    return JSONResponse(status_code=400, content={"detail": f"Invalid input: {problems}"})
