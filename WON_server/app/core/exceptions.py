from fastapi import HTTPException

'''
프로젝트 전체에서 사용할 공식 에러 코드 목록 정의
어떤 로직이 어떤 에러코드를 사용할지 참조하기 위한 내부 정의
'''


def not_found(msg: str = "Not Found"):
    raise HTTPException(status_code=404, detail=msg)

def bad_request(msg: str = "Bad Request"):
    raise HTTPException(status_code=400, detail=msg)
