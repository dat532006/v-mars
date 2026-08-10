import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.tsx";
import AicOperatorApp from "./aic/AicOperatorApp.tsx";

/**
 * Two apps, one bundle. The generic W1–W4 demo stays at `/`; the AIC operator
 * console lives at `/aic` (or `#aic`). This is a switch, not a rewrite — App.tsx
 * is untouched, so the generic `/search` path keeps behaving exactly as before.
 */
const path = window.location.pathname.replace(/\/+$/, "");
const isAic = path.endsWith("/aic") || window.location.hash.startsWith("#aic");

createRoot(document.getElementById("root")!).render(
  <StrictMode>{isAic ? <AicOperatorApp /> : <App />}</StrictMode>,
);
