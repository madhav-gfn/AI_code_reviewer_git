#include "ai/llama_client.h"

#include <cstdlib>
#include <memory>
#include <mutex>
#include <string>

namespace {
std::unique_ptr<mygit::ai::LlamaClient> engine;
std::mutex engine_mutex;
std::string last_error;
}

extern "C" {

int mygit_inference_init(const char* model_path) {
    std::lock_guard<std::mutex> lock(engine_mutex);
    try {
        const char* configured_layers = std::getenv("MYGIT_GPU_LAYERS");
        const int gpu_layers = configured_layers ? std::stoi(configured_layers) : -1;
        engine = std::make_unique<mygit::ai::LlamaClient>(
            model_path ? model_path : "", gpu_layers);
        last_error.clear();
        return 0;
    } catch (const std::exception& e) {
        engine.reset();
        last_error = e.what();
        return 1;
    }
}

const char* mygit_inference_review(const char* prompt) {
    std::lock_guard<std::mutex> lock(engine_mutex);
    try {
        if (!engine) throw std::runtime_error("Inference engine is not initialized");
        thread_local std::string result;
        result = engine->review(prompt ? prompt : "");
        last_error.clear();
        return result.c_str();
    } catch (const std::exception& e) {
        last_error = e.what();
        return nullptr;
    }
}

const char* mygit_inference_commit(const char* prompt) {
    std::lock_guard<std::mutex> lock(engine_mutex);
    try {
        if (!engine) throw std::runtime_error("Inference engine is not initialized");
        thread_local std::string result;
        result = engine->generate_commit_message(prompt ? prompt : "");
        last_error.clear();
        return result.c_str();
    } catch (const std::exception& e) {
        last_error = e.what();
        return nullptr;
    }
}

const char* mygit_inference_error() {
    return last_error.c_str();
}

}
