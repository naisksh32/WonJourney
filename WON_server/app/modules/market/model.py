from sqlalchemy import Column, String, DateTime, BigInteger, Date, Text
from sqlalchemy.orm import relationship # 현재 사용되지 않지만, 관계 설정을 위해 유지합니다.
from app.db.database import Base # 가정: Base 클래스는 여기에 있습니다.

class AssetInfo(Base):
    __tablename__ = "asset_info"

    # Primary Key 및 Auto Increment 설정
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True) 
    
    # 변경된 컬럼명 및 타입 적용
    asset_code = Column(String(20), index=True) # 기존: sector_code (Primary Key) -> 변경: asset_code (Index)
    asset_name = Column(String(100))        # 기존: stock_name -> 변경: asset_name
    asset_type = Column(String(10))         # 기존: group_code -> 변경: asset_type
    sector_code = Column(String(10))        # 신규/변경
    sector = Column(String(100))            # 기존: industry_name -> 변경: sector
    listing_date = Column(Date)            # 기존: listing_date
    theme = Column(Text)                    # 신규 컬럼
    dart_no = Column(String(10))            # 신규 컬럼

    # relationship 설정 (필요 시 주석 해제하여 사용)
    # stocks = relationship("PortfolioStock", back_populates="asset_info")