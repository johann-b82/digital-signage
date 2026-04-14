import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, NavLink, Navigate } from "react-router-dom";
import "./index.css";
import { MediaPage } from "./pages/Media";
import { PlaylistsPage } from "./pages/Playlists";
import { DevicesPage } from "./pages/Devices";

const qc = new QueryClient();

function Layout({ children }: { children: React.ReactNode }) {
  const link = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 rounded-md text-sm font-medium ${
      isActive ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-200"
    }`;
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b bg-white">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center gap-4">
          <h1 className="text-lg font-semibold">Signage CMS</h1>
          <nav className="flex gap-1 ml-6">
            <NavLink to="/media" className={link}>
              Media
            </NavLink>
            <NavLink to="/playlists" className={link}>
              Playlists
            </NavLink>
            <NavLink to="/devices" className={link}>
              Devices
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-6xl mx-auto w-full px-4 py-6">{children}</main>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Navigate to="/media" replace />} />
            <Route path="/media" element={<MediaPage />} />
            <Route path="/playlists" element={<PlaylistsPage />} />
            <Route path="/devices" element={<DevicesPage />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
