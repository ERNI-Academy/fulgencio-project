import { afterEach, expect, it, vi } from "vitest";
import {
  generateCaricature,
  registerPhotoUser,
} from "../app/services/photoApi";
afterEach(() => vi.unstubAllGlobals());
it("only confirms generation after storage of the matching ID", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue({
        ok: true,
        json: async () => ({ ok: true, storedInSql: false, orderNumber: "5" }),
      }),
  );
  await expect(generateCaricature("5", "photo")).rejects.toThrow(
    "not been saved",
  );
});
it("preserves bigint IDs as strings", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue({
        ok: true,
        json: async () => ({ orderNumber: "9007199254740993" }),
      }),
  );
  expect(
    await registerPhotoUser({
      fullName: "User",
      email: "test@example.com",
      requestId: "same",
    }),
  ).toBe("9007199254740993");
});
