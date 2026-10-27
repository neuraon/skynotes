## 2026-03-30 - Accessible Tooltips for Floating AI Copilot Components
**Learning:** PyQt6 floating action bars (like `InlineAIBar`) with quick-action chips and icon buttons often lack accessible names and tooltips showing prompt instructions, leaving screen readers and hover users without context.
**Action:** When adding or modifying compact floating action bars in PyQt6, ensure every button (including quick action chips) sets `setToolTip` with detailed prompt information and `setAccessibleName` / `setAccessibleDescription`.
