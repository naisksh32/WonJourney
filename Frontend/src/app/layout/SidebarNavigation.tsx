import { Moon, Sun } from "lucide-react";
import { useState, useEffect } from "react";

export default function SidebarNavigation() {
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("theme");
    if (saved === "dark") {
      setIsDark(true);
      document.documentElement.classList.add("dark");
    }
  }, []);

  const toggleDarkMode = () => {
    const next = !isDark;
    setIsDark(next);

    if (next) {
      document.documentElement.classList.add("dark");
      localStorage.setItem("theme", "dark");
    } else {
      document.documentElement.classList.remove("dark");
      localStorage.setItem("theme", "light");
    }
  };

  const sidebarItems: any[] = [];

  return (
    <aside
      className="
        w-20 flex flex-col items-center py-6 shadow-lg relative z-20
        bg-card text-card-foreground        /* ← Navbar 와 동일하게 통일 */
        border-r border-border
      "
    >
      <div className="flex-1 flex flex-col gap-4 mt-6">
        {sidebarItems.map((item, index) => (
          <button
            key={index}
            title={item.label}
            className="
              flex flex-col items-center gap-1 p-3 rounded transition-colors
              hover:bg-accent hover:text-accent-foreground
            "
          >
            <item.icon size={24} />
            <span className="text-xs">{item.label}</span>
          </button>
        ))}
      </div>

      <button
        title="다크 모드 전환"
        onClick={toggleDarkMode}
        className="
          p-3 mt-auto mb-2 rounded-full transition-all
          bg-brand-main text-brand-main-foreground
          hover:brightness-110 hover:scale-105
        "
      >
        {isDark ? <Sun size={22} /> : <Moon size={22} />}
      </button>
    </aside>
  );
}
