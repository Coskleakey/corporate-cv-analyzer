/**
 * src/services/api.js
 * ───────────────────
 * Thin API client for the CV Analyzer Flask backend.
 *
 * All communication with /api/* goes through this module so that:
 *   • The base URL is configured in one place (or via .env)
 *   • Error handling is normalised before reaching components
 *   • Swapping the backend URL for staging/prod is a one-line change
 *
 * Usage:
 *   import { analyzeCV } from './services/api'
 *   const result = await analyzeCV(pdfFile, jobDescriptionText)
 */

// In development, Vite proxies /api/* → http://localhost:5000 (see vite.config.js).
// In production, set VITE_API_URL to your deployed backend URL, e.g.:
//   VITE_API_URL=https://api.yourcvtool.co.ke
// Leave it unset locally — the proxy handles it with no CORS issues.
const BASE_URL = import.meta.env.VITE_API_URL ?? "";

/**
 * Analyse a CV PDF against a job description.
 *
 * @param {File}   cvFile         - PDF File object from an <input type="file">
 * @param {string} jobDescription - Plain-text job description
 * @returns {Promise<AnalysisResult>} Parsed JSON response from the backend
 * @throws {ApiError} With a human-readable `.message` on any failure
 *
 * @typedef {Object} AnalysisResult
 * @property {number}   cv_score
 * @property {number}   keyword_match_score
 * @property {number}   keyword_match_pct
 * @property {number}   impact_score
 * @property {number}   action_verb_score
 * @property {number}   structure_score
 * @property {string[]} matched_keywords
 * @property {string[]} missing_keywords
 * @property {string[]} found_action_verbs
 * @property {string[]} quantified_hits
 * @property {string[]} found_sections
 * @property {Object}   analysis
 * @property {string[]} analysis.weaknesses
 * @property {Object[]} analysis.bullet_rewrites
 * @property {string}   analysis.tone_feedback
 * @property {string}   analysis.strategic_summary
 */
export async function analyzeCV(cvFile, jobDescription) {
  if (!cvFile) throw new ApiError("No CV file provided.");
  if (!jobDescription?.trim()) throw new ApiError("Job description is required.");

  const formData = new FormData();
  formData.append("cv_file", cvFile);
  formData.append("job_description", jobDescription);

  let response;
  try {
    response = await fetch(`${BASE_URL}/api/analyze`, {
      method: "POST",
      body: formData,
      // Do NOT set Content-Type — the browser sets it automatically
      // with the correct multipart boundary when using FormData.
    });
  } catch (networkError) {
    throw new ApiError(
      "Could not reach the server. Make sure the backend is running on " +
        BASE_URL
    );
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new ApiError(
      data.error ?? `Server error ${response.status}: ${response.statusText}`
    );
  }

  return data;
}

/**
 * Check if the backend is alive.
 * @returns {Promise<boolean>}
 */
export async function healthCheck() {
  try {
    const res = await fetch(`${BASE_URL}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

/**
 * Structured error thrown by all api.js functions.
 * Components can catch this and display `.message` directly.
 */
export class ApiError extends Error {
  constructor(message) {
    super(message);
    this.name = "ApiError";
  }
}