"use client";
import { useEffect, useState } from "react";
import { onValue, ref } from "firebase/database";
import { getFirebaseDatabase } from "../../firebaseConfig";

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
    let database;
    try {
      database = getFirebaseDatabase();
    } catch (error) {
      console.error(
        error instanceof Error ? error.message : "Firebase unavailable",
      );
      return;
    }
    let stopStatus: (() => void) | undefined;
    const stopConnection = onValue(
      ref(database, ".info/connected"),
      (snapshot) => {
        const connected = snapshot.val() === true;
        stopStatus?.();
        setState((previous) => ({ ...previous, connected, status: null }));
        if (connected) {
          stopStatus = onValue(
            ref(database, "status"),
            (value) => {
              const status =
                typeof value.val() === "string" ? value.val() : null;
              setState((previous) => ({
                ...previous,
                status,
                idleCycle:
                  previous.idleCycle +
                  (status === "idle" && previous.status !== "idle" ? 1 : 0),
              }));
            },
            () => setState((previous) => ({ ...previous, status: null })),
          );
        }
      },
      () =>
        setState((previous) => ({
          ...previous,
          connected: false,
          status: null,
        })),
    );
    return () => {
      stopConnection();
      stopStatus?.();
    };
  }, []);
  return state;
}
