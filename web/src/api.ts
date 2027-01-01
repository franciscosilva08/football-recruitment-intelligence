export class ClubScopeError extends Error {
  constructor(message: string, readonly compatibleIds: number[]) {
    super(message);
  }
}

export class Api {
  session = "";
  async request<T>(
    path: string,
    method = "GET",
    body?: unknown,
    headers?: Record<string, string>,
  ): Promise<T> {
    const response = await fetch("/api" + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(this.session ? { "X-Session-Id": this.session } : {}),
        ...headers,
      },
      ...(method !== "GET" ? { body: JSON.stringify(body ?? {}) } : {}),
    });
    if (!response.ok) {
      const error = await response
        .json()
        .catch(() => ({ detail: "Request failed" }));
      const message = typeof error.detail === "string" ? error.detail : "Invalid request";
      if (error.code === "club_scope_conflict" && Array.isArray(error.compatible_club_ids))
        throw new ClubScopeError(message, error.compatible_club_ids);
      throw new Error(message);
    }
    return response.json() as Promise<T>;
  }
  async download(format: string, objective: string, count: number) {
    const response = await fetch("/api/reports/" + format, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Session-Id": this.session,
      },
      body: JSON.stringify({ objective, count }),
    });
    if (!response.ok) throw new Error("Report generation failed");
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = "scouting-report." + format;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }
}
export const api = new Api();
