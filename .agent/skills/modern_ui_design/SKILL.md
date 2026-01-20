---
name: modern_ui_design
description: Guidelines for creating high-impact, modern web interfaces with Fluid Design, Cyberpunk aesthetics, and Bento Grid layouts.
---

# Modern UI Design Skill

Use this skill whenever generating frontend code, designing dashboards, or building app interfaces. The goal is to always "WOW" the user with premium, high-fidelity designs.

## Design Philosophy

*   **Premium & Polished**: Avoid generic, default styles. Every element should feel intentional.
*   **Alive & Dynamic**: Use micro-animations, hover effects, and live status indicators.
*   **The "Vibe"**:
    *   **Cyberpunk/Glassmorphism**: Dark backgrounds, neon accents, frosted glass effects (`backdrop-filter: blur`), glowing borders.
    *   **Fluid Design**: Natural spacing, warm/nature-inspired palettes (if not Cyberpunk), smooth transitions.

## Key Layout Patterns

### 1. Bento Grid
Organize high-density information into a modular grid of "cards" (like the Bento box).
*   Use `grid-template-columns` or Streamlit's `st.columns`.
*   Each card should have a unified style (border-radius, padding, background).

### 2. Live Orchestration Logs
For AI/Agentic apps, visualize the "thinking" process.
*   **Streamlit**: Use `st.status` containers.
*   **Web**: Use scrolling terminal-like logs or step-by-step progress checklists.

### 3. Chat Overlays
Modernize input interactions.
*   Use floating input bars or sleek chat interfaces (e.g., `st.chat_input`) rather than static forms.

## Tech-Specific Implementation

### Streamlit (`app.py`)
*   **Custom CSS**: Inject CSS via `st.markdown("...<style>...</style>", unsafe_allow_html=True)` to override defaults.
    *   Hide default hamburger menus/footers if needed.
    *   Style buttons with gradients and glows.
*   **Components**: Use `st.metric` for stats, `st.toast` for feedback.

### Web (React/Next.js/HTML)
*   **Styling**: Use CSS Variables for theme colors.
*   **Fonts**: Use modern sans-serifs (Inter, Roboto, Outfit).
*   **Animations**: Use Framer Motion (React) or CSS Transitions (Vanilla).
