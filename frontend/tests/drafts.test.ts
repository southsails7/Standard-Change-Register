import { describe, expect, it, vi } from "vitest";

import { clearAllDrafts, clearDraft, loadDraft, saveDraft } from "../src/utils/drafts";

const isText = (values: unknown): values is { text: string } =>
  typeof (values as { text?: unknown } | null)?.text === "string";

describe("form drafts", () => {
  it("returns a saved draft for the same version only", () => {
    saveDraft("form", "v1", { text: "kept" });

    expect(loadDraft("form", "v1", isText)).toEqual({ text: "kept" });
    expect(loadDraft("form", "v2", isText)).toBeNull();
  });

  it("ignores drafts that are corrupt or the wrong shape", () => {
    window.sessionStorage.setItem("scr-draft:corrupt", "{not json");
    saveDraft("shape", null, { text: 42 });

    expect(loadDraft("corrupt", null, isText)).toBeNull();
    expect(loadDraft("shape", null, isText)).toBeNull();
    expect(loadDraft("missing", null, isText)).toBeNull();
  });

  it("clears one draft, or every draft but nothing else", () => {
    saveDraft("a", null, { text: "a" });
    saveDraft("b", null, { text: "b" });
    window.sessionStorage.setItem("unrelated", "stays");

    clearDraft("a");
    expect(loadDraft("a", null, isText)).toBeNull();
    expect(loadDraft("b", null, isText)).not.toBeNull();

    clearAllDrafts();
    expect(loadDraft("b", null, isText)).toBeNull();
    expect(window.sessionStorage.getItem("unrelated")).toBe("stays");
  });

  it("carries on when storage is unavailable", () => {
    saveDraft("form", null, { text: "saved before storage failed" });
    const blocked = () => {
      throw new Error("blocked");
    };
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(blocked);
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(blocked);
    vi.spyOn(Storage.prototype, "removeItem").mockImplementation(blocked);
    vi.spyOn(Storage.prototype, "key").mockImplementation(blocked);

    expect(() => saveDraft("form", null, { text: "x" })).not.toThrow();
    expect(loadDraft("form", null, isText)).toBeNull();
    expect(() => clearDraft("form")).not.toThrow();
    expect(() => clearAllDrafts()).not.toThrow();
  });
});
