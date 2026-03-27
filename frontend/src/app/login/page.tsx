"use client";

import { useState } from "react";
import { Zap, Eye, EyeOff, ArrowRight } from "lucide-react";
import toast from "react-hot-toast";

export default function LoginPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [showPw, setShowPw] = useState(false);

  const handle = (e: React.FormEvent) => {
    e.preventDefault();

    console.log("LOGIN CLICKED ✅");

    // ✅ Save token
    localStorage.setItem("token", "test-token");
    localStorage.setItem("user", JSON.stringify({ email, name }));

    toast.success("Welcome to DocMind-X 🚀");

    // 🔥 FORCE REDIRECT (guaranteed)
    window.location.href = "/dashboard";
  };

  return (
    <div
      className="min-h-screen flex items-center justify-center relative overflow-hidden"
      style={{ background: "#0a0d14" }}
    >
      {/* Background */}
      <div className="absolute inset-0 pointer-events-none">
        <div
          className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[600px] h-[400px] rounded-full opacity-20"
          style={{ background: "radial-gradient(ellipse, #4361ee, transparent)" }}
        />
        <div
          className="absolute bottom-0 right-0 w-96 h-96 rounded-full opacity-10"
          style={{ background: "radial-gradient(ellipse, #7c3aed, transparent)" }}
        />
      </div>

      <div className="relative w-full max-w-md px-6">
        {/* Logo */}
        <div className="flex flex-col items-center mb-10">
          <div
            className="w-14 h-14 rounded-2xl flex items-center justify-center mb-4"
            style={{
              background: "linear-gradient(135deg, #4361ee, #7c3aed)",
              boxShadow: "0 0 40px rgba(67,97,238,0.4)",
            }}
          >
            <Zap size={28} className="text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">DocMind-X</h1>
          <p className="text-sm mt-1 text-white/40">
            AI Document Intelligence Platform
          </p>
        </div>

        {/* Card */}
        <div
          className="rounded-2xl p-8"
          style={{
            background: "#0f1520",
            border: "1px solid rgba(255,255,255,0.08)",
          }}
        >
          {/* Toggle */}
          <div className="flex rounded-xl p-1 mb-6 bg-[#141c2e]">
            {(["login", "register"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium transition ${
                  mode === m
                    ? "text-white bg-[#4361ee]"
                    : "text-white/40 hover:text-white/70"
                }`}
              >
                {m === "login" ? "Sign In" : "Create Account"}
              </button>
            ))}
          </div>

          {/* Form */}
          <form onSubmit={handle} className="space-y-4">
            {mode === "register" && (
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Full Name"
                className="w-full px-4 py-3 rounded-xl text-white bg-[#141c2e] border border-white/10"
              />
            )}

            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email"
              required
              className="w-full px-4 py-3 rounded-xl text-white bg-[#141c2e] border border-white/10"
            />

            <div className="relative">
              <input
                type={showPw ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Password"
                required
                className="w-full px-4 py-3 rounded-xl text-white bg-[#141c2e] border border-white/10 pr-10"
              />
              <button
                type="button"
                onClick={() => setShowPw(!showPw)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-white/40"
              >
                {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>

            <button
              type="submit"
              className="w-full py-3 rounded-xl text-white font-semibold flex justify-center items-center gap-2 bg-gradient-to-r from-blue-500 to-purple-500"
            >
              Continue <ArrowRight size={16} />
            </button>
          </form>
        </div>

        <p className="text-center text-xs mt-6 text-white/20">
          DocMind-X · AI Document Intelligence
        </p>
      </div>
    </div>
  );
}