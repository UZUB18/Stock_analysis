---
name: statistical_analysis
description: Standardized workflow for robust statistical analysis, data integrity checks, and comprehensive reporting.
---

# Statistical Analysis Skill

Use this skill when the user requests data analysis, hypothesis testing, or statistical reporting.

## Workflow Overview

1.  **Data Integrity & Cleaning**
2.  **Assumption Testing**
3.  **Robust Inference**
4.  **Effect Size Calculation**
5.  **Final Reporting**

---

## 1. Data Integrity & Cleaning

Before modeling, perform a rigorous audit:
*   **Missingness**: Check if data is MCAR, MAR, or MNAR. Distinguish between structural zeros and true missingness.
*   **Distributions**: Check for ceiling/floor effects, zero-inflation, and discretization.
*   **Reliability**: If using composite scores, calculate Cronbach's Alpha.

## 2. Assumption Testing

Do not blindly apply tests. Verify assumptions:
*   **Normality**: Use Q-Q plots and Shapiro-Wilk (if N is small) or D'Agostino's K-squared.
*   **Homoscedasticity**: Use Levene’s test or Brown-Forsythe test.

## 3. Robust Inference

When assumptions are violated (which is common), use robust alternatives:
*   **Unequal Variance**: Use **Welch’s t-test** instead of Student’s t-test.
*   **Post-hoc**: Use **Games-Howell** instead of Tukey if variances are unequal.
*   **Multiple Comparisons**: ALWAYS control for FDR using the **Benjamini-Hochberg** procedure when testing multiple hypotheses.

## 4. Effect Sizes

P-values are not enough. Always report effect sizes with confidence intervals:
*   **T-tests**: Report **Cohen’s d**.
*   **Categorical**: Report **Odds Ratios** or Cramer’s V.
*   **Visuals**: Plot effect sizes with error bars.

## 5. Final Reporting

Synthesis is key. Structure reports to include:
*   **Research Questions**: Clearly stated and answered.
*   **Model Card**: Document model intent, training data, limitations, and fairness analysis.
*   **Visual Summaries**: High-level charts (e.g., effect size plots) for stakeholders.
*   **Narrative**: Consolidate findings into a coherent story, not just a list of stats.
