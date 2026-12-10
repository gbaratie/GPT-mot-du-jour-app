"use client";

import { useEffect } from "react";
import { api } from "@/lib/api/client";

export default function OfflinePreparation() {
  useEffect(() => {
    const prepare = () => {
      if (navigator.onLine !== false) void api.refreshSchedule();
    };
    const foreground = () => {
      if (document.visibilityState === "visible") prepare();
    };
    prepare();
    window.addEventListener("online", prepare);
    document.addEventListener("visibilitychange", foreground);

    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) {
      const base = (process.env.NEXT_PUBLIC_BASE_PATH ?? "").replace(/\/$/, "");
      void navigator.serviceWorker.register(`${base}/sw.js`).catch(() => {
        // The schedule still works on a loaded page if this browser blocks service workers.
      });
    }
    return () => {
      window.removeEventListener("online", prepare);
      document.removeEventListener("visibilitychange", foreground);
    };
  }, []);
  return null;
}
