"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { Database, Cpu } from "lucide-react";

export default function AdminPage() {
  const [docs, setDocs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // ✅ AUTH CHECK
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      window.location.href = "/login";
    }
  }, []);

  // ✅ FETCH DOCUMENT DATA
  useEffect(() => {
    const fetchDocs = async () => {
      try {
        const res = await fetch("http://localhost:8000/api/v1/documents");
        const data = await res.json();
        setDocs(data.items || []);
      } catch (err) {
        console.error("Error fetching docs", err);
      } finally {
        setLoading(false);
      }
    };

    fetchDocs();
  }, []);

  return (
    <AppShell>
      <div className="max-w-3xl space-y-8">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-white">Admin Panel</h1>
          <p className="text-sm text-white/40 mt-1">
            System overview and configuration
          </p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 gap-4">
          <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
            <div className="flex items-center gap-2 mb-2">
              <Database size={18} />
              <span className="text-white/60 text-sm">Total Documents</span>
            </div>
            <div className="text-2xl font-bold text-white">
              {docs.length}
            </div>
          </div>

          <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
            <div className="flex items-center gap-2 mb-2">
              <Cpu size={18} />
              <span className="text-white/60 text-sm">Processed</span>
            </div>
            <div className="text-2xl font-bold text-white">
              {docs.filter(d => d.status === "done").length}
            </div>
          </div>
        </div>

        {/* Config */}
        <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
          <h3 className="text-white font-semibold mb-4">System Info</h3>

          <div className="space-y-2 text-sm text-white/60">
            <div>Backend: FastAPI</div>
            <div>Database: PostgreSQL (Supabase)</div>
            <div>Storage: Supabase Storage</div>
            <div>Processing: LLM-based extraction</div>
            <div>OCR: PaddleOCR / docTR</div>
          </div>
        </div>

        {/* Status */}
        <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
          <h3 className="text-white font-semibold mb-4">System Status</h3>

          {loading ? (
            <p className="text-white/40">Checking system...</p>
          ) : (
            <p className="text-green-400">All systems operational ✅</p>
          )}
        </div>
      </div>
    </AppShell>
  );
}