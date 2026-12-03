import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createElement } from "react";
const mocks = vi.hoisted(() => ({register: vi.fn(),generate: vi.fn(),replace: vi.fn(),update: vi.fn()}));
vi.mock("next/navigation", () => ({useRouter: () => ({replace:mocks.replace}),
  useSearchParams: () => new URLSearchParams("name=User&email=test%40example.com&source=gallery")}));
vi.mock("next/image", () => ({default: ({src,alt}:{src:string,alt:string}) => createElement("img",{src,alt})}));
vi.mock("../app/components/TimedProgressBar", () => ({default: () => null}));
vi.mock("../app/services/photoApi", async importOriginal => ({...await importOriginal<typeof import("../app/services/photoApi")>(),
  registerPhotoUser:mocks.register,generateCaricature:mocks.generate}));
vi.mock("../firebaseConfig", () => ({getFirebaseDatabase: () => ({})}));
vi.mock("firebase/database", () => ({ref: () => "root", update:mocks.update}));
import PhotoCapturePage from "../app/photo/capture/page";
import RefillPage from "../app/refill/page";
afterEach(() => {cleanup();sessionStorage.clear();vi.clearAllMocks();});
it("retries generation with the same registered ID", async () => {
  sessionStorage.setItem("photo:selectedImageDataUrl","data:image/png;base64,photo");
  mocks.register.mockResolvedValue("42");
  mocks.generate.mockRejectedValueOnce(new Error("Try again")).mockResolvedValueOnce(undefined);
  render(<PhotoCapturePage />);
  fireEvent.click(await screen.findByRole("button",{name:"Send"}));
  await screen.findByText("Try again");
  fireEvent.click(screen.getByRole("button",{name:"Cerrar"}));
  fireEvent.click(screen.getByRole("button",{name:"Send"}));
  await waitFor(() => expect(mocks.replace).toHaveBeenCalledWith("/photo/code?code=42"));
  expect(mocks.register).toHaveBeenCalledTimes(1);
  expect(mocks.generate.mock.calls.map(call=>call[0])).toEqual(["42","42"]);
});
it("refill resets status and clears the command in one update", async () => {
  mocks.update.mockResolvedValue(undefined);
  render(<RefillPage />);
  fireEvent.click(screen.getByRole("button",{name:"Reset Status"}));
  await screen.findByText("Status y robot_action actualizado a idle.");
  expect(mocks.update).toHaveBeenCalledExactlyOnceWith("root",{status:"idle",robot_action:null});
});
