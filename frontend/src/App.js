import React, { useState, useEffect, useRef } from "react";
import "./index.css";
import UploadScreen from "./components/UploadScreen";
import ProcessingScreen from "./components/ProcessingScreen";
import ResultsScreen from "./components/ResultsScreen";
import { uploadFile, uploadUrl, startProcess, getStatus, getClips } from "./api";

const SCREEN = { UPLOAD: "upload", PROCESSING: "processing", RESULTS: "results" };

export default function App() {
  const [screen, setScreen] = useState(SCREEN.UPLOAD);
  const [jobId, setJobId] = useState(null);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState("");
  const [message, setMessage] = useState("");
  const [clips, setClips] = useState([]);
  const [error, setError] = useState("");
  const pollRef = useRef(null);

  const startPolling = (jid) => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const status = await getStatus(jid);
        setProgress(status.progress || 0);
        setStage(status.stage || "");
        setMessage(status.message || "");

        if (status.status === "completed") {
          clearInterval(pollRef.current);
          const clipsData = await getClips(jid);
          setClips(clipsData.clips || []);
          setScreen(SCREEN.RESULTS);
        } else if (status.status === "failed") {
          clearInterval(pollRef.current);
          setError(status.message || "Processing failed. Please try again.");
          setScreen(SCREEN.UPLOAD);
        }
      } catch (err) {
        console.error("Status poll error:", err);
      }
    }, 2000);
  };

  useEffect(() => {
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, []);

  const handleStart = async ({ file, url, contentType, maxHighlights, sensitivity, onProgress }) => {
    setError("");
    let data;
    if (file) {
      data = await uploadFile(file, onProgress);
    } else {
      data = await uploadUrl(url);
    }
    const jid = data.job_id;
    setJobId(jid);
    setProgress(0);
    setStage("Starting…");
    setScreen(SCREEN.PROCESSING);
    await startProcess(jid, contentType, maxHighlights, sensitivity);
    startPolling(jid);
  };

  const handleReset = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    setScreen(SCREEN.UPLOAD);
    setJobId(null);
    setProgress(0);
    setStage("");
    setMessage("");
    setClips([]);
    setError("");
  };

  return (
    <div className="min-h-screen bg-dark">
      {screen === SCREEN.UPLOAD && (
        <UploadScreen
          onStart={handleStart}
          initialError={error}
        />
      )}
      {screen === SCREEN.PROCESSING && (
        <ProcessingScreen
          progress={progress}
          stage={stage}
          message={message}
        />
      )}
      {screen === SCREEN.RESULTS && (
        <ResultsScreen
          jobId={jobId}
          clips={clips}
          onReset={handleReset}
        />
      )}
    </div>
  );
}
