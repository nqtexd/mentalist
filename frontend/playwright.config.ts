import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
const isolated = mkdtempSync(path.join(tmpdir(), "rxguard-e2e-"));
const python =
  process.env.RXGUARD_PYTHON ||
  (process.platform === "win32"
    ? "../.venv/Scripts/python.exe"
    : "../.venv/bin/python");
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:5193",
    channel: process.env.RXGUARD_BROWSER || undefined,
  },
  webServer: [
    {
      command: `"${python}" -m uvicorn app.main:app --app-dir ../backend --port 8093`,
      url: "http://127.0.0.1:8093/api/health",
      env: {
        DATA_DIR: isolated,
        DATABASE_URL: "sqlite:///" + path.join(isolated, "test.sqlite3"),
        OPENAI_API_KEY: "",
        GROQ_API_KEY: "",
        GROQ_VISION_MODEL: "",
        GEMINI_API_KEY: "",
        OPENAI_VISION_MODEL: "",
        GEMINI_VISION_MODEL: "",
      },
    },
    {
      command: "npx vite --port 5193 --strictPort",
      url: "http://127.0.0.1:5193",
      env: { RXGUARD_API_ORIGIN: "http://127.0.0.1:8093" },
    },
  ],
});
