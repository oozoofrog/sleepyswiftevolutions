import assert from "node:assert/strict";
import path from "node:path";
import test from "node:test";
import {
  findKcSecret,
  hasNonEmptyEnvFileKey,
  resolveEvoCommand,
} from "../scripts/run-evo.mjs";

const PROJECT_ROOT = "/repo/swift-evolutions";
const TSX_BIN = "/repo/swift-evolutions/node_modules/.bin/tsx";
const CLI_PATH = "/repo/swift-evolutions/src/cli.ts";

test("uses tsx directly when GEMINI_API_KEY is already set in process.env", () => {
  let statusChecked = false;
  const resolved = resolveEvoCommand(["status", "--all"], {
    projectRoot: PROJECT_ROOT,
    tsxBin: TSX_BIN,
    cliPath: CLI_PATH,
    env: { PATH: "/usr/local/bin", GEMINI_API_KEY: "already-set-placeholder" },
    existsSync: () => false,
    isExecutable: () => true,
    checkKcSecretStatus: () => {
      statusChecked = true;
      return true;
    },
  });

  assert.equal(statusChecked, false);
  assert.equal(resolved.usedKcSecret, false);
  assert.equal(resolved.command, TSX_BIN);
  assert.deepEqual(resolved.args, [CLI_PATH, "status", "--all"]);
});

test("uses tsx directly when .env defines a non-empty GEMINI_API_KEY", () => {
  let statusChecked = false;
  const resolved = resolveEvoCommand(["script", "SE-0001"], {
    projectRoot: PROJECT_ROOT,
    tsxBin: TSX_BIN,
    cliPath: CLI_PATH,
    env: { PATH: "/usr/local/bin" },
    existsSync: (p) => p === path.join(PROJECT_ROOT, ".env"),
    readFileSync: () => "LLM_PROVIDER=gemini\nGEMINI_API_KEY=from-dotenv-placeholder\n",
    isExecutable: () => true,
    checkKcSecretStatus: () => {
      statusChecked = true;
      return true;
    },
  });

  assert.equal(statusChecked, false);
  assert.equal(resolved.usedKcSecret, false);
  assert.equal(resolved.command, TSX_BIN);
  assert.deepEqual(resolved.args, [CLI_PATH, "script", "SE-0001"]);
});

test("wraps with kc-secret from PATH when key is unset and kc-secret status succeeds", () => {
  const calls: Array<{ bin: string; key: string }> = [];
  const resolved = resolveEvoCommand(["build", "SE-0008", "--llm"], {
    projectRoot: PROJECT_ROOT,
    tsxBin: TSX_BIN,
    cliPath: CLI_PATH,
    env: { PATH: `/opt/homebrew/bin${path.delimiter}/usr/local/bin` },
    homedir: "/Users/example",
    existsSync: (p) => p === path.join(PROJECT_ROOT, ".env"),
    readFileSync: () => "# GEMINI_API_KEY=commented\nGEMINI_API_KEY=   \n",
    isExecutable: (p) => p === "/usr/local/bin/kc-secret",
    checkKcSecretStatus: (bin, key) => {
      calls.push({ bin, key });
      return true;
    },
  });

  assert.deepEqual(calls, [{ bin: "/usr/local/bin/kc-secret", key: "GEMINI_API_KEY" }]);
  assert.equal(resolved.usedKcSecret, true);
  assert.equal(resolved.command, "/usr/local/bin/kc-secret");
  assert.deepEqual(resolved.args, [
    "run",
    "-k",
    "GEMINI_API_KEY",
    "--",
    TSX_BIN,
    CLI_PATH,
    "build",
    "SE-0008",
    "--llm",
  ]);
});

test("falls back to ~/.local/bin/kc-secret when kc-secret is not in PATH", () => {
  const expectedBin = path.join("/Users/example", ".local", "bin", "kc-secret");
  const resolved = resolveEvoCommand(["--help"], {
    projectRoot: PROJECT_ROOT,
    tsxBin: TSX_BIN,
    cliPath: CLI_PATH,
    env: { PATH: "/usr/bin:/bin" },
    homedir: "/Users/example",
    existsSync: () => false,
    isExecutable: (p) => p === expectedBin,
    checkKcSecretStatus: () => true,
  });

  assert.equal(resolved.usedKcSecret, true);
  assert.equal(resolved.command, expectedBin);
  assert.deepEqual(resolved.args, [
    "run",
    "-k",
    "GEMINI_API_KEY",
    "--",
    TSX_BIN,
    CLI_PATH,
    "--help",
  ]);
});

test("falls back to tsx directly when kc-secret status fails", () => {
  const resolved = resolveEvoCommand(["status"], {
    projectRoot: PROJECT_ROOT,
    tsxBin: TSX_BIN,
    cliPath: CLI_PATH,
    env: { PATH: "/usr/local/bin" },
    existsSync: () => false,
    isExecutable: (p) => p === "/usr/local/bin/kc-secret",
    checkKcSecretStatus: () => false,
  });

  assert.equal(resolved.usedKcSecret, false);
  assert.equal(resolved.command, TSX_BIN);
  assert.deepEqual(resolved.args, [CLI_PATH, "status"]);
});

test("falls back to tsx directly when kc-secret binary is absent", () => {
  const resolved = resolveEvoCommand(["next"], {
    projectRoot: PROJECT_ROOT,
    tsxBin: TSX_BIN,
    cliPath: CLI_PATH,
    env: { PATH: "/usr/bin:/bin" },
    homedir: "/Users/example",
    existsSync: () => false,
    isExecutable: () => false,
  });

  assert.equal(resolved.usedKcSecret, false);
  assert.equal(resolved.command, TSX_BIN);
  assert.deepEqual(resolved.args, [CLI_PATH, "next"]);
});

test("hasNonEmptyEnvFileKey ignores commented or blank values and handles missing files", () => {
  assert.equal(
    hasNonEmptyEnvFileKey("/missing/.env", "GEMINI_API_KEY", { existsSync: () => false }),
    false,
  );
  assert.equal(
    hasNonEmptyEnvFileKey("/repo/.env", "GEMINI_API_KEY", {
      existsSync: () => true,
      readFileSync: () => "# GEMINI_API_KEY=ignored\nGEMINI_API_KEY=\n",
    }),
    false,
  );
  assert.equal(
    hasNonEmptyEnvFileKey("/repo/.env", "GEMINI_API_KEY", {
      existsSync: () => true,
      readFileSync: () => 'GEMINI_API_KEY="  "\n',
    }),
    false,
  );
  assert.equal(
    hasNonEmptyEnvFileKey("/repo/.env", "GEMINI_API_KEY", {
      existsSync: () => true,
      readFileSync: () => "GEMINI_API_KEY=non-empty\n",
    }),
    true,
  );
});

test("findKcSecret returns null when neither PATH nor ~/.local/bin has kc-secret", () => {
  assert.equal(
    findKcSecret({
      env: { PATH: "/usr/bin:/bin" },
      homedir: "/Users/example",
      isExecutable: () => false,
    }),
    null,
  );
});
