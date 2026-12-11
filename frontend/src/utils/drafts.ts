const PREFIX = "scr-draft:";

interface StoredDraft {
  version: string | null;
  values: unknown;
}

function attempt<T>(action: () => T, fallback: T): T {
  try {
    return action();
  } catch {
    return fallback;
  }
}

export function loadDraft<T>(
  key: string,
  version: string | null,
  isValues: (values: unknown) => values is T,
): T | null {
  return attempt(() => {
    const raw = window.sessionStorage.getItem(PREFIX + key);
    if (raw === null) return null;
    const draft = JSON.parse(raw) as StoredDraft;
    return draft.version === version && isValues(draft.values) ? draft.values : null;
  }, null);
}

export function saveDraft(key: string, version: string | null, values: unknown): void {
  const draft: StoredDraft = { version, values };
  attempt(
    () => window.sessionStorage.setItem(PREFIX + key, JSON.stringify(draft)),
    undefined,
  );
}

export function clearDraft(key: string): void {
  attempt(() => window.sessionStorage.removeItem(PREFIX + key), undefined);
}

export function clearAllDrafts(): void {
  attempt(() => {
    const storage = window.sessionStorage;
    const keys = Array.from({ length: storage.length }, (_, index) => storage.key(index));
    for (const key of keys) {
      if (key?.startsWith(PREFIX)) storage.removeItem(key);
    }
  }, undefined);
}
