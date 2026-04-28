import { useState, useRef, useCallback, useEffect } from 'react';

/**
 * Custom hook for capturing microphone audio and streaming it
 * via WebSocket to the backend for real-time transcription.
 *
 * Returns segment-based transcript with trust scores for
 * the synchronized real-time pipeline.
 */
export function useRecorder(systemMode = 'offline') {
  const [isRecording, setIsRecording] = useState(false);
  const [segments, setSegments] = useState([]);
  // { text, trust_score, is_final, isChecking }
  const [currentPartial, setCurrentPartial] = useState('');
  const [latestTrustScore, setLatestTrustScore] = useState(null);
  const [latestStatus, setLatestStatus] = useState(null);
  const [latestVerification, setLatestVerification] = useState(null);
  const [wsStatus, setWsStatus] = useState('idle');
  const mediaRecorderRef = useRef(null);
  const websocketRef = useRef(null);
  const streamRef = useRef(null);

  const cleanup = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      try {
        mediaRecorderRef.current.stop();
      } catch (e) {
        console.warn('MediaRecorder stop error:', e);
      }
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
      websocketRef.current.close();
    }
    websocketRef.current = null;
    mediaRecorderRef.current = null;
    setIsRecording(false);
    setWsStatus('idle');
  }, []);

  useEffect(() => {
    return cleanup;
  }, [cleanup]);

  useEffect(() => {
    if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
      websocketRef.current.send(JSON.stringify({ type: "mode_change", mode: systemMode }));
    }
  }, [systemMode]);

  const getSupportedMimeType = useCallback(() => {
    const types = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/ogg;codecs=opus',
      'audio/ogg',
    ];
    for (const type of types) {
      if (MediaRecorder.isTypeSupported(type)) {
        console.log('Using audio MIME type:', type);
        return type;
      }
    }
    console.warn('No preferred MIME type supported, using browser default');
    return '';
  }, []);

  const startRecording = useCallback(async () => {
    try {
      console.log('Requesting microphone access...');
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true,
        }
      });
      console.log('Microphone access granted');
      streamRef.current = stream;

      const mimeType = getSupportedMimeType();
      const options = mimeType ? { mimeType } : {};
      const mediaRecorder = new MediaRecorder(stream, options);
      mediaRecorderRef.current = mediaRecorder;
      setSegments([]);
      setCurrentPartial('');
      setLatestTrustScore(null);
      setLatestStatus(null);
      setWsStatus('connecting');

      const wsUrl = `ws://127.0.0.1:8000/api/transcribe/chunk?system_mode=${systemMode}`;
      console.log('Connecting WebSocket to:', wsUrl);
      const ws = new WebSocket(wsUrl);
      websocketRef.current = ws;

      ws.onopen = () => {
        console.log('WebSocket connected');
        setWsStatus('connected');
        // 250ms chunks for real-time pipeline
        mediaRecorder.start(250);
        setIsRecording(true);
        console.log('Recording started (250ms chunks)');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.is_final) {
            // Finalized segment with trust score — replace ONLY the matching checking segment
            const v = data.verification || {};
            const text = data.transcript || data.text;
            const score = v.score !== undefined ? v.score : data.trust_score;
            const verdict = v.verdict !== undefined ? v.verdict : data.status;
            
            const finalizedEntry = {
              text: text,
              trust_score: score,
              status: verdict,
              explanation: v.explanation,
              source_url: v.source_url,
              publisher: v.publisher,
              is_final: true,
              isChecking: false
            };

            setSegments(prev => {
              // Try to replace the specific isChecking segment that matches this text
              let replaced = false;
              const updated = prev.map(s => {
                if (!replaced && s.isChecking && s.text === text) {
                  replaced = true;
                  return finalizedEntry;
                }
                return s;
              });
              if (replaced) return updated;
              // Fallback: remove oldest isChecking segment and append finalized
              const firstCheckingIdx = prev.findIndex(s => s.isChecking);
              if (firstCheckingIdx !== -1) {
                const copy = [...prev];
                copy.splice(firstCheckingIdx, 1, finalizedEntry);
                return copy;
              }
              return [...prev, finalizedEntry];
            });
            setCurrentPartial('');
            setLatestTrustScore(score);
            setLatestStatus(verdict);
            setLatestVerification(v);
          } else if (data.status === 'CHECKING') {
            // Currently fact-checking a segment — show pulsing icon
            if (data.checking_text) {
              setSegments(prev => [
                ...prev,
                {
                  text: data.checking_text,
                  trust_score: null,
                  is_final: false,
                  isChecking: true
                }
              ]);
            }
            setCurrentPartial('');
          } else {
            // Partial transcript update — use partial_text (just the window)
            setCurrentPartial(data.partial_text || data.text || '');
          }
        } catch (err) {
          console.error('Error parsing websocket message:', err);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket Error:', error);
        setWsStatus('error');
        cleanup();
      };

      ws.onclose = (event) => {
        console.log('WebSocket closed:', event.code, event.reason);
        if (websocketRef.current) {
          cleanup();
        }
      };

      mediaRecorder.ondataavailable = (event) => {
        if (
          event.data.size > 0 &&
          websocketRef.current &&
          websocketRef.current.readyState === WebSocket.OPEN
        ) {
          websocketRef.current.send(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        console.log('MediaRecorder stopped');
        if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
          websocketRef.current.close();
        }
      };

    } catch (err) {
      console.error('Error starting recording:', err);
      if (err.name === 'NotAllowedError') {
        console.error('Microphone permission denied.');
      } else if (err.name === 'NotFoundError') {
        console.error('No microphone found.');
      }
      setWsStatus('error');
      cleanup();
    }
  }, [cleanup, getSupportedMimeType, systemMode]);

  const stopRecording = useCallback(() => {
    cleanup();
  }, [cleanup]);

  const toggleRecording = useCallback(() => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  }, [isRecording, startRecording, stopRecording]);

  // Build a flat transcript string for backward compat (analyze button)
  const transcript = segments.map(s => s.text).join(' ') +
    (currentPartial ? ' ' + currentPartial : '');

  return {
    isRecording,
    transcript: transcript.trim(),
    segments,
    currentPartial,
    latestTrustScore,
    latestStatus,
    latestVerification,
    setTranscript: () => {},  // no-op for compat
    wsStatus,
    startRecording,
    stopRecording,
    toggleRecording,
  };
}
