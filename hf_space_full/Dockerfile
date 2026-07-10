FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=7860 \
    OMP_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 \
    TOKENIZERS_PARALLELISM=false \
    HF_HOME=/home/user/.cache/huggingface \
    TRANSFORMERS_CACHE=/home/user/.cache/huggingface/transformers

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

RUN apt-get update && \
    apt-get install -y --no-install-recommends git git-lfs curl && \
    rm -rf /var/lib/apt/lists/*

COPY --chown=user requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY --chown=user . .

RUN mkdir -p ui_runs && \
    chown user:user /home/user/app ui_runs && \
    chmod 755 /home/user/app ui_runs

USER user

EXPOSE 7860

CMD ["python", "start_hf_space.py"]
