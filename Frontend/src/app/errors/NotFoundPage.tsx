// src/app/errors/NotFoundPage.tsx
import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="w-full min-h-[60vh] flex flex-col items-center justify-center text-center p-8">
      <h1 className="text-4xl font-bold text-[var(--foreground)]">404</h1>
      <p className="text-[var(--muted-foreground)] mt-2">
        페이지를 찾을 수 없습니다.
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
