from collections.abc import Mapping


REQUIRED_ENVIRONMENT_VARIABLES = (
    "OPENAI_API_KEY",
    "LANGFUSE_SECRET_KEY",
    "LANGFUSE_PUBLIC_KEY",
    "TAVILY_API_KEY",
)


def missing_required_environment_variables(environ: Mapping[str, str]) -> list[str]:
    """Return required API keys that are unset or contain only whitespace."""
    return [
        name
        for name in REQUIRED_ENVIRONMENT_VARIABLES
        if not environ.get(name, "").strip()
    ]
