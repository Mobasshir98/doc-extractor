import os
from time import monotonic, sleep

import openai

from extractor import config
from extractor.log import log_error, log_info, log_warning


class LlmNotConfigured(Exception):
    pass


class LlmFailed(Exception):
    pass


class LlmBusy(LlmFailed):
    """Still rate limited after the retries, on the free tier that usually means the daily quota."""


_client = None


def _provider():
    """The provider to call and its key, from whichever key is set."""
    for name, env in (("gemini", "GEMINI_API_KEY"), ("openai", "OPENAI_API_KEY")):
        api_key = os.environ.get(env, "").strip()
        if api_key:
            return name, api_key
    return None, ""


def model_name():
    provider, _ = _provider()
    return config.LLM_MODEL or config.DEFAULT_MODELS[provider or "gemini"]


def _get_client():
    global _client
    if _client is None:
        provider, api_key = _provider()
        if provider is None:
            raise LlmNotConfigured()
        _client = openai.OpenAI(
            api_key=api_key,
            base_url=config.GEMINI_BASE_URL if provider == "gemini" else None,
            # the loop below is the only retry, so one slow call can't stack up the sdk's own retries
            timeout=config.LLM_TIMEOUT_S,
            max_retries=0,
        )
    return _client


def parse(messages, schema):
    """One structured-output call. Returns the parsed pydantic object and the token usage."""
    client = _get_client()
    # temperature 0 keeps gpt answers repeatable. google's gemini 3 guide says to leave
    # temperature at its default, lower values can make the model loop
    extra = {"temperature": 0} if _provider()[0] == "openai" else {}
    last_error = None
    for attempt in range(1, config.MAX_RETRIES + 2):
        started = monotonic()
        try:
            completion = client.chat.completions.parse(
                model=model_name(),
                messages=messages,
                response_format=schema,
                **extra,
            )
        except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError, openai.InternalServerError) as error:
            last_error = error
            log_warning("llm call failed, retrying", {"attempt": attempt, "error": type(error).__name__})
            if attempt <= config.MAX_RETRIES:
                sleep(2**attempt)
            continue
        except openai.APIError as error:
            log_error("llm call failed", error, {"schema": schema.__name__})
            raise LlmFailed() from error

        message = completion.choices[0].message
        usage = {
            "input_tokens": completion.usage.prompt_tokens if completion.usage else 0,
            "output_tokens": completion.usage.completion_tokens if completion.usage else 0,
        }
        log_info(
            "llm call done",
            {"schema": schema.__name__, "ms": round((monotonic() - started) * 1000), **usage},
        )
        if message.parsed is None:
            # a refusal or a cut off answer, neither fits the schema
            log_warning("llm gave no parsed output", {"refusal": message.refusal})
            raise LlmFailed()
        return message.parsed, usage

    log_error("llm call failed after retries", last_error)
    if isinstance(last_error, openai.RateLimitError):
        raise LlmBusy() from last_error
    raise LlmFailed() from last_error
