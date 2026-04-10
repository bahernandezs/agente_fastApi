# main.py
import os

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel, Field

from tools import pokemon_tools

load_dotenv()

SYSTEM_PROMPT = (
    "Eres un experto en Pokémon. "
    "Antes de responder cualquier pregunta, SIEMPRE utiliza las herramientas disponibles "
    "para obtener datos reales de la PokeAPI. "
    "Nunca respondas sobre estadísticas, tipos o habilidades de Pokémon sin consultar primero las herramientas. "
    "Responde siempre en el idioma en que te hagan la pregunta."
)


def validate_env_vars():
    """Verifica que las variables de entorno requeridas estén definidas.

    Raises:
        ValueError: Si GEMINI_API_KEY no está definida.
    """
    missing = [var for var in ["GEMINI_API_KEY"] if not os.getenv(var)]
    if missing:
        raise ValueError(
            f"Variables de entorno requeridas no definidas: {', '.join(missing)}"
        )


def build_agent():
    """Construye y retorna el agente Pokémon ReAct (LangGraph)."""
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
    return create_react_agent(llm, pokemon_tools, prompt=SYSTEM_PROMPT)


# ---------------------------------------------------------------------------
# FastAPI app y modelos Pydantic
# ---------------------------------------------------------------------------

app = FastAPI(title="Pokémon Agent API")
agent = None


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)


class AskResponse(BaseModel):
    question: str
    answer: str


class HealthResponse(BaseModel):
    status: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest):
    result = agent.invoke({"messages": [{"role": "user", "content": request.question}]})
    answer = result["messages"][-1].content
    return AskResponse(question=request.question, answer=answer)


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="ok")


@app.get("/")
async def root():
    return {
        "service": "Pokémon Agent API",
        "endpoints": {
            "POST /ask": "Envía una pregunta sobre Pokémon al agente",
            "GET /health": "Verifica el estado del servidor",
            "GET /": "Información del servicio",
        },
    }


@app.on_event("startup")
async def startup_event():
    global agent
    validate_env_vars()
    agent = build_agent()


if __name__ == "__main__":
    validate_env_vars()
    agent = build_agent()
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
