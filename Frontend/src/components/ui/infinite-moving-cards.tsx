"use client";

import { cn } from "@/lib/utils";
import React, { useEffect, useState } from "react";

export const InfiniteMovingCards = ({
  items,
  direction = "left",
  speed = "fast",
  pauseOnHover = true,
  className,
}: {
  items: React.ReactNode[];
  direction?: "left" | "right";
  speed?: "fast" | "normal" | "slow" | number; // 숫자로 직접 지정 가능 (초 단위)
  pauseOnHover?: boolean;
  className?: string;
}) => {
  const containerRef = React.useRef<HTMLDivElement>(null);
  const scrollerRef = React.useRef<HTMLUListElement>(null);

  useEffect(() => {
    getDirection();
    getSpeed();
  }, [direction, speed]);

  const [start, setStart] = useState(false);
  const [isPaused, setIsPaused] = useState(false);

  // items를 두 번 렌더링하여 무한 스크롤 효과 (React 컴포넌트 상태 유지)
  const duplicatedItems = [...items, ...items];

  const getDirection = () => {
    if (containerRef.current) {
      if (direction === "left") {
        containerRef.current.style.setProperty(
          "--animation-direction",
          "forwards"
        );
      } else {
        containerRef.current.style.setProperty(
          "--animation-direction",
          "reverse"
        );
      }
    }
  };

  const getSpeed = () => {
    if (containerRef.current) {
      let duration: string;
      
      if (typeof speed === "number") {
        // 숫자로 직접 지정된 경우 (초 단위)
        duration = `${speed}s`;
      } else if (speed === "fast") {
        duration = "20s";
      } else if (speed === "normal") {
        duration = "40s";
      } else {
        // "slow" 또는 기타
        duration = "80s";
      }
      
      containerRef.current.style.setProperty("--animation-duration", duration);
    }
  };

  return (
    <div
      ref={containerRef}
      className={cn(
        "scroller overflow-hidden",
        className
      )}
      onMouseEnter={() => pauseOnHover && setIsPaused(true)}
      onMouseLeave={() => pauseOnHover && setIsPaused(false)}
    >
      <ul
        ref={scrollerRef}
        className={cn(
          "flex min-w-full shrink-0 gap-2 py-4 w-max flex-nowrap",
          "animate-scroll"
        )}
        style={{
          animationPlayState: isPaused ? "paused" : "running",
        }}
      >
        {duplicatedItems.map((item, idx) => {
          // 뉴스 카드인지 확인 (Card에 min-w-[280px]가 있는지 확인)
          const isNewsCard = React.isValidElement(item) && 
            (item.props as any)?.className?.includes('min-w-[280px]');
          
          return (
            <li
              className={`relative shrink-0 ${isNewsCard ? 'w-[280px]' : ''}`}
              key={`${React.isValidElement(item) && item.key ? item.key : idx}-${Math.floor(idx / items.length)}`}
            >
              {item}
            </li>
          );
        })}
      </ul>
    </div>
  );
};

