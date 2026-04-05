from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.modules.portfolio.repository import PortfolioRepository
from app.modules.portfolio.schema import (
    PortfolioCreateRequest,
    PortfolioCreateResponse,
    PortfolioUpdateRequest,
    PortfolioUpdateResponse,
    PortfolioAsset,
    PortfolioInfo
)
from app.modules.backtesting.service import BacktestingService
from app.core.error_codes import ERRORS
from app.utils.response import raise_app_error

from app.core.logger import logger


class PortfolioService:
    def __init__(self, repo: PortfolioRepository, backtest_service: BacktestingService):
        self.repo = repo
        self.backtest_service = backtest_service


    async def get_portfolio_detail(
        self,
        user_id: int,
        portfolio_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        포트폴리오 단건 조회
        - portfolio_id가 있으면: 해당 포트폴리오
        - 없으면: 해당 유저의 가장 최근 포트폴리오
        """
        # 1) 대상 포트폴리오 찾기
        if portfolio_id is not None:
            portfolio = self.repo.get_by_id_and_user(portfolio_id, user_id)
        else:
            portfolio = self.repo.get_latest_by_user(user_id)

        if portfolio is None:
            # 사용자 소유 포트폴리오 없음
            raise_app_error("PF-404")  # portfolio_not_found

        # 2) 자산 목록 조회
        assets_rows = self.repo.get_assets_by_portfolio(portfolio.id)

        assets = [
            PortfolioAsset(
                category=row.category or "",
                name=row.name or "",
                price=row.price or 0,
                quantity=row.quantity or 0,
            )
            for row in assets_rows
        ]

        # 3) API 명세에 맞는 dict 조립
        info = PortfolioInfo(
            portfolio_id=portfolio.id,
            name=portfolio.name or "",
            total_budget=portfolio.total_budget,
            assets=assets,
            stock_amount=portfolio.stock_amount,
            bond_amount=portfolio.bond_amount,
            cash_amount=portfolio.cash_amount,
            stock_pct=portfolio.stock_pct,
            bond_pct=portfolio.bond_pct,
            cash_pct=portfolio.cash_pct,
            evaluation=portfolio.evaluation,
        )

        # 응답용 dict (utils.response.success()에서 감쌈)
        return info.model_dump()                                                                                      


    async def get_dashboard_data(
        self,
        user_id: int,
        portfolio_id: int | None,
        window: str = "12m",  # window는 추후 backtesting 연동 시 사용할 예정
    ) -> dict:
        """
        대시보드 응답 조립 (v1)
        - DB 기반 포트폴리오 목록 + 선택된 포트폴리오 정보
        - backtesting / asset_table / ai_analysis 는 일단 하드코딩 더미 데이터
        """

        # 1️⃣ 사용자 포트폴리오 목록 조회
        items = self.repo.list_by_user(user_id)

        # 2️⃣ 선택된 포트폴리오 결정
        if portfolio_id is not None:
            # 명시적으로 선택된 포트폴리오
            selected = self.repo.get_by_id_and_user(portfolio_id=portfolio_id, user_id=user_id)
        else:
            # 기본값: 가장 최근 포트폴리오
            selected = self.repo.get_latest_by_user(user_id=user_id)

        # 3️⃣ 포트폴리오가 하나도 없다면 → 생성 페이지로 유도
        if selected is None:
            return {
                "meta": {"user_id": user_id},
                "portfolios_list": {
                    "selected_portfolio_id": None,
                    "items": items,  # 대부분 빈 리스트일 것
                },
                "portfolio_info": None,
                "backtesting": None,
                "asset_table": None,
                "risk_evaluation": None,
                "ai_analysis": None,
                "redirect": "create",  # 프론트에서 이 값 보고 "포트폴리오 생성하기"로 이동
            }

        # 4️⃣ 선택된 포트폴리오의 자산 목록 조회
        asset_rows = self.repo.get_assets_by_portfolio(portfolio_id=selected.id)

        assets = [
            {
                "category": row.category,
                "name": row.name,
                "price": row.price,
                "quantity": row.quantity,
            }
            for row in asset_rows
        ]

        # 5️⃣ 포트폴리오 기본 정보 (PORTFOLIOS 테이블 기준)
        portfolio_info = {
            "portfolio_id": selected.id,
            "name": selected.name,
            "total_budget": selected.total_budget,
            "assets": assets,
            "stock_amount": selected.stock_amount,
            "bond_amount": selected.bond_amount,
            "cash_amount": selected.cash_amount,
            "stock_pct": selected.stock_pct,
            "bond_pct": selected.bond_pct,
            "cash_pct": selected.cash_pct,
            "evaluation": selected.evaluation,
        }

        # 6️⃣ backtesting 더미 데이터 (추후 PORTFOLIO_BACKTESTINGS 연동 예정)
        backtesting = {
            "window": window,
            "profit_rate": 0.18,          # 18% 수익률
            "max_drawdown": -0.12,        # -12% MDD
            "sharpe_ratio": 1.35,
            "summary": "최근 12개월 기준으로 시장 대비 양호한 성과를 기록한 포트폴리오입니다.",
        }

        # 7️⃣ 자산별 성과 테이블 더미 데이터 (추후 DB 데이터 연결 필요)
        asset_table = {
            "rows": [
                {"label": "KOSPI200", "return_pct": 18.0, "mdd_pct": -15.2, "status": "시장 지표"},
                {"label": "안정형",   "return_pct":  8.5, "mdd_pct":  -6.8, "status": "비교 포트폴리오"},
                {"label": "균형형",   "return_pct": 25.0, "mdd_pct": -11.3, "status": "선택됨"},
                {"label": "공격형",   "return_pct": 32.7, "mdd_pct": -22.1, "status": "비교 포트폴리오"},
            ]
        }

        # 8️⃣ 리스크 평가 더미 데이터
        risk_evaluation = {
            "rating": "medium",  # low / medium / high 등
            "summary_text": (
                "주식 비중이 상대적으로 높은 편이지만 채권과 현금 비중이 일정 수준 포함되어 "
                "변동성을 완화하고 있습니다. 중위험·중수익 성향의 포트폴리오로 평가됩니다."
            ),
        }

        # 9️⃣ AI 분석 더미 데이터
        ai_analysis = {
            "headline": f"{selected.name or '포트폴리오'} — 최근 구간에서 시장 대비 양호한 성과",
            "detail_text": (
                "최근 12개월 수익률이 KOSPI200 대비 초과 수익을 기록하고 있습니다. "
                "특히 성장주/기술주 비중이 성과를 견인했으며, 채권과 현금 비중이 급락 구간에서 "
                "손실을 완충하는 역할을 했습니다."
            ),
            "suggestions": (
                "단일 섹터 쏠림을 피하기 위해 업종 분산을 유지하고, "
                "현금 비중을 10~15% 사이로 관리해 리밸런싱 여력을 확보하는 것을 권장합니다."
            ),
        }

        # 🔟 최종 응답
        return {
            "meta": {"user_id": user_id},
            "portfolios_list": {
                "selected_portfolio_id": selected.id,
                "items": items,
            },
            "portfolio_info": portfolio_info,
            "backtesting": backtesting,
            "asset_table": asset_table,
            "risk_evaluation": risk_evaluation,
            "ai_analysis": ai_analysis,
        }




    # -------------------------
    #  포트폴리오 구성 비율 계산
    # -------------------------

    def _calculate_amounts_and_ratios(
        self, total_budget: int, assets: list[dict]
    ) -> dict:
        """
        자산 목록을 기반으로 주식/채권/현금 금액 및 비율 계산
        """
        stock_amount = 0
        bond_amount = 0
        cash_amount = 0

        for a in assets:
            amount = a["price"] * a["quantity"]

            category = a.get("category")

            # ✅ 한국어 / 영어 둘 다 대응
            if category in ("stock", "주식"):
                stock_amount += amount
            elif category in ("bond", "채권"):
                bond_amount += amount
            elif category in ("cash", "현금"):
                cash_amount += amount

        # total_budget이 0이거나 비어있으면 자산 합계 기준으로 보정
        base = total_budget if total_budget > 0 else (stock_amount + bond_amount + cash_amount) or 1

        stock_pct = round(stock_amount / base * 100, 2)
        bond_pct = round(bond_amount / base * 100, 2)
        cash_pct = round(cash_amount / base * 100, 2)

        return {
            "stock_amount": stock_amount,
            "bond_amount": bond_amount,
            "cash_amount": cash_amount,
            "stock_pct": stock_pct,
            "bond_pct": bond_pct,
            "cash_pct": cash_pct,
        }


    # -------------------------
    #  포트폴리오 생성
    # -------------------------

    async def create_portfolio(
        self,
        user_id: int,
        payload: PortfolioCreateRequest,
    ) -> PortfolioCreateResponse:
        """
        포트폴리오 생성
        - router 에서 Session-Id 로 식별된 user_id 를 넘겨받음
        - self.repo 에 이미 db 세션이 주입되어 있으므로 db 인자는 받지 않음
        - 자산 목록 기준 amount/pct 계산
        - created_at / updated_at 은 DB/ORM 에서 자동 관리
        
        """
        # Pydantic 모델 -> dict 리스트로 변환
        assets = [a.model_dump() for a in payload.assets]

        # 총 예산 + 자산 목록 기준으로 금액/비율 계산
        calc = self._calculate_amounts_and_ratios(
            total_budget=payload.total_budget,
            assets=assets,
        )

        # RDB 에 포트폴리오 및 자산 목록 저장
        portfolio = self.repo.create_portfolio(
            user_id=user_id,
            name=payload.portfolio_name,
            total_budget=payload.total_budget,
            stock_amount=calc["stock_amount"],
            bond_amount=calc["bond_amount"],
            cash_amount=calc["cash_amount"],
            stock_pct=calc["stock_pct"],
            bond_pct=calc["bond_pct"],
            cash_pct=calc["cash_pct"],
            evaluation=payload.risk_text,
            assets=assets,
        )

        logger.info(f"[CREATE-PORTFOLIO] Before insert: {portfolio.__dict__}")

        return PortfolioCreateResponse(
            portfolio_id=portfolio.id,
            user_id=user_id,
            portfolio_name=portfolio.name,
        )


    # -------------------------
    #  포트폴리오 수정
    # -------------------------

    async def update_portfolio(
        self,
        user_id: int,
        portfolio_id: int,
        payload: PortfolioUpdateRequest,
    ) -> PortfolioUpdateResponse:
        """
        포트폴리오 수정
        - user_id + portfolio_id 로 소유권 검증
        - 기존 자산 목록 삭제 후, 새 자산 목록으로 재구성 (v1 단순 전략)
        """
        assets = [a.model_dump() for a in payload.assets]

        calc = self._calculate_amounts_and_ratios(
            total_budget=payload.total_budget,
            assets=assets,
        )

        logger.info(f"[CALC] total={payload.total_budget}, result={calc}")

        portfolio = self.repo.update_portfolio(
            portfolio_id=portfolio_id,
            user_id=user_id,
            name=payload.portfolio_name,
            total_budget=payload.total_budget,
            stock_amount=calc["stock_amount"],
            bond_amount=calc["bond_amount"],
            cash_amount=calc["cash_amount"],
            stock_pct=calc["stock_pct"],
            bond_pct=calc["bond_pct"],
            cash_pct=calc["cash_pct"],
            evaluation=payload.risk_text,
            assets=assets,
        )

        if portfolio is None:
            raise_app_error(ERRORS["PF-404"]) # 포트폴리오가 존재하지 않는 경우

        return PortfolioUpdateResponse(
            portfolio_id=portfolio.id,
            user_id=user_id,
            portfolio_name=portfolio.name,
        )


    # async def get_dashboard_data(self, user_id: int, portfolio_id: str | None, window: str = "12m") -> dict:
    #     """
    #     대시보드 응답 조립
    #     """
    #     # TODO(실구현):
    #     # 1) items = self.repo.list_by_user(user_id)
    #     # 2) selected = get_by_id_and_user(...) if portfolio_id else get_latest_by_user(user_id)
    #     # 3) 포트폴리오 없으면 {"redirect": "create"} 반환
    #     # 4) backtesting = await self.backtest_service.get_backtesting_result(selected["portfolio_id"], window)
    #     # 5) asset_table / risk_evaluation / ai_analysis 생성
    #     # 6) 전체 dict 반환

    #     selected_portfolio_id = portfolio_id or "p-789"
    #     items = self.repo.list_by_user(user_id)

    #     portfolio_info = {
    #         "portfolio_id": selected_portfolio_id,
    #         "name": "균형형" if selected_portfolio_id == "p-789" else "안정형",
    #         "total_budget": 50000000,
    #         "assets": [
    #             {"category": "주식", "name": "삼성전자", "price": 75000, "quantity": 200},
    #             {"category": "주식", "name": "카카오",   "price": 52000, "quantity": 150},
    #             {"category": "채권", "name": "국고채 3년", "price": 100000, "quantity": 100},
    #             {"category": "현금", "name": "예금",     "price": 1, "quantity": 5000000},
    #         ],
    #         "stock_amount": 22800000,
    #         "bond_amount": 10000000,
    #         "cash_amount": 5000000,
    #         "stock_pct": 63.33,
    #         "bond_pct": 27.78,
    #         "cash_pct": 13.89,
    #     }

    #     backtesting = await self.backtest_service.get_backtesting_result(
    #         portfolio_id=selected_portfolio_id, window=window
    #     )

    #     asset_table = {
    #         "rows": [
    #             {"label": "KOSPI200", "return_pct": 18.0, "mdd_pct": -15.2, "status": "시장 지표"},
    #             {"label": "안정형",   "return_pct":  8.5, "mdd_pct":  -6.8, "status": "비교 포트폴리오"},
    #             {"label": "균형형",   "return_pct": 25.0, "mdd_pct": -11.3, "status": "선택됨"},
    #             {"label": "공격형",   "return_pct": 32.7, "mdd_pct": -22.1, "status": "비교 포트폴리오"},
    #         ]
    #     }

    #     risk_evaluation = {
    #         "rating": "low",
    #         "summary_text": "주식 63%로 다소 공격적이나 채권/현금이 변동성을 완화합니다. MDD가 12% 이하로 상대적으로 안정적입니다."
    #     }

    #     ai_analysis = {
    #         "headline": "균형형 포트폴리오, 시장 대비 초과 수익 달성",
    #         "detail_text": (
    #             "최근 12개월간 25% 수익률로 KOSPI200(18%) 대비 7%p 초과 달성. "
    #             "기술주 중심 편입이 성과를 견인했으며 채권/현금으로 리스크를 완화했습니다."
    #         ),
    #         "suggestions": "기술주 비중 60% 이내 유지, 채권 만기 다변화, 현금 10% 이상 유지"
    #     }

    #     return {
    #         "meta": {"user_id": f"u-{user_id}"},
    #         "portfolios_list": {"selected_portfolio_id": selected_portfolio_id, "items": items},
    #         "portfolio_info": portfolio_info,
    #         "backtesting": backtesting,
    #         "asset_table": asset_table,
    #         "risk_evaluation": risk_evaluation,
    #         "ai_analysis": ai_analysis,
    #     }