import React from "react";
import ReactDOM from "react-dom/client";

import { AnalyticsDashboard } from "../dashboards/AnalyticsDashboard";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AnalyticsDashboard />
  </React.StrictMode>
);
