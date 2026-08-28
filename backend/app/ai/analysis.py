"""
Structured lead analysis pipeline - built with LangChain.

WHAT IS LANGCHAIN DOING HERE? Two small, specific jobs:

1. ChatPromptTemplate (app/ai/prompts.py) - holds our prompt text and
   fills in the "{question}" blank with the actual lead details at
   call time. Same idea as an f-string, just LangChain's version of it.

2. with_structured_output(...) - tells the model "your reply must match
   this Pydantic schema" and automatically parses the JSON reply back
   into a real LeadAnalysisLLMOutput object for us. This replaces the
   manual json.loads() + retry-on-bad-JSON loop we wrote by hand in an
   earlier version of this file - LangChain does that retry/parsing
   work internally so we don't have to.

The `|` (pipe) below chains these two steps together: prompt | model.
This is called a "chain" in LangChain - just a pipeline where the
output of one step becomes the input to the next (fill in the prompt,
then send it to the model). Nothing more mysterious than that.

WHY LANGCHAIN AND NOT OUR OWN CODE (like Phase 6 had)? To show the
standard/expected way of doing structured output with LangChain, since
that's one of the required skills for this project. Functionally, this
produces the exact same LeadAnalysisLLMOutput object as before.
"""

from langchain_openai import ChatOpenAI

from app.ai.prompts import LEAD_ANALYSIS_PROMPT, build_lead_analysis_user_prompt
from app.core.config import settings
from app.models.lead import Lead
from app.schemas.analysis import LeadAnalysisLLMOutput


class AnalysisError(Exception):
    """Raised when the LLM's output can't be turned into valid structured
    data, or when the underlying LLM call itself fails (bad API key,
    network error, etc.)."""


# One shared LangChain chat model, reused for every analysis call -
# same reasoning as the single OpenAI client in app/ai/llm.py.
#
# max_tokens is generous (3000) because our model "thinks out loud"
# internally before writing its final JSON answer (see app/ai/llm.py
# for the full explanation) - too small a limit and the response gets
# cut off before the JSON is even finished.
_llm = ChatOpenAI(
    model=settings.llm_model,
    api_key=settings.nvidia_api_key,
    base_url=settings.llm_base_url,
    temperature=0.2,
    max_tokens=3000,
    timeout=45,
)

# with_structured_output(..., method="json_mode") = "always reply with
# valid JSON, and parse it into this Pydantic class for me". This is
# the LangChain equivalent of the json.loads() + Pydantic validate we
# wrote by hand in Phase 6.
_structured_llm = _llm.with_structured_output(LeadAnalysisLLMOutput, method="json_mode")

# The actual chain: fill in the prompt template, then send it to the
# structured-output model. LEAD_ANALYSIS_PROMPT | _structured_llm reads
# left-to-right: "prompt's output becomes the model's input".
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
        # LangChain/OpenAI can raise several different exception types
        # here (invalid JSON, network error, schema mismatch). We treat
        # all of them the same way: analysis failed, tell the caller why.
        raise AnalysisError(f"Lead analysis failed: {exc}") from exc

    return result
