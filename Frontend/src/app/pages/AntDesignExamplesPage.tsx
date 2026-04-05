import AntDesignExamples from "@/examples/AntDesignExamples";

/**
 * Ant Design 예제 페이지
 * /app/examples 경로로 접근 가능
 */
export default function AntDesignExamplesPage() {
  return (
    <div className="min-h-screen bg-background">
      <div className="container mx-auto py-8">
        <AntDesignExamples />
      </div>
    </div>
  );
}

