import React, { useEffect, useRef } from "react";

const STAGE_LABELS = {
  "Video loaded":            "Video loaded",
  "Analysing audio":         "Analysing audio excitement…",
  "Audio analysed":          "Audio analysis complete",
  "Transcribing speech":     "🎙 Whisper is reading the video…",
  "Speech analysed":         "Speech analysis complete",
  "Analysing motion":        "Detecting visual motion…",
  "Visual motion analysed":  "Visual analysis complete",
  "Detecting emotions":      "Reading faces & emotions…",
  "Emotions analysed":       "Emotion analysis complete",
  "Selecting highlights":    "Fusing all signals — picking best moments…",
  "Highlights selected":     "Highlights identified",
  "Extracting clips":        "Cutting highlight clips…",
  "Clips extracted":         "Clips extracted",
  "Rendering reel":          "Adding fades and stitching reel…",
  "Done":                    "Your highlights are ready!",
  "Error":                   "Something went wrong",
};

function CircleProgress({ progress }) {
  const radius = 80;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (progress / 100) * circ;

  return (
    <svg width="220" height="220" className="rotate-[-90deg]">
      <circle
        cx="110" cy="110" r={radius}
        fill="none" stroke="#1A1A2E" strokeWidth="14"
      />
      <circle
        cx="110" cy="110" r={radius}
        fill="none"
        stroke="url(#grad)"
        strokeWidth="14"
        strokeDasharray={circ}
        strokeDashoffset={offset}
        strokeLinecap="round"
        style={{ transition: "stroke-dashoffset 0.6s ease" }}
      />
      <defs>
        <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#6C63FF" />
          <stop offset="100%" stopColor="#a78bfa" />
        </linearGradient>
      </defs>
    </svg>
  );
}

export default function ProcessingScreen({ progress, stage, message }) {
  const dots = useRef(0);
  const [dotStr, setDotStr] = React.useState(".");

  useEffect(() => {
    const id = setInterval(() => {
      dots.current = (dots.current + 1) % 4;
      setDotStr(".".repeat(dots.current + 1));
    }, 500);
    return () => clearInterval(id);
  }, []);

  const label = STAGE_LABELS[stage] || stage || "Processing…";

  return (
    <div className="min-h-screen bg-dark flex flex-col items-center justify-center relative overflow-hidden">
      {/* Animated background blobs */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-brand/5 rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-80 h-80 bg-violet-500/5 rounded-full blur-3xl animate-pulse"
          style={{ animationDelay: "1s" }} />
      </div>

      <div className="relative flex flex-col items-center gap-6">
        <div className="relative">
          <CircleProgress progress={progress} />
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-5xl font-bold text-white">{progress}</span>
            <span className="text-brand text-xl font-semibold">%</span>
          </div>
        </div>

        <div className="text-center mt-2">
          <p className="text-white text-xl font-semibold">{label}</p>
          {message && (
            <p className="text-slate-400 text-sm mt-1 max-w-xs">{message}</p>
          )}
        </div>

        <div className="flex gap-2 mt-4">
          {[0, 1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="w-2 h-2 rounded-full bg-brand"
              style={{
                animation: "bounce 1.4s infinite",
                animationDelay: `${i * 0.2}s`,
                opacity: progress > i * 20 ? 1 : 0.2,
              }}
            />
          ))}
        </div>

        <p className="text-slate-600 text-xs mt-2">
          This may take a few minutes depending on video length
        </p>
      </div>

      <style>{`
        @keyframes bounce {
          0%, 80%, 100% { transform: translateY(0); }
          40% { transform: translateY(-8px); }
        }
      `}</style>
    </div>
  );
}
