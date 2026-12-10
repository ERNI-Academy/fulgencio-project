"use client";
import { useEffect, useState } from "react";
import { fetchRobotStatus } from "../services/photoApi";

export interface RobotState {
  status: string | null;
  connected: boolean;
  idleCycle: number;
}

export function useRobotStatus(): RobotState {
  const [state, setState] = useState<RobotState>({
    status: null,
    connected: false,
    idleCycle: 0,
  });
  useEffect(() => {
    let active = true;
    let polling = false;
    const refresh = async () => {
      if (polling) return;
      polling = true;
      try {
        const status = await fetchRobotStatus();
        if (active) {
          setState((previous) => ({
            connected: true,
            status,
            idleCycle:
              previous.idleCycle +
              (status === "idle" && previous.status !== "idle" ? 1 : 0),
          }));
        }
      } catch {
        if (active)
          setState((previous) => ({
            ...previous,
            connected: false,
            status: null,
          }));
      } finally {
        polling = false;
      }
    };
    void refresh();
    const timer = window.setInterval(() => void refresh(), 2000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);
  return state;
}
