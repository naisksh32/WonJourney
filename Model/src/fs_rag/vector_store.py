# 벡터 저장소(FAISS/Chroma/PGVector 등) 접근 레이어. 인덱스 로드/저장, 문서 추가, 검색 인터페이스를 정의

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

import numpy as np

logger = logging.getLogger(__name__)

SUPPORTED_BACKENDS = {"naive"}


@dataclass
class VectorStore:
    index_dir: Path
    dim: int
    overwrite: bool = False

    _embeddings: np.ndarray | None = None
    _ids: List[str] | None = None
    _texts: List[str] | None = None
    _metas: List[Dict[str, Any]] | None = None

    def __post_init__(self) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        if not self.overwrite:
            self._load()
        else:
            self._reset()

    # Public API -----------------------------------------------------
    def add_documents(
        self,
        *,
        ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        metadatas: Sequence[Dict[str, Any]],
        texts: Sequence[str],
    ) -> None:
        if not (len(ids) == len(embeddings) == len(metadatas) == len(texts)):
            raise ValueError("ids/embeddings/metadatas/texts lengths must match")

        emb_array = np.asarray(embeddings, dtype=np.float32)
        if emb_array.shape[1] != self.dim:
            raise ValueError(f"Embedding dimension mismatch: expected {self.dim}, got {emb_array.shape[1]}")

        if self._embeddings is None:
            self._embeddings = emb_array
            self._ids = list(ids)
            self._texts = list(texts)
            self._metas = list(metadatas)
        else:
            self._embeddings = np.vstack([self._embeddings, emb_array])
            self._ids.extend(ids)
            self._texts.extend(texts)
            self._metas.extend(metadatas)

    def similarity_search_by_vector(
        self,
        vector: Sequence[float],
        *,
        top_k: int,
        filters: Dict[str, Any] | None = None,
    ) -> List[Dict[str, Any]]:
        if self._embeddings is None or not len(self._embeddings):
            return []

        query = np.asarray(vector, dtype=np.float32)
        if query.shape[0] != self.dim:
            raise ValueError(f"Query embedding dimension mismatch: expected {self.dim}")

        embeddings = self._embeddings
        scores = embeddings @ query / (
            (np.linalg.norm(embeddings, axis=1) * np.linalg.norm(query) + 1e-9)
        )

        filter_mask = self._build_filter_mask(filters or {})
        if filter_mask is not None:
            valid_idx = np.where(filter_mask)[0]
            embeddings = embeddings[valid_idx]
            scores = scores[valid_idx]
            ids = [self._ids[i] for i in valid_idx]
            texts = [self._texts[i] for i in valid_idx]
            metas = [self._metas[i] for i in valid_idx]
        else:
            ids = self._ids or []
            texts = self._texts or []
            metas = self._metas or []

        if not len(scores):
            return []

        top_indices = np.argsort(-scores)[: max(1, top_k)]
        results: List[Dict[str, Any]] = []
        for rank in top_indices:
            results.append(
                {
                    "doc_id": ids[rank],
                    "text": texts[rank],
                    "metadata": metas[rank],
                    "score": float(scores[rank]),
                }
            )
        return results

    def persist(self) -> None:
        if self._embeddings is None:
            logger.info("No embeddings to persist for %s", self.index_dir)
            return
        
        # 데이터 일관성 확인
        if not (len(self._ids) == len(self._texts) == len(self._metas) == len(self._embeddings)):
            logger.error(f"저장 전 데이터 일관성 오류: ids={len(self._ids)}, texts={len(self._texts)}, metas={len(self._metas)}, embeddings={len(self._embeddings)}")
            raise ValueError("데이터 일관성 오류: 저장할 수 없습니다")
        
        try:
            # 디렉토리 생성
            self.index_dir.mkdir(parents=True, exist_ok=True)
            
            # numpy 파일 저장 (임시 파일 방식 제거 - 직접 저장)
            emb_path = self.index_dir / "embeddings.npy"
            np.save(emb_path, self._embeddings)
            
            # 파일 저장 확인
            if not emb_path.exists() or emb_path.stat().st_size == 0:
                raise IOError(f"임베딩 파일 저장 실패: {emb_path}")
            
            logger.info(f"임베딩 저장 완료: {emb_path} ({emb_path.stat().st_size} bytes)")
            
            # JSON 파일들 저장
            ids_path = self.index_dir / "ids.json"
            texts_path = self.index_dir / "texts.json"
            metas_path = self.index_dir / "metas.json"
            
            ids_path.write_text(json.dumps(self._ids, ensure_ascii=False), encoding="utf-8")
            texts_path.write_text(json.dumps(self._texts, ensure_ascii=False), encoding="utf-8")
            metas_path.write_text(json.dumps(self._metas, ensure_ascii=False), encoding="utf-8")
            
            logger.info(f"인덱스 저장 완료: {len(self._ids)}개 문서")
            
        except Exception as e:
            logger.error(f"인덱스 저장 실패: {e}")
            import traceback
            logger.exception(traceback.format_exc())
            raise

    def close(self) -> None:  # pragma: no cover
        self.persist()

    # Internal helpers ----------------------------------------------
    def _reset(self) -> None:
        self._embeddings = None
        self._ids = []
        self._texts = []
        self._metas = []

    def _load(self) -> None:
        emb_path = self.index_dir / "embeddings.npy"
        ids_path = self.index_dir / "ids.json"
        texts_path = self.index_dir / "texts.json"
        metas_path = self.index_dir / "metas.json"
        
        # 임베딩 파일은 필수 (RAG 작동을 위해)
        if not emb_path.exists():
            logger.warning(f"임베딩 파일이 없습니다: {emb_path}")
            self._reset()
            return
        
        # 파일 크기 확인 (0바이트면 손상된 것으로 간주)
        try:
            if emb_path.stat().st_size == 0:
                logger.warning(f"인덱스 파일이 손상되었습니다 (크기: 0바이트): {emb_path}")
                self._reset()
                return
        except OSError as e:
            logger.error(f"파일 크기 확인 실패: {e}")
            self._reset()
            return
        
        try:
            # numpy 파일 로드 시도 (에러 처리 강화)
            try:
                self._embeddings = np.load(emb_path, allow_pickle=False)
                logger.info(f"임베딩 로드 성공: shape={self._embeddings.shape if self._embeddings is not None else None}")
            except (OSError, IOError, ValueError) as np_error:
                error_msg = str(np_error).lower()
                if "no data left in file" in error_msg:
                    logger.error(f"⚠️ numpy 파일이 손상되었습니다 (데이터 없음): {emb_path}")
                    logger.error("인덱스를 재빌드해야 합니다.")
                    self._reset()
                    raise
                else:
                    logger.error(f"⚠️ numpy 파일 로드 실패: {np_error}")
                    self._reset()
                    raise
            
            num_docs = len(self._embeddings) if self._embeddings is not None else 0
            
            # JSON 파일들 로드 (일부 누락 허용 - 기본값 사용)
            try:
                self._ids = json.loads(ids_path.read_text(encoding="utf-8")) if ids_path.exists() else []
            except Exception as e:
                logger.warning(f"ids.json 로드 실패, 자동 생성: {e}")
                self._ids = []
            
            try:
                self._texts = json.loads(texts_path.read_text(encoding="utf-8")) if texts_path.exists() else []
            except Exception as e:
                logger.warning(f"texts.json 로드 실패, 빈 문자열 사용: {e}")
                self._texts = []
            
            try:
                self._metas = json.loads(metas_path.read_text(encoding="utf-8")) if metas_path.exists() else []
            except Exception as e:
                logger.warning(f"metas.json 로드 실패, 빈 딕셔너리 사용: {e}")
                self._metas = []
            
            # 데이터 개수 맞추기 (임베딩 개수 기준)
            if num_docs > 0:
                # IDs가 없으면 자동 생성
                if not self._ids:
                    logger.warning(f"IDs가 없어 자동 생성합니다: {num_docs}개")
                    self._ids = [f"doc_{i}" for i in range(num_docs)]
                elif len(self._ids) != num_docs:
                    logger.warning(f"IDs 개수 불일치 ({len(self._ids)} != {num_docs}), 조정합니다")
                    if len(self._ids) < num_docs:
                        self._ids.extend([f"doc_{i}" for i in range(len(self._ids), num_docs)])
                    else:
                        self._ids = self._ids[:num_docs]
                
                # Texts가 없으면 빈 문자열 사용
                if not self._texts:
                    logger.warning(f"Texts가 없어 빈 문자열을 사용합니다: {num_docs}개")
                    self._texts = [""] * num_docs
                elif len(self._texts) != num_docs:
                    logger.warning(f"Texts 개수 불일치 ({len(self._texts)} != {num_docs}), 조정합니다")
                    if len(self._texts) < num_docs:
                        self._texts.extend([""] * (num_docs - len(self._texts)))
                    else:
                        self._texts = self._texts[:num_docs]
                
                # Metas가 없으면 빈 딕셔너리 사용
                if not self._metas:
                    logger.warning(f"Metas가 없어 빈 딕셔너리를 사용합니다: {num_docs}개")
                    self._metas = [{}] * num_docs
                elif len(self._metas) != num_docs:
                    logger.warning(f"Metas 개수 불일치 ({len(self._metas)} != {num_docs}), 조정합니다")
                    if len(self._metas) < num_docs:
                        self._metas.extend([{}] * (num_docs - len(self._metas)))
                    else:
                        self._metas = self._metas[:num_docs]
            
            logger.info(f"✅ 인덱스 로드 성공: {num_docs}개 문서 (일부 파일 누락 허용)")
            
        except (OSError, IOError, ValueError) as e:
            error_msg = str(e).lower()
            if "no data left in file" in error_msg or "file" in error_msg:
                logger.error(f"인덱스 파일 로드 실패 (파일 손상 가능성): {e}")
                logger.error(f"실패한 파일: {emb_path}")
                self._reset()
                raise
            else:
                logger.error(f"인덱스 로드 실패: {e}")
                self._reset()
                raise
        except Exception as e:
            logger.error(f"인덱스 로드 중 예상치 못한 오류: {e}")
            self._reset()
            raise

    def _build_filter_mask(self, filters: Dict[str, Any]) -> np.ndarray | None:
        if not filters:
            return None

        mask = np.ones(len(self._ids or []), dtype=bool)
        for key, value in filters.items():
            if value is None:
                continue
            col = np.array([
                (meta or {}).get(key)
                for meta in (self._metas or [])
            ])
            mask &= col == value
        return mask


def get_store(
    *,
    index_dir: Path | str,
    dim: int,
    backend: str = "naive",
    overwrite: bool = False,
) -> VectorStore:
    if backend not in SUPPORTED_BACKENDS:
        raise ValueError(f"Unsupported backend '{backend}'. Supported: {SUPPORTED_BACKENDS}")

    return VectorStore(Path(index_dir), dim=dim, overwrite=overwrite)


__all__ = ["get_store", "VectorStore", "SUPPORTED_BACKENDS"]
