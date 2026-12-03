import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
const mocks = vi.hoisted(() => ({
  state: { status: "idle" as string | null, connected: true, idleCycle: 1 },
  submit: vi.fn(),
}));
vi.mock("../app/hooks/useRobotStatus", () => ({
  useRobotStatus: () => mocks.state,
}));
vi.mock("../app/services/photoApi", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../app/services/photoApi")>()),
  submitDrawing: mocks.submit,
}));
import DrawNowButton from "../app/components/DrawNowButton";

afterEach(cleanup);
beforeEach(() => {
  mocks.state = { status: "idle", connected: true, idleCycle: 1 };
  mocks.submit.mockReset();
  sessionStorage.clear();
});
describe("Draw now", () => {
  it.each([
    "thinking",
    "drawing",
    "painting",
    "offline",
    "error",
    "unknown",
    null,
  ])("disables for %s", (status) => {
    mocks.state.status = status;
    render(<DrawNowButton code="5" />);
    expect((screen.getByRole("button") as HTMLButtonElement).disabled).toBe(
      true,
    );
    if (["thinking", "drawing", "painting"].includes(status || ""))
      expect(screen.getByRole("status").textContent).toContain("busy");
  });
  it("disables when disconnected or the ID is absent", () => {
    mocks.state.connected = false;
    const view = render(<DrawNowButton code="5" />);
    expect((screen.getByRole("button") as HTMLButtonElement).disabled).toBe(
      true,
    );
    mocks.state.connected = true;
    view.rerender(<DrawNowButton code="" />);
    expect((screen.getByRole("button") as HTMLButtonElement).disabled).toBe(
      true,
    );
  });
  it("sends once on double click and enables a deliberate repeat after idle", async () => {
    mocks.submit.mockResolvedValue({ ok: true, status: "thinking" });
    const view = render(<DrawNowButton code="5" />);
    const button = screen.getByRole("button");
    fireEvent.click(button);
    fireEvent.click(button);
    await screen.findByText("Drawing request sent.");
    expect(mocks.submit).toHaveBeenCalledTimes(1);
    const first = mocks.submit.mock.calls[0][1];
    expect((button as HTMLButtonElement).disabled).toBe(true);
    mocks.state = { status: "idle", connected: true, idleCycle: 2 };
    view.rerender(<DrawNowButton code="5" />);
    fireEvent.click(button);
    await waitFor(() => expect(mocks.submit).toHaveBeenCalledTimes(2));
    expect(mocks.submit.mock.calls[1][1]).not.toBe(first);
  });
  it("retains the request ID after a lost response and across reload", async () => {
    mocks.submit.mockRejectedValue(new Error("Network failure"));
    const view = render(<DrawNowButton code="5" />);
    fireEvent.click(screen.getByRole("button"));
    await screen.findByText("Network failure");
    const id = mocks.submit.mock.calls[0][1];
    view.unmount();
    render(<DrawNowButton code="5" />);
    fireEvent.click(screen.getByRole("button"));
    await waitFor(() => expect(mocks.submit).toHaveBeenCalledTimes(2));
    expect(mocks.submit.mock.calls[1][1]).toBe(id);
  });
  it("handles another sender reserving idle during the request", async () => {
    const { ApiError } = await import("../app/services/photoApi");
    mocks.submit.mockRejectedValue(new ApiError("Robot ocupado", 409));
    const view = render(<DrawNowButton code="5" />);
    fireEvent.click(screen.getByRole("button"));
    await screen.findByText("Robot ocupado");
    mocks.state.status = "drawing";
    view.rerender(<DrawNowButton code="5" />);
    expect((screen.getByRole("button") as HTMLButtonElement).disabled).toBe(
      true,
    );
    expect(sessionStorage.getItem("drawing-request:5")).toBeNull();
  });
});
