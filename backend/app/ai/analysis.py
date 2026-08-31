#Structured lead analysis pipeline - built with LangChain.

from langchain_openai import ChatOpenAI

from app.ai.prompts import LEAD_ANALYSIS_PROMPT, build_lead_analysis_user_prompt
from app.core.config import settings
from app.models.lead import Lead
from app.schemas.analysis import LeadAnalysisLLMOutput

class AnalysisError(Exception):
    """Raised when the LLM's output can't be turned into valid structured
    data, or when the underlying LLM call itself fails (bad API key,
    network error, etc.)."""

_llm = ChatOpenAI(
    model=settings.llm_model,
    api_key=settings.nvidia_api_key,
    base_url=settings.llm_base_url,
    temperature=0.2,
    max_tokens=3000,
    timeout=45,
)


_structured_llm = _llm.with_structured_output(LeadAnalysisLLMOutput, method="json_mode")
_analysis_chain = LEAD_ANALYSIS_PROMPT | _structured_llm


def analyze_lead(lead: Lead) -> LeadAnalysisLLMOutput:
    """
    Runs one lead through the LangChain analysis chain and returns a
    validated LeadAnalysisLLMOutput object.

    If the model's JSON doesn't match the schema, LangChain raises an
    OutputParsingException on its own (no manual json.loads needed).
    We catch that (and any other failure) and re-raise it as our own
    AnalysisError, so the API route (app/api/leads.py) only needs to
    know about one exception type, not LangChain's internals.
    """
    if not settings.nvidia_api_key:
        raise AnalysisError(
            "NVIDIA_API_KEY is not set. Add it to backend/.env "
            "(get a free key from https://build.nvidia.com)."
        )

    try:
        result = _analysis_chain.invoke({"question": build_lead_analysis_user_prompt(lead)})
    except Exception as exc:
        raise AnalysisError(f"Lead analysis failed: {exc}") from exc

    return result
