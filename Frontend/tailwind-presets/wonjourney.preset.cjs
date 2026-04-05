// tailwind-presets/wonjourney.preset.cjs
// Ant Design 디자인 시스템 기반 WONJourney 프리셋
module.exports = {
  darkMode: ["class"],

  theme: {
    extend: {
      // ============================================
      // Ant Design Design Tokens
      // ============================================
      
      // Border Radius (Ant Design 기본값: 10px = 0.625rem)
      borderRadius: {
        none: "0",
        sm: "0.25rem",      // 4px
        DEFAULT: "0.625rem", // 10px (Ant Design 기본값)
        md: "0.625rem",     // 10px
        lg: "0.75rem",      // 12px
        xl: "1rem",         // 16px
        "2xl": "1.5rem",    // 24px
        full: "9999px",
        card: "0.625rem",   // Ant Design Card
        glass: "1rem",       // 약간 더 큰 반경
      },

      // Box Shadow (Ant Design 스타일)
      boxShadow: {
        sm: "0 1px 2px rgba(0, 0, 0, 0.05)",
        DEFAULT: "0 1px 2px rgba(0, 0, 0, 0.05)",
        md: "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)",
        lg: "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)",
        xl: "0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)",
        "2xl": "0 25px 50px -12px rgba(0, 0, 0, 0.25)",
        inner: "inset 0 2px 4px 0 rgba(0, 0, 0, 0.06)",
        none: "none",
        // Ant Design 특화 그림자
        "antd-sm": "0 1px 2px rgba(0, 0, 0, 0.05)",
        "antd-md": "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)",
        "antd-lg": "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)",
        card: "0 6px 20px rgba(0, 0, 0, 0.06)",
        glass: "0 8px 30px rgba(0, 0, 0, 0.10)",
      },

      // Spacing (Ant Design spacing system)
      spacing: {
        "control": "40px",  // Ant Design controlHeight
        "control-sm": "32px",
        "control-lg": "48px",
      },

      // Font Size (Ant Design typography scale)
      fontSize: {
        xs: ["0.75rem", { lineHeight: "1.5" }],      // 12px
        sm: ["0.875rem", { lineHeight: "1.5" }],     // 14px
        base: ["1rem", { lineHeight: "1.5" }],       // 16px
        lg: ["1.125rem", { lineHeight: "1.5" }],     // 18px
        xl: ["1.25rem", { lineHeight: "1.5" }],      // 20px
        "2xl": ["1.5rem", { lineHeight: "1.5" }],   // 24px
        "3xl": ["1.875rem", { lineHeight: "1.5" }], // 30px
        "4xl": ["2.25rem", { lineHeight: "1.5" }],  // 36px
      },

      // Font Weight
      fontWeight: {
        normal: "400",
        medium: "500",  // Ant Design 기본
        semibold: "600",
        bold: "700",
      },

      // Line Height
      lineHeight: {
        none: "1",
        tight: "1.25",
        snug: "1.375",
        normal: "1.5",  // Ant Design 기본
        relaxed: "1.625",
        loose: "2",
      },

      // Colors (Ant Design Color System)
      colors: {
        // Ant Design Primary Colors (이미지 프리셋 기반)
        primary: {
          DEFAULT: "#487AFF",  // Main
          50: "#E4E9F6",       // 가장 연한
          100: "#C4D4FF",      // 연한
          200: "#8AAAFF",      // 중간-연한
          300: "#6D95FF",      // 중간
          400: "#487AFF",      // Main
          500: "#487AFF",      // 기본
          600: "#2862FF",       // 진한
          700: "#2862FF",       // 더 진한
          800: "#1e40af",
          900: "#1e3a8a",
        },
        
        // Ant Design Success
        success: {
          DEFAULT: "#10b981",  // Ant Design colorSuccess
          50: "#ecfdf5",
          100: "#d1fae5",
          200: "#a7f3d0",
          300: "#6ee7b7",
          400: "#34d399",
          500: "#10b981",  // 기본
          600: "#059669",
          700: "#047857",
          800: "#065f46",
          900: "#064e3b",
        },

        // Ant Design Warning
        warning: {
          DEFAULT: "#f59e0b",  // Ant Design colorWarning
          50: "#fffbeb",
          100: "#fef3c7",
          200: "#fde68a",
          300: "#fcd34d",
          400: "#fbbf24",
          500: "#f59e0b",  // 기본
          600: "#d97706",
          700: "#b45309",
          800: "#92400e",
          900: "#78350f",
        },

        // Ant Design Error/Danger
        error: {
          DEFAULT: "#d4183d",  // Ant Design colorError
          50: "#fef2f2",
          100: "#fee2e2",
          200: "#fecaca",
          300: "#fca5a5",
          400: "#f87171",
          500: "#ef4444",
          600: "#dc2626",
          700: "#b91c1c",
          800: "#991b1b",
          900: "#7f1d1d",
          danger: "#d4183d",  // Ant Design colorError
        },

        // Ant Design Info
        info: {
          DEFAULT: "#3b82f6",  // Ant Design colorInfo
          50: "#eff6ff",
          100: "#dbeafe",
          200: "#bfdbfe",
          300: "#93c5fd",
          400: "#60a5fa",
          500: "#3b82f6",  // 기본
          600: "#2563eb",
          700: "#1d4ed8",
          800: "#1e40af",
          900: "#1e3a8a",
        },

        // Ant Design Background Colors
        "bg-container": "#ffffff",      // Ant Design colorBgContainer
        "bg-elevated": "#f8fafc",       // Ant Design colorBgElevated
        "bg-layout": "#f2f6ff",         // Ant Design colorBgLayout

        // Ant Design Text Colors
        "text": "#0f172a",              // Ant Design colorText
        "text-secondary": "#717182",    // Ant Design colorTextSecondary

        // Ant Design Border Colors
        border: {
          DEFAULT: "rgba(0, 0, 0, 0.115)",  // Ant Design colorBorder
          secondary: "rgba(0, 0, 0, 0.08)",  // Ant Design colorBorderSecondary
        },

        // WONJourney Custom Colors (기존 유지)
        "wj-red": "var(--wj-red)",
        "wj-orange": "var(--wj-orange)",
        "wj-yellow": "var(--wj-yellow)",
        "wj-green": "var(--wj-green)",
        "wj-blue": "var(--wj-blue)",
        "wj-indigo": "var(--wj-indigo)",
        "wj-purple": "var(--wj-purple)",

        "wj-pastel-red": "var(--wj-pastel-red)",
        "wj-pastel-orange": "var(--wj-pastel-orange)",
        "wj-pastel-yellow": "var(--wj-pastel-yellow)",
        "wj-pastel-green": "var(--wj-pastel-green)",
        "wj-pastel-blue": "var(--wj-pastel-blue)",
        "wj-pastel-indigo": "var(--wj-pastel-indigo)",
        "wj-pastel-purple": "var(--wj-pastel-purple)",

        "wj-gray-100": "var(--wj-gray-100)",
        "wj-gray-200": "var(--wj-gray-200)",
        "wj-gray-300": "var(--wj-gray-300)",
        "wj-gray-400": "var(--wj-gray-400)",
        "wj-gray-500": "var(--wj-gray-500)",
        "wj-gray-600": "var(--wj-gray-600)",
        "wj-gray-700": "var(--wj-gray-700)",
        "wj-gray-800": "var(--wj-gray-800)",
        "wj-gray-900": "var(--wj-gray-900)",

        "status-success": "var(--status-success)",
        "status-warning": "var(--status-warning)",
        "status-danger": "var(--status-danger)",

        "status-success-bg": "var(--status-success-bg)",
        "status-warning-bg": "var(--status-warning-bg)",
        "status-danger-bg": "var(--status-danger-bg)",
      },

      // Transition (Ant Design 기본 transition)
      transitionDuration: {
        DEFAULT: "200ms",  // Ant Design 기본
        fast: "150ms",
        normal: "200ms",
        slow: "300ms",
      },

      transitionTimingFunction: {
        DEFAULT: "cubic-bezier(0.4, 0, 0.2, 1)",  // Ant Design easing
        "antd": "cubic-bezier(0.4, 0, 0.2, 1)",
      },
    },
  },

  plugins: [
    function ({ addComponents, theme }) {
      addComponents({
        /* ===========================
            CARD (Ant Design 스타일)
        ============================ */
        ".wj-card": {
          background: "var(--card)",
          color: "var(--card-foreground)",
          borderRadius: theme("borderRadius.DEFAULT"), // 0.625rem
          border: "1px solid var(--border)",
          boxShadow: theme("boxShadow.card"),
          padding: "24px", // Ant Design paddingLG
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        },
        ".dark .wj-card": {
          background: "var(--card)",
          color: "var(--card-foreground)",
        },
        
        /* Ant Design Card 호환 */
        ".ant-card": {
          borderRadius: theme("borderRadius.DEFAULT"),
        },
        ".ant-card-head": {
          borderBottom: "1px solid var(--border)",
        },
        ".ant-card-body": {
          padding: "24px",
        },

        /* ===========================
            BUTTONS (Ant Design 스타일)
        ============================ */
        ".btn-primary": {
          backgroundColor: theme("colors.primary.DEFAULT"),
          color: "#ffffff",
          borderRadius: theme("borderRadius.DEFAULT"),
          padding: "0.5rem 1rem",
          fontWeight: theme("fontWeight.medium"),
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
          height: theme("spacing.control"), // 40px
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          border: "none",
          cursor: "pointer",
        },
        ".btn-primary:hover": {
          backgroundColor: theme("colors.primary.600"),
          transform: "translateY(-1px)",
          boxShadow: theme("boxShadow.md"),
        },
        ".btn-primary:active": {
          transform: "translateY(0)",
        },
        ".btn-primary:disabled": {
          opacity: 0.5,
          cursor: "not-allowed",
        },
        
        /* Ant Design Button 호환 */
        ".ant-btn": {
          borderRadius: theme("borderRadius.DEFAULT"),
          height: theme("spacing.control"),
          fontWeight: theme("fontWeight.medium"),
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        },
        ".ant-btn-primary": {
          backgroundColor: theme("colors.primary.DEFAULT"),
          borderColor: theme("colors.primary.DEFAULT"),
        },
        ".ant-btn-primary:hover": {
          backgroundColor: theme("colors.primary.600"),
          borderColor: theme("colors.primary.600"),
        },

        /* ===========================
            INPUT (Ant Design 스타일)
        ============================ */
        ".wj-input": {
          background: "var(--input-background)",
          borderRadius: theme("borderRadius.DEFAULT"),
          border: "1px solid var(--border)",
          color: "var(--foreground)",
          height: theme("spacing.control"), // 40px
          padding: "0 11px",
          fontSize: theme("fontSize.base[0]"),
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        },
        ".wj-input:focus": {
          borderColor: theme("colors.primary.DEFAULT"),
          boxShadow: `0 0 0 2px ${theme("colors.primary.100")}`,
          outline: "none",
        },
        ".wj-input:hover": {
          borderColor: theme("colors.primary.400"),
        },
        
        /* Ant Design Input 호환 */
        ".ant-input": {
          borderRadius: theme("borderRadius.DEFAULT"),
          height: theme("spacing.control"),
        },
        ".ant-input:focus": {
          borderColor: theme("colors.primary.DEFAULT"),
          boxShadow: `0 0 0 2px ${theme("colors.primary.100")}`,
        },

        /* ===========================
            SELECT (Ant Design 스타일)
        ============================ */
        ".wj-select": {
          background: "var(--surface)",
          borderRadius: theme("borderRadius.DEFAULT"),
          border: "1px solid var(--border)",
          boxShadow: theme("boxShadow.sm"),
          color: "var(--foreground)",
          height: theme("spacing.control"), // 40px
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        },
        ".wj-select:hover": {
          borderColor: theme("colors.primary.400"),
        },
        ".wj-select:focus": {
          borderColor: theme("colors.primary.DEFAULT"),
          boxShadow: `0 0 0 2px ${theme("colors.primary.100")}`,
        },
        ".dark .wj-select": {
          background: "var(--surface)",
          border: "1px solid var(--border)",
        },
        
        /* Ant Design Select 호환 - 전역 스타일 */
        ".ant-select": {
          borderRadius: theme("borderRadius.DEFAULT"),
          fontSize: theme("fontSize.base[0]"),
          fontFamily: theme("fontFamily.sans"),
        },
        ".ant-select-selector": {
          borderRadius: `${theme("borderRadius.DEFAULT")} !important`,
          height: `${theme("spacing.control")} !important`,
          minHeight: `${theme("spacing.control")} !important`,
          padding: "0 11px !important",
          border: "1px solid var(--border) !important",
          backgroundColor: "var(--bg-container) !important",
          color: "var(--foreground) !important",
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important",
        },
        ".ant-select:hover .ant-select-selector": {
          borderColor: `${theme("colors.primary.400")} !important`,
        },
        ".ant-select-focused .ant-select-selector": {
          borderColor: `${theme("colors.primary.DEFAULT")} !important`,
          boxShadow: `0 0 0 2px ${theme("colors.primary.100")} !important`,
        },
        ".ant-select-selection-item": {
          lineHeight: `${theme("spacing.control")} !important`,
          color: "var(--foreground) !important",
        },
        ".ant-select-selection-placeholder": {
          lineHeight: `${theme("spacing.control")} !important`,
          color: "var(--muted-foreground) !important",
        },
        ".ant-select-arrow": {
          color: "var(--muted-foreground) !important",
        },
        ".ant-select-dropdown": {
          borderRadius: `${theme("borderRadius.DEFAULT")} !important`,
          boxShadow: `${theme("boxShadow.lg")} !important`,
          backgroundColor: "var(--bg-container) !important",
          border: "1px solid var(--border) !important",
          minWidth: "200px !important",
          padding: "8px !important",
        },
        ".ant-select-item": {
          borderRadius: `${theme("borderRadius.sm")} !important`,
          color: "var(--foreground) !important",
          padding: "12px 16px !important",
          minHeight: "40px !important",
          fontSize: theme("fontSize.base[0]"),
          lineHeight: "1.5 !important",
        },
        ".ant-select-item-option-selected": {
          backgroundColor: `${theme("colors.primary.50")} !important`,
          color: `${theme("colors.primary.DEFAULT")} !important`,
          fontWeight: theme("fontWeight.medium"),
        },
        ".ant-select-item-option-active": {
          backgroundColor: "var(--bg-elevated) !important",
        },
        ".dark .ant-select-selector": {
          backgroundColor: "var(--bg-container) !important",
          borderColor: "var(--border) !important",
        },
        ".dark .ant-select-dropdown": {
          backgroundColor: "var(--bg-container) !important",
          borderColor: "var(--border) !important",
        },
        ".dark .ant-select-item": {
          color: "var(--foreground) !important",
        },
        ".dark .ant-select-item-option-selected": {
          backgroundColor: `${theme("colors.primary.900")} !important`,
          color: `${theme("colors.primary.200")} !important`,
        },

        /* ===========================
            MODAL (Ant Design 스타일)
        ============================ */
        ".wj-dialog": {
          background: "var(--surface)",
          borderRadius: theme("borderRadius.DEFAULT"),
          border: "1px solid var(--border)",
          backdropFilter: "var(--backdrop-blur)",
          boxShadow: theme("boxShadow.xl"),
        },
        ".dark .wj-dialog": {
          background: "var(--surface)",
        },
        
        /* Ant Design Modal 호환 */
        ".ant-modal": {
          borderRadius: theme("borderRadius.DEFAULT"),
        },
        ".ant-modal-content": {
          borderRadius: theme("borderRadius.DEFAULT"),
        },
        ".ant-modal-header": {
          borderBottom: "1px solid var(--border)",
          padding: "16px 24px",
        },
        ".ant-modal-body": {
          padding: "24px",
        },
        ".ant-modal-footer": {
          borderTop: "1px solid var(--border)",
          padding: "10px 16px",
        },

        /* ===========================
            TABLE (Ant Design 스타일)
        ============================ */
        ".ant-table": {
          borderRadius: theme("borderRadius.DEFAULT"),
        },
        ".ant-table-thead > tr > th": {
          background: "var(--bg-elevated)",
          borderBottom: "1px solid var(--border)",
          fontWeight: theme("fontWeight.medium"),
        },
        ".ant-table-tbody > tr > td": {
          borderBottom: "1px solid var(--border)",
        },
        ".ant-table-tbody > tr:hover > td": {
          background: "var(--bg-elevated)",
        },

        /* ===========================
            TABS (Ant Design 스타일)
        ============================ */
        ".ant-tabs": {
          borderRadius: theme("borderRadius.DEFAULT"),
        },
        ".ant-tabs-tab": {
          borderRadius: `${theme("borderRadius.DEFAULT")} ${theme("borderRadius.DEFAULT")} 0 0`,
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        },
        ".ant-tabs-tab-active": {
          color: theme("colors.primary.DEFAULT"),
        },
        ".ant-tabs-ink-bar": {
          background: theme("colors.primary.DEFAULT"),
        },

        /* ===========================
            BADGE (Ant Design 스타일)
        ============================ */
        ".wj-badge": {
          padding: "0.2rem 0.6rem",
          borderRadius: "0.7rem",
          fontSize: theme("fontSize.xs[0]"),
          fontWeight: theme("fontWeight.medium"),
          background: "var(--surface-elevated)",
          border: "1px solid var(--border)",
          color: "var(--foreground)",
        },
        ".ant-badge": {
          fontSize: theme("fontSize.xs[0]"),
        },
        ".ant-badge-count": {
          borderRadius: theme("borderRadius.full"),
          minWidth: "20px",
          height: "20px",
          lineHeight: "20px",
          padding: "0 6px",
        },

        /* ===========================
            PROGRESS (Ant Design 스타일)
        ============================ */
        ".ant-progress-line": {
          borderRadius: theme("borderRadius.full"),
        },
        ".ant-progress-inner": {
          borderRadius: theme("borderRadius.full"),
        },

        /* ===========================
            TAG (Ant Design 스타일)
        ============================ */
        ".ant-tag": {
          borderRadius: theme("borderRadius.sm"),
          padding: "0 8px",
          fontSize: theme("fontSize.xs[0]"),
          lineHeight: "22px",
          border: "1px solid var(--border)",
        },

        /* ===========================
            ALERT (Ant Design 스타일)
        ============================ */
        ".ant-alert": {
          borderRadius: theme("borderRadius.DEFAULT"),
          padding: "8px 15px",
        },
        ".ant-alert-success": {
          backgroundColor: theme("colors.success.50"),
          borderColor: theme("colors.success.200"),
          color: theme("colors.success.700"),
        },
        ".ant-alert-warning": {
          backgroundColor: theme("colors.warning.50"),
          borderColor: theme("colors.warning.200"),
          color: theme("colors.warning.700"),
        },
        ".ant-alert-error": {
          backgroundColor: theme("colors.error.50"),
          borderColor: theme("colors.error.200"),
          color: theme("colors.error.700"),
        },
        ".ant-alert-info": {
          backgroundColor: theme("colors.info.50"),
          borderColor: theme("colors.info.200"),
          color: theme("colors.info.700"),
        },
      });
    },
  ],
};
