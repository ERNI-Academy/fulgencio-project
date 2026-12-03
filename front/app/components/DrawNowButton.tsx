"use client";
import { useRef, useState } from "react";
import { ApiError, submitDrawing, createRequestId } from "../services/photoApi";
import { useRobotStatus } from "../hooks/useRobotStatus";

export default function DrawNowButton({ code }: { code: string }) {
  const { status, connected, idleCycle } = useRobotStatus();
  const [submitting, setSubmitting] = useState(false);
  const [acceptedCycle, setAcceptedCycle] = useState<number | null>(null);
  const [message, setMessage] = useState("");
  const sending = useRef(false);
  const requestId = useRef<string | null>(null);
  const validCode = /^[1-9]\d*$/.test(code);
  const pending = acceptedCycle !== null && idleCycle <= acceptedCycle;
  const disabled =
    !validCode || !connected || status !== "idle" || submitting || pending;

  const draw = async () => {
    if (disabled || sending.current) return;
    sending.current = true;
    setSubmitting(true);
    setMessage("");
    try {
      const key = `drawing-request:${code}`;
      requestId.current ??= sessionStorage.getItem(key) || createRequestId();
      sessionStorage.setItem(key, requestId.current);
      const result = await submitDrawing(code, requestId.current);
      if (!result.ok)
        throw new ApiError("The drawing request was not accepted.", 503);
      sessionStorage.removeItem(key);
      requestId.current = null;
      setAcceptedCycle(result.status === "idle" ? null : idleCycle);
      setMessage("Drawing request sent.");
    } catch (error) {
      if (
        error instanceof ApiError &&
        error.status >= 400 &&
        error.status < 500
      ) {
        sessionStorage.removeItem(`drawing-request:${code}`);
        requestId.current = null;
      }
      setMessage(
        error instanceof Error
          ? error.message
          : "Unable to request the drawing.",
      );
    } finally {
      sending.current = false;
      setSubmitting(false);
    }
  };

  const availability = !validCode
    ? "Invalid order number."
    : !connected
      ? "Connecting to the robot…"
      : ["thinking", "drawing", "painting"].includes(status || "")
        ? "The robot is busy. Please wait."
        : status !== "idle"
          ? "The robot is unavailable. Please wait."
          : pending
            ? "Waiting for the robot to start…"
            : "The robot is ready.";

  return (
    <div className="w-full max-w-xs flex flex-col items-center gap-3">
      <button
        type="button"
        onClick={draw}
        disabled={disabled}
        className="w-full py-3 px-6 rounded-lg font-semibold bg-white text-[#033778] disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {submitting ? "Sending…" : "Draw now!"}
      </button>
      <p role="status" aria-live="polite" className="text-center text-white">
        {availability}
      </p>
      {message && (
        <p aria-live="polite" className="text-center text-white">
          {message}
        </p>
      )}
    </div>
  );
}
