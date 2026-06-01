import React, { useState } from "react";
import { Play, Download, FileText, FileJson, RefreshCw, X, Clock, Zap } from "lucide-react";
import { downloadUrl, clipPreviewUrl } from "../api";

function ScoreBar({ score }) {
  const pct = Math.round(score * 100);
  const color =
    pct >= 80 ? "#ef4444" :
    pct >= 60 ? "#a855f7" :
    pct >= 40 ? "#6C63FF" : "#3b82f6";
  return (
    <div className="mt-2">
      <div className="flex justify-between text-xs text-slate-400 mb-1">
        <span>Excitement</span>
        <span style={{ color }}>{pct}%</span>
      </div>
      <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
}

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function ClipModal({ clip, jobId, onClose }) {
  return (
    <div
      className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4"
      onClick={onClose}
    >
      <div
        className="bg-card rounded-2xl overflow-hidden max-w-2xl w-full shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-700">
          <div>
            <h3 className="text-white font-semibold">Highlight #{clip.clip_index + 1}</h3>
            <p className="text-slate-400 text-xs mt-0.5">at {formatTime(clip.timestamp)}</p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white transition-colors">
            <X size={20} />
          </button>
        </div>
        <div className="bg-black">
          <video
            src={clipPreviewUrl(jobId, clip.clip_index)}
            controls
            autoPlay
            className="w-full max-h-[360px] object-contain"
          />
        </div>
        <div className="px-5 py-3 bg-card border-t border-slate-700 flex justify-between text-xs text-slate-400">
          <span>Source timestamp: {formatTime(clip.timestamp)}</span>
          <span>Score: {Math.round(clip.score * 100)}%</span>
        </div>
      </div>
    </div>
  );
}

export default function ResultsScreen({ jobId, clips, onReset }) {
  const [activeClip, setActiveClip] = useState(null);

  return (
    <div className="min-h-screen bg-dark px-4 py-10">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-block bg-brand/15 border border-brand/30 rounded-full px-4 py-1 text-brand text-sm font-medium mb-4">
            ✦ Processing Complete
          </div>
          <h1 className="text-3xl font-bold text-white mb-2">Your Highlights are Ready</h1>
          <p className="text-slate-400 text-sm">{clips.length} highlight moments detected and clipped</p>
        </div>

        {/* Play full reel */}
        <div className="flex justify-center mb-6">
          <a
            href={downloadUrl(jobId, "reel")}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-2 bg-brand hover:bg-brand/90 text-white font-bold px-8 py-3
              rounded-2xl transition-all shadow-lg shadow-brand/30 hover:shadow-brand/50 hover:-translate-y-0.5"
          >
            <Play size={18} fill="white" />
            Play Full Reel
          </a>
        </div>

        {/* Download row */}
        <div className="flex flex-wrap justify-center gap-3 mb-10">
          <a
            href={downloadUrl(jobId, "reel")}
            download
            className="flex items-center gap-2 bg-card border border-slate-700 hover:border-brand/50
              text-slate-300 hover:text-white px-5 py-2.5 rounded-xl text-sm font-medium transition-all"
          >
            <Download size={15} />
            Download Reel MP4
          </a>
          <a
            href={downloadUrl(jobId, "srt")}
            download
            className="flex items-center gap-2 bg-card border border-slate-700 hover:border-brand/50
              text-slate-300 hover:text-white px-5 py-2.5 rounded-xl text-sm font-medium transition-all"
          >
            <FileText size={15} />
            Download Timestamps SRT
          </a>
          <a
            href={downloadUrl(jobId, "metadata")}
            download
            className="flex items-center gap-2 bg-card border border-slate-700 hover:border-brand/50
              text-slate-300 hover:text-white px-5 py-2.5 rounded-xl text-sm font-medium transition-all"
          >
            <FileJson size={15} />
            Download Metadata JSON
          </a>
        </div>

        {/* Clips grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-10">
          {clips.map((clip) => (
            <div
              key={clip.clip_index}
              className="bg-card border border-slate-700 hover:border-brand/40 rounded-2xl overflow-hidden
                transition-all duration-200 hover:shadow-lg hover:shadow-brand/10 cursor-pointer group"
              onClick={() => setActiveClip(clip)}
            >
              {/* Video thumbnail / preview */}
              <div className="relative bg-black aspect-video flex items-center justify-center overflow-hidden">
                <video
                  src={clipPreviewUrl(jobId, clip.clip_index)}
                  className="w-full h-full object-cover opacity-70 group-hover:opacity-90 transition-opacity"
                  muted
                  preload="metadata"
                  onLoadedMetadata={(e) => { e.target.currentTime = 0.5; }}
                />
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="bg-brand/80 rounded-full p-3 group-hover:scale-110 transition-transform">
                    <Play size={20} fill="white" className="text-white" />
                  </div>
                </div>
                <div className="absolute top-2 left-2 bg-black/70 rounded-lg px-2 py-1 flex items-center gap-1">
                  <Clock size={11} className="text-slate-300" />
                  <span className="text-white text-xs font-mono">{formatTime(clip.timestamp)}</span>
                </div>
                <div className="absolute top-2 right-2 bg-brand/80 rounded-lg px-2 py-1">
                  <span className="text-white text-xs font-bold">#{clip.clip_index + 1}</span>
                </div>
              </div>

              <div className="p-4">
                <ScoreBar score={clip.score} />
                <div className="flex items-center justify-between mt-3">
                  <p className="text-slate-500 text-xs">
                    Duration: {clip.duration ? `${clip.duration.toFixed(1)}s` : "—"}
                  </p>
                  <p className="text-slate-500 text-xs">
                    Source: {formatTime(clip.timestamp)}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Reset button */}
        <div className="flex justify-center">
          <button
            onClick={onReset}
            className="flex items-center gap-2 bg-card border border-slate-700 hover:border-brand/50
              text-slate-300 hover:text-white px-6 py-3 rounded-xl font-medium transition-all"
          >
            <RefreshCw size={16} />
            Process Another Video
          </button>
        </div>
      </div>

      {/* Clip modal */}
      {activeClip && (
        <ClipModal
          clip={activeClip}
          jobId={jobId}
          onClose={() => setActiveClip(null)}
        />
      )}
    </div>
  );
}
