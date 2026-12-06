// main.tsx | Vitalia Kit v0.0.1 | 06-12-2026 06:34(GMT-04:00)
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);

