# 오프라인 인덱싱 스크립트 진입점. ingest -> embeddings -> vector_store 파이프라인을 연결해 인덱스를 생성/갱신 

import argparse
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, List, Sequence

from .config import FS_RAG_VERSION, get_settings
from .embeddings import embed_texts
...
def build_index(*, overwrite: bool = False) -> dict[str, Any]:
    settings = get_settings()
    chunks = _load_chunks(settings.data_root)
    embeddings = embed_texts([chunk.text for chunk in chunks])
    store = _init_store(overwrite=overwrite)
    store.add_documents(
        ids=[chunk.doc_id for chunk in chunks],
        embeddings=embeddings,
        metadatas=[chunk.metadata for chunk in chunks],
        texts=[chunk.text for chunk in chunks],
    )
    store.persist()
    ...