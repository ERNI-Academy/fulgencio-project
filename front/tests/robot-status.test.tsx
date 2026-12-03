import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
const mocks = vi.hoisted(() => ({
  callbacks: new Map<string, (snapshot: { val: () => unknown }) => void>(),
  stops: new Map<string, ReturnType<typeof vi.fn>>(),
}));
vi.mock("../firebaseConfig", () => ({ getFirebaseDatabase: () => ({}) }));
vi.mock("firebase/database", () => ({
  ref: (_db: unknown, path: string) => path,
  onValue: (
    path: string,
    callback: (snapshot: { val: () => unknown }) => void,
  ) => {
    mocks.callbacks.set(path, callback);
    const stop = vi.fn();
    mocks.stops.set(path, stop);
    return stop;
  },
}));
import { useRobotStatus } from "../app/hooks/useRobotStatus";
afterEach(cleanup);
it("listens only while connected, tracks idle cycles and unsubscribes", () => {
  const { result, unmount } = renderHook(() => useRobotStatus());
  expect(result.current.connected).toBe(false);
  act(() => mocks.callbacks.get(".info/connected")!({ val: () => true }));
  act(() => mocks.callbacks.get("status")!({ val: () => "idle" }));
  expect(result.current.status).toBe("idle");
  act(() => mocks.callbacks.get("status")!({ val: () => "drawing" }));
  act(() => mocks.callbacks.get("status")!({ val: () => "idle" }));
  expect(result.current.idleCycle).toBe(2);
  const stop = mocks.stops.get("status")!;
  act(() => mocks.callbacks.get(".info/connected")!({ val: () => false }));
  expect(stop).toHaveBeenCalled();
  expect(result.current.status).toBeNull();
  expect(result.current.connected).toBe(false);
  unmount();
  expect(mocks.stops.get(".info/connected")).toHaveBeenCalled();
});
