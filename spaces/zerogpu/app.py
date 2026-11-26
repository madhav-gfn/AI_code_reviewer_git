"""Gradio front end for the mygit C++ inference engine on Hugging Face Spaces."""

import ctypes
import hmac
import os
from pathlib import Path

import gradio as gr
import spaces


MODEL_PATH = os.environ.get("MYGIT_MODEL_PATH", "/data/model.gguf")
LIBRARY_PATH = os.environ.get("MYGIT_INFERENCE_LIBRARY", "build/libmygit_inference.so")
MAX_PROMPT_CHARS = int(os.environ.get("MYGIT_MAX_PROMPT_CHARS", "60000"))


def _load_engine():
    library = Path(LIBRARY_PATH)
    if not library.is_file():
        raise RuntimeError(f"Inference library not found: {library}")
    if not Path(MODEL_PATH).is_file():
        raise RuntimeError(
            "Model file is missing. Set MYGIT_MODEL_PATH to a model file mounted "
            "from a private Hugging Face model repository or Space storage."
        )
    lib = ctypes.CDLL(str(library.resolve()))
    lib.mygit_inference_init.argtypes = [ctypes.c_char_p]
    lib.mygit_inference_init.restype = ctypes.c_int
    lib.mygit_inference_review.argtypes = [ctypes.c_char_p]
    lib.mygit_inference_review.restype = ctypes.c_char_p
    lib.mygit_inference_commit.argtypes = [ctypes.c_char_p]
    lib.mygit_inference_commit.restype = ctypes.c_char_p
    lib.mygit_inference_error.restype = ctypes.c_char_p
    status = lib.mygit_inference_init(os.fsencode(MODEL_PATH))
    if status:
        message = lib.mygit_inference_error().decode("utf-8", errors="replace")
        raise RuntimeError(f"Could not load inference model: {message}")
    return lib


ENGINE = None


def _engine():
    global ENGINE
    if ENGINE is None:
        ENGINE = _load_engine()
    return ENGINE


def _authorized(token):
    configured = [item.strip() for item in os.environ.get("MYGIT_USER_TOKENS", "").split(",") if item.strip()]
    if not configured:
        raise gr.Error("Service authentication is not configured. Set MYGIT_USER_TOKENS in Space Secrets.")
    if not token or not any(hmac.compare_digest(token, item) for item in configured):
        raise gr.Error("Invalid access token.")


@spaces.GPU(duration=120)
def review(token, prompt):
    _authorized(token)
    if not prompt or not prompt.strip():
        raise gr.Error("Enter a review prompt.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise gr.Error(f"Prompt exceeds the {MAX_PROMPT_CHARS:,} character limit.")
    result = _engine().mygit_inference_review(prompt.encode("utf-8"))
    if result is None:
        message = _engine().mygit_inference_error().decode("utf-8", errors="replace")
        raise gr.Error(f"Inference failed: {message}")
    return result.decode("utf-8", errors="replace")


@spaces.GPU(duration=120)
def commit_message(token, prompt):
    _authorized(token)
    if not prompt or not prompt.strip():
        raise gr.Error("Enter a commit-message prompt.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise gr.Error(f"Prompt exceeds the {MAX_PROMPT_CHARS:,} character limit.")
    result = _engine().mygit_inference_commit(prompt.encode("utf-8"))
    if result is None:
        message = _engine().mygit_inference_error().decode("utf-8", errors="replace")
        raise gr.Error(f"Inference failed: {message}")
    return result.decode("utf-8", errors="replace")


with gr.Blocks(title="mygit inference") as demo:
    gr.Markdown(
        "# mygit inference\n"
        "Authenticated inference only. Repository files, SQLite data, and vector embeddings "
        "remain on the client; prompts are processed in memory for inference."
    )
    token = gr.Textbox(label="Access token", type="password")
    with gr.Tab("Code review"):
        review_prompt = gr.Textbox(label="Review prompt", lines=14, max_lines=30)
        review_button = gr.Button("Review", variant="primary")
        review_output = gr.Code(label="Review result", language="json")
        review_button.click(review, [token, review_prompt], review_output, api_name="review")
    with gr.Tab("Commit message"):
        commit_prompt = gr.Textbox(label="Commit prompt", lines=8, max_lines=20)
        commit_button = gr.Button("Generate", variant="primary")
        commit_output = gr.Textbox(label="Commit message")
        commit_button.click(commit_message, [token, commit_prompt], commit_output, api_name="commit")


if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1).launch(server_name="0.0.0.0")
