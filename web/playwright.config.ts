import { defineConfig } from "@playwright/test";

const liveOpenAI = process.env.FRI_TEST_OPENAI_DEMO === "true";

export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: liveOpenAI ? "http://127.0.0.1:8001" : "http://127.0.0.1:8002",
    browserName: "chromium",
    channel: "msedge",
    viewport: { width: 1600, height: 1080 },
    deviceScaleFactor: 1.5,
    acceptDownloads: true,
  },
  webServer: liveOpenAI
    ? undefined
    : {
        command:
          ".venv-v12\\Scripts\\python.exe -m uvicorn football_recruitment.assistant.api:create_app --factory --host 127.0.0.1 --port 8002",
        cwd: "..",
        env: { PYTHONPATH: "src", FRI_ENABLE_OPENAI: "false" },
        url: "http://127.0.0.1:8002/api/catalog",
        reuseExistingServer: false,
        timeout: 30000,
      },
});
