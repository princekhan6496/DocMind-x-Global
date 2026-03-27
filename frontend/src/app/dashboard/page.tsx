"use client";

import { useEffect, useState } from "react";
import { FileText, CheckCircle } from "lucide-react";

export default function DashboardPage() {
  const [docs, setDocs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isReady, setIsReady] = useState(false);

  // ✅ AUTH CHECK
  useEffect(() => {
    const token = localStorage.getItem("token");

    console.log("TOKEN:", token);

    if (!token) {
      window.location.href = "/login";
    } else {
      setIsReady(true);
    }
  }, []);

  // ✅ FETCH DOCUMENTS
  const fetchDocs = async () => {
    try {
      const res = await fetch("http://localhost:8000/api/v1/documents");
      const data = await res.json();
      setDocs(data.items || []);
    } catch (err) {
      console.error("Error fetching documents", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!isReady) return;
    fetchDocs();
  }, [isReady]);

  // ⛔ WAIT FOR AUTH
  if (!isReady) {
    return (
      <div className="min-h-screen flex items-center justify-center text-white">
        Checking authentication...
      </div>
    );
  }

  return (
    <div className="p-8 text-white space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-white/40">
          Document Intelligence Overview
        </p>
      </div>

      {/* 🔥 UPLOAD BUTTON */}
      <div className="p-4 rounded-xl bg-[#0f1520] border border-white/10">
        <input
          type="file"
          onChange={async (e) => {
            const file = e.target.files?.[0];
            if (!file) return;

            const formData = new FormData();
            formData.append("file", file);

            try {
              const res = await fetch(
                "http://localhost:8000/api/v1/documents/upload",
                {
                  method: "POST",
                  body: formData,
                }
              );

              const data = await res.json();
              console.log("UPLOAD:", data);

              alert("Upload started ✅");

              // 🔥 refresh documents
              fetchDocs();
            } catch (err) {
              console.error(err);
              alert("Upload failed ❌");
            }
          }}
        />
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 gap-4">
        <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
          <div className="flex items-center gap-3 mb-2">
            <FileText size={18} />
            <span className="text-white/60 text-sm">
              Total Documents
            </span>
          </div>
          <div className="text-2xl font-bold">{docs.length}</div>
        </div>

        <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
          <div className="flex items-center gap-3 mb-2">
            <CheckCircle size={18} />
            <span className="text-white/60 text-sm">
              Processed
            </span>
          </div>
          <div className="text-2xl font-bold">
            {docs.filter((d) => d.status === "done").length}
          </div>
        </div>
      </div>

      {/* Documents List */}
      <div className="p-6 rounded-xl bg-[#0f1520] border border-white/10">
        <h3 className="font-semibold mb-4">Recent Documents</h3>

        {loading ? (
          <p className="text-white/40">Loading...</p>
        ) : docs.length === 0 ? (
          <p className="text-white/30">
            No documents uploaded yet
          </p>
        ) : (
          <div className="space-y-3">
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="flex justify-between items-center p-3 rounded-lg bg-[#141c2e]"
              >
                <div>
                  <p className="text-sm">{doc.filename}</p>
                  <p className="text-xs text-white/40">
                    {doc.status}
                  </p>
                </div>

                <a
                  href={`/documents/${doc.id}`}
                  className="text-blue-400 text-xs"
                >
                  View
                </a>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}