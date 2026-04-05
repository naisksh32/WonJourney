import React from "react";
import ReactDOM from "react-dom/client";
import { RouterProvider } from "@/app/providers/RouterProvider";
import "@/index.css";
// import "@/styles/scrollbar.css";
import "./styles/markdown.css";


ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <RouterProvider />
  </React.StrictMode>
);
