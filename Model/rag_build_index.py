#!/usr/bin/env python3
"""
RAG 인덱스 빌드 스크립트
실행: python build_index.py
"""

import sys
import os

# 모듈 경로 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.fs_rag import pipeline

def main():
    print("📦 RAG 인덱스 빌드를 시작합니다...")
    print(f"데이터 경로: {pipeline.get_settings().data_root}")
    print(f"인덱스 경로: {pipeline.get_settings().index_dir}")
    
    try:
        doc_count = pipeline.build_index()
        print(f"\n✅ 인덱스 빌드 완료!")
        print(f"   - 총 {doc_count}개 문서 인덱싱됨")
        
        # 리소스 로드 테스트
        pipeline.load_resources()
        print("✅ 리소스 로드 성공!")
        
        # 테스트 검색
        print("\n🔍 테스트 검색: '삼성전자 2025년 2분기 매출액'")
        result = pipeline.search_financial_data(
            query="삼성전자 2025년 2분기 매출액",
            company_name="삼성전자",
            top_k=3
        )
        
        print(f"   - 검색 결과: {result['count']}개")
        for i, r in enumerate(result['results'][:2]):
            print(f"   [{i+1}] 점수: {r['score']:.3f}")
            print(f"       {r['text'][:100]}...")
        
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

