---
title: mygit inference
emoji: 🛡️
colorFrom: blue
colorTo: purple
sdk: gradio
sdk_version: 5.49.1
python_version: 3.10
app_file: app.py
hardware: zero-gpu
zero_gpu: true
startup_duration_timeout: 1h
---

# mygit ZeroGPU inference Space

This Space hosts the existing C++ `LlamaClient` through a small C ABI adapter.
The Gradio app does not implement a second model engine. It accepts review and
commit prompts, authenticates the caller, and runs inference. Git operations,
SQLite history, repository files, and vector embeddings remain client-side.

## Important: current adapter status

The Space app is scaffolded, but Hugging Face ZeroGPU runs functions on a GPU
allocated to compatible Python/PyTorch workloads. The current engine is
`llama.cpp` and the current CMake dependency does not enable CUDA. Before this
Space can run actual GPU inference, build `mygit_inference` against a
ZeroGPU-compatible CUDA-enabled llama.cpp/runtime and verify that the runtime
can access the allocated GPU. ZeroGPU allocation alone does not make a
CPU-only llama.cpp build use the GPU. This integration needs a deployment
validation pass on Hugging Face.

## Configure

1. Create a Gradio Space from this directory (`spaces/zerogpu`) or copy its
   contents into the Space repository.
2. Put the GGUF model in a private model repository or persistent mounted
   storage. Do not commit model weights to this source repository.
3. Configure `MYGIT_MODEL_PATH` to the mounted model file.
4. Configure `MYGIT_USER_TOKENS` as a Space Secret containing comma-separated,
   high-entropy user tokens. Give each authorized user a distinct token.
5. Build and place `libmygit_inference.so` at `build/libmygit_inference.so`.

The Gradio login/Space visibility is separate from the app's inference
authentication. Keep the Space private during setup. App-level authentication
is an allowlist of bearer-like tokens; do not enable public access before
provisioning tokens. Tokens are not persisted by this app.

## Client data boundary

The Space keeps model memory in the running process and receives prompts only
for the duration of an inference request. It has no database, vector index,
repository checkout, or file upload component. Avoid adding request-body
logging or persistent prompt storage. The C++ inference engine may log timing
metadata; it must not log prompts or tokens.

## Build adapter (Linux)

From repository root, use the project's vcpkg manifest and a CUDA-enabled
llama.cpp package/toolchain, then configure with:

```sh
cmake -S . -B build/zerogpu -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" \
  -DVCPKG_MANIFEST_DIR="$PWD/client" \
  -DVCPKG_TARGET_TRIPLET=x64-linux-dynamic \
  -DMYGIT_BUILD_CLIENT=OFF -DMYGIT_BUILD_DAEMON=OFF \
  -DMYGIT_BUILD_PYTHON_INFERENCE=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build/zerogpu --target mygit_inference
```

The present manifest uses standard `llama-cpp` and does not yet define the
CUDA feature/toolchain for the ZeroGPU image. Select and pin a CUDA-enabled
llama.cpp build compatible with the Space's CUDA runtime before deployment.
