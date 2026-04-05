// src/app/errors/GeneralErrorPage.tsx
import { useRouteError, Link } from "react-router-dom";

export default function GeneralErrorPage() {
  const error: any = useRouteError();

  return (
    <div className="w-full min-h-[60vh] flex flex-col items-center justify-center text-center p-8">
      <h1 className="text-3xl font-bold text-[var(--foreground)]">
        ⚠️ 오류가 발생했습니다
      </h1>

      <p className="text-[var(--muted-foreground)] mt-3">
        {error?.statusText || error?.message || "알 수 없는 오류가 발생했습니다."}
      </p>

      <Link
        to="/"
        className="btn-primary mt-6 px-6 py-2 rounded-card"
      >
        홈으로 돌아가기
      </Link>
    </div>
  );
}
