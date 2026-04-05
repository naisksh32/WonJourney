import { Info } from "lucide-react";
import { Popover } from "antd";

interface ChartInfoButtonProps {
  title: string;
  description: string;
}

export function ChartInfoButton({ title, description }: ChartInfoButtonProps) {
  return (
    <Popover
      content={
        <div className="max-w-xs">
          <p className="font-medium mb-2">{title}</p>
          <p className="whitespace-pre-line text-sm">{description}</p>
        </div>
      }
      trigger="hover"
      placement="top"
    >
      <button
        className="h-6 w-6 absolute top-2 right-2 z-10 p-1 rounded hover:bg-muted transition-colors"
        aria-label="차트 설명 보기"
      >
        <Info className="h-4 w-4 text-muted-foreground" />
      </button>
    </Popover>
  );
}

