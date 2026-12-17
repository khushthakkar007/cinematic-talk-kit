#!/usr/bin/env bash
# Talk kit setup and launcher (Mac / Linux).  ./setup.sh   (or ./setup.sh reconfigure to choose again)
set -e
cd "$(dirname "$0")"
HERE="$PWD/native"; VENV="$HERE/.venv"; PY="$VENV/bin/python"; MF="$HERE/machine.json"
echo; echo "  ===  Talk kit  ==="
OS="$(uname -s)"; NV=""; command -v nvidia-smi >/dev/null 2>&1 && NV="$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1)"
if [ "$OS" = "Darwin" ]; then RAM=$(( $(sysctl -n hw.memsize) / 1073741824 )); CORES=$(sysctl -n hw.ncpu); CHIP="$(sysctl -n machdep.cpu.brand_string 2>/dev/null)"
else RAM=$(( $(grep MemTotal /proc/meminfo | awk '{print $2}') / 1048576 )); CORES=$(nproc); CHIP="$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2)"; fi
echo "  Processor: ${CHIP:-unknown} ($CORES threads)  |  Memory: ${RAM} GB  |  NVIDIA: ${NV:-none}"
if [ ! -f "$MF" ] || [ ! -x "$PY" ] || [ "$1" = "reconfigure" ]; then
  if [ -n "$NV" ]; then REC=1; elif [ "$RAM" -ge 8 ]; then REC=2; else REC=3; fi
  echo; echo "  How should the presenter view turn your voice into text (voice cues and rehearsals)?"
  echo "   1  Whisper on the NVIDIA graphics card  - fastest, free, offline ${NV:+($NV)}"
  echo "   2  Whisper on the processor            - free, offline, a little slower (good on Apple Silicon)"
  echo "   3  Cloud only (ElevenLabs Scribe)       - smallest install, needs internet and an ElevenLabs key"
  read -r -p "  Choose 1, 2 or 3 (Enter = $REC, recommended): " C; C="${C:-$REC}"
  case "$C" in
    1) ENGINE=whisper; DEVICE=cuda; MODEL=small.en; LABEL="Whisper on the NVIDIA GPU (small.en)";;
    2) ENGINE=whisper; DEVICE=cpu; if [ "$CORES" -ge 8 ]; then MODEL=base.en; else MODEL=tiny.en; fi; LABEL="Whisper on the processor ($MODEL)";;
    *) ENGINE=none; DEVICE=none; MODEL=""; LABEL="Cloud speech to text (ElevenLabs Scribe)";;
  esac
  PYBASE=""; for p in python3.12 python3.11 python3.10 python3; do command -v $p >/dev/null 2>&1 && $p -c 'import sys;exit(0 if (3,10)<=sys.version_info[:2]<=(3,12) else 1)' && { PYBASE=$p; break; }; done
  [ -z "$PYBASE" ] && { echo "  Python 3.10-3.12 is needed (Mac: brew install python@3.12). Then run ./setup.sh again."; exit 1; }
  [ -x "$PY" ] || "$PYBASE" -m venv "$VENV"
  "$PY" -m pip install -q --upgrade pip
  PKGS="numpy"; [ "$ENGINE" = whisper ] && PKGS="$PKGS faster-whisper"; [ "$DEVICE" = cuda ] && PKGS="$PKGS nvidia-cublas-cu12 nvidia-cudnn-cu12==9.*"
  echo "  Installing: $PKGS"; "$PY" -m pip install -q $PKGS
  if [ "$ENGINE" = whisper ] && [ ! -f "$HERE/models/$MODEL/model.bin" ]; then
    echo "  Downloading the speech model ($MODEL) into the kit folder..."
    "$PY" -c "import sys; from faster_whisper.utils import download_model; download_model(sys.argv[1], output_dir=sys.argv[2])" "$MODEL" "$HERE/models/$MODEL"
  fi
  printf '{"engine": "%s", "device": "%s", "model": "%s", "label": "%s"}\n' "$ENGINE" "$DEVICE" "$MODEL" "$LABEL" > "$MF"
  echo "  Set up: $LABEL"
fi
exec "$PY" "$HERE/server.py" --open present
