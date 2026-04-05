// src/app/errors/AppErrorBoundary.tsx
import { Component, ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
}

export class AppErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="w-full min-h-[60vh] flex flex-col items-center justify-center text-center p-8">
          <h1 className="text-3xl font-bold text-[var(--foreground)]">
            ⚠️ 예상치 못한 오류 발생
          </h1>
          <p className="text-[var(--muted-foreground)] mt-3">
            페이지 렌더링 중 문제가 발생했습니다.
          </p>
        </div>
      );
    }

    return this.props.children;
  }
}
