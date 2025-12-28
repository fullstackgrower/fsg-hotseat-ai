#!/bin/bash
# =============================================================================
# Hotseat-AI: AI Model Download Script
# =============================================================================
# Downloads required AI models for offline operation:
#   - whisper.cpp small model (466 MB) - Speech to Text
#   - Qwen2.5-3B-Instruct Q4 (2 GB) - LLM for questions/analysis
#   - Piper TTS voices (80 MB) - Text to Speech
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default model directory
MODEL_DIR="${HOTSEAT_MODEL_DIR:-$HOME/.hotseat-ai/models}"

# Model URLs
WHISPER_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"
WHISPER_FILE="whisper-small.bin"
WHISPER_SHA256="1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b"

QWEN_URL="https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf"
QWEN_FILE="qwen2.5-3b-instruct-q4_k_m.gguf"

PIPER_VOICE_BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US"
PIPER_AMY_ONNX="amy/medium/en_US-amy-medium.onnx"
PIPER_AMY_JSON="amy/medium/en_US-amy-medium.onnx.json"
PIPER_JOE_ONNX="joe/medium/en_US-joe-medium.onnx"
PIPER_JOE_JSON="joe/medium/en_US-joe-medium.onnx.json"

# -----------------------------------------------------------------------------
# Helper Functions
# -----------------------------------------------------------------------------

print_header() {
    echo -e "\n${BLUE}==============================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}==============================================================================${NC}\n"
}

print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

check_disk_space() {
    local required_gb=5
    local available_gb=$(df -BG "$MODEL_DIR" 2>/dev/null | tail -1 | awk '{print $4}' | sed 's/G//')

    if [ -z "$available_gb" ]; then
        print_warning "Could not check disk space"
        return 0
    fi

    if [ "$available_gb" -lt "$required_gb" ]; then
        print_error "Insufficient disk space. Required: ${required_gb}GB, Available: ${available_gb}GB"
        exit 1
    fi

    print_status "Disk space check passed (${available_gb}GB available)"
}

download_with_progress() {
    local url="$1"
    local output="$2"
    local description="$3"

    echo -e "\n${YELLOW}Downloading:${NC} $description"
    echo -e "${YELLOW}From:${NC} $url"
    echo -e "${YELLOW}To:${NC} $output"

    if command -v curl &> /dev/null; then
        curl -L --progress-bar -o "$output" "$url"
    elif command -v wget &> /dev/null; then
        wget --show-progress -O "$output" "$url"
    else
        print_error "Neither curl nor wget found. Please install one."
        exit 1
    fi

    if [ -f "$output" ]; then
        local size=$(du -h "$output" | cut -f1)
        print_status "Downloaded: $output ($size)"
    else
        print_error "Failed to download: $output"
        exit 1
    fi
}

verify_checksum() {
    local file="$1"
    local expected="$2"

    if [ -z "$expected" ]; then
        return 0
    fi

    echo "Verifying checksum..."

    if command -v sha256sum &> /dev/null; then
        local actual=$(sha256sum "$file" | cut -d' ' -f1)
    elif command -v shasum &> /dev/null; then
        local actual=$(shasum -a 256 "$file" | cut -d' ' -f1)
    else
        print_warning "Cannot verify checksum (sha256sum/shasum not found)"
        return 0
    fi

    if [ "$actual" = "$expected" ]; then
        print_status "Checksum verified"
    else
        print_error "Checksum mismatch!"
        print_error "Expected: $expected"
        print_error "Actual:   $actual"
        exit 1
    fi
}

# -----------------------------------------------------------------------------
# Download Functions
# -----------------------------------------------------------------------------

download_whisper() {
    print_header "Downloading Whisper STT Model (~466 MB)"

    local dest="$MODEL_DIR/$WHISPER_FILE"

    if [ -f "$dest" ]; then
        print_status "Whisper model already exists: $dest"
        return 0
    fi

    download_with_progress "$WHISPER_URL" "$dest" "Whisper Small Model"
    verify_checksum "$dest" "$WHISPER_SHA256"
}

download_qwen() {
    print_header "Downloading Qwen2.5-3B LLM (~2 GB)"

    local dest="$MODEL_DIR/$QWEN_FILE"

    if [ -f "$dest" ]; then
        print_status "Qwen model already exists: $dest"
        return 0
    fi

    download_with_progress "$QWEN_URL" "$dest" "Qwen2.5-3B-Instruct Q4_K_M"
}

download_piper() {
    print_header "Downloading Piper TTS Voices (~80 MB)"

    local piper_dir="$MODEL_DIR/piper-voices"
    mkdir -p "$piper_dir"

    # Download Amy voice (female)
    if [ ! -f "$piper_dir/en_US-amy-medium.onnx" ]; then
        download_with_progress "$PIPER_VOICE_BASE/$PIPER_AMY_ONNX" "$piper_dir/en_US-amy-medium.onnx" "Amy Voice (Female)"
        download_with_progress "$PIPER_VOICE_BASE/$PIPER_AMY_JSON" "$piper_dir/en_US-amy-medium.onnx.json" "Amy Voice Config"
    else
        print_status "Amy voice already exists"
    fi

    # Download Joe voice (male)
    if [ ! -f "$piper_dir/en_US-joe-medium.onnx" ]; then
        download_with_progress "$PIPER_VOICE_BASE/$PIPER_JOE_ONNX" "$piper_dir/en_US-joe-medium.onnx" "Joe Voice (Male)"
        download_with_progress "$PIPER_VOICE_BASE/$PIPER_JOE_JSON" "$piper_dir/en_US-joe-medium.onnx.json" "Joe Voice Config"
    else
        print_status "Joe voice already exists"
    fi
}

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

main() {
    print_header "Hotseat-AI Model Downloader"

    echo "Model directory: $MODEL_DIR"
    echo ""

    # Create model directory
    mkdir -p "$MODEL_DIR"

    # Check disk space
    check_disk_space

    # Parse arguments
    local download_all=true
    local download_whisper_flag=false
    local download_qwen_flag=false
    local download_piper_flag=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --whisper)
                download_whisper_flag=true
                download_all=false
                shift
                ;;
            --qwen|--llm)
                download_qwen_flag=true
                download_all=false
                shift
                ;;
            --piper|--tts)
                download_piper_flag=true
                download_all=false
                shift
                ;;
            --model-dir)
                MODEL_DIR="$2"
                mkdir -p "$MODEL_DIR"
                shift 2
                ;;
            --help|-h)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --whisper       Download Whisper STT model only"
                echo "  --qwen, --llm   Download Qwen LLM model only"
                echo "  --piper, --tts  Download Piper TTS voices only"
                echo "  --model-dir DIR Set model directory (default: ~/.hotseat-ai/models)"
                echo "  --help, -h      Show this help"
                echo ""
                echo "If no options specified, downloads all models."
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done

    # Download models
    if [ "$download_all" = true ]; then
        download_whisper
        download_qwen
        download_piper
    else
        [ "$download_whisper_flag" = true ] && download_whisper
        [ "$download_qwen_flag" = true ] && download_qwen
        [ "$download_piper_flag" = true ] && download_piper
    fi

    print_header "Download Complete!"

    echo "Models installed to: $MODEL_DIR"
    echo ""
    echo "Total size:"
    du -sh "$MODEL_DIR"
    echo ""
    echo "Contents:"
    ls -lh "$MODEL_DIR"
    if [ -d "$MODEL_DIR/piper-voices" ]; then
        echo ""
        echo "Piper voices:"
        ls -lh "$MODEL_DIR/piper-voices"
    fi
}

main "$@"
