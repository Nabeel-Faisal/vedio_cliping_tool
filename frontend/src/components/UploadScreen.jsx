import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import {
  Upload, Link, Zap, BookOpen, Mic, Heart,
  Gamepad2, ChefHat, Monitor, Star, AlertCircle,
} from "lucide-react";

const CONTENT_TYPES = [
  { id: "sports",     label: "Sports",      Icon: Zap },
  { id: "lecture",    label: "Lecture",     Icon: BookOpen },
  { id: "podcast",    label: "Podcast",     Icon: Mic },
  { id: "wedding",    label: "Wedding",     Icon: Heart },
  { id: "gaming",     label: "Gaming",      Icon: Gamepad2 },
  { id: "cooking",    label: "Cooking",     Icon: ChefHat },
  { id: "conference", label: "Conference",  Icon: Monitor },
  { id: "general",    label: "General",     Icon: Star },
];

const MAX_OPTIONS = [3, 5, 8, 10];

export default function UploadScreen({ onStart }) {
  const [file, setFile] = useState(null);
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [contentType, setContentType] = useState("general");
  const [sensitivity, setSensitivity] = useState("medium");
  const [maxHighlights, setMaxHighlights] = useState(5);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const onDrop = useCallback((accepted) => {
    if (accepted.length > 0) {
      setFile(accepted[0]);
      setYoutubeUrl("");
      setError("");
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "video/*": [".mp4", ".mov", ".avi", ".mkv"] },
    maxFiles: 1,
  });

  const handleSubmit = async () => {
    if (!file && !youtubeUrl.trim()) {
      setError("Please upload a video file or enter a YouTube URL.");
      return;
    }
    setError("");
    setUploading(true);
    try {
      await onStart({
        file,
        url: youtubeUrl.trim(),
        contentType,
        maxHighlights,
        sensitivity,
        onProgress: setUploadProgress,
      });
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || "Upload failed. Please try again.");
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-dark flex flex-col items-center justify-center px-4 py-12">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-white mb-2">
            <span className="text-brand">✦</span> Highlight Generator
          </h1>
          <p className="text-slate-400 text-sm">
            Drop any long video — AI finds the best moments automatically
          </p>
        </div>

        {/* Drop zone */}
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all duration-200
            ${isDragActive ? "border-brand bg-brand/10" : "border-slate-600 hover:border-brand/60 bg-card"}
            ${file ? "border-green-500/60 bg-green-500/5" : ""}`}
        >
          <input {...getInputProps()} />
          <Upload className="mx-auto mb-3 text-brand" size={36} />
          {file ? (
            <div>
              <p className="text-green-400 font-semibold">{file.name}</p>
              <p className="text-slate-400 text-sm mt-1">{(file.size / 1024 / 1024).toFixed(1)} MB</p>
            </div>
          ) : isDragActive ? (
            <p className="text-brand font-medium">Drop it here…</p>
          ) : (
            <div>
              <p className="text-white font-medium">Drag & drop a video here</p>
              <p className="text-slate-400 text-sm mt-1">MP4, MOV, AVI, MKV supported</p>
            </div>
          )}
        </div>

        {/* OR divider */}
        <div className="flex items-center my-5 gap-3">
          <div className="flex-1 h-px bg-slate-700" />
          <span className="text-slate-500 text-sm font-medium">OR</span>
          <div className="flex-1 h-px bg-slate-700" />
        </div>

        {/* YouTube URL */}
        <div className="flex items-center gap-2 bg-card border border-slate-700 rounded-xl px-4 py-3">
          <Link size={18} className="text-slate-400 flex-shrink-0" />
          <input
            type="url"
            placeholder="Paste a YouTube URL…"
            value={youtubeUrl}
            onChange={(e) => { setYoutubeUrl(e.target.value); setFile(null); setError(""); }}
            className="flex-1 bg-transparent text-white placeholder-slate-500 outline-none text-sm"
          />
        </div>

        {/* Content type grid */}
        <div className="mt-8">
          <p className="text-slate-300 text-sm font-semibold mb-3 uppercase tracking-wider">Content Type</p>
          <div className="grid grid-cols-4 gap-2">
            {CONTENT_TYPES.map(({ id, label, Icon }) => (
              <button
                key={id}
                onClick={() => setContentType(id)}
                className={`flex flex-col items-center gap-1.5 p-3 rounded-xl border transition-all text-sm font-medium
                  ${contentType === id
                    ? "border-brand bg-brand/15 text-brand"
                    : "border-slate-700 bg-card text-slate-400 hover:border-slate-500 hover:text-white"}`}
              >
                <Icon size={20} />
                <span>{label}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Sensitivity slider */}
        <div className="mt-6">
          <p className="text-slate-300 text-sm font-semibold mb-3 uppercase tracking-wider">Sensitivity</p>
          <div className="flex gap-3">
            {["low", "medium", "high"].map((s) => (
              <button
                key={s}
                onClick={() => setSensitivity(s)}
                className={`flex-1 py-2 rounded-xl border text-sm font-medium capitalize transition-all
                  ${sensitivity === s
                    ? "border-brand bg-brand/15 text-brand"
                    : "border-slate-700 bg-card text-slate-400 hover:border-slate-500"}`}
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        {/* Max highlights */}
        <div className="mt-6">
          <p className="text-slate-300 text-sm font-semibold mb-3 uppercase tracking-wider">Max Highlights</p>
          <div className="flex gap-3">
            {MAX_OPTIONS.map((n) => (
              <button
                key={n}
                onClick={() => setMaxHighlights(n)}
                className={`flex-1 py-2 rounded-xl border text-sm font-bold transition-all
                  ${maxHighlights === n
                    ? "border-brand bg-brand/15 text-brand"
                    : "border-slate-700 bg-card text-slate-400 hover:border-slate-500"}`}
              >
                {n}
              </button>
            ))}
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mt-4 flex items-center gap-2 bg-red-900/30 border border-red-500/40 rounded-xl px-4 py-3 text-red-400 text-sm">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        {/* Upload progress */}
        {uploading && uploadProgress > 0 && uploadProgress < 100 && (
          <div className="mt-4">
            <div className="flex justify-between text-xs text-slate-400 mb-1">
              <span>Uploading…</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-brand rounded-full transition-all duration-300"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}

        {/* Submit */}
        <button
          onClick={handleSubmit}
          disabled={uploading}
          className="mt-8 w-full py-4 rounded-2xl bg-brand hover:bg-brand/90 disabled:opacity-50
            text-white font-bold text-lg transition-all duration-200 shadow-lg shadow-brand/30
            hover:shadow-brand/50 hover:-translate-y-0.5 active:translate-y-0"
        >
          {uploading ? "Uploading…" : "✦ Generate Highlights"}
        </button>
      </div>
    </div>
  );
}
