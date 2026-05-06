# Minerva - RAG + Treino (skeleton)

Diretriz:
- Minerva é motor técnico (RAG modular) e NÃO "chatbot genérico"
- Treino profundo deve ser controlado (LoRA/QLoRA) e reprodutível
- Integração obrigatória com stack Intel (Windows): OpenVINO, IPEX, oneAPI quando aplicável

Ferramentas (open-source) previstas:
- PyTorch, Hugging Face Transformers, PEFT (LoRA/QLoRA), bitsandbytes (4/8-bit)
- Datasets (HF), ONNX, OpenVINO
- FAISS (RAG local) e/ou SQLite vetorial (fase inicial)

Pastas:
- rag/                -> índices, chunks, embeddings (FAISS/SQLite)
- models/             -> modelos exportados (ONNX/OpenVINO IR)
- training/           -> scripts de fine-tuning/LoRA e configs
