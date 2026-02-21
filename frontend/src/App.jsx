/**
 * src/App.jsx
 * ───────────
 * Root application component.
 *
 * Owns all state (file, jobDescription, loading, error, results) and
 * passes data + callbacks down to CVAnalyzer. This keeps CVAnalyzer.jsx
 * a pure presentational component if you ever want to refactor it,
 * while App.jsx is the single source of truth for application state.
 *
 * Currently renders CVAnalyzer directly. When you add routing (e.g.
 * React Router for a history page or settings), add it here.
 */

import CVAnalyzer from "./CVAnalyzer";

export default function App() {
  return <CVAnalyzer />;
}